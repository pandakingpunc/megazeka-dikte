"""Megazeka-Dikte kirletici modülü.

Temiz Türkçe paragraflar ve terim havuzundan (ham dikte, temiz hedef, sistem mesajı)
üçlüleri üretir. Yalnız Python standart kütüphanesi kullanır ve verilen `rng`
üzerinden tamamen deterministiktir.
"""

from __future__ import annotations

import random
import re
from typing import Any, Sequence

# docs/SPEC.md bölüm 2 — birebir sabit yönerge
SABIT_YONERGE = (
    "Sen Megazeka-Dikte'sin. Kullanıcının mikrofonla söyleyip yazıya dökülen "
    "metnini temize çek: dolguları ve tekrarları at, kendini düzelttiği yerde "
    "son söylediğini tut, noktalama ve yazımı düzelt. Anlamı, tonu ve bilgiyi "
    "değiştirme, yeni bilgi ekleme. Yalnız düzeltilmiş metni yaz."
)

# --- Türkçe ses ve yazım sabitleri ---

KALIN_DUZ = set("aı")
KALIN_YUVARLAK = set("ou")
INCE_DUZ = set("eiî")
INCE_YUVARLAK = set("öü")
SAPKALI_UNLULER = set("âîû")
TUM_UNLULER = KALIN_DUZ | KALIN_YUVARLAK | INCE_DUZ | INCE_YUVARLAK | SAPKALI_UNLULER
SERT_UNSUZLER = set("fstkçşhp")

# İnce 'l' veya yerleşik ince uyum alan Türkçe/alıntı son kelimeler
PALATAL_INCE_SONLAR = {
    "alkol",
    "ampul",
    "bilal",
    "celal",
    "cemal",
    "dijital",
    "gol",
    "harf",
    "hayal",
    "hilal",
    "interpol",
    "kabul",
    "kalp",
    "kemal",
    "kontrol",
    "mahsul",
    "meşgul",
    "misal",
    "nihal",
    "protokol",
    "resul",
    "rol",
    "saat",
    "sembol",
    "terminal",
    "usul",
    "zülal",
}

GECERLI_EKLER = {"i", "e", "de", "den", "in", "le"}

YUVA_RE = re.compile(r"\{([a-zçğıöşüA-ZÇĞİÖŞÜ0-9_]+)(?:#([a-zçğıöşüA-ZÇĞİÖŞÜ0-9_]+))?(?::([a-z]+))?\}")

# --- Türkçe büyük/küçük harf yardımcıları ---

_TR_LOWER_MAP = str.maketrans({"I": "ı", "İ": "i", "Â": "â", "Î": "î", "Û": "û"})
_TR_UPPER_MAP = str.maketrans({"i": "İ", "ı": "I", "â": "Â", "î": "Î", "û": "Û"})
_SAPKA_MAP = str.maketrans({"â": "a", "î": "i", "û": "u", "Â": "A", "Î": "İ", "Û": "U"})


def tr_lower(metin: str) -> str:
    """Türkçe kurallarına uygun küçük harfe çevirme (I→ı, İ→i)."""
    return metin.translate(_TR_LOWER_MAP).lower()


def tr_upper(metin: str) -> str:
    """Türkçe kurallarına uygun büyük harfe çevirme (i→İ, ı→I)."""
    return metin.translate(_TR_UPPER_MAP).upper()


def tr_capitalize(metin: str) -> str:
    """İlk karakteri Türkçe kurallarına göre büyütür, kalanını korur."""
    if not metin:
        return metin
    return tr_upper(metin[0]) + metin[1:]


def _tr_uncapitalize_first(metin: str) -> str:
    if not metin:
        return metin
    return tr_lower(metin[0]) + metin[1:]


def _cumle_basinda_mi(metin: str, indeks: int) -> bool:
    onceki = metin[:indeks].rstrip()
    if not onceki:
        return True
    return onceki[-1] in ".?!\n"


def _camel_veya_kisaltma_mi(kelime: str) -> bool:
    """iPhone, macOS, GPU, ODTÜ gibi yazımı korunacak özel biçimleri tanır."""
    if len(kelime) >= 2 and any(ch.isupper() for ch in kelime[1:]):
        return True
    return False


# --- Türkçe ek uyumu ---

def _son_kelime_okunus(okunus: str) -> str:
    temiz = tr_lower(okunus.strip())
    parcalar = [p for p in re.split(r"[\s\-/]+", temiz) if any(ch.isalpha() for ch in p)]
    if not parcalar:
        return temiz
    return re.sub(r"[^a-zçğıöşüâîû]", "", parcalar[-1])


def _son_unlu_bilgisi(son_kelime: str) -> tuple[str, bool, bool, bool, bool]:
    """Döner: (son_unlu, kalin_mi, yuvarlak_mi, unluyle_biter_mi, sert_biter_mi)."""
    if not son_kelime:
        return ("e", False, False, False, False)

    son_harf = son_kelime[-1]
    unluyle_biter = son_harf in TUM_UNLULER
    sert_biter = son_harf in SERT_UNSUZLER

    son_unlu = "e"
    for ch in reversed(son_kelime):
        if ch in TUM_UNLULER:
            son_unlu = ch
            break

    if son_kelime in PALATAL_INCE_SONLAR:
        kalin_mi = False
        yuvarlak_mi = son_unlu in (KALIN_YUVARLAK | INCE_YUVARLAK | {"û"})
        return (son_unlu, kalin_mi, yuvarlak_mi, unluyle_biter, sert_biter)

    if son_unlu == "â":
        # 'l' veya 'k' ile biten â'lı kelimeler genelde ince ek alır (kemâl→i, idrâk→i)
        kalin_mi = not (son_kelime.endswith("l") or son_kelime.endswith("k"))
        yuvarlak_mi = False
    elif son_unlu == "û":
        kalin_mi = not son_kelime.endswith("l")
        yuvarlak_mi = True
    elif son_unlu == "î":
        kalin_mi = False
        yuvarlak_mi = False
    elif son_unlu in KALIN_DUZ:
        kalin_mi = True
        yuvarlak_mi = False
    elif son_unlu in KALIN_YUVARLAK:
        kalin_mi = True
        yuvarlak_mi = True
    elif son_unlu in INCE_DUZ:
        kalin_mi = False
        yuvarlak_mi = False
    else:
        kalin_mi = False
        yuvarlak_mi = True

    return (son_unlu, kalin_mi, yuvarlak_mi, unluyle_biter, sert_biter)


def _iki_yonlu(kalin_mi: bool) -> str:
    return "a" if kalin_mi else "e"


def _dort_yonlu(kalin_mi: bool, yuvarlak_mi: bool) -> str:
    if kalin_mi:
        return "u" if yuvarlak_mi else "ı"
    return "ü" if yuvarlak_mi else "i"


def ek_olustur(okunus: str, ek: str, iyelik: bool = False) -> str:
    """Verilen okunuşun son hecesine göre kesmesiz Türkçe durum ekini döndürür."""
    if ek not in GECERLI_EKLER:
        raise ValueError(f"Desteklenmeyen ek: {ek!r}")

    son_kelime = _son_kelime_okunus(okunus)
    _, kalin_mi, yuvarlak_mi, unluyle_biter, sert_biter = _son_unlu_bilgisi(son_kelime)
    v2 = _iki_yonlu(kalin_mi)
    v4 = _dort_yonlu(kalin_mi, yuvarlak_mi)
    d_harfi = "t" if sert_biter else "d"
    iyelik_n = iyelik and unluyle_biter

    if ek == "i":
        if iyelik_n:
            return "n" + v4
        return ("y" if unluyle_biter else "") + v4
    if ek == "e":
        if iyelik_n:
            return "n" + v2
        return ("y" if unluyle_biter else "") + v2
    if ek == "de":
        return ("n" if iyelik_n else "") + d_harfi + v2
    if ek == "den":
        return ("n" if iyelik_n else "") + d_harfi + v2 + "n"
    if ek == "in":
        return ("n" if unluyle_biter else "") + v4 + "n"
    if ek == "le":
        return ("y" if unluyle_biter else "") + "l" + v2
    raise ValueError(f"Desteklenmeyen ek: {ek!r}")


def _unlu_sayisi(kelime: str) -> int:
    return sum(1 for ch in tr_lower(kelime) if ch in TUM_UNLULER)


def _govde_yumusat(govde: str) -> str:
    """Kesmesiz (bitişik) yazılımda çok heceli sözcüklerde ünsüz yumuşaması uygular."""
    if not govde:
        return govde
    son_parca = govde.split()[-1]
    if _unlu_sayisi(son_parca) < 2 or len(son_parca) < 3:
        return govde

    son_kucuk = tr_lower(son_parca)
    son = son_kucuk[-1]
    onceki = son_kucuk[-2]
    buyuk_mu = govde[-1].isupper()

    yeni = None
    if son == "k" and onceki in TUM_UNLULER:
        yeni = "Ğ" if buyuk_mu else "ğ"
    elif son == "k" and onceki == "n":
        yeni = "G" if buyuk_mu else "g"
    elif son == "p" and onceki in TUM_UNLULER:
        yeni = "B" if buyuk_mu else "b"
    elif son == "ç" and onceki in TUM_UNLULER:
        yeni = "C" if buyuk_mu else "c"

    if yeni is None:
        return govde
    return govde[:-1] + yeni


def _duyulan_turkce_fonetik_mi(duyulan: str) -> bool:
    """Duyulan metnin son kelimesi saf Türkçe fonetik yazım mı kontrol eder."""
    parcalar = [p for p in re.split(r"[\s\-/]+", tr_lower(duyulan.strip())) if p]
    if not parcalar:
        return False
    son = parcalar[-1]
    if any(ch.isdigit() for ch in son) or any(ch in "qwx" for ch in son):
        return False
    # İngilizce sessiz 'e' ile biten yaygın yazımlar (face, code, drive, claude...)
    if re.search(r"(ce|de|ge|ke|le|me|ne|pe|se|te|ve|ze)$", son) and len(son) >= 4:
        # "tuğçe", "türkçe", "bence" gibi Türkçe kelimeleri hariç tut
        if not any(ch in "çğıöşü" for ch in son) and son not in {"anne", "dede", "tepe", "dere", "kale", "lale"}:
            return False
    return any(ch.isalpha() for ch in son)


def ek_ekle(
    govde: str,
    okunus: str,
    ek: str | None,
    kesme: bool = True,
    yumusat: bool = False,
    iyelik: bool = False,
) -> str:
    """Terime/gövdeye okunuşun son hecesine uyumlu Türkçe ek ekler."""
    if not ek:
        return govde
    ek_str = ek_olustur(okunus, ek, iyelik=iyelik)
    if kesme:
        return f"{govde}'{ek_str}"
    yeni_govde = govde
    if yumusat and ek in {"i", "e", "in"}:
        yeni_govde = _govde_yumusat(govde)
    return f"{yeni_govde}{ek_str}"


def _dir_eki(okunus: str) -> str:
    """Bildirme eki (-dır/-dir/-dur/-dür/-tır/-tir/-tur/-tür)."""
    son_kelime = _son_kelime_okunus(okunus)
    _, kalin_mi, yuvarlak_mi, _, sert_biter = _son_unlu_bilgisi(son_kelime)
    v4 = _dort_yonlu(kalin_mi, yuvarlak_mi)
    d_harfi = "t" if sert_biter else "d"
    return f"{d_harfi}{v4}r"


def _havuzu_normallestir(terim_havuzu: Any) -> dict[str, list[dict[str, Any]]]:
    """Liste veya tür->liste sözlüğü biçimindeki terim havuzunu tek biçime çevirir."""
    if isinstance(terim_havuzu, dict):
        sonuc: dict[str, list[dict[str, Any]]] = {}
        for tur, liste in terim_havuzu.items():
            sonuc[tur] = list(liste)
        return sonuc

    sonuc = {}
    for oge in terim_havuzu or []:
        tur = oge.get("tur", "genel")
        sonuc.setdefault(tur, []).append(oge)
    return sonuc


def _tum_havuz_listesi(terim_havuzu: Any) -> list[dict[str, Any]]:
    if isinstance(terim_havuzu, dict):
        liste: list[dict[str, Any]] = []
        for alt in terim_havuzu.values():
            liste.extend(alt)
        return liste
    return list(terim_havuzu or [])


def _terim_yuzeyleri(terim_bilgi: dict[str, Any]) -> list[str]:
    """Bir terim kaydının metindeki tüm yüzey biçimlerini (tekrarsız sırayla) döndürür."""
    yuzeyler = terim_bilgi.get("yuzeyler")
    if yuzeyler:
        sonuc: list[str] = []
        for y in yuzeyler:
            if y and y not in sonuc:
                sonuc.append(y)
        if sonuc:
            return sonuc
    tek = terim_bilgi.get("yuzey") or terim_bilgi.get("terim")
    return [tek] if tek else []


def _tum_terim_yuzeyleri(kullanilan_terimler: Sequence[dict[str, Any]]) -> list[str]:
    """Kullanılan tüm terimlerin yüzey biçimlerini düz liste olarak döndürür."""
    sonuc: list[str] = []
    for t in kullanilan_terimler:
        sonuc.extend(_terim_yuzeyleri(t))
    return sonuc


def _terimle_baslar_mi(metin: str, kullanilan_terimler: Sequence[dict[str, Any]]) -> bool:
    for t in kullanilan_terimler:
        if metin.startswith(t.get("terim", "###")):
            return True
        for y in _terim_yuzeyleri(t):
            if metin.startswith(y):
                return True
    return False


def _terim_gecis_ciftleri(terim_bilgi: dict[str, Any]) -> list[tuple[str, str | None]]:
    """Terimin benzersiz (yuzey, ek) çiftlerini en uzundan kısaya sıralı döndürür."""
    gecisler = terim_bilgi.get("gecisler")
    if gecisler:
        gorulen: set[tuple[str, str | None]] = set()
        ciftler: list[tuple[str, str | None]] = []
        for g in gecisler:
            y = g.get("yuzey")
            ek = g.get("ek")
            if y and (y, ek) not in gorulen:
                gorulen.add((y, ek))
                ciftler.append((y, ek))
        if ciftler:
            if len(ciftler) > 1:
                ciftler.sort(key=lambda x: len(x[0]), reverse=True)
            return ciftler
    yuzey = terim_bilgi.get("yuzey") or terim_bilgi.get("terim")
    if not yuzey:
        return []
    return [(yuzey, terim_bilgi.get("ek"))]


# --- 1. doldur ---

def doldur(
    metin: str,
    terim_havuzu: Sequence[dict[str, Any]] | dict[str, list[dict[str, Any]]],
    rng: random.Random,
) -> tuple[str, list[dict[str, Any]]]:
    """{tur} / {tur:ek} / {tur#n} / {tur#n:ek} yuvalarını havuzdan terimle doldurur, kesme + Türkçe ek ekler."""
    turlere_gore = _havuzu_normallestir(terim_havuzu)
    tum_terimler = _tum_havuz_listesi(terim_havuzu)

    kullanilan_terimler: list[dict[str, Any]] = []
    secilen_adlar_tur: dict[str, set[str]] = {}
    numarali_secimler: dict[tuple[str, str], dict[str, Any]] = {}
    numarali_kayitlar: dict[tuple[str, str], dict[str, Any]] = {}
    parcalar: list[str] = []
    son_konum = 0

    for eslesme in YUVA_RE.finditer(metin):
        tur = eslesme.group(1)
        yuva_no = eslesme.group(2)
        ek = eslesme.group(3)

        if yuva_no is not None and (tur, yuva_no) in numarali_secimler:
            secilen = numarali_secimler[(tur, yuva_no)]
        else:
            adaylar = turlere_gore.get(tur)
            if not adaylar:
                if tum_terimler:
                    adaylar = tum_terimler
                else:
                    raise ValueError(f"Terim havuzunda '{tur}' türü için terim bulunamadı.")

            oncekiler = secilen_adlar_tur.setdefault(tur, set())
            kullanilmamis = [t for t in adaylar if t["terim"] not in oncekiler]
            secilen = rng.choice(kullanilmamis if kullanilmamis else adaylar)
            oncekiler.add(secilen["terim"])
            if yuva_no is not None:
                numarali_secimler[(tur, yuva_no)] = secilen

        onceki_parca = metin[son_konum : eslesme.start()]
        parcalar.append(onceki_parca)
        mevcut_metin = "".join(parcalar)
        cumle_basi = _cumle_basinda_mi(mevcut_metin, len(mevcut_metin))

        terim_yazi = secilen["terim"]
        if cumle_basi and terim_yazi and terim_yazi[0].islower() and not _camel_veya_kisaltma_mi(terim_yazi):
            terim_yazi = tr_capitalize(terim_yazi)

        okunus = secilen.get("okunus") or tr_lower(secilen["terim"])
        iyelik = bool(secilen.get("iyelik", False))
        yuzey = ek_ekle(terim_yazi, okunus, ek, kesme=True, iyelik=iyelik)
        parcalar.append(yuzey)
        son_konum = eslesme.end()

        gecis_bilgi = {
            "yuzey": yuzey,
            "ek": ek,
            "cumle_basi": cumle_basi,
        }

        if yuva_no is not None and (tur, yuva_no) in numarali_kayitlar:
            mevcut_kayit = numarali_kayitlar[(tur, yuva_no)]
            mevcut_kayit["yuzeyler"].append(yuzey)
            mevcut_kayit["gecisler"].append(gecis_bilgi)
        else:
            kayit: dict[str, Any] = {
                "terim": secilen["terim"],
                "tur": secilen.get("tur", tur),
                "okunus": okunus,
                "duyulan": list(secilen.get("duyulan", [])),
                "iyelik": iyelik,
                "ek": ek,
                "yuzey": yuzey,
                "yuzeyler": [yuzey],
                "gecisler": [gecis_bilgi],
                "cumle_basi": cumle_basi,
            }
            if yuva_no is not None:
                kayit["yuva_no"] = yuva_no
                numarali_kayitlar[(tur, yuva_no)] = kayit
            kullanilan_terimler.append(kayit)

    parcalar.append(metin[son_konum:])
    temiz = "".join(parcalar)
    return temiz, kullanilan_terimler


# --- v1.5: Terim aileleri (iç içe notlar), okunuşa göre ek yoğunlaştırma ---

ODAK_EKLI_TERIMLER = {
    "Claude Code",
    "Google",
    "Apple",
    "Chrome",
    "Adobe",
    "Steam",
    "Joey",
    "Renault",
    "YouTube",
    "Notion",
}

_AILE_CIFT_SABLONLARI: dict[str, list[tuple[str, str, str]]] = {
    "urun_urun": [
        ("i", "e", "Normalde {A} zaten kullanıyoruz ama bu işte {B} geçmek daha pratik oldu."),
        ("de", "le", "Önce {A} baktık, sonra {B} devam edince iş bayağı hızlandı."),
        ("in", "i", "Ekipte {A} yanında {B} açıp ikisini karşılaştırdık."),
        ("den", "de", "Dün {A} örnek aldık, bugün {B} aynı adımları tekrar kontrol ettik."),
        ("e", "in", "Başta {A} alışmıştık ama {B} ayarları burada daha düzenli duruyor."),
        ("le", "den", "Sabah {A} uğraştım, öğleden sonra da {B} çıktıları aldım."),
    ],
    "marka_urun": [
        ("in", "i", "Genelde {A} araçlarını seviyorum, özellikle {B} sık sık açıyorum."),
        ("e", "de", "Dün {A} ayrıca baktık, sonra bütün dosyaları {B} topladık."),
        ("den", "le", "Önce {A} bilgi aldık, ardından {B} küçük bir deneme yaptık."),
        ("i", "e", "Ekipte {A} herkes biliyor ama yeni projede {B} ihtiyaç oldu."),
        ("le", "den", "Geçen hafta {A} ilgili notları toparlayıp {B} paylaştık."),
        ("de", "in", "Bu konuda {A} epey kaynak var, {B} ekranı da gayet sade."),
    ],
    "marka_yer": [
        ("in", "de", "Akşam {B} etkinlik var, {A} duyurusunda saat bilgisi yazıyordu."),
        ("den", "e", "Biletleri {A} ayarladık, yarın akşam {B} erken gideceğiz."),
        ("i", "den", "Yolda {A} arayıp bilgi aldık, çıkışta da {B} metroya bindik."),
        ("le", "in", "Bu iş için {A} görüştük, {B} kapıları saat yedide açılıyormuş."),
        ("e", "i", "Önce {A} uğrayacağız, akşam da ilk kez {B} göreceğiz."),
    ],
    "kisi_kisi": [
        ("e", "le", "Toplantıda {B} konuştuk, sonra {A} ayrıca notları da gönderdim."),
        ("i", "in", "İlk başta {B} önerisini dinledik, ardından {A} gruba ekledik."),
        ("den", "e", "Sabah {A} haber gelince {B} hemen dönüş yaptık."),
        ("i", "le", "Dün {A} aradım, yarın da {B} tekrar üzerinden geçeceğiz."),
        ("de", "in", "Son dosyalar {A} duruyor, {B} hazırladığı özet de çok temiz olmuş."),
        ("e", "den", "Taslağı {A} ilettim, {B} onay gelince paylaşırız."),
    ],
    "yer_yer": [
        ("e", "de", "Önce {A} geçeceğiz, sonra tam olarak {B} buluşuruz."),
        ("de", "den", "Dün {A} biraz dolaştık, akşam da {B} vapura bindik."),
        ("i", "in", "Haritada {A} açınca {B} hemen yakında olduğu görünüyor."),
        ("den", "e", "Sabah {A} çıktık, öğlene doğru {B} uğradık."),
        ("in", "i", "Biz {A} ara sokaklarını severiz ama bu sefer {B} tercih ettik."),
        ("le", "de", "Bence {A} ilgili planı netleştirip {B} kahve içelim."),
    ],
    "kurum_kurum": [
        ("den", "e", "Geçen hafta {A} bilgi istedik, yeni başvuru ise {B} gitti."),
        ("de", "le", "Önce {A} paylaşılan raporlara baktık, sonra {B} yeni takvimi konuştuk."),
        ("in", "i", "Toplantıda {A} duyurusundan sonra {B} gündeme aldık."),
        ("e", "den", "Raporu {A} ilettik, yarın {B} dönüş bekliyoruz."),
        ("i", "de", "Önce {A} araştırdık, sonra {B} paylaşılan örneklere baktık."),
    ],
    "kurum_urun": [
        ("den", "i", "Geçen hafta {A} aldığımız erişimle bugün {B} denedik."),
        ("in", "e", "Toplantıda {A} duyurusunu okuyup hemen {B} geçtik."),
        ("de", "le", "Önce {A} paylaşılan örneklere baktık, sonra {B} testi kurduk."),
        ("e", "den", "Soruları {A} ilettik, örnek yanıtları da {B} çektik."),
        ("i", "de", "Ekipte {A} takip ediyoruz, yeni akışı da {B} çalıştırıyoruz."),
    ],
    "kavram_kavram": [
        ("i", "e", "Projede önce {A} inceledik, sonra {B} göre ayarları güncelledik."),
        ("den", "de", "Dokümanda {A} kısaca söz edilmiş ama asıl ayrıntı {B} duruyor."),
        ("le", "in", "Bence {A} başlayıp sonra {B} sonuçlarına bakalım."),
        ("e", "i", "Ekipte {A} alıştıktan sonra {B} kurmak daha kolay oldu."),
        ("in", "le", "Başta {A} mantığını çözdük, ardından {B} küçük bir test yaptık."),
    ],
}

_TEKIL_EK_SABLONLARI: dict[str, list[tuple[str, str, str]]] = {
    "urun": [
        ("e", "i", "Dün {T1} kısaca baktım, özellikle {T2} biraz daha yakından inceledim."),
        ("de", "den", "Son denemeyi {T1} yaptık, sonra {T2} çıkan sonuçları not ettik."),
        ("in", "le", "Bence {T1} arayüzü sade, bu yüzden {T2} ilerlemek daha rahat."),
        ("i", "de", "Önce {T1} açıp kontrol ettik, ardından {T2} küçük bir ayar yaptık."),
        ("e", "le", "Yarın {T1} tekrar bakalım, gerekirse {T2} yeni bir deneme kurarız."),
        ("den", "in", "Geçen sefer {T1} aldığımız çıktılar {T2} ne kadar hızlı olduğunu gösterdi."),
    ],
    "marka": [
        ("e", "i", "Geçen hafta {T1} ayrıca baktık, sonra {T2} diğer seçeneklerle karşılaştırdık."),
        ("de", "le", "Bu tarafta {T1} epey seçenek var, o yüzden {T2} devam etmek mantıklı."),
        ("den", "in", "Önce {T1} bilgi aldık, ayrıca {T2} yeni duyurusunu da okuduk."),
        ("i", "e", "Ekipte {T1} herkes tanıyor, son toplantıda {T2} yeniden döndük."),
        ("le", "de", "Biz {T1} uzun zamandır çalışıyoruz, servis tarafında {T2} sorun yaşamadık."),
    ],
    "kisi": [
        ("e", "le", "Akşam {T1} kısa bir mesaj attım, yarın {T2} tekrar konuşacağız."),
        ("i", "den", "Sabah {T1} aradım, birazdan {T2} haber bekliyorum."),
        ("in", "de", "Bu konuda {T1} fikri önemli, zaten taslak dosya da {T2} duruyor."),
        ("le", "i", "Öğlen {T1} görüştüm, akşam da {T2} toplantıya davet ettik."),
    ],
    "yer": [
        ("e", "de", "Hafta sonu {T1} geçmeyi düşünüyoruz, öğlen {T2} buluşuruz."),
        ("den", "in", "Dün {T1} dönerken {T2} ne kadar kalabalık olduğunu gördük."),
        ("i", "le", "Uzun zamandır {T1} gezmemiştik, şimdi {T2} ilgili plan yapıyoruz."),
    ],
    "kurum": [
        ("e", "den", "Belgeleri {T1} gönderdik, cuma günü {T2} yanıt bekliyoruz."),
        ("in", "de", "Bence {T1} rehberi çok açık, zaten örnekler de {T2} yer alıyor."),
        ("i", "le", "Önce {T1} arayıp teyit aldık, sonra {T2} takvimi netleştirdik."),
    ],
    "kavram": [
        ("i", "e", "Toplantıda {T1} konuştuk, yarın da {T2} göre testi yenileyeceğiz."),
        ("le", "in", "Önce {T1} bir deneme yaptık, sonra {T2} etkisini ölçtük."),
        ("de", "den", "Bu sorun {T1} belirgin oluyor, o yüzden {T2} gelen kaydı sakladık."),
    ],
}


def _yazim_okunus_farkli_mi(terim_bilgi: dict[str, Any]) -> bool:
    """Yazımıyla okunuşu farklı ek üreten veya v1.5 odak listesinde olan terimleri tanır."""
    terim = terim_bilgi.get("terim", "")
    if terim in ODAK_EKLI_TERIMLER:
        return True
    okunus = terim_bilgi.get("okunus") or tr_lower(terim)
    iyelik = bool(terim_bilgi.get("iyelik", False))
    for ek in GECERLI_EKLER:
        if ek_olustur(terim, ek, iyelik=iyelik) != ek_olustur(okunus, ek, iyelik=iyelik):
            return True
    return False


def _aile_gruplari(terim_havuzu: Any) -> dict[str, list[dict[str, Any]]]:
    """Havuzdaki `aile` alanlı ve en az 2 önek paylaşan üyeli aileleri döndürür."""
    ham_gruplar: dict[str, list[dict[str, Any]]] = {}
    for t in _tum_havuz_listesi(terim_havuzu):
        aile = t.get("aile")
        if aile:
            ham_gruplar.setdefault(str(aile), []).append(t)
    gecerli: dict[str, list[dict[str, Any]]] = {}
    for aile, uyeler in ham_gruplar.items():
        if len(uyeler) < 2:
            continue
        sirali = sorted(uyeler, key=lambda x: (len(x["terim"]), x["terim"]))
        en_kisa = sirali[0]["terim"]
        uzunlar = [u for u in sirali[1:] if u["terim"].startswith(en_kisa)]
        if uzunlar:
            gecerli[aile] = [sirali[0]] + uzunlar
    return gecerli


def _kayit_olustur_v15(
    secilen: dict[str, Any],
    tur_varsayilan: str,
    ek: str | None,
    yuzey: str,
    cumle_basi: bool,
) -> dict[str, Any]:
    okunus = secilen.get("okunus") or tr_lower(secilen["terim"])
    iyelik = bool(secilen.get("iyelik", False))
    kayit: dict[str, Any] = {
        "terim": secilen["terim"],
        "tur": secilen.get("tur", tur_varsayilan),
        "okunus": okunus,
        "duyulan": list(secilen.get("duyulan", [])),
        "iyelik": iyelik,
        "ek": ek,
        "yuzey": yuzey,
        "yuzeyler": [yuzey],
        "gecisler": [{"yuzey": yuzey, "ek": ek, "cumle_basi": cumle_basi}],
        "cumle_basi": cumle_basi,
    }
    if secilen.get("aile"):
        kayit["aile"] = secilen["aile"]
    if secilen.get("duyulan_whisper"):
        kayit["duyulan_whisper"] = list(secilen["duyulan_whisper"])
    return kayit


def _kayda_gecis_ekle(
    kullanilan_terimler: list[dict[str, Any]],
    secilen: dict[str, Any],
    ek: str | None,
    yuzey: str,
    cumle_basi: bool,
) -> None:
    for k in kullanilan_terimler:
        if k["terim"] == secilen["terim"]:
            k["yuzeyler"].append(yuzey)
            k["gecisler"].append({"yuzey": yuzey, "ek": ek, "cumle_basi": cumle_basi})
            return
    kullanilan_terimler.append(
        _kayit_olustur_v15(secilen, secilen.get("tur", "urun"), ek, yuzey, cumle_basi)
    )


def _terim_yuzeyi_hazirla(secilen: dict[str, Any], ek: str | None, cumle_basi: bool) -> str:
    terim_yazi = secilen["terim"]
    if cumle_basi and terim_yazi and terim_yazi[0].islower() and not _camel_veya_kisaltma_mi(terim_yazi):
        terim_yazi = tr_capitalize(terim_yazi)
    okunus = secilen.get("okunus") or tr_lower(secilen["terim"])
    iyelik = bool(secilen.get("iyelik", False))
    return ek_ekle(terim_yazi, okunus, ek, kesme=True, iyelik=iyelik)


def _cift_sablon_sec(
    kisa: dict[str, Any],
    uzun: dict[str, Any],
    kullanilan_ekler: set[str | None],
    rng: random.Random,
) -> tuple[str, str, str]:
    t1 = kisa.get("tur", "urun")
    t2 = uzun.get("tur", "urun")
    anahtar = f"{t1}_{t2}"
    sablonlar = _AILE_CIFT_SABLONLARI.get(anahtar)
    if not sablonlar:
        if t1 == t2 and f"{t1}_{t1}" in _AILE_CIFT_SABLONLARI:
            sablonlar = _AILE_CIFT_SABLONLARI[f"{t1}_{t1}"]
        else:
            sablonlar = _AILE_CIFT_SABLONLARI["urun_urun"]
    tercihli = [s for s in sablonlar if s[0] not in kullanilan_ekler or s[1] not in kullanilan_ekler]
    return rng.choice(tercihli if tercihli else sablonlar)


def _tekil_ek_sablon_sec(
    terim_bilgi: dict[str, Any],
    kullanilan_ekler: set[str | None],
    rng: random.Random,
) -> tuple[str, str, str]:
    tur = terim_bilgi.get("tur", "urun")
    sablonlar = _TEKIL_EK_SABLONLARI.get(tur, _TEKIL_EK_SABLONLARI["urun"])
    tercihli = [s for s in sablonlar if s[0] not in kullanilan_ekler and s[1] not in kullanilan_ekler]
    if not tercihli:
        tercihli = [s for s in sablonlar if s[0] not in kullanilan_ekler or s[1] not in kullanilan_ekler]
    return rng.choice(tercihli if tercihli else sablonlar)


def _ek_cumle_ekle(temiz: str, ek_cumle: str) -> str:
    temiz_s = temiz.rstrip()
    if not temiz_s:
        return ek_cumle
    if temiz_s[-1] not in ".?!":
        temiz_s += "."
    return f"{temiz_s} {ek_cumle}"


def _doldur_v15(
    metin: str,
    terim_havuzu: Sequence[dict[str, Any]] | dict[str, list[dict[str, Any]]],
    rng: random.Random,
    *,
    ic_ice_not: bool = False,
) -> tuple[str, list[dict[str, Any]], dict[str, Any] | None]:
    """v1.5 yuva doldurma: iç içe not aile seçimi + yazım-okunuş farklı terimlerde ek ağırlıklandırma."""
    turlere_gore = _havuzu_normallestir(terim_havuzu)
    tum_terimler = _tum_havuz_listesi(terim_havuzu)
    eslesmeler = list(YUVA_RE.finditer(metin))

    # 1) İç içe not (aile) seçimi
    aile_plani: dict[str, Any] | None = None
    slot_zorlama: dict[tuple[str, str], dict[str, Any]] = {}

    if ic_ice_not:
        aileler = _aile_gruplari(terim_havuzu)
        slot_turleri = {m.group(1) for m in eslesmeler}
        uygun_aileler: list[tuple[str, list[dict[str, Any]]]] = []
        for aile_adi, uyeler in sorted(aileler.items()):
            uye_turleri = {u.get("tur") for u in uyeler}
            if not slot_turleri or (uye_turleri & slot_turleri):
                uygun_aileler.append((aile_adi, uyeler))

        if uygun_aileler:
            aile_adi, uyeler = rng.choice(uygun_aileler)
            kisa = uyeler[0]
            uzun_adaylar = list(uyeler[1:])
            rng.shuffle(uzun_adaylar)
            # Notta 2–3 aile üyesi (kısa + 1 veya 2 uzun)
            uzun_adet = 2 if (len(uzun_adaylar) >= 2 and rng.random() < 0.45) else 1
            secilen_uzunlar = uzun_adaylar[:uzun_adet]
            not_uyeleri = [kisa] + secilen_uzunlar
            ana_uzun = secilen_uzunlar[0]

            # Metinde ~%78 hem kısa hem uzun, ~%22 yalnız biri (çoğunlukla uzun)
            ikisi_birlikte = rng.random() < 0.78
            yalniz_terim = None if ikisi_birlikte else (ana_uzun if rng.random() < 0.78 else kisa)

            # Yuvalardaki benzersiz varlık anahtarlarını topla
            varliklar: list[tuple[str, str]] = []
            for idx, m in enumerate(eslesmeler):
                anahtar = (m.group(1), m.group(2)) if m.group(2) is not None else (m.group(1), f"__u{idx}")
                if anahtar not in varliklar:
                    varliklar.append(anahtar)

            # Önce uzun üyeyi eşleşen bir varlığa (tercihen tekrarlı numaralı yuvaya) ata
            hedef_sira = [ana_uzun, kisa] if ikisi_birlikte else [yalniz_terim]
            atanan_varliklar: set[tuple[str, str]] = set()
            for uye in hedef_sira:
                if uye is None:
                    continue
                for anahtar in varliklar:
                    if anahtar in atanan_varliklar:
                        continue
                    if anahtar[0] == uye.get("tur"):
                        slot_zorlama[anahtar] = uye
                        atanan_varliklar.add(anahtar)
                        break

            aile_plani = {
                "aile": aile_adi,
                "kisa": kisa,
                "ana_uzun": ana_uzun,
                "not_uyeleri": not_uyeleri,
                "ikisi_birlikte": ikisi_birlikte,
                "yalniz_terim": yalniz_terim,
            }

    # 2) Yuvaları doldur
    kullanilan_terimler: list[dict[str, Any]] = []
    secilen_adlar_tur: dict[str, set[str]] = {}
    numarali_secimler: dict[tuple[str, str], dict[str, Any]] = {}
    numarali_kayitlar: dict[tuple[str, str], dict[str, Any]] = {}
    parcalar: list[str] = []
    son_konum = 0

    for idx, eslesme in enumerate(eslesmeler):
        tur = eslesme.group(1)
        yuva_no = eslesme.group(2)
        ek = eslesme.group(3)
        varlik_anahtar = (tur, yuva_no) if yuva_no is not None else (tur, f"__u{idx}")

        if yuva_no is not None and (tur, yuva_no) in numarali_secimler:
            secilen = numarali_secimler[(tur, yuva_no)]
        elif varlik_anahtar in slot_zorlama:
            secilen = slot_zorlama[varlik_anahtar]
            secilen_adlar_tur.setdefault(tur, set()).add(secilen["terim"])
            if yuva_no is not None:
                numarali_secimler[(tur, yuva_no)] = secilen
        else:
            adaylar = turlere_gore.get(tur)
            if not adaylar:
                if tum_terimler:
                    adaylar = tum_terimler
                else:
                    raise ValueError(f"Terim havuzunda '{tur}' türü için terim bulunamadı.")

            oncekiler = secilen_adlar_tur.setdefault(tur, set())
            kullanilmamis = [t for t in adaylar if t["terim"] not in oncekiler]
            havuz_secim = kullanilmamis if kullanilmamis else adaylar

            # v1.5: Ekli yuvalarda yazım-okunuş sonu farklı terimleri ve odak terimleri öne çıkar
            if ek is not None or tur == "marka":
                agirliklar = []
                for t in havuz_secim:
                    if t["terim"] in ODAK_EKLI_TERIMLER:
                        agirliklar.append(6.5 if ek is not None else 3.5)
                    elif ek is not None and _yazim_okunus_farkli_mi(t):
                        agirliklar.append(2.2)
                    else:
                        agirliklar.append(1.0)
                secilen = rng.choices(havuz_secim, weights=agirliklar, k=1)[0]
            else:
                secilen = rng.choice(havuz_secim)

            oncekiler.add(secilen["terim"])
            if yuva_no is not None:
                numarali_secimler[(tur, yuva_no)] = secilen

        onceki_parca = metin[son_konum : eslesme.start()]
        parcalar.append(onceki_parca)
        mevcut_metin = "".join(parcalar)
        cumle_basi = _cumle_basinda_mi(mevcut_metin, len(mevcut_metin))
        yuzey = _terim_yuzeyi_hazirla(secilen, ek, cumle_basi)
        parcalar.append(yuzey)
        son_konum = eslesme.end()

        gecis_bilgi = {"yuzey": yuzey, "ek": ek, "cumle_basi": cumle_basi}
        if yuva_no is not None and (tur, yuva_no) in numarali_kayitlar:
            mevcut_kayit = numarali_kayitlar[(tur, yuva_no)]
            mevcut_kayit["yuzeyler"].append(yuzey)
            mevcut_kayit["gecisler"].append(gecis_bilgi)
        else:
            kayit = _kayit_olustur_v15(secilen, tur, ek, yuzey, cumle_basi)
            if yuva_no is not None:
                kayit["yuva_no"] = yuva_no
                numarali_kayitlar[(tur, yuva_no)] = kayit
            kullanilan_terimler.append(kayit)

    parcalar.append(metin[son_konum:])
    temiz = "".join(parcalar)

    # 3) İç içe not zenginleştirme: kısa+uzun birlikte geçiş ve aynı terimin 2–4 kez (farklı eklerle) geçmesi
    if aile_plani is not None:
        kisa = aile_plani["kisa"]
        ana_uzun = aile_plani["ana_uzun"]
        ikisi_birlikte = aile_plani["ikisi_birlikte"]
        kull_harita = {k["terim"]: k for k in kullanilan_terimler}

        if ikisi_birlikte:
            kisa_var = kisa["terim"] in kull_harita
            uzun_var = ana_uzun["terim"] in kull_harita
            en_cok_gecis = max(
                len(kull_harita[kisa["terim"]]["gecisler"]) if kisa_var else 0,
                len(kull_harita[ana_uzun["terim"]]["gecisler"]) if uzun_var else 0,
            )
            # Hem kısa hem uzun metinde geçsin VE en az biri 2–4 kez farklı eklerle geçsin
            eklenecek_cift_sayisi = 0
            if not kisa_var or not uzun_var:
                eklenecek_cift_sayisi = 2 if en_cok_gecis < 2 else 1
            elif en_cok_gecis < 2:
                eklenecek_cift_sayisi = 1

            kullanilan_ekler: set[str | None] = set()
            for t_ad in (kisa["terim"], ana_uzun["terim"]):
                if t_ad in kull_harita:
                    for g in kull_harita[t_ad]["gecisler"]:
                        kullanilan_ekler.add(g.get("ek"))

            for _ in range(eklenecek_cift_sayisi):
                ek_a, ek_b, sablon = _cift_sablon_sec(kisa, ana_uzun, kullanilan_ekler, rng)
                kullanilan_ekler.update({ek_a, ek_b})
                yuzey_a = _terim_yuzeyi_hazirla(kisa, ek_a, False)
                yuzey_b = _terim_yuzeyi_hazirla(ana_uzun, ek_b, False)
                ek_cumle = sablon.format(A=yuzey_a, B=yuzey_b)
                temiz = _ek_cumle_ekle(temiz, ek_cumle)
                _kayda_gecis_ekle(kullanilan_terimler, kisa, ek_a, yuzey_a, False)
                _kayda_gecis_ekle(kullanilan_terimler, ana_uzun, ek_b, yuzey_b, False)
        else:
            hedef_t = aile_plani["yalniz_terim"]
            if hedef_t is not None:
                mevcut_k = kull_harita.get(hedef_t["terim"])
                mevcut_n = len(mevcut_k["gecisler"]) if mevcut_k else 0
                if mevcut_n < 2:
                    kull_ekler = {g.get("ek") for g in (mevcut_k["gecisler"] if mevcut_k else [])}
                    ek1, ek2, sablon = _tekil_ek_sablon_sec(hedef_t, kull_ekler, rng)
                    yuzey1 = _terim_yuzeyi_hazirla(hedef_t, ek1, False)
                    yuzey2 = _terim_yuzeyi_hazirla(hedef_t, ek2, False)
                    ek_cumle = sablon.format(T1=yuzey1, T2=yuzey2)
                    temiz = _ek_cumle_ekle(temiz, ek_cumle)
                    _kayda_gecis_ekle(kullanilan_terimler, hedef_t, ek1, yuzey1, False)
                    _kayda_gecis_ekle(kullanilan_terimler, hedef_t, ek2, yuzey2, False)
    else:
        # 4) Odak ekli terimlerden biri yalnız yalın geçtiyse ~%75 olasılıkla ekli tamamlayıcı cümle ekle
        for k in list(kullanilan_terimler):
            if k["terim"] in ODAK_EKLI_TERIMLER and all(g.get("ek") is None for g in k["gecisler"]):
                if rng.random() < 0.78:
                    ek1, ek2, sablon = _tekil_ek_sablon_sec(k, set(), rng)
                    yuzey1 = _terim_yuzeyi_hazirla(k, ek1, False)
                    yuzey2 = _terim_yuzeyi_hazirla(k, ek2, False)
                    ek_cumle = sablon.format(T1=yuzey1, T2=yuzey2)
                    temiz = _ek_cumle_ekle(temiz, ek_cumle)
                    _kayda_gecis_ekle(kullanilan_terimler, k, ek1, yuzey1, False)
                    _kayda_gecis_ekle(kullanilan_terimler, k, ek2, yuzey2, False)
                    break

    return temiz, kullanilan_terimler, aile_plani


# --- v1.6: Tireli bileşik aileler, önek çakışmalı iç içe not, dengeli yalın/ekli şablonlar ---

_AILE_CIFT_SABLONLARI_V16: dict[str, list[tuple[str | None, str | None, str]]] = {
    "urun_urun": [
        # Yalın + yalın (7)
        (None, None, "{B} şu an yayında ama {A} hâlâ ekibin ana aracı."),
        (None, None, "Yeni sürümde {B} öne çıkıyor, {A} zaten herkesin bilgisayarında kurulu."),
        (None, None, "Bence {B} de gayet pratik, {A} kadar hızlı açılıyor."),
        (None, None, "Kısa işlerde {A} yetiyor ama büyük dosyalarda {B} daha rahat."),
        (None, None, "Bizde {A} standart olarak duruyor, yanında {B} de açık."),
        (None, None, "Geçen ay {A} konuşuluyordu, şimdi herkes {B} nasıl diye soruyor."),
        (None, None, "Test ekranında {B} hazır görünüyor, {A} da arka planda çalışıyor."),
        # Yalın + ekli / ekli + yalın (10)
        ("in", None, "Sabah {A} yeni sürümüne baktık, {B} de şu an yayında."),
        (None, "e", "Normalde {A} yetiyor ama bu projede {B} geçmek daha mantıklı."),
        (None, "i", "Ekipte {A} bayağı yaygın, dün özellikle {B} inceledik."),
        (None, "le", "Önce {A} tarafına baktık, sonra {B} devam ettik."),
        ("de", None, "Toplantıda {A} kalan notları açtık, zaten {B} de hazır."),
        (None, "den", "Günlük notlarda {A} çok rahat, uzun çıktıları ise {B} alıyoruz."),
        ("i", None, "Sabah {A} güncelledik, öğleden sonra {B} tarafı da açılacak."),
        (None, "in", "Bu akışta {A} gayet sade, {B} ayarları da bayağı düzenli."),
        ("e", None, "Başta {A} alışmıştık ama artık {B} daha sık açılıyor."),
        (None, "de", "Bizde {A} hep kenarda durur, dün {B} küçük bir deneme yaptık."),
        # Ekli + ekli (7)
        ("i", "e", "Normalde {A} zaten kullanıyoruz ama bu işte {B} geçmek daha pratik oldu."),
        ("de", "le", "Önce {A} baktık, sonra {B} devam edince iş bayağı hızlandı."),
        ("in", "i", "Ekipte {A} yanında {B} açıp ikisini karşılaştırdık."),
        ("den", "de", "Dün {A} örnek aldık, bugün {B} aynı adımları tekrar kontrol ettik."),
        ("e", "in", "Başta {A} alışmıştık ama {B} ekranı burada daha düzenli duruyor."),
        ("le", "den", "Sabah {A} uğraştım, öğleden sonra da {B} çıktıları aldım."),
        ("i", "le", "Önce {A} kontrol edip hemen {B} son testi bitirdik."),
    ],
    "marka_urun": [
        (None, None, "{A} tarafında seçenek çok ama bugün {B} daha fazla öne çıktı."),
        (None, None, "Bence {B} gayet akıcı çalışıyor, {A} bu işi güzel toparlamış."),
        (None, None, "Bizde {A} zaten bilinen bir isim, yeni akışta {B} de eklendi."),
        (None, None, "Kısa denemelerde {B} bayağı hızlı, {A} ekosistemiyle uyumlu."),
        (None, None, "Geçen hafta {A} gündemdeydi, şimdi herkes {B} nasıl diye bakıyor."),
        (None, "i", "Genelde {A} ürünlerini beğeniyorum, dün özellikle {B} denedim."),
        ("in", None, "Bence {A} arayüz çizgisi temiz, {B} de şu an sorunsuz çalışıyor."),
        (None, "de", "Bizde {A} hep ilk tercih olur, dosyaları da {B} topluyoruz."),
        ("e", None, "Sabah {A} kısaca baktık, öğlen de {B} yayına girdi."),
        (None, "le", "Ekipte {A} standart duruyor, son denemeyi {B} yaptık."),
        ("den", None, "Dün {A} yeni duyuru geldi, {B} tarafı da güncellenmiş."),
        (None, "e", "Aslında {A} bu konuda oturmuş, biz de bugün {B} geçtik."),
        ("i", None, "Herkes {A} tanıyor ama yeni projede {B} asıl işi yapıyor."),
        (None, "in", "Bizim tarafta {A} yaygın, {B} performansı da fena değil."),
        ("in", "i", "Genelde {A} araçlarını seviyorum, özellikle {B} sık sık açıyorum."),
        ("e", "de", "Dün {A} ayrıca baktık, sonra bütün dosyaları {B} topladık."),
        ("den", "le", "Önce {A} bilgi aldık, ardından {B} küçük bir deneme yaptık."),
        ("i", "e", "Ekipte {A} herkes biliyor ama yeni projede {B} ihtiyaç oldu."),
        ("le", "den", "Geçen hafta {A} ilgili notları toparlayıp {B} paylaştık."),
        ("de", "in", "Bu konuda {A} epey kaynak var, {B} ekranı da gayet sade."),
    ],
    "kisi_kisi": [
        (None, None, "Toplantıya {A} erken geldi, biraz sonra {B} da katıldı."),
        (None, None, "Bence {B} konuyu net özetledi, {A} da aynı fikirdeydi."),
        (None, None, "Sabah {A} notları toparladı, akşam {B} son kontrolü yapacak."),
        (None, None, "Bu bölümde {B} bayağı destek oldu, {A} zaten ekibi koordine ediyor."),
        (None, None, "Dün {A} kısa bir bilgi verdi, bugün {B} ayrıntıları paylaştı."),
        (None, "le", "Toplantıda {A} söz aldı, sonra {B} takvimi konuştuk."),
        ("e", None, "Sabah {A} mesaj attım, zaten {B} da aynı grupta."),
        (None, "i", "İlk oturumda {A} dinledi, ardından {B} arayıp bilgi aldık."),
        ("in", None, "Dün {A} önerisini not ettik, bugün {B} de raporu gördü."),
        (None, "e", "Bu işi {A} başlattı, son hâlini de {B} ilettik."),
        ("den", None, "Öğlen {A} kısa bir dönüş geldi, {B} de akşam haber verecek."),
        (None, "in", "Listede {A} ilk sırada, {B} hazırladığı özet de çok temiz."),
        ("le", None, "Sabah {A} görüştük, öğleden sonra {B} ofise uğradı."),
        (None, "den", "Ekipte {A} bu işi takip ediyor, biraz önce {B} onay geldi."),
        ("e", "le", "Toplantıda {B} konuştuk, sonra {A} ayrıca notları da gönderdim."),
        ("i", "in", "İlk başta {B} önerisini dinledik, ardından {A} gruba ekledik."),
        ("den", "e", "Sabah {A} haber gelince {B} hemen dönüş yaptık."),
        ("i", "le", "Dün {A} aradım, yarın da {B} tekrar üzerinden geçeceğiz."),
        ("de", "in", "Son dosyalar {A} duruyor, {B} hazırladığı özet de çok temiz olmuş."),
        ("e", "den", "Taslağı {A} ilettim, {B} onay gelince paylaşırız."),
    ],
    "yer_yer": [
        (None, None, "Haritada {A} bayağı merkezi, {B} da hemen yakınında kalıyor."),
        (None, None, "Hafta sonu {A} kalabalık olur ama {B} biraz daha sakin."),
        (None, "e", "Bence {A} güzel bir semt, akşam doğrudan {B} geçelim."),
        ("de", None, "Öğlen {A} işimiz bitince {B} yürüyerek beş dakika sürüyor."),
        (None, "de", "Bizim için {A} ulaşım açısından rahat, genelde {B} buluşuyoruz."),
        ("den", None, "Sabah {A} çıktık, zaten {B} hemen yolumuzun üstündeydi."),
        ("e", None, "Önce {A} uğrayalım, sonra {B} ne kadar kalabalık bakarız."),
        ("e", "de", "Önce {A} geçeceğiz, sonra tam olarak {B} buluşuruz."),
        ("de", "den", "Dün {A} biraz dolaştık, akşam da {B} vapura bindik."),
        ("i", "in", "Haritada {A} açınca {B} hemen yakında olduğu görünüyor."),
        ("den", "e", "Sabah {A} çıktık, öğlene doğru {B} uğradık."),
        ("in", "i", "Biz {A} ara sokaklarını severiz ama bu sefer {B} tercih ettik."),
    ],
    "kurum_kurum": [
        (None, None, "Yeni duyuruda {A} genel çerçeveyi çizmiş, {B} ise teknik kısmı yürütüyor."),
        (None, None, "Bu projede {A} ana destekçi, sahadaki testleri {B} üstleniyor."),
        (None, "e", "Aslında {A} bu alanı koordine ediyor, başvuruyu da {B} gönderdik."),
        ("den", None, "Geçen hafta {A} rehber yayımlandı, {B} de aynı takvimi izliyor."),
        (None, "de", "Ekipte {A} belgelerini referans alıyoruz, örnekler de {B} duruyor."),
        ("in", None, "Toplantıda {A} duyurusuna baktık, {B} tarafı da yarın açıklama yapacak."),
        (None, "den", "Normalde {A} standartları belirliyor, teknik yanıt ise {B} geldi."),
        ("den", "e", "Geçen hafta {A} bilgi istedik, yeni başvuru ise {B} gitti."),
        ("de", "le", "Önce {A} paylaşılan raporlara baktık, sonra {B} yeni takvimi konuştuk."),
        ("in", "i", "Toplantıda {A} duyurusundan sonra {B} gündeme aldık."),
        ("e", "den", "Raporu {A} ilettik, yarın {B} dönüş bekliyoruz."),
        ("i", "de", "Önce {A} araştırdık, sonra {B} paylaşılan örneklere baktık."),
    ],
    "kurum_urun": [
        (None, None, "Bu tarafta {A} altyapıyı sağlıyor, {B} de şu an aktif çalışıyor."),
        (None, None, "Yeni akışta {A} dokümanları açık, {B} ise doğrudan entegre oluyor."),
        (None, "i", "Dün {A} sayfasına baktık, ardından {B} kendi projemizde denedik."),
        ("in", None, "Sabah {A} duyurusunu okuduk, {B} de bugün güncellenmiş."),
        (None, "e", "Ekipte {A} bayağı yakından izleniyor, test için de {B} geçtik."),
        ("den", None, "Geçen hafta {A} erişim açıldı, şimdi {B} sorunsuz yanıt veriyor."),
        (None, "le", "Aslında {A} bu işi hızlandırdı, son denemeyi {B} yaptık."),
        ("den", "i", "Geçen hafta {A} aldığımız erişimle bugün {B} denedik."),
        ("in", "e", "Toplantıda {A} duyurusunu okuyup hemen {B} geçtik."),
        ("de", "le", "Önce {A} paylaşılan örneklere baktık, sonra {B} testi kurduk."),
        ("e", "den", "Soruları {A} ilettik, örnek yanıtları da {B} çektik."),
        ("i", "de", "Ekipte {A} takip ediyoruz, yeni akışı da {B} çalıştırıyoruz."),
    ],
    "kavram_kavram": [
        (None, None, "Bu mimaride {A} temel taş sayılır, {B} ise bütün akışı düzenliyor."),
        (None, None, "Bence {A} konusu anlaşıldı, şimdi {B} tarafını netleştirelim."),
        (None, None, "İlk derste {A} anlatılıyor, ikinci kısımda {B} devreye giriyor."),
        (None, "i", "Önce {A} mantığını oturttuk, sonra {B} adım adım kurduk."),
        ("in", None, "Dokümanda {A} rolü kısa geçilmiş ama {B} burada kritik."),
        (None, "e", "Normalde {A} tek başına yetiyor, büyük sistemde {B} geçiyoruz."),
        ("de", None, "Son testte {A} küçük bir gecikme gördük, {B} ise gayet temiz."),
        ("i", "e", "Projede önce {A} inceledik, sonra {B} göre ayarları güncelledik."),
        ("den", "de", "Dokümanda {A} kısaca söz edilmiş ama asıl ayrıntı {B} duruyor."),
        ("le", "in", "Bence {A} başlayıp sonra {B} sonuçlarına bakalım."),
        ("e", "i", "Ekipte {A} alıştıktan sonra {B} kurmak daha kolay oldu."),
        ("in", "le", "Başta {A} mantığını çözdük, ardından {B} küçük bir test yaptık."),
    ],
    "marka_yer": [
        (None, None, "Hafta sonu {A} sponsor oluyor, etkinlik mekanı da {B}."),
        (None, None, "Bu akşam {B} bayağı dolu olacak, {A} standı da girişte kurulmuş."),
        (None, "de", "Duyuruyu {A} paylaştı, buluşma ise saat yedide {B}."),
        ("in", None, "Sabah {A} paylaşımını gördük, {B} hemen metronun yanında kalıyor."),
        (None, "e", "Bilet işi için {A} yardımcı oldu, akşam erken {B} geçiyoruz."),
        ("in", "de", "Akşam {B} etkinlik var, {A} duyurusunda saat bilgisi yazıyordu."),
        ("den", "e", "Biletleri {A} ayarladık, yarın akşam {B} erken gideceğiz."),
        ("i", "den", "Yolda {A} arayıp bilgi aldık, çıkışta da {B} metroya bindik."),
        ("le", "in", "Bu iş için {A} görüştük, {B} kapıları saat yedide açılıyormuş."),
        ("e", "i", "Önce {A} uğrayacağız, akşam da ilk kez {B} göreceğiz."),
    ],
}

# v1.6 odak terimler: yalın geçenlere %30 olasılıkla eklenen 16+ tek-cümlelik şablon (yarısı 1 yalın + 1 ekli)
_TEKIL_ODAK_EK_SABLONLARI_V16: dict[str, list[tuple[str | None, str | None, str]]] = {
    "urun": [
        # 1 yalın + 1 ekli (8)
        (None, "e", "Zaten {T1} elimizin altında, yarın kısaca {T2} tekrar bakarız."),
        (None, "i", "Bence {T1} gayet hızlı, dün özellikle {T2} yakından inceledim."),
        (None, "de", "Bizde {T1} hep açık duruyor, son denemeyi de {T2} yaptık."),
        (None, "den", "Normalde {T1} pratik sayılır, sabahki çıktıları da {T2} aldık."),
        (None, "in", "Ekipte {T1} bayağı seviliyor, zaten {T2} arayüzü de çok sade."),
        (None, "le", "Bu işte {T1} yeterli oluyor, o yüzden {T2} devam etmek mantıklı."),
        ("e", None, "Akşam {T1} bir göz atacağım, çünkü {T2} son sürümde bayağı hızlandı."),
        ("i", None, "Sabah {T1} güncelledik, şimdi {T2} çok daha stabil çalışıyor."),
        # 2 ekli (8)
        ("e", "i", "Dün {T1} kısaca baktım, özellikle {T2} biraz daha yakından inceledim."),
        ("de", "den", "Son denemeyi {T1} yaptık, sonra {T2} çıkan sonuçları not ettik."),
        ("in", "le", "Bence {T1} arayüzü sade, bu yüzden {T2} ilerlemek daha rahat."),
        ("i", "de", "Önce {T1} açıp kontrol ettik, ardından {T2} küçük bir ayar yaptık."),
        ("e", "le", "Yarın {T1} tekrar bakalım, gerekirse {T2} yeni bir deneme kurarız."),
        ("den", "in", "Geçen sefer {T1} aldığımız çıktılar {T2} ne kadar hızlı olduğunu gösterdi."),
        ("i", "den", "Önce {T1} temiz kurduk, sonra {T2} eski kayıtları tek tek çektik."),
        ("de", "e", "Bugün {T1} biraz vakit geçirdik, haftaya da tamamen {T2} geçeriz."),
    ],
    "marka": [
        # 1 yalın + 1 ekli (8)
        (None, "e", "Bu alanda {T1} iyi biliniyor, yarın da {T2} kısaca bakacağız."),
        (None, "i", "Bence {T1} güvenilir bir seçenek, dün {T2} diğerleriyle kıyasladık."),
        (None, "de", "Piyasada {T1} epey yaygın, servis tarafında da {T2} sorun çıkmadı."),
        (None, "den", "Aslında {T1} köklü bir marka, geçen hafta {T2} bilgi aldık."),
        (None, "in", "Bizim tarafta {T1} öne çıkıyor, ayrıca {T2} yeni duyurusu da güzel."),
        (None, "le", "Şu an {T1} mantıklı duruyor, o yüzden {T2} ilerlemeye karar verdik."),
        ("e", None, "Son toplantıda {T1} yeniden döndük, çünkü {T2} fiyat olarak dengeli."),
        ("i", None, "Ekipte {T1} herkes tanıyor, bence {T2} bu işte de sağlam duruyor."),
        # 2 ekli (8)
        ("e", "i", "Geçen hafta {T1} ayrıca baktık, sonra {T2} diğer seçeneklerle karşılaştırdık."),
        ("de", "le", "Bu tarafta {T1} epey seçenek var, o yüzden {T2} devam etmek mantıklı."),
        ("den", "in", "Önce {T1} bilgi aldık, ayrıca {T2} yeni duyurusunu da okuduk."),
        ("i", "e", "Ekipte {T1} herkes tanıyor, son toplantıda {T2} yeniden döndük."),
        ("le", "de", "Biz {T1} uzun zamandır çalışıyoruz, servis tarafında {T2} sorun yaşamadık."),
        ("in", "den", "Yeni katalogda {T1} modelleri öne çıkıyor, akşam {T2} teklif istedik."),
        ("e", "den", "Önce {T1} haber verdik, birkaç saat sonra da {T2} yanıt geldi."),
        ("i", "le", "İlk aşamada {T1} inceledik, sonraki adımda {T2} çalışmayı seçtik."),
    ],
    "kisi": [
        # 1 yalın + 1 ekli (8)
        (None, "e", "Toplantıda {T1} da vardı, çıkışta {T2} kısa bir not gönderdim."),
        (None, "i", "Bence {T1} konuya hâkim, akşam {T2} arayıp ayrıntıları soracağım."),
        (None, "de", "Bu ekipte {T1} bayağı titiz, zaten son taslak da {T2} duruyor."),
        (None, "den", "Bugün {T1} erken ayrıldı, yarın sabah {T2} haber bekliyoruz."),
        (None, "in", "Normalde {T1} hızlı dönüş yapar, ayrıca {T2} fikri de önemli."),
        (None, "le", "Sabah {T1} notları paylaştı, öğleden sonra da {T2} konuşacağız."),
        ("e", None, "Akşam {T1} mesaj attım, büyük ihtimalle {T2} yarın katılır."),
        ("le", None, "Öğlen {T1} görüştük, bence {T2} bu planı da beğenecek."),
        # 2 ekli (8)
        ("e", "le", "Akşam {T1} kısa bir mesaj attım, yarın {T2} tekrar konuşacağız."),
        ("i", "den", "Sabah {T1} aradım, birazdan {T2} haber bekliyorum."),
        ("in", "de", "Bu konuda {T1} fikri önemli, zaten taslak dosya da {T2} duruyor."),
        ("le", "i", "Öğlen {T1} görüştüm, akşam da {T2} toplantıya davet ettik."),
        ("den", "e", "Dün {T1} özet geldi, ben de bugün {T2} güncel dosyayı attım."),
        ("i", "in", "Önce {T1} gruba ekledik, sonra {T2} paylaştığı notlara baktık."),
        ("de", "le", "Eski kayıtlar {T1} duruyor, akşam {T2} hepsini toparlarız."),
        ("e", "in", "Taslağı {T1} ilettim, yarın {T2} yorumlarına göre düzenleriz."),
    ],
}

# v1.6 odak terimler: yalnız ekli geçen urun/kisi odak terimlerine yalın denge sağlayan 16 doğal şablon
_TEKIL_ODAK_YALIN_SABLONLARI_V16: dict[str, list[str]] = {
    "urun": [
        "Bu arada {T1} şu an en güncel sürümünde duruyor.",
        "Zaten {T1} bu tarafta bayağı pratik çalışıyor.",
        "Bence {T1} günlük kullanımda epey zaman kazandırıyor.",
        "Ekipte {T1} neredeyse her gün açık kalıyor.",
        "Kısa işlerde {T1} gerçekten çok rahat oluyor.",
        "Yeni güncellemeyle {T1} eskisine göre daha akıcı.",
        "Benim bilgisayarda {T1} doğrudan başlangıçta açılıyor.",
        "Bu akışta {T1} tek başına yeterli görünüyor.",
        "Açıkçası {T1} sade ekranıyla işimizi epey kolaylaştırıyor.",
        "Son testlerde {T1} beklediğimizden daha kararlı çıktı.",
        "Genelde {T1} burada en az sorun çıkaran araç oluyor.",
        "Özetle {T1} bizim senaryo için gayet uygun duruyor.",
        "Şimdilik {T1} aynı ayarlarla sorunsuz çalışmaya devam ediyor.",
        "Hafta boyunca {T1} bayağı yoğun kullanıldı ama hiç takılmadı.",
        "İlk bakışta {T1} biraz sade duruyor ama işlev olarak güçlü.",
        "Gördüğüm kadarıyla {T1} yeni sürüme sorunsuz uyum sağladı.",
    ],
    "kisi": [
        "Bu arada {T1} yarınki oturuma da katılacakmış.",
        "Zaten {T1} bu konuyu daha önce de incelemişti.",
        "Bence {T1} son taslağı epey düzenli hazırlamış.",
        "Toplantıda {T1} birkaç güzel nokta daha paylaştı.",
        "Sabah {T1} kısa bir özet gönderip çıktı.",
        "Normalde {T1} böyle ayrıntıları hiç atlamaz.",
        "Gördüğüm kadarıyla {T1} takvim konusunda oldukça esnek.",
        "Akşamüstü {T1} yeni notları da gruba bırakacak.",
        "Bu bölümde {T1} ekibe bayağı hız kazandırdı.",
        "Şimdilik {T1} eski plan üzerinden devam ediyor.",
        "Açıkçası {T1} sorunu en baştan doğru görmüş.",
        "Son görüşmede {T1} gayet yapıcı öneriler sundu.",
        "Yarın sabah {T1} de son kontrolü yapacak.",
        "Büyük ihtimalle {T1} birkaç saate dönüş yapar.",
        "Ekipte {T1} bu süreci yakından takip ediyor.",
        "Dün {T1} bütün dosyaları tek klasörde toplamıştı.",
    ],
}


def _aile_tireli_mi(uyeler: Sequence[dict[str, Any]]) -> bool:
    """Ailenin en az bir uzun üyesinde tireli bileşik yapı (`X-Y`) var mı kontrol eder."""
    return any("-" in u.get("terim", "") for u in uyeler[1:])


def _onekli_duyulan_sec(
    kisa: dict[str, Any],
    uzun: dict[str, Any],
    d_kisa: str,
    whisper_kaynak: bool,
    rng: random.Random,
) -> str:
    """Uzun aile üyesi için `d_kisa + ' '` önekiyle başlayan duyulan biçim seçer veya türetir."""
    onek_k = tr_lower(d_kisa.strip()) + " "
    uzun_ad_k = tr_lower(uzun["terim"])

    birincil = list(uzun.get("duyulan_whisper", [])) if whisper_kaynak else list(uzun.get("duyulan", []))
    ikincil = list(uzun.get("duyulan", [])) if whisper_kaynak else list(uzun.get("duyulan_whisper", []))

    for liste in (birincil, ikincil):
        eslesen = [
            d
            for d in liste
            if d and tr_lower(d) != uzun_ad_k and tr_lower(d).startswith(onek_k)
        ]
        if eslesen:
            return rng.choice(eslesen)

    # Doğrudan eşleşen yoksa mevcut duyulanlardan kalan eki çıkarıp `f"{d_kisa} {kalan}"` türet
    kisa_adaylar: list[str] = [kisa["terim"]]
    if kisa.get("okunus"):
        kisa_adaylar.append(str(kisa["okunus"]))
    kisa_adaylar.extend(kisa.get("duyulan", []))
    kisa_adaylar.extend(kisa.get("duyulan_whisper", []))
    kisa_adaylar = sorted({c.strip() for c in kisa_adaylar if c and c.strip()}, key=len, reverse=True)

    tum_uzun_adaylar = [d for d in (birincil + ikincil) if d and tr_lower(d) != uzun_ad_k]
    kalan_secenekler: list[str] = []
    for d_ref in tum_uzun_adaylar:
        d_ref_k = tr_lower(d_ref)
        for c in kisa_adaylar:
            ck = tr_lower(c)
            if d_ref_k.startswith(ck + " "):
                kalan = d_ref[len(c) :].strip()
                if kalan:
                    kalan_secenekler.append(kalan)
                break

    if kalan_secenekler:
        kalan = rng.choice(kalan_secenekler)
        if not whisper_kaynak and d_kisa == tr_lower(d_kisa):
            kalan = tr_lower(kalan)
        aday = f"{d_kisa} {kalan}"
        if tr_lower(aday) != uzun_ad_k:
            return aday

    # Son çare: uzun terimin okunuşundan veya terim adından kalan parçayı al
    kisa_ok = tr_lower(str(kisa.get("okunus") or kisa["terim"])).strip()
    uzun_ok = tr_lower(str(uzun.get("okunus") or uzun["terim"])).strip()
    if uzun_ok.startswith(kisa_ok + " "):
        kalan = uzun_ok[len(kisa_ok) :].strip()
    else:
        kalan = uzun["terim"][len(kisa["terim"]) :].lstrip(" -").strip()
        if not whisper_kaynak:
            kalan = tr_lower(kalan)
    return f"{d_kisa} {kalan}" if kalan else d_kisa


def _aile_duyulan_plani_olustur(
    aile_plani: dict[str, Any],
    whisper_kaynak: bool,
    rng: random.Random,
) -> dict[str, str]:
    """İç içe not ailesi için önce kısa terimin duyulanını, sonra her uzun üye için önekli duyulanı seçer."""
    kisa = aile_plani["kisa"]
    kisa_ad_k = tr_lower(kisa["terim"])
    kisa_birincil = [
        d for d in (kisa.get("duyulan_whisper", []) if whisper_kaynak else kisa.get("duyulan", []))
        if d and tr_lower(d) != kisa_ad_k
    ]
    kisa_ikincil = [
        d for d in (kisa.get("duyulan", []) if whisper_kaynak else kisa.get("duyulan_whisper", []))
        if d and tr_lower(d) != kisa_ad_k
    ]
    kisa_havuz = kisa_birincil or kisa_ikincil
    if not kisa_havuz:
        return {}

    d_kisa = rng.choice(kisa_havuz)
    plan: dict[str, str] = {kisa["terim"]: d_kisa}
    for u in aile_plani["not_uyeleri"]:
        if u["terim"] == kisa["terim"]:
            continue
        plan[u["terim"]] = _onekli_duyulan_sec(kisa, u, d_kisa, whisper_kaynak, rng)
    return plan


def _cift_sablon_sec_v16(
    kisa: dict[str, Any],
    uzun: dict[str, Any],
    kullanilan_ekler: set[str | None],
    yalin_tercih: bool,
    rng: random.Random,
) -> tuple[str | None, str | None, str]:
    t1 = kisa.get("tur", "urun")
    t2 = uzun.get("tur", "urun")
    anahtar = f"{t1}_{t2}"
    sablonlar = _AILE_CIFT_SABLONLARI_V16.get(anahtar)
    if not sablonlar:
        if t1 == t2 and f"{t1}_{t1}" in _AILE_CIFT_SABLONLARI_V16:
            sablonlar = _AILE_CIFT_SABLONLARI_V16[f"{t1}_{t1}"]
        else:
            sablonlar = _AILE_CIFT_SABLONLARI_V16["urun_urun"]

    if yalin_tercih:
        cift_yalin = [s for s in sablonlar if s[0] is None and s[1] is None]
        tek_yalin = [s for s in sablonlar if (s[0] is None) != (s[1] is None)]
        if cift_yalin and rng.random() < 0.80:
            return rng.choice(cift_yalin)
        if tek_yalin:
            tercihli = [s for s in tek_yalin if s[0] not in kullanilan_ekler or s[1] not in kullanilan_ekler]
            return rng.choice(tercihli if tercihli else tek_yalin)
        if cift_yalin:
            return rng.choice(cift_yalin)
    else:
        ekliler = [s for s in sablonlar if s[0] is not None or s[1] is not None]
        if ekliler:
            tercihli = [s for s in ekliler if s[0] not in kullanilan_ekler or s[1] not in kullanilan_ekler]
            return rng.choice(tercihli if tercihli else ekliler)

    tercihli = [s for s in sablonlar if s[0] not in kullanilan_ekler or s[1] not in kullanilan_ekler]
    return rng.choice(tercihli if tercihli else sablonlar)


def _odak_ek_sablon_sec_v16(
    terim_bilgi: dict[str, Any],
    rng: random.Random,
) -> tuple[str | None, str | None, str]:
    tur = terim_bilgi.get("tur", "urun")
    sablonlar = _TEKIL_ODAK_EK_SABLONLARI_V16.get(tur, _TEKIL_ODAK_EK_SABLONLARI_V16["urun"])
    return rng.choice(sablonlar)


def _odak_yalin_sablon_sec_v16(
    terim_bilgi: dict[str, Any],
    rng: random.Random,
) -> str:
    tur = terim_bilgi.get("tur", "urun")
    sablonlar = _TEKIL_ODAK_YALIN_SABLONLARI_V16.get(tur, _TEKIL_ODAK_YALIN_SABLONLARI_V16["urun"])
    return rng.choice(sablonlar)


def _doldur_v16(
    metin: str,
    terim_havuzu: Sequence[dict[str, Any]] | dict[str, list[dict[str, Any]]],
    rng: random.Random,
    *,
    ic_ice_not: bool = False,
) -> tuple[str, list[dict[str, Any]], dict[str, Any] | None]:
    """v1.6 yuva doldurma: çok-yuvalı öncelikli iç içe not (≤%40 ek cümle, yalın+ekli denge) + odak ek dengesi (%45-%75)."""
    turlere_gore = _havuzu_normallestir(terim_havuzu)
    tum_terimler = _tum_havuz_listesi(terim_havuzu)
    eslesmeler = list(YUVA_RE.finditer(metin))

    # Varlıkları ve her varlığın geçiş / yalın geçiş sayısını topla
    varliklar: list[tuple[str, str]] = []
    varlik_gecis_sayisi: dict[tuple[str, str], int] = {}
    varlik_yalin_sayisi: dict[tuple[str, str], int] = {}
    for idx, m in enumerate(eslesmeler):
        anahtar = (m.group(1), m.group(2)) if m.group(2) is not None else (m.group(1), f"__u{idx}")
        if anahtar not in varlik_gecis_sayisi:
            varliklar.append(anahtar)
            varlik_gecis_sayisi[anahtar] = 0
            varlik_yalin_sayisi[anahtar] = 0
        varlik_gecis_sayisi[anahtar] += 1
        if m.group(3) is None:
            varlik_yalin_sayisi[anahtar] += 1

    # 1) İç içe not (aile) seçimi
    aile_plani: dict[str, Any] | None = None
    slot_zorlama: dict[tuple[str, str], dict[str, Any]] = {}

    if ic_ice_not:
        aileler = _aile_gruplari(terim_havuzu)
        slot_turleri = {m.group(1) for m in eslesmeler}
        # İki ayrı varlığa hem kısa hem uzun sığabilen aileleri önce ayır (sıfır ek cümle!)
        tam_cift_aileler: list[tuple[str, list[dict[str, Any]], list[dict[str, Any]]]] = []
        tek_eslesen_aileler: list[tuple[str, list[dict[str, Any]]]] = []

        varlik_tur_sayac: dict[str, int] = {}
        for v_tur, _ in varliklar:
            varlik_tur_sayac[v_tur] = varlik_tur_sayac.get(v_tur, 0) + 1

        for aile_adi, uyeler in sorted(aileler.items()):
            kisa_u = uyeler[0]
            kisa_tur = kisa_u.get("tur")
            eslesen_uzunlar: list[dict[str, Any]] = []
            for u in uyeler[1:]:
                u_tur = u.get("tur")
                if kisa_tur == u_tur:
                    if varlik_tur_sayac.get(kisa_tur, 0) >= 2:
                        eslesen_uzunlar.append(u)
                else:
                    if varlik_tur_sayac.get(kisa_tur, 0) >= 1 and varlik_tur_sayac.get(u_tur, 0) >= 1:
                        eslesen_uzunlar.append(u)
            if eslesen_uzunlar:
                tam_cift_aileler.append((aile_adi, uyeler, eslesen_uzunlar))
            elif not slot_turleri or ({u.get("tur") for u in uyeler} & slot_turleri):
                tek_eslesen_aileler.append((aile_adi, uyeler))

        secilen_cift_var = False
        if tam_cift_aileler:
            agirliklar = [2.2 if _aile_tireli_mi(u) else 1.0 for _, u, _ in tam_cift_aileler]
            aile_adi, uyeler, eslesen_uzunlar = rng.choices(tam_cift_aileler, weights=agirliklar, k=1)[0]
            secilen_cift_var = True
            kisa = uyeler[0]
            uzun_adaylar = list(eslesen_uzunlar)
            rng.shuffle(uzun_adaylar)
            diger_uzunlar = [u for u in uyeler[1:] if u["terim"] not in {x["terim"] for x in uzun_adaylar}]
            rng.shuffle(diger_uzunlar)
            tum_uzun_sirali = uzun_adaylar + diger_uzunlar
        elif tek_eslesen_aileler:
            agirliklar = [2.2 if _aile_tireli_mi(u) else 1.0 for _, u in tek_eslesen_aileler]
            aile_adi, uyeler = rng.choices(tek_eslesen_aileler, weights=agirliklar, k=1)[0]
            kisa = uyeler[0]
            tum_uzun_sirali = list(uyeler[1:])
            rng.shuffle(tum_uzun_sirali)
        else:
            aile_adi = ""
            uyeler = []
            kisa = {}
            tum_uzun_sirali = []

        if aile_adi and tum_uzun_sirali:
            # Eğer tek eşleşen aile seçildiyse, mevcut slot türüne uyan uzun üyeyi başa al
            if not secilen_cift_var and slot_turleri:
                uyumlu_uzun = [u for u in tum_uzun_sirali if u.get("tur") in slot_turleri]
                diger_u = [u for u in tum_uzun_sirali if u.get("tur") not in slot_turleri]
                if uyumlu_uzun:
                    tum_uzun_sirali = uyumlu_uzun + diger_u

            uzun_adet = 2 if (len(tum_uzun_sirali) >= 2 and rng.random() < 0.45) else 1
            secilen_uzunlar = tum_uzun_sirali[:uzun_adet]
            not_uyeleri = [kisa] + secilen_uzunlar
            ana_uzun = secilen_uzunlar[0]

            # Varlıkları yalın geçişli + çok-geçişli öncelikli sırala (hem ekli hem yalın geçiş dengesi)
            sirali_varliklar = sorted(
                varliklar,
                key=lambda v: (1 if varlik_yalin_sayisi[v] > 0 else 0, varlik_gecis_sayisi[v]),
                reverse=True,
            )

            if secilen_cift_var:
                # Her ikisi de mevcut iki ayrı varlığa sığar -> ek cümleye gerek yok!
                ikisi_birlikte = rng.random() < 0.85
                yalniz_terim = None if ikisi_birlikte else ana_uzun
            else:
                # Eşleşen varlığın geçiş sayısına bak
                uyumlu_varliklar = [
                    v for v in sirali_varliklar if v[0] in {ana_uzun.get("tur"), kisa.get("tur")}
                ]
                en_cok_gecis_v = max((varlik_gecis_sayisi[v] for v in uyumlu_varliklar), default=0)
                if en_cok_gecis_v >= 2:
                    # p15/p16 gibi 2–4 geçişli doğal paragraflar: ~%64 yalnız uzun/kısa (0 ek cümle), ~%36 ikisi birlikte (1 ek cümle)
                    ikisi_birlikte = rng.random() < 0.36
                else:
                    # Tek geçişli paragraflar: ~%55 yalnız üye (0 ek cümle), ~%45 ikisi birlikte (1 ek cümle)
                    ikisi_birlikte = rng.random() < 0.45

                if ikisi_birlikte:
                    yalniz_terim = None
                else:
                    # Mümkünse ana_uzun'u (en uzun eşleşme testi!), değilse kisa'yı seç
                    uzun_sigar = any(v[0] == ana_uzun.get("tur") for v in sirali_varliklar)
                    kisa_sigar = any(v[0] == kisa.get("tur") for v in sirali_varliklar)
                    if uzun_sigar and kisa_sigar:
                        yalniz_terim = ana_uzun if rng.random() < 0.82 else kisa
                    elif uzun_sigar:
                        yalniz_terim = ana_uzun
                    else:
                        yalniz_terim = kisa

            hedef_sira = [ana_uzun, kisa] if ikisi_birlikte else [yalniz_terim]
            atanan_varliklar: set[tuple[str, str]] = set()
            for uye in hedef_sira:
                if uye is None:
                    continue
                for anahtar in sirali_varliklar:
                    if anahtar in atanan_varliklar:
                        continue
                    if anahtar[0] == uye.get("tur"):
                        slot_zorlama[anahtar] = uye
                        atanan_varliklar.add(anahtar)
                        break

            harf_rejimi = rng.choices(
                ["not_kucuk_ham_buyuk", "not_buyuk_ham_kucuk", "ayni"],
                weights=[0.38, 0.38, 0.24],
                k=1,
            )[0]

            aile_plani = {
                "aile": aile_adi,
                "kisa": kisa,
                "ana_uzun": ana_uzun,
                "not_uyeleri": not_uyeleri,
                "ikisi_birlikte": ikisi_birlikte,
                "yalniz_terim": yalniz_terim,
                "harf_rejimi": harf_rejimi,
                "ek_cumle_eklendi": False,
            }

    # 2) Yuvaları doldur
    kullanilan_terimler: list[dict[str, Any]] = []
    secilen_adlar_tur: dict[str, set[str]] = {}
    numarali_secimler: dict[tuple[str, str], dict[str, Any]] = {}
    numarali_kayitlar: dict[tuple[str, str], dict[str, Any]] = {}
    parcalar: list[str] = []
    son_konum = 0

    for idx, eslesme in enumerate(eslesmeler):
        tur = eslesme.group(1)
        yuva_no = eslesme.group(2)
        ek = eslesme.group(3)
        varlik_anahtar = (tur, yuva_no) if yuva_no is not None else (tur, f"__u{idx}")

        if yuva_no is not None and (tur, yuva_no) in numarali_secimler:
            secilen = numarali_secimler[(tur, yuva_no)]
        elif varlik_anahtar in slot_zorlama:
            secilen = slot_zorlama[varlik_anahtar]
            secilen_adlar_tur.setdefault(tur, set()).add(secilen["terim"])
            if yuva_no is not None:
                numarali_secimler[(tur, yuva_no)] = secilen
        else:
            adaylar = turlere_gore.get(tur)
            if not adaylar:
                if tum_terimler:
                    adaylar = tum_terimler
                else:
                    raise ValueError(f"Terim havuzunda '{tur}' türü için terim bulunamadı.")

            oncekiler = secilen_adlar_tur.setdefault(tur, set())
            kullanilmamis = [t for t in adaylar if t["terim"] not in oncekiler]
            havuz_secim = kullanilmamis if kullanilmamis else adaylar

            # v1.6: Odak terimleri hem yalın hem ekli yuvalarda dengeli seç
            agirliklar = []
            for t in havuz_secim:
                if t["terim"] in ODAK_EKLI_TERIMLER:
                    if ek is None:
                        agirliklar.append(12.0 if tur == "urun" else (3.0 if tur == "marka" else 5.0))
                    else:
                        agirliklar.append(4.8 if tur == "urun" else (6.0 if tur == "marka" else 3.5))
                elif _yazim_okunus_farkli_mi(t):
                    agirliklar.append(2.0 if ek is not None else 1.5)
                else:
                    agirliklar.append(1.0)
            secilen = rng.choices(havuz_secim, weights=agirliklar, k=1)[0]

            oncekiler.add(secilen["terim"])
            if yuva_no is not None:
                numarali_secimler[(tur, yuva_no)] = secilen

        onceki_parca = metin[son_konum : eslesme.start()]
        parcalar.append(onceki_parca)
        mevcut_metin = "".join(parcalar)
        cumle_basi = _cumle_basinda_mi(mevcut_metin, len(mevcut_metin))
        yuzey = _terim_yuzeyi_hazirla(secilen, ek, cumle_basi)
        parcalar.append(yuzey)
        son_konum = eslesme.end()

        gecis_bilgi = {"yuzey": yuzey, "ek": ek, "cumle_basi": cumle_basi}
        if yuva_no is not None and (tur, yuva_no) in numarali_kayitlar:
            mevcut_kayit = numarali_kayitlar[(tur, yuva_no)]
            mevcut_kayit["yuzeyler"].append(yuzey)
            mevcut_kayit["gecisler"].append(gecis_bilgi)
        else:
            kayit = _kayit_olustur_v15(secilen, tur, ek, yuzey, cumle_basi)
            if yuva_no is not None:
                kayit["yuva_no"] = yuva_no
                numarali_kayitlar[(tur, yuva_no)] = kayit
            kullanilan_terimler.append(kayit)

    parcalar.append(metin[son_konum:])
    temiz = "".join(parcalar)

    # 3) İç içe not tamamlayıcı cümle: yalnızca ikisi_birlikte=True iken bir üye eksikse EN ÇOK 1 cümle ekle
    if aile_plani is not None:
        kisa = aile_plani["kisa"]
        ana_uzun = aile_plani["ana_uzun"]
        ikisi_birlikte = aile_plani["ikisi_birlikte"]
        kull_harita = {k["terim"]: k for k in kullanilan_terimler}

        if ikisi_birlikte:
            kisa_var = kisa["terim"] in kull_harita
            uzun_var = ana_uzun["terim"] in kull_harita
            if not kisa_var or not uzun_var:
                kullanilan_ekler: set[str | None] = set()
                mevcut_ekli = 0
                mevcut_yalin = 0
                for t_ad in (kisa["terim"], ana_uzun["terim"]):
                    if t_ad in kull_harita:
                        for g in kull_harita[t_ad]["gecisler"]:
                            kullanilan_ekler.add(g.get("ek"))
                            if g.get("ek") is None:
                                mevcut_yalin += 1
                            else:
                                mevcut_ekli += 1
                # Mevcut yuvalar çoğunlukla ekliyse yalın geçiş içeren şablonu tercih et (~%40 yalın / ~%60 ekli)
                yalin_tercih = mevcut_ekli >= mevcut_yalin and rng.random() < 0.90
                ek_a, ek_b, sablon = _cift_sablon_sec_v16(kisa, ana_uzun, kullanilan_ekler, yalin_tercih, rng)
                a_cb = sablon.startswith("{A}")
                b_cb = sablon.startswith("{B}")
                yuzey_a = _terim_yuzeyi_hazirla(kisa, ek_a, a_cb)
                yuzey_b = _terim_yuzeyi_hazirla(ana_uzun, ek_b, b_cb)
                ek_cumle = sablon.format(A=yuzey_a, B=yuzey_b)
                temiz = _ek_cumle_ekle(temiz, ek_cumle)
                _kayda_gecis_ekle(kullanilan_terimler, kisa, ek_a, yuzey_a, a_cb)
                _kayda_gecis_ekle(kullanilan_terimler, ana_uzun, ek_b, yuzey_b, b_cb)
                aile_plani["ek_cumle_eklendi"] = True
        else:
            hedef_t = aile_plani["yalniz_terim"]
            if hedef_t is not None and hedef_t["terim"] not in kull_harita:
                # Yalnız terim hiç yerleşemediyse 1 doğal cümleyle ekle
                ek1, ek2, sablon = _odak_ek_sablon_sec_v16(hedef_t, rng)
                cb1 = sablon.startswith("{T1}")
                cb2 = sablon.startswith("{T2}")
                yuzey1 = _terim_yuzeyi_hazirla(hedef_t, ek1, cb1)
                yuzey2 = _terim_yuzeyi_hazirla(hedef_t, ek2, cb2)
                ek_cumle = sablon.format(T1=yuzey1, T2=yuzey2)
                temiz = _ek_cumle_ekle(temiz, ek_cumle)
                _kayda_gecis_ekle(kullanilan_terimler, hedef_t, ek1, yuzey1, cb1)
                _kayda_gecis_ekle(kullanilan_terimler, hedef_t, ek2, yuzey2, cb2)
                aile_plani["ek_cumle_eklendi"] = True
    else:
        # 4) Odak terim ek dengesi (%45-%75 bandı):
        #    - Yalnız yalın geçtiyse %30 olasılıkla 16+ tek-cümlelik şablon (yarısı 1 yalın + 1 ekli)
        #    - Yalnız ekli geçtiyse urun (%48) / kisi (%25) için 1 kısa yalın cümle (kaynak urun yuvaları %95 ekli olduğu için)
        for k in list(kullanilan_terimler):
            if k["terim"] not in ODAK_EKLI_TERIMLER:
                continue
            gecisler_k = k["gecisler"]
            if all(g.get("ek") is None for g in gecisler_k):
                if rng.random() < 0.30:
                    ek1, ek2, sablon = _odak_ek_sablon_sec_v16(k, rng)
                    cb1 = sablon.startswith("{T1}")
                    cb2 = sablon.startswith("{T2}")
                    yuzey1 = _terim_yuzeyi_hazirla(k, ek1, cb1)
                    yuzey2 = _terim_yuzeyi_hazirla(k, ek2, cb2)
                    ek_cumle = sablon.format(T1=yuzey1, T2=yuzey2)
                    temiz = _ek_cumle_ekle(temiz, ek_cumle)
                    _kayda_gecis_ekle(kullanilan_terimler, k, ek1, yuzey1, cb1)
                    _kayda_gecis_ekle(kullanilan_terimler, k, ek2, yuzey2, cb2)
                    break
            elif all(g.get("ek") is not None for g in gecisler_k):
                yalin_olasilik = 0.62 if k.get("tur") == "urun" else (0.28 if k.get("tur") == "kisi" else 0.0)
                if yalin_olasilik > 0.0 and rng.random() < yalin_olasilik:
                    sablon = _odak_yalin_sablon_sec_v16(k, rng)
                    cb1 = sablon.startswith("{T1}")
                    yuzey1 = _terim_yuzeyi_hazirla(k, None, cb1)
                    ek_cumle = sablon.format(T1=yuzey1)
                    temiz = _ek_cumle_ekle(temiz, ek_cumle)
                    _kayda_gecis_ekle(kullanilan_terimler, k, None, yuzey1, cb1)
                    break

    return temiz, kullanilan_terimler, aile_plani


# --- Kirletici veri tabloları ---

DOLGULAR_BASI = [
    "ee",
    "ıı",
    "şey",
    "yani",
    "işte",
    "neyse",
    "bak",
    "hani",
    "atıyorum",
    "ee şey",
]

DOLGULAR_ICI = [
    "ıı",
    "ee",
    "şey",
    "yani",
    "işte",
    "ne bileyim",
    "hani",
    "neyse",
    "atıyorum",
    "bak",
]

DOLGULAR_SONU = [
    "öyle yani",
    "yani",
    "işte",
]

# v1.2 duraksama/hedge dolguları: yalnızca cümle ortasında/virgül yerinde eklenir, hedefte yer almaz
DOLGULAR_ICI_V12_EK = [
    "nasıl diyeyim",
    "nasıl denir",
    "nasıl anlatayım",
    "ne diyeyim",
]
DOLGULAR_ICI_V12 = DOLGULAR_ICI + DOLGULAR_ICI_V12_EK

DUZELTME_ISARETLERI = [
    "yok yok",
    "pardon",
    "hayır",
    "yani",
    "dur",
    "aslında",
    "yanlış dedim",
    "ay yanlış dedim",
    "demek istediğim",
    "yani şey",
]

# v1.1 yeni kendini düzeltme işaretleri ve işlem sabitleri
YENI_DUZELTME_ISARETLERI = [
    "değil pardon",
    "bekle",
    "hayır hayır",
    "yanlış söyledim",
    "pardon pardon",
    "yok dur",
    "ay pardon",
    "aslında hayır",
    "yok yok yok",
]

DUZELTME_ISARETLERI_V11 = DUZELTME_ISARETLERI + YENI_DUZELTME_ISARETLERI

ZINCIR_ILK_ISARETLER = [
    "yok",
    "hayır",
    "pardon",
    "değil pardon",
    "yok yok",
    "bekle",
    "yok dur",
    "yanlış söyledim",
]

ZINCIR_SON_ISARETLER = [
    "hatta dur",
    "yok dur",
    "yok yok",
    "yok yok yok",
    "pardon pardon",
    "ay pardon",
    "aslında hayır",
    "hayır hayır",
    "değil pardon",
    "bekle",
    "yanlış söyledim",
    "yok",
]

VAZGECME_ISARETLERI = [
    "boş ver",
    "yok vazgeçtim",
    "neyse onu geç",
    "unut onu",
    "yok bunu sil",
]

# v1.2 silme sınırı: cümle silme yalnız açık vazgeçme işaretiyle yapılır ("yok" olmadan)
VAZGECME_ISARETLERI_V12 = [
    "vazgeçtim",
    "boş ver",
    "unut onu",
    "bunu sil",
    "neyse onu geç",
]

YENIDEN_BASLAMA_ISARETLERI = [
    "dur baştan alayım",
    "baştan söyleyeyim",
    "şöyle diyeyim",
    "yok şöyle",
]

CUMLE_ARASI_ISARETLER = [
    "pardon",
    "hayır",
    "yok dur",
    "yanlış söyledim",
    "ay pardon",
    "pardon pardon",
    "hayır hayır",
    "bekle",
    "aslında hayır",
]

YENI_DUZELTME_TURLERI = {
    "duzeltme_zincir",
    "sayi_duzeltme",
    "obek_vazgecme",
    "yeniden_baslama",
    "cumle_arasi_duzeltme",
}

KENDINI_DUZELTME_TURLERI = {"kendini_duzeltme", "secenek_zinciri"} | YENI_DUZELTME_TURLERI

# v1.2 koruma işlemleri (fazla silmeyi önleme)
KORUMA_TURLERI = {
    "yanki_koruma",
    "soru_koruma",
    "anlamli_isaret",
}

# v1.4 koruma işlemleri (v1.2 korumaları + vurgu_tekrari)
KORUMA_TURLERI_V14 = KORUMA_TURLERI | {"vurgu_tekrari"}

# v1.4 vazgeçme kalıpları (işaret öbekten sonra gelir)
VAZGECME_ISARETLERI_V14_ICI = [
    "diyecektim ama boş ver",
    "yok vazgeçtim",
    "neyse onu geç",
    "unut onu",
]

VAZGECME_ISARETLERI_V14_PLAN = [
    "yok vazgeçtim",
    "diyecektim ama boş ver",
    "neyse onu geç",
    "boş ver",
    "unut onu",
]

VAZGECME_ISARETLERI_V14_SON = [
    "diyecektim ama boş ver onu sil",
    "neyse bunu yazma",
    "neyse boş ver bunu yazma",
    "bunu sil",
    "son cümleyi sil",
    "onu yazma",
    "boş ver onu sil",
]

SECENEK_ZINCIRI_BAGLACLARI = [
    "yok",
    "hayır",
    "ya da",
    "ya da boş ver",
    "hatta",
    "aslında",
    "pardon",
]
_SECENEK_ZINCIRI_KESIN_BAGLACLAR = [
    "yok",
    "hayır",
    "ya da boş ver",
    "hatta",
    "aslında",
    "pardon",
]

# v1.4 vurgu tekrarı: yalnız anlatı / samimi türler ve fiil / zarf üzerinde
ANLATI_SAMIMI_TURLERI = {
    "gezi_anisi",
    "aile_anisi",
    "okul_anisi",
    "olay_anisi",
    "film_anlatimi",
    "dizi_anlatimi",
    "kitap_anlatimi",
    "oyun_anlatimi",
    "youtube_video_anlatimi",
    "gunluk",
    "fikir_anlatma",
    "sosyal_medya_gonderisi",
    "arkadas_mesaji",
    "arkadas_sohbeti",
    "aile_mesaji",
    "bulusma_plani",
    "film_sohbeti",
    "dizi_sohbeti",
    "oyun_sohbeti",
    "spor_sohbeti",
    "sesli_mesaj",
    "telefon_konusmasi",
    "komsu_mesaji",
    "whatsapp",
    "gunluk_not",
    "kisisel_not",
    "seyahat_plani",
}

VURGU_ZARFLARI = {
    "çok",
    "uzun",
    "yavaş",
    "hızlı",
    "derin",
    "iyice",
    "bayağı",
    "epey",
    "sürekli",
    "hep",
    "az",
    "fazla",
    "güzel",
    "zor",
    "kolay",
    "erken",
    "geç",
    "sessiz",
    "sakin",
    "sıcak",
    "soğuk",
    "temiz",
    "net",
}

_VURGU_ZARF_ONCESI_YASAK = {"bir", "pek", "en", "daha", "ne", "bu", "şu", "o", "çok"}

# Yalnız karşıdakine yöneltilmiş gerçek sorular (duraksama/hedge ifadeleri dahil değil)
SORU_KORUMA_GENEL_CUMLELERI = [
    "Sence ne olur?",
    "Sen ne düşünüyorsun?",
    "Ne yapayım şimdi?",
    "Bunu kime sorayım?",
    "Hangisini seçeyim?",
    "Yarın gelir misin?",
    "Sence hangisi daha mantıklı?",
    "Şimdi ne yapalım?",
    "Böyle mi devam edelim?",
    "Başka bir yolu var mı?",
    "Buna ne diyorsun?",
    "Sence yetişir mi?",
    "Bunu kim kontrol edecek?",
    "Ne zaman netleşir bu?",
    "O kısım nasıl olacak?",
    "Sence bir sorun çıkar mı?",
    "Nasıl yapalım dersin?",
    "Böyle kalsın mı?",
    "Bundan sonra ne yapacağız?",
    "Sence uygun mu?",
]

# Mesajın yalnızca SONUNDA tek başına duran gerçek sorular (cümle ortasında geçerse dolgu sayılır)
SORU_KORUMA_SONU_CUMLELERI = [
    "Ne diyeyim?",
    "Ne cevap vereyim?",
]

SORU_KORUMA_CUMLELERI = SORU_KORUMA_GENEL_CUMLELERI + SORU_KORUMA_SONU_CUMLELERI
_SORU_KORUMA_SONU_SET = set(SORU_KORUMA_SONU_CUMLELERI)

ANLAMLI_ISARET_KELIMELERI = [
    "yok",
    "değil",
    "hayır",
    "pardon",
    "dur",
    "bekle",
    "aslında",
]

ANLAMLI_ISARET_CUMLELERI: dict[str, list[str]] = {
    "yok": [
        "Bende o kitap yok.",
        "Elimde başka bir örnek yok.",
        "Şu an için ekstra bir masraf yok.",
        "Bunun dışında bir eksiğimiz yok.",
        "Orada beklemeye hiç gerek yok.",
        "Listede onun adı yok.",
    ],
    "değil": [
        "Bu o kadar kolay değil.",
        "Sorun yalnız hız değil, düzen de önemli.",
        "Bence bu yanlış bir karar değil.",
        "Henüz her şey bitmiş değil.",
        "O kısım o kadar kritik değil.",
        "Fiyatı düşündüğümüz kadar yüksek değil.",
    ],
    "hayır": [
        "Hayır, gelmiyorum dedi.",
        "Ona sordum ama hayır cevabını aldım.",
        "Bunu kabul edip etmeyeceğini sorduk, hayır dedi.",
        "Hayır demek bazen en doğrusu oluyor.",
        "Karşı taraf hayır derse başka bir plan yaparız.",
    ],
    "pardon": [
        "Pardon diyip geçti.",
        "Kapıda çarpışınca hemen pardon dedi.",
        "Bir an sözünü kestim, pardon dedim.",
        "Geç kaldığı için pardon diyerek içeri girdi.",
        "Yanlış masaya oturunca pardon diyip kalktı.",
    ],
    "dur": [
        "Bir dakika dur, şunu da not alayım.",
        "Kapıda biraz dur, ben hemen geliyorum.",
        "Orada dur dedi ama kimse dinlemedi.",
        "Hemen çıkma, iki dakika dur da konuşalım.",
        "Şurada biraz dur, dosyayı bulup getireyim.",
    ],
    "bekle": [
        "Biraz bekle, geliyorum.",
        "Acele etme, sonucu bekle derim.",
        "Haber gelene kadar biraz daha bekle.",
        "Önce onayı bekle, sonra paylaşırız.",
        "İki dakika bekle, ben de hazırlanıp çıkıyorum.",
    ],
    "aslında": [
        "Aslında fena değildi.",
        "Aslında bu yöntem daha pratik görünüyor.",
        "Başta zor sandık ama aslında gayet kolaymış.",
        "Aslında planladığımız gibi ilerliyor.",
        "Dışarıdan karışık duruyor ama aslında çok basit.",
    ],
}

_YANKI_BAS_ATILACAK = {
    "ama",
    "fakat",
    "lakin",
    "ancak",
    "çünkü",
    "ve",
    "veya",
    "eğer",
    "şayet",
    "zaten",
    "şimdi",
    "hâlâ",
    "hala",
    "ayrıca",
    "sonra",
    "böylece",
    "özellikle",
    "kanka",
    "abi",
    "abla",
    "hocam",
    "merhaba",
    "arkadaşlar",
    "yani",
    "işte",
    "neyse",
}

_YANKI_KONU_ISIMLERI = [
    "toplantı",
    "görüşme",
    "sunum",
    "rapor",
    "dosya",
    "klasör",
    "belge",
    "tablo",
    "not",
    "proje",
    "ders",
    "sınav",
    "ödev",
    "mesaj",
    "mail",
    "yorum",
    "model",
    "sistem",
    "servis",
    "sunucu",
    "uygulama",
    "panel",
    "eklenti",
    "kod",
    "test",
    "hata",
    "sürüm",
    "ayar",
    "çıktı",
    "girdi",
    "veri",
    "liste",
    "metin",
    "örnek",
    "etiket",
    "küme",
    "sayfa",
    "satır",
    "sütun",
    "başlık",
    "paragraf",
    "özet",
    "bölüm",
    "arayüz",
    "buton",
    "menü",
    "filtre",
    "grafik",
    "sekme",
    "ekran",
    "rota",
    "konum",
    "adres",
    "harita",
    "plan",
    "bütçe",
    "fiyat",
    "fatura",
    "ödeme",
    "sipariş",
    "kargo",
    "sınır",
    "süre",
    "zaman",
    "takvim",
    "kaynak",
    "hesap",
    "rehber",
    "taslak",
    "film",
    "dizi",
    "kitap",
    "doküman",
    "sorun",
    "karar",
    "değişiklik",
]

_YANKI_YASAK_ISARETLER = (
    VAZGECME_ISARETLERI
    + VAZGECME_ISARETLERI_V12
    + YENIDEN_BASLAMA_ISARETLERI
    + [
        "yok yok",
        "yanlış dedim",
        "ay yanlış dedim",
        "yanlış söyledim",
        "demek istediğim",
        "değil pardon",
        "yok dur",
        "pardon pardon",
        "hayır hayır",
        "ay pardon",
        "aslında hayır",
    ]
)

_YANKI_SORU_SOZCUKLERI = {
    "ne",
    "nasıl",
    "neden",
    "niye",
    "nerede",
    "nereden",
    "nereye",
    "hangi",
    "kaç",
    "kim",
    "kime",
    "kimi",
}

# Türkçede anlamlı ikileme oluşturan sözcükler — tek kelime tekrarından hariç tutulur
IKILEME_KELIMELERI = {
    "adım",
    "ara",
    "ayrı",
    "az",
    "bazen",
    "bir",
    "bol",
    "büyük",
    "çeşit",
    "çok",
    "doğru",
    "eski",
    "farklı",
    "güzel",
    "hemen",
    "hızlı",
    "iyi",
    "kısa",
    "kolay",
    "kötü",
    "küçük",
    "parça",
    "renk",
    "sıcak",
    "sık",
    "soğuk",
    "tek",
    "uzak",
    "uzun",
    "yakın",
    "yanlış",
    "yavaş",
    "yeni",
    "zaman",
    "zor",
}

# "şey" ve "işte" dolgusunun anlamlı sözcüklerle karışmaması için komşu yasakları
_SEY_ONCESI_YASAK = {"bu", "şu", "o", "bir", "her", "hiçbir", "aynı", "başka", "kimi", "hangi", "ne", "çok", "az"}
_ISTE_ONCESI_YASAK = {"bu", "şu", "her", "o", "aynı", "yeni", "eski", "ilk", "son"}
_BOLUNMEZ_IKILILER = {
    ("bir", "şey"),
    ("her", "şey"),
    ("hiçbir", "şey"),
    ("ya", "da"),
    ("bir", "de"),
    ("ne", "bileyim"),
    ("öyle", "yani"),
    ("yok", "yok"),
    ("yanlış", "dedim"),
}
_DOLGU_KELIMELERI = {
    p for d in (DOLGULAR_BASI + DOLGULAR_ICI + DOLGULAR_SONU) for p in d.split()
}
_DOLGU_KELIMELERI_V12 = _DOLGU_KELIMELERI | {
    p for d in DOLGULAR_ICI_V12_EK for p in d.split()
}

# ASR'nin sık yaptığı, anlam belirsizliği yaratmayan ses/yazım hataları
ASR_SES_HATALARI: list[tuple[str, list[str]]] = [
    ("her şey", ["herşey"]),
    ("bir şey", ["birşey", "bişey"]),
    ("hiçbir", ["hiç bir"]),
    ("herkes", ["herkez"]),
    ("yalnız", ["yanlız"]),
    ("yanlış", ["yalnış"]),
    ("biraz", ["bir az"]),
    ("birkaç", ["bir kaç"]),
    ("birçok", ["bir çok"]),
    ("herhâlde", ["heralde"]),
    ("herhalde", ["heralde"]),
    ("değil", ["deyil"]),
    ("çünkü", ["çünki"]),
    ("maalesef", ["malesef"]),
    ("orijinal", ["orjinal"]),
    ("sürpriz", ["süpriz"]),
    ("doküman", ["döküman"]),
    ("şarj", ["şarz"]),
    ("profesyonel", ["profosyonel"]),
    ("stajyer", ["stajer"]),
    ("dakika", ["dakka"]),
    ("bilgisayar", ["bilgisiyar"]),
    ("teşekkür", ["teşekür"]),
    ("makine", ["makina"]),
    ("bayağı", ["baya"]),
    ("pek çok", ["pekçok"]),
]

# Kendini düzeltme için eş tür grupları
GUNLER = ["pazartesi", "salı", "çarşamba", "perşembe", "cuma", "cumartesi", "pazar"]
AYLAR = [
    "ocak",
    "şubat",
    "mart",
    "nisan",
    "mayıs",
    "haziran",
    "temmuz",
    "ağustos",
    "eylül",
    "ekim",
    "kasım",
    "aralık",
]

ZAMAN_GRUPLARI = [
    ["dün", "bugün", "yarın"],
    ["sabah", "öğlen", "akşam", "gece"],
    ["dakika", "saat", "gün", "hafta", "ay", "yıl"],
    ["önce", "sonra"],
    ["erken", "geç"],
]

SAYI_GRUPLARI = [
    ["iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"],
    ["on", "on beş", "yirmi", "otuz", "kırk", "elli", "altmış"],
    ["yüz", "iki yüz", "üç yüz", "beş yüz"],
    ["ilk", "ikinci", "üçüncü", "son"],
]

SIFAT_GRUPLARI = [
    ["büyük", "küçük", "orta"],
    ["uzun", "kısa"],
    ["hızlı", "yavaş"],
    ["ucuz", "pahalı"],
    ["kolay", "zor"],
    ["yeni", "eski"],
    ["sıcak", "soğuk"],
    ["yakın", "uzak"],
    ["kırmızı", "mavi", "yeşil", "siyah", "beyaz", "sarı"],
    ["sağ", "sol"],
    ["üst", "alt"],
    ["açık", "kapalı"],
    ["doğru", "yanlış"],
    ["iyi", "kötü"],
    ["fazla", "az"],
]

ISIM_GRUPLARI = [
    ["ev", "ofis", "okul", "kafe", "market", "hastane", "kütüphane", "park"],
    ["oda", "mutfak", "salon", "balkon", "bahçe"],
    ["telefon", "bilgisayar", "tablet", "ekran", "klavye", "kulaklık"],
    ["dosya", "klasör", "belge", "rapor", "sunum", "tablo", "not"],
    ["mesaj", "mail", "yorum", "bildirim", "çağrı"],
    ["toplantı", "görüşme", "ders", "sınav", "ödev", "proje"],
    ["kahve", "çay", "su", "meyve suyu"],
    ["otobüs", "metro", "tramvay", "taksi", "araba", "tren", "uçak"],
    ["arkadaş", "kardeş", "abla", "abi", "hoca", "müdür", "müşteri", "komşu"],
    ["kitap", "defter", "kalem", "çanta", "masa", "sandalye"],
    ["model", "sistem", "servis", "sunucu", "uygulama", "panel", "eklenti"],
    ["kod", "test", "hata", "sürüm", "ayar", "çıktı", "girdi"],
    ["veri", "liste", "metin", "örnek", "etiket", "küme"],
]

# Fiil kök grupları (yalnız kurallı çekimle uyumlu kökler)
FIIL_GRUPLARI = [
    ["yaz", "oku", "gönder", "söyle", "anlat", "konuş", "sor", "dinle"],
    ["git", "gel", "çık", "gir", "dön", "geç", "kal"],
    ["aç", "kapat", "başlat", "bitir", "durdur"],
    ["kur", "sil", "ekle", "değiştir", "güncelle", "kaydet", "indir", "yükle", "dene"],
    ["hazırla", "düzelt", "incele", "seç", "düzenle", "temizle", "topla"],
    ["al", "ver", "bırak", "taşı", "bul", "tut"],
    ["bak", "gör", "izle", "çalış", "öğren", "anla", "unut", "hatırla"],
    ["yap", "çöz", "ölç", "say", "çiz", "böl"],
]

YEDEK_TERIMLER: dict[str, list[dict[str, str]]] = {
    "urun": [
        {"terim": "Cursor", "okunus": "körsır"},
        {"terim": "Notion", "okunus": "noşın"},
        {"terim": "Figma", "okunus": "figma"},
        {"terim": "Slack", "okunus": "slek"},
        {"terim": "Trello", "okunus": "tırlo"},
        {"terim": "Discord", "okunus": "diskord"},
    ],
    "marka": [
        {"terim": "Samsung", "okunus": "samsung"},
        {"terim": "Sony", "okunus": "soni"},
        {"terim": "Nike", "okunus": "nayk"},
        {"terim": "Apple", "okunus": "epıl"},
        {"terim": "Bosch", "okunus": "boş"},
    ],
    "kisi": [
        {"terim": "Kerem", "okunus": "kerem"},
        {"terim": "Zeynep", "okunus": "zeynep"},
        {"terim": "Mert", "okunus": "mert"},
        {"terim": "Elif", "okunus": "elif"},
        {"terim": "Burak", "okunus": "burak"},
    ],
    "yer": [
        {"terim": "Ankara", "okunus": "ankara"},
        {"terim": "İzmir", "okunus": "izmir"},
        {"terim": "Berlin", "okunus": "berlin"},
        {"terim": "Londra", "okunus": "londra"},
        {"terim": "Kadıköy", "okunus": "kadıköy"},
    ],
    "kurum": [
        {"terim": "ODTÜ", "okunus": "ot tü"},
        {"terim": "TÜBİTAK", "okunus": "tübitak"},
        {"terim": "İTÜ", "okunus": "i tü"},
        {"terim": "CERN", "okunus": "sörn"},
    ],
    "kavram": [
        {"terim": "deploy", "okunus": "diploy"},
        {"terim": "commit", "okunus": "komit"},
        {"terim": "token", "okunus": "tokın"},
        {"terim": "prompt", "okunus": "promt"},
        {"terim": "backend", "okunus": "bekend"},
    ],
}

TUR_ACIKLAMALARI = {
    "urun": "ürün adı",
    "marka": "marka adı",
    "kisi": "kişi adı",
    "yer": "yer adı",
    "kurum": "kurum adı",
    "kavram": "teknik terim",
}


# --- Sayı okunuşu (ekli sayılarda kendini düzeltme için) ---

_BIRLER = {
    0: "sıfır",
    1: "bir",
    2: "iki",
    3: "üç",
    4: "dört",
    5: "beş",
    6: "altı",
    7: "yedi",
    8: "sekiz",
    9: "dokuz",
}
_ONLAR = {
    1: "on",
    2: "yirmi",
    3: "otuz",
    4: "kırk",
    5: "elli",
    6: "altmış",
    7: "yetmiş",
    8: "seksen",
    9: "doksan",
}


def _sayi_okunus(sayi: int) -> str:
    if sayi == 0:
        return "sıfır"
    if sayi % 1_000_000_000 == 0 and sayi >= 1_000_000_000:
        return "milyar"
    if sayi % 1_000_000 == 0 and sayi >= 1_000_000:
        return "milyon"
    if sayi % 1000 == 0 and sayi >= 1000:
        return "bin"
    if sayi % 100 == 0 and sayi >= 100:
        return "yüz"
    son_iki = sayi % 100
    if son_iki % 10 == 0:
        return _ONLAR[son_iki // 10]
    return _BIRLER[son_iki % 10]


# --- v1.1: Türkçe yazılı sayı çözümleyici/üretici ve anlamlı "şey" koruması ---

_SAYI_BIRLER_SOZLUK = {v: k for k, v in _BIRLER.items()}
_SAYI_ONLAR_SOZLUK = {v: k * 10 for k, v in _ONLAR.items()}
_SAYI_KELIMELERI = set(_SAYI_BIRLER_SOZLUK) | set(_SAYI_ONLAR_SOZLUK) | {"yüz", "bin", "milyon", "milyar"}
_SAYI_OLCEK_KELIMELERI = {"yüz", "bin", "milyon", "milyar"}
_BIR_BIRIMLERI = {
    "saat", "dakika", "saniye", "gün", "hafta", "ay", "yıl", "sene",
    "kilo", "kilogram", "gram", "miligram", "ton",
    "litre", "mililitre", "metre", "santimetre", "santim", "milimetre", "kilometre", "metrekare",
    "lira", "tl", "dolar", "euro", "avro", "sterlin", "kuruş",
    "kişi", "tane", "adet", "kez", "sefer", "defa", "kere", "buçuk", "porsiyon",
    "bardak", "fincan", "tabak", "dilim", "kaşık", "şişe", "kutu", "paket", "çift", "düzine",
    "derece", "puan",
    "kişilik", "liralık", "dakikalık", "saatlik", "günlük", "haftalık", "aylık", "yıllık",
    # Yaygın hâl ekli ölçü/sayılabilir birimler
    "saatte", "saatten", "saate", "dakikada", "dakikadan", "dakikaya",
    "günde", "günden", "güne", "haftada", "haftadan", "haftaya",
    "ayda", "aydan", "yılda", "yıldan", "senede", "seneden",
    "liraya", "lirada", "liradan", "kiloya", "kiloda", "kilodan",
    "grama", "gramda", "litreye", "litrede", "metreye", "metrede",
    "kişiye", "kişide", "kişiden", "porsiyona",
}
_SAYI_BIRIMLERI = _BIR_BIRIMLERI | {
    "sayfa", "satır", "kat", "parça", "örnek", "kelime", "soru", "madde",
}
_BIR_ONCESI_YASAK = {"her", "hiç", "bir"}
_SAAT_YAKLASIK_CIFTLER = {(5, 10), (10, 15), (10, 20), (15, 20), (20, 25), (20, 30)}

_SEY_AILESI_RE = re.compile(
    r"^şey(?:i|e|de|den|in|le|ler(?:i|e|de|den|in|le|im|imiz|in|iniz)?|"
    r"im|in|imiz|iniz|dir|miş|di|se|si|sine|sini|sinde|sinden|sinin|siyle)?$"
)


def _sey_ailesi_mi(kelime: str) -> bool:
    """Anlam taşıyan 'şey' veya ekli biçimlerini ('şeyde', 'şeyle', 'şeyi', ...) tanır."""
    return bool(_SEY_AILESI_RE.match(tr_lower(kelime)))


def _sey_korunan_araliklar(metin: str) -> list[tuple[int, int]]:
    """Temiz metindeki anlamlı 'şey' ve '<belirteç> şey(+ek)' öbeklerinin aralıklarını döndürür."""
    araliklar: list[tuple[int, int]] = []
    kelimeler = list(re.finditer(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", metin))
    for i, m in enumerate(kelimeler):
        if _sey_ailesi_mi(m.group(0)):
            bas = m.start()
            bit = m.end()
            if i > 0 and tr_lower(kelimeler[i - 1].group(0)) in _SEY_ONCESI_YASAK:
                bas = kelimeler[i - 1].start()
            araliklar.append((bas, bit))
    return araliklar


# --- v1.2: Koruma işlemleri (yanki_koruma, soru_koruma, anlamli_isaret) ve cümle bölücü ---

_CUMLE_SONU_RE = re.compile(r"(?:(?<!\d)\.(?!\d)|[?!])+(?=\s|$)|\n+")
_ANLAMLI_ISARET_SET = set(ANLAMLI_ISARET_KELIMELERI)
_YANKI_ORPHAN_BAS = {
    "ve",
    "ya",
    "da",
    "de",
    "ki",
    "ile",
    "için",
    "gibi",
    "kadar",
    "göre",
    "diye",
    "mi",
    "mı",
    "mu",
    "mü",
    "ama",
    "fakat",
    "çünkü",
    "ancak",
    "veya",
    "yok",
    "hayır",
    "pardon",
    "dur",
    "bekle",
    "aslında",
}
_YANKI_CEKIMLI_SON_RE = re.compile(
    r"(?:yor(?:um|sun|uz|sunuz|du|muş)?|d[ıiuü][mk]?|t[ıiuü][mk]?|"
    r"[ae]c[ae](?:ğ[ıi][mz]|k)|m[ıiuü]ş(?:[ıiuü][mz])?|"
    r"m[ae]z|m[ae]y[ae]l[ıi]m|m[ae]y[ıi]n|m[ae]d[ıiuü][mk]?|[ae]l[ıi]m|[ae]y[ıi]m|"
    r"var|lazım|gerek|önemli|iyi|zor|kolay|güzel|temiz|net|doğru|yanlış|mümkün|yeterli|eksik|hazır)$"
)
_YANKI_HABER_SON_RE = re.compile(
    r"(?:yor(?:um|sun|uz|sunuz|du|muş)?|d[ıiuü][mk]?|t[ıiuü][mk]?|"
    r"[ae]c[ae](?:ğ[ıi][mz]|k)|m[ıiuü]ş(?:[ıiuü][mz])?|"
    r"var|lazım|gerek|önemli|iyi|zor|kolay|güzel|temiz|net|doğru|yanlış|mümkün|yeterli|eksik|hazır)$"
)


def _cumlelere_bol(metin: str) -> list[tuple[int, int, str]]:
    """Ondalık ve binlik sayıları bölmeden cümleleri (bas, bit, metin) olarak döndürür."""
    cumleler: list[tuple[int, int, str]] = []
    son = 0
    for m in _CUMLE_SONU_RE.finditer(metin):
        parca = metin[son : m.end()]
        sol_bos = len(parca) - len(parca.lstrip())
        sag_bos = len(parca) - len(parca.rstrip())
        bas = son + sol_bos
        bit = m.end() - sag_bos
        if bas < bit:
            cumleler.append((bas, bit, metin[bas:bit]))
        son = m.end()
    if son < len(metin):
        parca = metin[son:]
        sol_bos = len(parca) - len(parca.lstrip())
        sag_bos = len(parca) - len(parca.rstrip())
        bas = son + sol_bos
        bit = len(metin) - sag_bos
        if bas < bit:
            cumleler.append((bas, bit, metin[bas:bit]))
    return cumleler


def _cumle_sonrasina_ekle(metin: str, cumle_bit: int, ek_cumle: str) -> str:
    """Verilen cümle bitiş konumunun arkasına ek cümleyi temiz boşlukla yerleştirir."""
    onceki = metin[:cumle_bit]
    sonraki = metin[cumle_bit:]
    nokt_ek = "" if (onceki and onceki[-1] in ".?!") else "."
    if sonraki and not sonraki[0].isspace():
        return f"{onceki}{nokt_ek} {ek_cumle} {sonraki}"
    return f"{onceki}{nokt_ek} {ek_cumle}{sonraki}"


def _anlamli_isaret_araliklari(
    metin: str,
    haric_araliklar: Sequence[tuple[int, int]] | None = None,
) -> list[tuple[int, int]]:
    """Metindeki anlam taşıyan 'yok/değil/hayır/pardon/dur/bekle/aslında' sözcük aralıklarını döndürür."""
    haric = haric_araliklar or ()
    araliklar: list[tuple[int, int]] = []
    for m in re.finditer(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", metin):
        if tr_lower(m.group(0)) in _ANLAMLI_ISARET_SET:
            if not _aralik_cakisir_mi(m.start(), m.end(), haric):
                araliklar.append((m.start(), m.end()))
    return araliklar


def _terim_icerir_mi(parca: str, kullanilan_terimler: Sequence[dict[str, Any]]) -> bool:
    """Verilen parçanın slotla doldurulmuş terimlerden birini içerip içermediğini kontrol eder."""
    parca_k = tr_lower(parca)
    for t in kullanilan_terimler:
        for aday in (*_terim_yuzeyleri(t), t.get("terim")):
            if not aday:
                continue
            ak = tr_lower(aday)
            if re.search(rf"(?<!\w){re.escape(ak)}(?!\w)", parca_k):
                return True
    return False


def _yanki_isaret_icerir_mi(parca: str) -> bool:
    """Yankı cümlesinde vazgeçme veya yeniden başlama işareti geçmemesini sağlar."""
    pk = tr_lower(parca)
    for isr in _YANKI_YASAK_ISARETLER:
        if re.search(rf"(?<!\w){re.escape(isr)}(?!\w)", pk):
            return True
    return False


def _yanki_ilk_harf_kucult(parca: str, cumle_basindan: bool) -> str:
    """Cümle başından alınan parça özel ad değilse ilk harfini küçültür."""
    if not parca or not cumle_basindan:
        return parca
    ilk_kel = parca.split()[0]
    if "'" in ilk_kel or _camel_veya_kisaltma_mi(ilk_kel):
        return parca
    return _tr_uncapitalize_first(parca)


def _yanki_adaylari_uret(
    kaynak_cumle: str,
    temiz_kucuk: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    rng: random.Random,
) -> list[tuple[str, str]]:
    """Verilen kaynak cümleden (alt_tur, yanki_cumlesi) adayları üretir; işaret içermez."""
    adaylar: list[tuple[str, str]] = []
    s = kaynak_cumle.strip()
    if not s:
        return adaylar
    son_nokt = s[-1] if s[-1] in ".?!" else ""
    s_govde = s[:-1].strip() if son_nokt else s

    def _ekle(alt_tur: str, cumle: str) -> None:
        c = _bosluk_duzenle(cumle)
        if not c or _terim_icerir_mi(c, kullanilan_terimler) or _yanki_isaret_icerir_mi(c):
            return
        if tr_lower(c) in temiz_kucuk:
            return
        adaylar.append((alt_tur, c))

    # 1) Soru / 'mı-mi-mu-mü' öbeği yankısı ("Ama bunun bir sınırı var mı bilmiyorum." -> "Sınırı var mı acaba?")
    mi_re = re.compile(
        r"(?<!\w)(m[ıiuü](?:y[ıiuü]m|s[ıiuü]n|y[ıiuü]z|s[ıiuü]n[ıiuü]z|d[ıiuü]r)?)(?!\w)",
        flags=re.IGNORECASE,
    )
    for m in mi_re.finditer(s_govde):
        on_metin = s_govde[: m.end()]
        # Son virgül/noktalı virgülden sonrasını al
        parca_ham = re.split(r"[,;:]", on_metin)[-1].strip()
        sozler = parca_ham.split()
        cumle_basindan = on_metin.strip() == parca_ham
        while sozler and tr_lower(sozler[0].strip(",;:")) in _YANKI_BAS_ATILACAK:
            sozler.pop(0)
            cumle_basindan = False
        if len(sozler) > 5:
            sozler = sozler[-4:]
            cumle_basindan = False
        while len(sozler) > 2 and tr_lower(sozler[0].strip(",;:")) in _YANKI_ORPHAN_BAS:
            sozler.pop(0)
            cumle_basindan = False
        if 2 <= len(sozler) <= 5:
            # İsteğe bağlı olarak daha kısa 2-3 kelimelik odak sorusu da üret
            secenekler = [sozler]
            if len(sozler) >= 4 and tr_lower(sozler[-3].strip(",;:")) not in _YANKI_ORPHAN_BAS:
                secenekler.append(sozler[-3:])
            for slc in secenekler:
                q_raw = " ".join(slc).strip(",;:")
                q_low = _yanki_ilk_harf_kucult(q_raw, cumle_basindan and slc is sozler)
                q_cap = tr_capitalize(q_low)
                if not _terim_icerir_mi(q_raw, kullanilan_terimler):
                    sablon = rng.choice(
                        [
                            f"{q_cap} acaba?",
                            f"{q_cap} gerçekten?",
                            f"Peki {q_low}?",
                            f"Hakikaten {q_low}?",
                            f"{q_cap}, emin olamadım.",
                            f"Onu merak ediyorum, {q_low}?",
                        ]
                    )
                    _ekle("soru_yanki", sablon)

    # 1b) Soru cümlesi (wh-sorusu: "sence nereden bakayım?", "Bu arayüz saatleri nereden alıyor?")
    if son_nokt == "?" and not adaylar:
        for klauz in re.split(r"[,;]", s_govde):
            sozler = klauz.strip().split()
            wh_idx = next(
                (i for i, w in enumerate(sozler) if tr_lower(w) in _YANKI_SORU_SOZCUKLERI),
                None,
            )
            if wh_idx is None:
                continue
            bas_i = wh_idx - 1 if (wh_idx > 0 and tr_lower(sozler[wh_idx - 1]) == "sence") else wh_idx
            slc = sozler[bas_i:]
            if 2 <= len(slc) <= 6:
                q_raw = " ".join(slc).strip(",;:")
                q_low = _yanki_ilk_harf_kucult(q_raw, bas_i == 0 and klauz.strip() == s_govde[: len(klauz.strip())])
                q_cap = tr_capitalize(q_low)
                if not _terim_icerir_mi(q_raw, kullanilan_terimler):
                    sablon = rng.choice(
                        [
                            f"{q_cap} acaba?",
                            f"Peki {q_low}?",
                            f"Gerçekten {q_low}?",
                            f"Onu düşünüyorum, {q_low}?",
                        ]
                    )
                    _ekle("soru_yanki", sablon)

    # 2) Kısa cümlecik / yüklem öbeği yankısı
    bolumler = re.split(r"[,;]|\s+(?:çünkü|ama|fakat|ancak)\s+", s_govde, flags=re.IGNORECASE)
    for b_idx, bolum in enumerate(bolumler):
        parca = bolum.strip()
        if not parca:
            continue
        sozler = parca.split()
        cumle_basindan = b_idx == 0 and s_govde.startswith(parca)
        while sozler and tr_lower(sozler[0].strip(",;:")) in _YANKI_BAS_ATILACAK:
            sozler.pop(0)
            cumle_basindan = False
        if not sozler:
            continue
        son_w = re.sub(r"[^A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]", "", tr_lower(sozler[-1]))
        if not son_w:
            continue
        if len(sozler) > 6:
            # Uzun cümlecikte son 3-4 kelimelik çekimli yüklem öbeğini al
            if _YANKI_CEKIMLI_SON_RE.search(son_w) or _fiil_tani_v11(son_w):
                kuyruk = sozler[-4:] if len(sozler) >= 5 else sozler[-3:]
                while len(kuyruk) > 2 and tr_lower(kuyruk[0].strip(",;:")) in _YANKI_ORPHAN_BAS:
                    kuyruk.pop(0)
                sozler = kuyruk
                cumle_basindan = False
            else:
                continue
        if not (2 <= len(sozler) <= 6):
            continue
        if tr_lower(sozler[0].strip(",;:")) in _YANKI_ORPHAN_BAS:
            continue
        if not (_YANKI_CEKIMLI_SON_RE.search(son_w) or _fiil_tani_v11(son_w)):
            continue
        if any(tr_lower(w.strip(",;:")) in _ANLAMLI_ISARET_SET for w in sozler):
            continue
        p_raw = " ".join(sozler).strip(",;:")
        if _terim_icerir_mi(p_raw, kullanilan_terimler):
            continue
        p_low = _yanki_ilk_harf_kucult(p_raw, cumle_basindan)
        p_cap = tr_capitalize(p_low)
        sablonlar = [
            f"Dediğim gibi, {p_low}.",
            f"{p_cap}, orası önemli.",
            f"{p_cap}, bunu unutmayalım.",
            f"{p_cap}, oraya dikkat edelim.",
            f"Özellikle söylüyorum, {p_low}.",
        ]
        if _YANKI_HABER_SON_RE.search(son_w):
            sablonlar.extend(
                [
                    f"Gerçekten {p_low}.",
                    f"Hakikaten {p_low}.",
                    f"{p_cap}, orası kesin.",
                    f"{p_cap} sonuçta.",
                ]
            )
        _ekle("cumlecik_yanki", rng.choice(sablonlar))

    # 3) Konu ismi yankısı (kaynak cümlede geçen temel konu sözcüğüyle kısa hatırlatma)
    terim_araliklari = _korunan_araliklar_bul(
        s, _tum_terim_yuzeyleri(kullanilan_terimler)
    )
    bulunan_kokler: list[str] = []
    for m in re.finditer(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", s):
        if _aralik_cakisir_mi(m.start(), m.end(), terim_araliklari):
            continue
        wk = tr_lower(m.group(0))
        isim = _isim_tani_v11(wk)
        if isim and isim[0] in _YANKI_KONU_ISIMLERI and isim[0] not in bulunan_kokler:
            bulunan_kokler.append(isim[0])
            continue
        for kok in _YANKI_KONU_ISIMLERI:
            if kok in bulunan_kokler:
                continue
            if wk == kok or (len(kok) >= 4 and wk.startswith(kok) and len(wk) <= len(kok) + 6):
                bulunan_kokler.append(kok)
                break
    for kok in bulunan_kokler:
        ek_e = ek_ekle(kok, kok, "e", kesme=False, yumusat=True)
        ek_i = ek_ekle(kok, kok, "i", kesme=False, yumusat=True)
        sablon = rng.choice(
            [
                f"{tr_capitalize(kok)} konusu önemli, orayı atlamayalım.",
                f"Peki {kok} tarafında durum ne olacak?",
                f"Dediğim gibi, {ek_e} tekrar göz atmak lazım.",
                f"Bir de {kok} meselesi var, ona dikkat edelim.",
                f"{tr_capitalize(ek_i)} iyice netleştirmek iyi olur.",
                f"O {kok} kısmını ayrıca konuşuruz.",
            ]
        )
        _ekle("konu_yanki", sablon)

    return adaylar


def _yanki_koruma_uygula(
    temiz: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    rng: random.Random,
    korunan_metinler: Sequence[str] = (),
) -> tuple[str, dict[str, Any] | None]:
    """Önceki bir cümlenin fikrini 1–3 cümle sonra işaretsiz yineleyen doğal cümle ekler."""
    cumleler = _cumlelere_bol(temiz)
    if len(cumleler) < 2:
        return temiz, None

    temiz_kucuk = tr_lower(temiz)
    korunan_set = {tr_lower(k) for k in korunan_metinler}

    # Aday (kaynak_idx, aradaki_cumle_sayisi, alt_tur, yanki_cumlesi)
    son_sinir = len(cumleler) - 1 if cumleler[-1][2] in _SORU_KORUMA_SONU_SET else len(cumleler)
    secenekler: list[tuple[int, int, str, str]] = []
    for i in range(son_sinir - 1):
        _, _, kaynak_cumle = cumleler[i]
        if tr_lower(kaynak_cumle) in korunan_set:
            continue
        uygun_bosluklar = [g for g in (1, 2, 3) if i + g < son_sinir]
        if not uygun_bosluklar:
            continue
        yanki_adaylari = _yanki_adaylari_uret(kaynak_cumle, temiz_kucuk, kullanilan_terimler, rng)
        if not yanki_adaylari:
            continue
        # Soru yankısı varsa öne al, yoksa rastgele seç
        soru_aday = [a for a in yanki_adaylari if a[0] == "soru_yanki"]
        alt_tur, ek_cumle = rng.choice(soru_aday if (soru_aday and rng.random() < 0.75) else yanki_adaylari)
        g = rng.choice(uygun_bosluklar)
        secenekler.append((i, g, alt_tur, ek_cumle))

    if not secenekler:
        return temiz, None

    kaynak_idx, aradaki, alt_tur, ek_cumle = rng.choice(secenekler)
    hedef_idx = kaynak_idx + aradaki
    _, hedef_bit, _ = cumleler[hedef_idx]
    yeni_temiz = _cumle_sonrasina_ekle(temiz, hedef_bit, ek_cumle)
    return yeni_temiz, {
        "tur": "yanki_koruma",
        "alt_tur": alt_tur,
        "kaynak_cumle": cumleler[kaynak_idx][2],
        "aradaki_cumle_sayisi": aradaki,
        "eklenen": ek_cumle,
    }


def _soru_koruma_uygula(
    temiz: str,
    rng: random.Random,
) -> tuple[str, dict[str, Any] | None]:
    """Paragrafa hem hamda hem hedefte soru işaretiyle kalacak gerçek bir soru cümlesi ekler."""
    cumleler = _cumlelere_bol(temiz)
    if not cumleler:
        return temiz, None

    temiz_kucuk = tr_lower(temiz)
    aday_sorular = [s for s in SORU_KORUMA_CUMLELERI if tr_lower(s) not in temiz_kucuk]
    if not aday_sorular:
        return temiz, None

    secilen_soru = rng.choice(aday_sorular)
    if secilen_soru in _SORU_KORUMA_SONU_SET:
        hedef_idx = len(cumleler) - 1
    else:
        hedef_idx = rng.randrange(len(cumleler))
    _, hedef_bit, _ = cumleler[hedef_idx]
    yeni_temiz = _cumle_sonrasina_ekle(temiz, hedef_bit, secilen_soru)
    return yeni_temiz, {
        "tur": "soru_koruma",
        "eklenen": secilen_soru,
        "konum": "son" if hedef_idx == len(cumleler) - 1 else "orta",
    }


def _anlamli_isaret_uygula(
    temiz: str,
    rng: random.Random,
    ayar: dict[str, Any],
    korunan_metinler: Sequence[str] = (),
) -> tuple[str, dict[str, Any] | None]:
    """'yok/değil/hayır/pardon/dur/bekle/aslında' sözcüklerinin anlam taşıdığı cümle ekler veya korur."""
    cumleler = _cumlelere_bol(temiz)
    if not cumleler:
        return temiz, None

    temiz_kucuk = tr_lower(temiz)
    korunan_set = {tr_lower(k) for k in korunan_metinler}
    mod_zorla = ayar.get("anlamli_isaret_modu")
    kelime_zorla = ayar.get("anlamli_isaret_kelime")

    # Mevcut cümlelerde anlamlı işaret sözcüğü ara
    mevcut_adaylar: list[tuple[str, str]] = []
    for _, _, cumle in cumleler:
        if tr_lower(cumle) in korunan_set:
            continue
        ck = tr_lower(cumle)
        for kel in ANLAMLI_ISARET_KELIMELERI:
            if kelime_zorla and kel != kelime_zorla:
                continue
            if re.search(rf"(?<!\w){re.escape(kel)}(?!\w)", ck):
                mevcut_adaylar.append((kel, cumle))
                break

    if mod_zorla == "mevcut_koruma" or (
        mod_zorla is None and not kelime_zorla and mevcut_adaylar and rng.random() < 0.22
    ):
        if mevcut_adaylar:
            kelime, cumle = rng.choice(mevcut_adaylar)
            return temiz, {
                "tur": "anlamli_isaret",
                "mod": "mevcut_koruma",
                "isaret_kelime": kelime,
                "eklenen": cumle,
                "korunan": cumle,
            }
        if mod_zorla == "mevcut_koruma":
            return temiz, None

    # Ekleme modu: 7 sözcük arasında dengeli seçim (henüz metinde olmayanlara öncelik)
    if kelime_zorla and kelime_zorla in ANLAMLI_ISARET_CUMLELERI:
        secilen_kelime = kelime_zorla
    else:
        eksik_kelimeler = [
            k for k in ANLAMLI_ISARET_KELIMELERI
            if not re.search(rf"(?<!\w){re.escape(k)}(?!\w)", temiz_kucuk)
        ]
        havuz = eksik_kelimeler if eksik_kelimeler else ANLAMLI_ISARET_KELIMELERI
        secilen_kelime = rng.choice(havuz)

    aday_cumleler = [c for c in ANLAMLI_ISARET_CUMLELERI[secilen_kelime] if tr_lower(c) not in temiz_kucuk]
    if not aday_cumleler:
        return temiz, None

    secilen_cumle = rng.choice(aday_cumleler)
    max_idx = len(cumleler) - 1 if (len(cumleler) > 1 and cumleler[-1][2] in _SORU_KORUMA_SONU_SET) else len(cumleler)
    hedef_idx = rng.randrange(max_idx)
    _, hedef_bit, _ = cumleler[hedef_idx]
    yeni_temiz = _cumle_sonrasina_ekle(temiz, hedef_bit, secilen_cumle)
    return yeni_temiz, {
        "tur": "anlamli_isaret",
        "mod": "ekleme",
        "isaret_kelime": secilen_kelime,
        "eklenen": secilen_cumle,
    }


def _v12_koruma_uygula(
    temiz: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    rng: random.Random,
    ayar: dict[str, Any],
) -> tuple[str, list[dict[str, Any]], list[str]]:
    """v1.2 koruma katmanı: temiz paragrafa (hem hamda hem hedefte kalacak) koruma cümleleri ekler."""
    zorunlu_tur = ayar.get("koruma_turu")
    if zorunlu_tur == "yankı_koruma":
        zorunlu_tur = "yanki_koruma"

    koruma_zorla = ayar.get("koruma")
    if zorunlu_tur:
        hedef_adet = 1
    elif koruma_zorla is not None:
        if isinstance(koruma_zorla, int) and not isinstance(koruma_zorla, bool):
            hedef_adet = max(0, koruma_zorla)
        else:
            hedef_adet = 1 if koruma_zorla else 0
    else:
        # Genel örneklerin ~%20'sinde en az bir koruma (temiz %8 hariç payda %92 -> 0.225 * 0.92 ≈ %20.7)
        olasilik = float(ayar.get("koruma_olasiligi", 0.225))
        if rng.random() >= olasilik:
            return temiz, [], []
        hedef_adet = 2 if rng.random() < 0.15 else 1

    if hedef_adet <= 0:
        return temiz, [], []

    mevcut = temiz
    islemler: list[dict[str, Any]] = []
    korunan_metinler: list[str] = []
    kullanilan_turler: set[str] = set()

    def _tek_koruma(tur_adi: str) -> tuple[str, dict[str, Any] | None]:
        if tur_adi == "yanki_koruma":
            return _yanki_koruma_uygula(mevcut, kullanilan_terimler, rng, korunan_metinler)
        if tur_adi == "soru_koruma":
            return _soru_koruma_uygula(mevcut, rng)
        if tur_adi == "anlamli_isaret":
            return _anlamli_isaret_uygula(mevcut, rng, ayar, korunan_metinler)
        return mevcut, None

    if zorunlu_tur:
        yeni_temiz, kayit = _tek_koruma(zorunlu_tur)
        if kayit:
            mevcut = yeni_temiz
            islemler.append(kayit)
            if kayit.get("eklenen"):
                korunan_metinler.append(kayit["eklenen"])
        return mevcut, islemler, korunan_metinler

    sirali_turler = _agirlikli_sirala(
        [
            ("yanki_koruma", 0.34),
            ("soru_koruma", 0.33),
            ("anlamli_isaret", 0.33),
        ],
        rng,
    )
    for tur_adi in sirali_turler:
        if len(islemler) >= hedef_adet:
            break
        if tur_adi in kullanilan_turler:
            continue
        yeni_temiz, kayit = _tek_koruma(tur_adi)
        if kayit:
            mevcut = yeni_temiz
            islemler.append(kayit)
            kullanilan_turler.add(tur_adi)
            if kayit.get("eklenen"):
                korunan_metinler.append(kayit["eklenen"])

    return mevcut, islemler, korunan_metinler


_VURGU_FIIL_EK_KOKLER = [
    "ağla", "anımsa", "ara", "bağır", "bekle", "bin", "boya", "çalış", "çağır",
    "çek", "çiz", "dene", "dinle", "dinlen", "dokun", "dön", "dur", "düş", "düşün",
    "gez", "git", "gel", "gül", "hazırla", "in", "incele", "it", "izle", "kaç",
    "kal", "kalk", "kes", "konuş", "koş", "oku", "otur", "oyna", "pişir", "sar",
    "sev", "sor", "söyle", "sür", "taşı", "temizle", "tırman", "topla", "uç",
    "uğra", "uğraş", "uyu", "yat", "yaz", "yıka", "yürü", "yüz",
]
_VURGU_FIIL_SOZLUK_CACHE: set[str] | None = None


def _vurgu_fiil_mi(kelime: str) -> bool:
    """Anlatımda üçlü vurgu tekrarına uygun çekimli eylem fiilini tanır."""
    global _VURGU_FIIL_SOZLUK_CACHE
    if _VURGU_FIIL_SOZLUK_CACHE is None:
        sozluk: set[str] = set()
        cekim_kaliplari = [
            "s1s", "s2s", "s1p", "s3s",
            "g1s", "g2s", "g1p", "g2p", "g3s",
            "m1s", "m1p", "m3s",
            "r1s", "r1p", "r3s",
        ]
        kokler = set(_TUM_FIIL_KOKLERI_V11) | set(_VURGU_FIIL_EK_KOKLER)
        for kok in kokler:
            for kalip in cekim_kaliplari:
                cekim = _fiil_cekimle_v11(kok, kalip)
                sozluk.add(cekim)
                if kalip == "s3s":
                    sozluk.add(cekim + "du")
                    sozluk.add(cekim + "dum")
                    sozluk.add(cekim + "duk")
                    sozluk.add(cekim + "muş")
        _VURGU_FIIL_SOZLUK_CACHE = sozluk
    return tr_lower(kelime) in _VURGU_FIIL_SOZLUK_CACHE


def _vurgu_tekrari_uygula(
    temiz: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    rng: random.Random,
    korunan_metinler: Sequence[str] = (),
) -> tuple[str, dict[str, Any] | None]:
    """v1.4: Anlatımda fiil veya zarf üzerinde vurgulu üçlü tekrar ('w, w, w') ekler."""
    terim_araliklari = _korunan_araliklar_bul(temiz, _tum_terim_yuzeyleri(kullanilan_terimler))
    korunan_araliklar = _korunan_araliklar_bul(temiz, korunan_metinler) if korunan_metinler else []
    engeller = terim_araliklari + korunan_araliklar + _sey_korunan_araliklar(temiz)

    kelime_eslesmeleri = list(re.finditer(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", temiz))
    adaylar: list[tuple[re.Match[str], str]] = []  # (match, sozcuk_turu: "fiil"|"zarf")

    for idx, m in enumerate(kelime_eslesmeleri):
        if _aralik_cakisir_mi(m.start(), m.end(), engeller):
            continue
        w = m.group(0)
        wk = tr_lower(w)
        # Hemen komşu aynı kelime varsa (zaten tekrarlıysa) atla
        if idx > 0 and tr_lower(kelime_eslesmeleri[idx - 1].group(0)) == wk:
            continue
        if idx + 1 < len(kelime_eslesmeleri) and tr_lower(kelime_eslesmeleri[idx + 1].group(0)) == wk:
            continue
        # Kesme işaretli özel ad gövdesiyse atla
        if m.end() < len(temiz) and temiz[m.end()] == "'":
            continue

        if _vurgu_fiil_mi(w) and len(wk) >= 4:
            adaylar.append((m, "fiil"))
        elif wk in VURGU_ZARFLARI:
            onceki_k = tr_lower(kelime_eslesmeleri[idx - 1].group(0)) if idx > 0 else ""
            if onceki_k in _VURGU_ZARF_ONCESI_YASAK:
                continue
            # Zarfın hemen ardından başka bir kelime gelsin (ör. "çok güzel", "yavaş yürüdü")
            if idx + 1 < len(kelime_eslesmeleri):
                ara = temiz[m.end() : kelime_eslesmeleri[idx + 1].start()]
                if ara.strip() == "" and "\n" not in ara:
                    adaylar.append((m, "zarf"))

    if not adaylar:
        return temiz, None

    # Fiil ve zarf arasında dengeli seçim
    fiiller = [a for a in adaylar if a[1] == "fiil"]
    zarflar = [a for a in adaylar if a[1] == "zarf"]
    if fiiller and zarflar:
        secilen_grup = fiiller if rng.random() < 0.55 else zarflar
    else:
        secilen_grup = adaylar

    m, sozcuk_turu = rng.choice(secilen_grup)
    w = m.group(0)
    w_kucuk = tr_lower(w)
    if w[0].isupper() and not _camel_veya_kisaltma_mi(w):
        hedef_uc = f"{w}, {w_kucuk}, {w_kucuk}"
    else:
        hedef_uc = f"{w}, {w}, {w}"

    yeni_temiz = temiz[: m.start()] + hedef_uc + temiz[m.end() :]
    return yeni_temiz, {
        "tur": "vurgu_tekrari",
        "sozcuk_turu": sozcuk_turu,
        "kelime": w,
        "eklenen": hedef_uc,
    }


def _v14_koruma_uygula(
    temiz: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    rng: random.Random,
    ayar: dict[str, Any],
    paragraf_tur: str | None = None,
) -> tuple[str, list[dict[str, Any]], list[str]]:
    """v1.4 koruma katmanı: v1.2 korumaları + anlatı/samimi türlerde ~%3 vurgu_tekrari (toplam ~%15)."""
    zorunlu_tur = ayar.get("koruma_turu")
    if zorunlu_tur in ("vurgu_tekrari", "vurgu_tekrarı"):
        yeni_temiz, kayit = _vurgu_tekrari_uygula(temiz, kullanilan_terimler, rng)
        if kayit:
            return yeni_temiz, [kayit], [kayit["eklenen"]]
        return temiz, [], []

    if zorunlu_tur:
        return _v12_koruma_uygula(temiz, kullanilan_terimler, rng, ayar)

    koruma_zorla = ayar.get("koruma")
    if koruma_zorla is not None:
        if (isinstance(koruma_zorla, bool) and not koruma_zorla) or (
            isinstance(koruma_zorla, int) and not isinstance(koruma_zorla, bool) and koruma_zorla <= 0
        ):
            return temiz, [], []
        if paragraf_tur in ANLATI_SAMIMI_TURLERI and rng.random() < 0.25:
            yeni_temiz, kayit = _vurgu_tekrari_uygula(temiz, kullanilan_terimler, rng)
            if kayit:
                hedef_adet = koruma_zorla if isinstance(koruma_zorla, int) and not isinstance(koruma_zorla, bool) else 1
                if hedef_adet <= 1:
                    return yeni_temiz, [kayit], [kayit["eklenen"]]
                alt_ayar = dict(ayar)
                alt_ayar["koruma"] = hedef_adet - 1
                son_temiz, alt_isl, alt_kor = _v12_koruma_uygula(yeni_temiz, kullanilan_terimler, rng, alt_ayar)
                return son_temiz, [kayit] + alt_isl, [kayit["eklenen"]] + alt_kor
        return _v12_koruma_uygula(temiz, kullanilan_terimler, rng, ayar)

    anlati_samimi = paragraf_tur in ANLATI_SAMIMI_TURLERI
    if anlati_samimi:
        vurgu_p = float(ayar.get("vurgu_tekrari_olasiligi", 0.090))
        if rng.random() < vurgu_p:
            yeni_temiz, kayit = _vurgu_tekrari_uygula(temiz, kullanilan_terimler, rng)
            if kayit:
                islemler = [kayit]
                korunanlar = [kayit["eklenen"]]
                if rng.random() < 0.15:
                    alt_ayar = dict(ayar)
                    alt_ayar["koruma"] = 1
                    yeni_temiz, alt_isl, alt_kor = _v12_koruma_uygula(
                        yeni_temiz, kullanilan_terimler, rng, alt_ayar
                    )
                    islemler.extend(alt_isl)
                    korunanlar.extend(alt_kor)
                return yeni_temiz, islemler, korunanlar
        alt_ayar = dict(ayar)
        alt_ayar.setdefault("koruma_olasiligi", 0.090)
        return _v12_koruma_uygula(temiz, kullanilan_terimler, rng, alt_ayar)

    alt_ayar = dict(ayar)
    alt_ayar.setdefault("koruma_olasiligi", 0.152)
    return _v12_koruma_uygula(temiz, kullanilan_terimler, rng, alt_ayar)


def _turkce_yazi_sayi_coz(kelimeler: Sequence[str]) -> int | None:
    """Standart Türkçe yazılı sayıyı (ör. ['iki', 'bin', 'dört', 'yüz']) tamsayıya çevirir."""
    if not kelimeler:
        return None
    kucukler = [tr_lower(k) for k in kelimeler]
    if kucukler == ["sıfır"]:
        return 0
    if "sıfır" in kucukler:
        return None

    toplam = 0
    grup = 0
    has_yuz = False
    has_on = False
    has_bir = False
    son_olcek = 10**12

    for w in kucukler:
        if w in _SAYI_BIRLER_SOZLUK:
            if has_bir:
                return None
            grup += _SAYI_BIRLER_SOZLUK[w]
            has_bir = True
        elif w in _SAYI_ONLAR_SOZLUK:
            if has_on or has_bir:
                return None
            grup += _SAYI_ONLAR_SOZLUK[w]
            has_on = True
        elif w == "yüz":
            if has_yuz or has_on:
                return None
            if has_bir:
                if grup == 1:
                    return None
                grup *= 100
            else:
                grup = 100
            has_yuz = True
            has_bir = False
        elif w in ("bin", "milyon", "milyar"):
            olcek = {"bin": 1000, "milyon": 1_000_000, "milyar": 1_000_000_000}[w]
            if olcek >= son_olcek:
                return None
            if w == "bin":
                if grup == 1 and not has_yuz and not has_on:
                    return None
                carpan = grup if (has_yuz or has_on or has_bir) else 1
            else:
                if not (has_yuz or has_on or has_bir):
                    return None
                carpan = grup
            toplam += carpan * olcek
            grup = 0
            has_yuz = False
            has_on = False
            has_bir = False
            son_olcek = olcek
        else:
            return None

    return toplam + grup


def _uc_basamak_yazi(n: int) -> str:
    parcalar: list[str] = []
    yuz = n // 100
    on = (n % 100) // 10
    bir = n % 10
    if yuz == 1:
        parcalar.append("yüz")
    elif yuz > 1:
        parcalar.append(f"{_BIRLER[yuz]} yüz")
    if on > 0:
        parcalar.append(_ONLAR[on])
    if bir > 0:
        parcalar.append(_BIRLER[bir])
    return " ".join(parcalar)


def _int_to_turkce(n: int) -> str:
    """Negatif olmayan tamsayıyı standart Türkçe yazıyla döndürür (ör. 2400 -> 'iki bin dört yüz')."""
    if n < 0:
        return str(n)
    if n == 0:
        return "sıfır"
    parcalar: list[str] = []
    milyar = n // 1_000_000_000
    n %= 1_000_000_000
    milyon = n // 1_000_000
    n %= 1_000_000
    binlik = n // 1000
    kalan = n % 1000
    if milyar > 0:
        parcalar.append(f"{_uc_basamak_yazi(milyar)} milyar")
    if milyon > 0:
        parcalar.append(f"{_uc_basamak_yazi(milyon)} milyon")
    if binlik == 1:
        parcalar.append("bin")
    elif binlik > 1:
        parcalar.append(f"{_uc_basamak_yazi(binlik)} bin")
    if kalan > 0:
        parcalar.append(_uc_basamak_yazi(kalan))
    return " ".join(parcalar)


def _buyukluk_araligi(deger: int) -> tuple[int, int]:
    """Verilen pozitif sayı için aynı büyüklük (basamak) aralığını döndürür."""
    if deger < 10:
        return (1, 9)
    if deger < 100:
        return (10, 99)
    if deger < 1000:
        return (100, 999)
    if deger < 10_000:
        return (1000, 9999)
    if deger < 100_000:
        return (10_000, 99_999)
    if deger < 1_000_000:
        return (100_000, 999_999)
    if deger < 1_000_000_000:
        return (1_000_000, 999_999_999)
    return (1_000_000_000, 999_999_999_999)


def _saat_yazi_bicimle(saat: int, dk: int, saat_sifirli: bool = False, dk_sifirli: bool = False) -> str:
    """Saat ve dakikayı Türkçe yazılı saat biçimine çevirir (ör. 13, 30 -> 'on üç otuz')."""
    if saat_sifirli and 1 <= saat <= 9:
        s_str = f"sıfır {_int_to_turkce(saat)}"
    else:
        s_str = _int_to_turkce(saat)
    if dk == 0:
        d_str = "sıfır sıfır"
    elif dk < 10:
        d_str = f"sıfır {_int_to_turkce(dk)}"
    else:
        d_str = _int_to_turkce(dk)
    return f"{s_str} {d_str}"


def _yazi_saat_alternatifleri_uret(
    saat: int,
    dk: int,
    saat_sifirli: bool,
    dk_sifirli: bool,
    rng: random.Random,
) -> list[str]:
    """Yazılı saat ('on üç otuz', 'on dört kırk beş', ...) için aynı ölçekte çok kelimeli saat alternatifleri üretir."""
    min_saat, max_saat = (10, 23) if saat >= 12 else ((1, 12) if saat >= 1 else (0, 23))
    ham_ciftler: list[tuple[int, int]] = [
        (saat - 1, dk),
        (saat + 1, dk),
        (saat - 2, dk),
        (saat + 2, dk),
    ]
    if dk == 0:
        ham_ciftler.extend([(saat - 3, 0), (saat + 3, 0)])
    elif dk_sifirli and 1 <= dk <= 9:
        ham_ciftler.extend([(saat, dk + 2), (saat, dk - 2), (saat, dk + 3), (saat, dk - 3), (saat + 1, dk), (saat - 1, dk)])
    else:
        ham_ciftler.extend(
            [
                (saat, dk + 15),
                (saat, dk - 15),
                (saat, dk + 10),
                (saat, dk - 10),
                (saat + 1, 15),
                (saat - 1, 45),
                (saat + 1, 30),
                (saat - 1, 30),
            ]
        )

    gorulen: set[tuple[int, int]] = set()
    sonuc: list[str] = []
    for s_y, d_y in ham_ciftler:
        if (s_y, d_y) == (saat, dk) or (s_y, d_y) in gorulen:
            continue
        if not (min_saat <= s_y <= max_saat):
            continue
        if dk == 0:
            if d_y != 0:
                continue
        elif dk_sifirli and 1 <= dk <= 9:
            if not (1 <= d_y <= 9):
                continue
        else:
            if not (10 <= d_y <= 59):
                continue
        gorulen.add((s_y, d_y))
        bicim = _saat_yazi_bicimle(s_y, d_y, saat_sifirli=saat_sifirli, dk_sifirli=dk_sifirli)
        if len(bicim.split()) >= 2:
            sonuc.append(bicim)

    rng.shuffle(sonuc)
    return sonuc


def _sayi_alternatifleri_uret(deger: int, rng: random.Random) -> list[int]:
    """Verilen sayı için aynı ölçekte makul alternatif sayı listesi döndürür."""
    if deger == 0:
        ham = [1, 2, 3, 5]
    elif 1900 <= deger <= 2100 and deger % 100 != 0:
        ham = [deger - 1, deger + 1, deger - 2, deger + 2, deger - 3, deger + 3, deger - 5, deger + 5]
    elif deger <= 9:
        ham = [v for v in range(1, 10) if v != deger]
    elif deger == 10:
        ham = [5, 6, 8, 9, 12, 15, 20, 25, 30]
    elif deger <= 30:
        ham = [
            deger - 1, deger + 1, deger - 2, deger + 2,
            deger - 3, deger + 3, deger - 5, deger + 5, deger + 10,
        ]
    elif deger <= 99:
        if deger % 10 == 0:
            ham = [
                deger - 10, deger + 10, deger - 20, deger + 20,
                deger - 5, deger + 5, deger - 15, deger + 15, deger + 30,
            ]
        else:
            ham = [
                deger - 5, deger + 5, deger - 10, deger + 10,
                deger - 2, deger + 2, deger - 1, deger + 1, deger - 15, deger + 15,
            ]
    elif deger <= 999:
        if deger % 100 == 0:
            ham = [
                deger - 100, deger + 100, deger - 200, deger + 200,
                deger + 50, deger - 50, deger + 150, deger - 150, deger + 300,
            ]
        elif deger % 50 == 0:
            ham = [
                deger - 150, deger - 50, deger + 50, deger - 100, deger + 100,
                deger + 150, deger - 250, deger + 250, deger - 200, deger + 200,
            ]
        elif deger % 10 == 0:
            ham = [
                deger - 20, deger + 20, deger - 50, deger + 50,
                deger - 100, deger + 100, deger - 30, deger + 30, deger - 150, deger + 150,
            ]
        else:
            ham = [
                deger - 10, deger + 10, deger - 20, deger + 20,
                deger - 50, deger + 50, deger - 100, deger + 100,
            ]
            if deger <= 150:
                ham.extend([deger + 1, deger + 2, deger + 3, deger + 5, deger + 200])
    else:
        if deger % 1_000_000_000 == 0:
            ham = [
                deger - 1_000_000_000, deger + 1_000_000_000, deger + 500_000_000,
                deger - 500_000_000, deger + 2_000_000_000, deger + 3_000_000_000,
                deger + 2_500_000_000,
            ]
        elif deger % 1_000_000 == 0:
            ham = [
                deger - 1_000_000, deger + 1_000_000, deger + 500_000,
                deger - 500_000, deger + 2_000_000, deger + 3_000_000,
                deger + 2_500_000,
            ]
        elif deger % 100_000 == 0:
            ham = [
                deger - 100_000, deger + 100_000, deger - 50_000, deger + 50_000,
                deger + 150_000, deger + 200_000, deger + 300_000,
            ]
        elif deger % 1000 == 0:
            ham = [
                deger - 1000, deger + 1000, deger - 500, deger + 500,
                deger - 2000, deger + 2000, deger + 1500, deger + 3000,
                deger + 2500, deger + 4000,
            ]
            if deger >= 10_000:
                ham.extend([deger + 5000, deger + 10_000, deger - 5000])
        elif deger % 100 == 0:
            ham = [
                deger - 100, deger + 100, deger - 200, deger + 200,
                deger - 300, deger + 300, deger - 500, deger + 500,
                deger - 1000, deger + 1000, deger - 400, deger + 400,
            ]
        else:
            ham = [
                deger - 50, deger + 50, deger - 100, deger + 100,
                deger - 200, deger + 200, deger - 500, deger + 500,
                deger - 1000, deger + 1000,
            ]
            if deger <= 1100:
                ham.extend([deger + 1, deger + 2, deger + 3, deger + 5, deger + 2000])

    gorulen: set[int] = set()
    sonuc: list[int] = []
    for v in ham:
        if v > 0 and v != deger and v not in gorulen:
            gorulen.add(v)
            sonuc.append(v)
    rng.shuffle(sonuc)
    return sonuc


# --- Fiil çekimi (kendini düzeltme ve cümle tekrarı için) ---

_FIIL_KISI_EKLERI_GECMIS = [
    ("dım", "g1s"), ("dim", "g1s"), ("dum", "g1s"), ("düm", "g1s"),
    ("tım", "g1s"), ("tim", "g1s"), ("tum", "g1s"), ("tüm", "g1s"),
    ("dın", "g2s"), ("din", "g2s"), ("dun", "g2s"), ("dün", "g2s"),
    ("tın", "g2s"), ("tin", "g2s"), ("tun", "g2s"), ("tün", "g2s"),
    ("dık", "g1p"), ("dik", "g1p"), ("duk", "g1p"), ("dük", "g1p"),
    ("tık", "g1p"), ("tik", "g1p"), ("tuk", "g1p"), ("tük", "g1p"),
    ("dınız", "g2p"), ("diniz", "g2p"), ("dunuz", "g2p"), ("dünüz", "g2p"),
    ("tınız", "g2p"), ("tiniz", "g2p"), ("tunuz", "g2p"), ("tünüz", "g2p"),
    ("dı", "g3s"), ("di", "g3s"), ("du", "g3s"), ("dü", "g3s"),
    ("tı", "g3s"), ("ti", "g3s"), ("tu", "g3s"), ("tü", "g3s"),
]

_FIIL_SIMDIKI = [
    ("ıyorum", "s1s"), ("iyorum", "s1s"), ("uyorum", "s1s"), ("üyorum", "s1s"),
    ("ıyorsun", "s2s"), ("iyorsun", "s2s"), ("uyorsun", "s2s"), ("üyorsun", "s2s"),
    ("ıyoruz", "s1p"), ("iyoruz", "s1p"), ("uyoruz", "s1p"), ("üyoruz", "s1p"),
    ("ıyor", "s3s"), ("iyor", "s3s"), ("uyor", "s3s"), ("üyor", "s3s"),
]

_FIIL_GELECEK = [
    ("acağım", "f1s"), ("eceğim", "f1s"), ("yacağım", "f1s"), ("yeceğim", "f1s"),
    ("acağız", "f1p"), ("eceğiz", "f1p"), ("yacağız", "f1p"), ("yeceğiz", "f1p"),
    ("acak", "f3s"), ("ecek", "f3s"), ("yacak", "f3s"), ("yecek", "f3s"),
]

_FIIL_ISTEK = [
    ("alım", "i1p"), ("elim", "i1p"), ("yalım", "i1p"), ("yelim", "i1p"),
    ("ayım", "i1s"), ("eyim", "i1s"), ("yayım", "i1s"), ("yeyim", "i1s"),
]

_FIIL_DUYULAN = [
    ("mışım", "m1s"), ("mişim", "m1s"), ("muşum", "m1s"), ("müşüm", "m1s"),
    ("mışız", "m1p"), ("mişiz", "m1p"), ("muşuz", "m1p"), ("müşüz", "m1p"),
    ("mış", "m3s"), ("miş", "m3s"), ("muş", "m3s"), ("müş", "m3s"),
]

_FIIL_MASTAR = [("mak", "inf"), ("mek", "inf")]

_TUM_FIIL_KALIPLARI = (
    _FIIL_SIMDIKI
    + _FIIL_GELECEK
    + _FIIL_ISTEK
    + _FIIL_DUYULAN
    + _FIIL_KISI_EKLERI_GECMIS
    + _FIIL_MASTAR
)

_TUM_FIIL_KOKLERI: dict[str, list[str]] = {}
for _grup in FIIL_GRUPLARI:
    for _kok in _grup:
        _TUM_FIIL_KOKLERI[_kok] = _grup


def _fiil_cekimle(kok: str, kalip: str) -> str:
    """Bilinen fiil kökünü istenen zaman+kişi kalıbına çekimler."""
    _, kalin_mi, yuvarlak_mi, unluyle_biter, sert_biter = _son_unlu_bilgisi(kok)
    v2 = _iki_yonlu(kalin_mi)
    v4 = _dort_yonlu(kalin_mi, yuvarlak_mi)
    d_harfi = "t" if sert_biter else "d"
    unlu_kok = "gid" if kok == "git" else kok

    if kalip.startswith("g"):
        kisi = {"g1s": "m", "g2s": "n", "g1p": "k", "g2p": f"n{v4}z", "g3s": ""}[kalip]
        return f"{kok}{d_harfi}{v4}{kisi}"

    if kalip.startswith("s"):
        taban = unlu_kok[:-1] if unluyle_biter else unlu_kok
        _, k2, y2, _, _ = _son_unlu_bilgisi(taban)
        sv4 = _dort_yonlu(k2, y2)
        kisi = {"s1s": "um", "s2s": "sun", "s1p": "uz", "s3s": ""}[kalip]
        return f"{taban}{sv4}yor{kisi}"

    if kalip.startswith("f"):
        kaynastirma = "y" if unluyle_biter else ""
        if kalip == "f1s":
            return f"{unlu_kok}{kaynastirma}{v2}c{v2}ğ{'ı' if kalin_mi else 'i'}m"
        if kalip == "f1p":
            return f"{unlu_kok}{kaynastirma}{v2}c{v2}ğ{'ı' if kalin_mi else 'i'}z"
        return f"{unlu_kok}{kaynastirma}{v2}c{v2}k"

    if kalip.startswith("i"):
        kaynastirma = "y" if unluyle_biter else ""
        if kalip == "i1p":
            return f"{unlu_kok}{kaynastirma}{v2}l{'ı' if kalin_mi else 'i'}m"
        return f"{unlu_kok}{kaynastirma}{v2}y{'ı' if kalin_mi else 'i'}m"

    if kalip.startswith("m"):
        kisi = {"m1s": f"{v4}m", "m1p": f"{v4}z", "m3s": ""}[kalip]
        return f"{kok}m{v4}ş{kisi}"

    if kalip == "inf":
        return f"{kok}m{v2}k"

    return kok


_FIIL_KALIP_KODLARI = sorted({kalip for _, kalip in _TUM_FIIL_KALIPLARI})
_FIIL_CEKIM_SOZLUK: dict[str, tuple[str, str, list[str]]] = {}
for _kok, _grup in _TUM_FIIL_KOKLERI.items():
    for _kalip in _FIIL_KALIP_KODLARI:
        _cekim = _fiil_cekimle(_kok, _kalip)
        _FIIL_CEKIM_SOZLUK.setdefault(_cekim, (_kok, _kalip, _grup))


def _fiil_tani(kelime: str) -> tuple[str, str, list[str]] | None:
    """Kelime bilinen bir fiilin çekimiyse (kök, kalıp, eş_grup) döndürür (O(1))."""
    return _FIIL_CEKIM_SOZLUK.get(tr_lower(kelime))


# --- İsim/gün/ay/sıfat için ek ayırma ve yeniden takma (O(1) ön hesaplı) ---

_ISIM_SOZLUK_GRUPLARI: dict[str, list[str]] = {}
for _g in [GUNLER, AYLAR] + ZAMAN_GRUPLARI + SAYI_GRUPLARI + SIFAT_GRUPLARI + ISIM_GRUPLARI:
    for _k in _g:
        if " " not in _k:
            _ISIM_SOZLUK_GRUPLARI[_k] = _g

_ISIM_EK_LISTESI = ["den", "de", "in", "le", "i", "e"]
_ISIM_CEKIM_SOZLUK: dict[str, tuple[str, str | None, list[str]]] = {}
for _kok, _grup in _ISIM_SOZLUK_GRUPLARI.items():
    _ISIM_CEKIM_SOZLUK[_kok] = (_kok, None, _grup)
    for _ek in _ISIM_EK_LISTESI:
        _ISIM_CEKIM_SOZLUK.setdefault(ek_ekle(_kok, _kok, _ek, kesme=False, yumusat=True), (_kok, _ek, _grup))
        _ISIM_CEKIM_SOZLUK.setdefault(ek_ekle(_kok, _kok, _ek, kesme=False, yumusat=False), (_kok, _ek, _grup))


def _isim_tani(kelime: str) -> tuple[str, str | None, list[str]] | None:
    """Bilinen yalın veya durum ekli ismi/günü/sıfatı tanır (O(1))."""
    return _ISIM_CEKIM_SOZLUK.get(tr_lower(kelime))


# --- v1.1 genişletilmiş isim/fiil/konu tabloları (v1 tablolarına dokunulmaz) ---

ISIM_GRUPLARI_V11 = ISIM_GRUPLARI + [
    ["film", "dizi", "maç", "belgesel", "oyun", "konser", "tiyatro"],
    ["sinema", "tiyatro", "restoran", "kafe", "sahil", "park", "müze"],
    ["ekmek", "süt", "peynir", "meyve", "sebze", "tatlı", "poğaça"],
    ["sayfa", "satır", "sütun", "başlık", "paragraf", "özet", "bölüm"],
    ["arayüz", "buton", "menü", "filtre", "grafik", "sekme", "ekran"],
    ["rota", "durak", "konum", "adres", "harita", "sokak", "yol"],
]

FIIL_GRUPLARI_V11 = FIIL_GRUPLARI + [
    ["izle", "oyna", "dinle", "gez", "yürü", "koş", "dinlen"],
    ["iç", "pişir", "ısmarla", "demle"],
    ["paylaş", "aktar", "ilet", "belirt", "onayla", "planla", "ertele"],
    ["bekle", "ara", "çağır", "uğra"],
]

_ISIM_SOZLUK_GRUPLARI_V11: dict[str, list[str]] = dict(_ISIM_SOZLUK_GRUPLARI)
for _g in ISIM_GRUPLARI_V11:
    for _k in _g:
        if " " not in _k:
            _ISIM_SOZLUK_GRUPLARI_V11.setdefault(_k, _g)

_ISIM_CEKIM_SOZLUK_V11: dict[str, tuple[str, str | None, bool, list[str]]] = {}
for _kok, _grup in _ISIM_SOZLUK_GRUPLARI_V11.items():
    _ISIM_CEKIM_SOZLUK_V11[_kok] = (_kok, None, False, _grup)
    for _ek in _ISIM_EK_LISTESI:
        _b1 = ek_ekle(_kok, _kok, _ek, kesme=False, yumusat=True)
        _b2 = ek_ekle(_kok, _kok, _ek, kesme=False, yumusat=False)
        _ISIM_CEKIM_SOZLUK_V11.setdefault(_b1, (_kok, _ek, False, _grup))
        _ISIM_CEKIM_SOZLUK_V11.setdefault(_b2, (_kok, _ek, False, _grup))
        if _ek == "de":
            _idi1 = _b1 + ("ydı" if _b1.endswith("a") else "ydi")
            _idi2 = _b2 + ("ydı" if _b2.endswith("a") else "ydi")
            _ISIM_CEKIM_SOZLUK_V11.setdefault(_idi1, (_kok, "de", True, _grup))
            _ISIM_CEKIM_SOZLUK_V11.setdefault(_idi2, (_kok, "de", True, _grup))


def _isim_tani_v11(kelime: str) -> tuple[str, str | None, bool, list[str]] | None:
    """v1.1: yalın, durum ekli veya -deydi/-daydı/-teydi/-taydı biçimlerini tanır."""
    return _ISIM_CEKIM_SOZLUK_V11.get(tr_lower(kelime))


def _isim_ek_uygula_v11(kok: str, ek: str | None, idi: bool) -> str:
    if not ek:
        return kok
    y = ek_ekle(kok, kok, ek, kesme=False, yumusat=True)
    if idi and ek == "de":
        return y + ("ydı" if y.endswith("a") else "ydi")
    return y


def _fiil_cekimle_v11(kok: str, kalip: str) -> str:
    """v1.1 genişletilmiş fiil çekimi (emir 2s ve geniş zaman dahil)."""
    if kalip == "imp2s":
        return kok
    if kalip.startswith("r"):
        _, kalin_mi, yuvarlak_mi, unluyle_biter, _ = _son_unlu_bilgisi(kok)
        v2 = _iki_yonlu(kalin_mi)
        v4 = _dort_yonlu(kalin_mi, yuvarlak_mi)
        unlu_kok = "gid" if kok == "git" else kok
        if unluyle_biter:
            taban = f"{unlu_kok}r"
        elif _unlu_sayisi(kok) == 1 and kok not in {"al", "bil", "bul", "dur", "gel", "gör", "kal", "ol", "öl", "san", "var", "ver", "vur"}:
            taban = f"{unlu_kok}{v2}r"
        else:
            taban = f"{unlu_kok}{v4}r"
        kisi = {"r1s": f"{v4}m", "r1p": f"{v4}z", "r3s": ""}[kalip]
        return f"{taban}{kisi}"
    return _fiil_cekimle(kok, kalip)


_FIIL_KALIP_KODLARI_V11 = _FIIL_KALIP_KODLARI + ["imp2s", "r1s", "r1p", "r3s"]
_TUM_FIIL_KOKLERI_V11: dict[str, list[str]] = {}
for _grup in FIIL_GRUPLARI_V11:
    for _kok in _grup:
        _TUM_FIIL_KOKLERI_V11.setdefault(_kok, _grup)

_FIIL_CEKIM_SOZLUK_V11: dict[str, tuple[str, str, list[str]]] = {}
for _kok, _grup in _TUM_FIIL_KOKLERI_V11.items():
    for _kalip in _FIIL_KALIP_KODLARI_V11:
        _cekim = _fiil_cekimle_v11(_kok, _kalip)
        _FIIL_CEKIM_SOZLUK_V11.setdefault(_cekim, (_kok, _kalip, _grup))


def _fiil_tani_v11(kelime: str) -> tuple[str, str, list[str]] | None:
    return _FIIL_CEKIM_SOZLUK_V11.get(tr_lower(kelime))


# Konu tabanlı cümle düzeyi vazgeçme önerileri: (anahtar kelimeler, [(nesne/tümleç, fiil_kökü), ...])
_KONU_VAZGECME_ONERILERI: list[tuple[set[str], list[tuple[str, str]]]] = [
    (
        {"film", "dizi", "izle", "ev", "evde", "sinema", "oyun", "müzik", "belgesel", "maç"},
        [
            ("sinemaya", "git"),
            ("dışarıda yürüyüş", "yap"),
            ("kafede kahve", "iç"),
            ("parkta biraz", "gez"),
            ("kitap", "oku"),
            ("müzik", "dinle"),
            ("oyun", "oyna"),
        ],
    ),
    (
        {"toplantı", "görüşme", "sunum", "randevu", "takvim", "ekip"},
        [
            ("maille kısa özet", "gönder"),
            ("yazılı not", "bırak"),
            ("görüşmeyi yarına", "ertele"),
            ("telefonla kısa", "konuş"),
            ("sesli not", "bırak"),
            ("gündemi kısaca", "yaz"),
        ],
    ),
    (
        {"kahve", "çay", "market", "ekmek", "yemek", "sipariş", "fırın", "kafe", "mutfak"},
        [
            ("dışarıdan yemek", "söyle"),
            ("pastaneye", "uğra"),
            ("çay", "demle"),
            ("fırından poğaça", "al"),
            ("lokantaya", "git"),
            ("evde kahvaltı", "hazırla"),
        ],
    ),
    (
        {
            "kod", "test", "hata", "model", "sistem", "veri", "sürüm", "dosya", "rapor",
            "tablo", "ekran", "arayüz", "filtre", "klasör", "doküman", "not", "sütun",
            "satır", "sunucu", "uygulama", "panel", "eklenti", "ayar", "çıktı", "girdi",
            "belge", "liste", "etiket", "küme", "kur", "yükle", "çalış", "tema", "kutu",
            "tasarım", "buton", "düğme", "menü", "sekme", "grafik", "sözlük", "duyuru",
            "metin", "yazı", "paragraf", "başlık", "özet",
        },
        [
            ("önce yedeği", "al"),
            ("eski sürümü", "dene"),
            ("kısa taslak", "hazırla"),
            ("ekran görüntüsü", "gönder"),
            ("yeni tablo", "aç"),
            ("eski kaydı", "sil"),
            ("listeyi", "temizle"),
            ("özeti", "paylaş"),
            ("loglara", "bak"),
            ("başlığı", "değiştir"),
            ("eski taslağı", "kapat"),
        ],
    ),
    (
        {"fatura", "ödeme", "bütçe", "fiyat", "lira", "tutar", "kargo", "sipariş", "indirim"},
        [
            ("taksit seçeneğine", "bak"),
            ("fiyatı", "karşılaştır"),
            ("siparişi yarına", "ertele"),
            ("başka mağazaya", "bak"),
            ("faturayı", "incele"),
        ],
    ),
    (
        {"otobüs", "metro", "tramvay", "taksi", "araba", "tren", "uçak", "rota", "durak", "sokak", "yol"},
        [
            ("yürüyerek", "git"),
            ("taksi", "çağır"),
            ("erken", "çık"),
            ("başka yoldan", "dön"),
            ("metroya", "geç"),
        ],
    ),
    (
        {"mesaj", "mail", "çağrı", "yorum", "bildirim", "haber", "telefon"},
        [
            ("telefonla", "ara"),
            ("sesli not", "bırak"),
            ("yarın haber", "ver"),
            ("kısa yazı", "gönder"),
        ],
    ),
    (
        {"ofis", "okul", "ders", "sınav", "ödev", "proje", "müdür", "hoca", "müşteri", "kitap", "defter"},
        [
            ("kısa mola", "ver"),
            ("yarın sabah", "bak"),
            ("planı", "değiştir"),
            ("notları", "topla"),
            ("taslağı", "incele"),
        ],
    ),
]

_GENEL_VAZGECME_ONERILERI: list[tuple[str, str]] = [
    ("yarın sabah", "bak"),
    ("kısa not", "bırak"),
    ("planı", "değiştir"),
    ("başka yol", "dene"),
    ("önce biraz", "bekle"),
    ("taslağı", "düzenle"),
    ("özeti", "hazırla"),
    ("detayları", "topla"),
]


def _kelime_temizde_var_mi(aday: str, temiz_kucuk: str) -> bool:
    aday_kucuk = tr_lower(aday).strip()
    if not aday_kucuk:
        return True
    if re.search(rf"(?<!\w){re.escape(aday_kucuk)}(?!\w)", temiz_kucuk):
        return True
    return False


def _kok_temizde_var_mi(kok: str, temiz_kucuk: str) -> bool:
    kok_kucuk = tr_lower(kok).strip()
    if not kok_kucuk:
        return True
    return bool(re.search(rf"(?<!\w){re.escape(kok_kucuk)}", temiz_kucuk))


# --- Kirletme alt işlemleri ---

def _korunan_araliklar_bul(metin: str, yuzeyler: Sequence[str]) -> list[tuple[int, int]]:
    araliklar: list[tuple[int, int]] = []
    for yuzey in yuzeyler:
        if not yuzey:
            continue
        for m in re.finditer(rf"(?<!\w){re.escape(yuzey)}(?!\w)", metin):
            araliklar.append((m.start(), m.end()))
    return araliklar


def _aralik_cakisir_mi(bas: int, bit: int, araliklar: Sequence[tuple[int, int]]) -> bool:
    return any(not (bit <= a or bas >= b) for a, b in araliklar)


def _kendini_duzeltme_uygula(
    metin: str,
    temiz_referans: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    terim_havuzu: Any,
    rng: random.Random,
    yasak_araliklar: list[tuple[int, int]],
    *,
    v11: bool = False,
) -> tuple[str, dict[str, Any] | None]:
    """Temizdeki X için aynı türden Y bulup 'Y, <işaret> X' biçiminde ekler.

    Y'nin `temiz_referans` içinde kesinlikle yer almamasını garanti eder.
    """
    temiz_kucuk = tr_lower(temiz_referans)
    duyulan_yasak = {
        tr_lower(d)
        for t in kullanilan_terimler
        for d in t.get("duyulan", [])
    }
    turlere_gore = _havuzu_normallestir(terim_havuzu) if terim_havuzu else {}

    # Aday listesi: (bas, bit, x_metin, y_metin, kategori)
    adaylar: list[tuple[int, int, str, str, str]] = []

    # 1) Kullanılan terimler -> aynı türden başka terim
    for t in kullanilan_terimler:
        tur = t.get("tur", "urun")
        havuz_adaylari = list(turlere_gore.get(tur, [])) + list(YEDEK_TERIMLER.get(tur, []))
        for yuzey, ek in _terim_gecis_ciftleri(t):
            for m in re.finditer(rf"(?<!\w){re.escape(yuzey)}(?!\w)", metin):
                if _aralik_cakisir_mi(m.start(), m.end(), yasak_araliklar):
                    continue
                uygun_yler: list[str] = []
                for h in havuz_adaylari:
                    h_ad = h["terim"]
                    if tr_lower(h_ad) == tr_lower(t["terim"]):
                        continue
                    if _kelime_temizde_var_mi(h_ad, temiz_kucuk) or tr_lower(h_ad) in duyulan_yasak:
                        continue
                    h_okunus = h.get("okunus") or tr_lower(h_ad)
                    y_yuzey = ek_ekle(h_ad, h_okunus, ek, kesme=True, iyelik=bool(h.get("iyelik", False)))
                    if not _kelime_temizde_var_mi(y_yuzey, temiz_kucuk):
                        uygun_yler.append(y_yuzey)
                if uygun_yler:
                    adaylar.append((m.start(), m.end(), m.group(0), rng.choice(uygun_yler), "terim"))

    # 2) Sayılar (rakamla, ekli veya eksiz)
    for m in re.finditer(r"(?<!\w)(\d{1,4})(?:'([a-zçğıöşü]+))?(?!\w)", metin):
        if _aralik_cakisir_mi(m.start(), m.end(), yasak_araliklar):
            continue
        # Ondalık sayı parçalarını atla (ör. 3.5)
        if (m.start() > 0 and metin[m.start() - 1] in ".,") or (m.end() < len(metin) and metin[m.end()] in ".,"):
            continue
        deger = int(m.group(1))
        ek_yuzey = m.group(2)
        if deger >= 1900 and deger <= 2100:
            alternatifler = [deger - 1, deger + 1, deger - 2]
        elif deger <= 10:
            alternatifler = [v for v in range(1, 12) if v != deger]
        elif deger <= 60:
            alternatifler = [v for v in [deger - 5, deger + 5, deger - 2, deger + 2, deger - 1, deger + 1] if v > 0]
        else:
            adim = 10 if deger < 200 else 50
            alternatifler = [v for v in [deger - adim, deger + adim] if v > 0]

        ek_kod = None
        if ek_yuzey:
            eski_ok = _sayi_okunus(deger)
            for k in GECERLI_EKLER:
                if ek_olustur(eski_ok, k) == tr_lower(ek_yuzey):
                    ek_kod = k
                    break
            if ek_kod is None:
                continue

        rng.shuffle(alternatifler)
        for yeni_deger in alternatifler:
            yeni_str = str(yeni_deger)
            if _kelime_temizde_var_mi(yeni_str, temiz_kucuk):
                continue
            if ek_kod:
                y_tam = ek_ekle(yeni_str, _sayi_okunus(yeni_deger), ek_kod, kesme=True)
            else:
                y_tam = yeni_str
            if not _kelime_temizde_var_mi(y_tam, temiz_kucuk):
                adaylar.append((m.start(), m.end(), m.group(0), y_tam, "sayi"))
                break

    # 3) Sözcük bazlı: gün, ay, zaman, sayı kelimesi, sıfat, isim, fiil
    terim_araliklari = _korunan_araliklar_bul(
        metin, _tum_terim_yuzeyleri(kullanilan_terimler)
    )
    for m in re.finditer(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", metin):
        if _aralik_cakisir_mi(m.start(), m.end(), yasak_araliklar):
            continue
        if _aralik_cakisir_mi(m.start(), m.end(), terim_araliklari):
            continue
        kelime = m.group(0)
        if len(kelime) < 2:
            continue

        # İsim / gün / ay / sıfat / sayı kelimesi
        isim_sonuc = _isim_tani(kelime)
        if isim_sonuc:
            kok, ek, grup = isim_sonuc
            uygun = [
                g for g in grup
                if g != kok and " " not in g and not _kok_temizde_var_mi(g, temiz_kucuk)
            ]
            if uygun:
                y_kok = rng.choice(uygun)
                y_kelime = ek_ekle(y_kok, y_kok, ek, kesme=False, yumusat=True) if ek else y_kok
                if not _kelime_temizde_var_mi(y_kelime, temiz_kucuk):
                    kategori = "gun" if grup is GUNLER else ("ay" if grup is AYLAR else "isim_sifat")
                    adaylar.append((m.start(), m.end(), kelime, y_kelime, kategori))
                    continue

        # Fiil
        fiil_sonuc = _fiil_tani(kelime)
        if fiil_sonuc:
            kok, kalip, grup = fiil_sonuc
            uygun_kokler = [
                g for g in grup
                if g != kok and not _kok_temizde_var_mi(g, temiz_kucuk)
            ]
            rng.shuffle(uygun_kokler)
            for y_kok in uygun_kokler:
                y_kelime = _fiil_cekimle(y_kok, kalip)
                if y_kelime != tr_lower(kelime) and not _kelime_temizde_var_mi(y_kelime, temiz_kucuk):
                    adaylar.append((m.start(), m.end(), kelime, y_kelime, "fiil"))
                    break

    if not adaylar:
        return metin, None

    bas, bit, x_metin, y_metin, kategori = rng.choice(adaylar)
    isaret = rng.choice(DUZELTME_ISARETLERI_V11 if v11 else DUZELTME_ISARETLERI)
    cumle_basi = _cumle_basinda_mi(metin, bas)

    y_goster = tr_capitalize(y_metin) if cumle_basi else y_metin
    x_goster = x_metin
    if cumle_basi and kategori != "terim" and x_goster and not _camel_veya_kisaltma_mi(x_goster):
        x_goster = _tr_uncapitalize_first(x_goster)

    if v11 and isaret.startswith("değil"):
        sablon = rng.choice(
            [
                f"{y_goster} {isaret} {x_goster}",
                f"{y_goster} {isaret}, {x_goster}",
            ]
        )
    else:
        sablon = rng.choice(
            [
                f"{y_goster}, {isaret} {x_goster}",
                f"{y_goster} {isaret} {x_goster}",
                f"{y_goster}, {isaret}, {x_goster}",
            ]
        )
    yeni_metin = metin[:bas] + sablon + metin[bit:]
    kayit = {
        "tur": "kendini_duzeltme",
        "kategori": kategori,
        "yanlis": y_goster,
        "isaret": isaret,
        "dogru": x_metin,
        "eklenen": sablon,
    }
    return yeni_metin, kayit


# --- v1.1 yeni kendini düzeltme işlemleri (1-5) ---

def _y_gecerli_mi(y_str: str, temiz_kucuk: str) -> bool:
    """Çok kelimeli veya tek kelimeli Y'nin temiz metinde geçmediğini doğrular."""
    if _kelime_temizde_var_mi(y_str, temiz_kucuk):
        return False
    parcalar = [p for p in re.findall(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû0-9]+", tr_lower(y_str)) if p]
    if not parcalar:
        return False
    if len(parcalar) == 1:
        return True
    # Çok kelimeli Y'de ölçek dışı en az bir ayırt edici kelime temizde geçmemeli
    farkli_var = any(
        not _kelime_temizde_var_mi(p, temiz_kucuk)
        for p in parcalar
        if p not in _SAYI_OLCEK_KELIMELERI
    )
    if farkli_var:
        return True
    return any(not _kelime_temizde_var_mi(p, temiz_kucuk) for p in parcalar)


def _coklu_adaylari_topla(
    metin: str,
    temiz_referans: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    terim_havuzu: Any,
    rng: random.Random,
    yasak_araliklar: list[tuple[int, int]],
    *,
    en_az_y: int = 1,
    idi_destekle: bool = False,
) -> list[tuple[int, int, str, list[str], str]]:
    """v1.1: Her aday X için aynı türden en az `en_az_y` benzersiz Y listesi toplar."""
    temiz_kucuk = tr_lower(temiz_referans)
    duyulan_yasak = {
        tr_lower(d)
        for t in kullanilan_terimler
        for d in t.get("duyulan", [])
    }
    turlere_gore = _havuzu_normallestir(terim_havuzu) if terim_havuzu else {}
    terim_araliklari = _korunan_araliklar_bul(
        metin, _tum_terim_yuzeyleri(kullanilan_terimler)
    )
    sey_araliklari = _sey_korunan_araliklar(metin)
    engeller = list(yasak_araliklar) + sey_araliklari
    adaylar: list[tuple[int, int, str, list[str], str]] = []

    # 1) Kullanılan terimler
    for t in kullanilan_terimler:
        ciftler = _terim_gecis_ciftleri(t)
        if not ciftler:
            continue
        tur = t.get("tur", "urun")
        ek = t.get("ek")
        havuz_adaylari = list(turlere_gore.get(tur, [])) + list(YEDEK_TERIMLER.get(tur, []))
        gorulen_araliklar: set[tuple[int, int]] = set()

        for yuzey, gecis_ek in ciftler:
            for m in re.finditer(rf"(?<!\w){re.escape(yuzey)}(?!\w)", metin):
                span = (m.start(), m.end())
                if span in gorulen_araliklar or _aralik_cakisir_mi(m.start(), m.end(), engeller):
                    continue
                gorulen_araliklar.add(span)
                uygun_yler: list[str] = []
                gorulen: set[str] = set()
                for h in havuz_adaylari:
                    h_ad = h["terim"]
                    hk = tr_lower(h_ad)
                    if hk == tr_lower(t["terim"]) or hk in gorulen:
                        continue
                    if _kelime_temizde_var_mi(h_ad, temiz_kucuk) or hk in duyulan_yasak:
                        continue
                    h_okunus = h.get("okunus") or hk
                    y_yuzey = ek_ekle(h_ad, h_okunus, gecis_ek, kesme=True, iyelik=bool(h.get("iyelik", False)))
                    if not _kelime_temizde_var_mi(y_yuzey, temiz_kucuk):
                        gorulen.add(hk)
                        uygun_yler.append(y_yuzey)
                if len(uygun_yler) >= en_az_y:
                    adaylar.append((m.start(), m.end(), m.group(0), uygun_yler, "terim"))

        # Terim + 'deydi/'daydı/'teydi/'taydı (cümle arası düzeltme için)
        if idi_destekle and not ek:
            for m in re.finditer(rf"(?<!\w){re.escape(t['terim'])}'(deydi|daydı|teydi|taydı)(?!\w)", metin):
                if _aralik_cakisir_mi(m.start(), m.end(), engeller):
                    continue
                uygun_yler = []
                gorulen = set()
                for h in havuz_adaylari:
                    h_ad = h["terim"]
                    hk = tr_lower(h_ad)
                    if hk == tr_lower(t["terim"]) or hk in gorulen:
                        continue
                    if _kelime_temizde_var_mi(h_ad, temiz_kucuk) or hk in duyulan_yasak:
                        continue
                    h_okunus = h.get("okunus") or hk
                    ek_de = ek_olustur(h_okunus, "de", iyelik=bool(h.get("iyelik", False)))
                    y_yuzey = f"{h_ad}'{ek_de}{'ydı' if ek_de.endswith('a') else 'ydi'}"
                    if not _kelime_temizde_var_mi(y_yuzey, temiz_kucuk):
                        gorulen.add(hk)
                        uygun_yler.append(y_yuzey)
                if len(uygun_yler) >= en_az_y:
                    adaylar.append((m.start(), m.end(), m.group(0), uygun_yler, "terim"))

    # 2) Rakam sayıları (ekli, -deydi/-teydi veya eksiz)
    for m in re.finditer(r"(?<!\w)(\d{1,5})(?:'([a-zçğıöşü]+))?(?!\w)", metin):
        if _aralik_cakisir_mi(m.start(), m.end(), engeller) or _aralik_cakisir_mi(m.start(), m.end(), terim_araliklari):
            continue
        if (m.start() > 0 and metin[m.start() - 1] in ".,:%") or (m.end() < len(metin) and metin[m.end()] in ".,:"):
            continue
        deger = int(m.group(1))
        ek_yuzey = m.group(2)
        ek_kod = None
        idi = False
        if ek_yuzey:
            ek_kucuk = tr_lower(ek_yuzey)
            eski_ok = _sayi_okunus(deger)
            if idi_destekle and ek_kucuk in {"deydi", "daydı", "teydi", "taydı"}:
                ek_de = ek_olustur(eski_ok, "de")
                if ek_kucuk == ek_de + ("ydı" if ek_de.endswith("a") else "ydi"):
                    ek_kod = "de"
                    idi = True
                else:
                    continue
            else:
                for k in GECERLI_EKLER:
                    if ek_olustur(eski_ok, k) == ek_kucuk:
                        ek_kod = k
                        break
                if ek_kod is None:
                    continue

        uygun_yler = []
        for yeni_deger in _sayi_alternatifleri_uret(deger, rng):
            yeni_str = str(yeni_deger)
            if _kelime_temizde_var_mi(yeni_str, temiz_kucuk):
                continue
            if ek_kod:
                ek_str = ek_olustur(_sayi_okunus(yeni_deger), ek_kod)
                if idi:
                    y_tam = f"{yeni_str}'{ek_str}{'ydı' if ek_str.endswith('a') else 'ydi'}"
                else:
                    y_tam = f"{yeni_str}'{ek_str}"
            else:
                y_tam = yeni_str
            if not _kelime_temizde_var_mi(y_tam, temiz_kucuk):
                uygun_yler.append(y_tam)
        if len(uygun_yler) >= en_az_y:
            adaylar.append((m.start(), m.end(), m.group(0), uygun_yler, "sayi"))

    # 3) Sözcük bazlı: gün, ay, zaman, sıfat, isim, fiil (genişletilmiş v1.1 tabloları)
    for m in re.finditer(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", metin):
        if _aralik_cakisir_mi(m.start(), m.end(), engeller) or _aralik_cakisir_mi(m.start(), m.end(), terim_araliklari):
            continue
        kelime = m.group(0)
        if len(kelime) < 2 or _sey_ailesi_mi(kelime):
            continue

        isim_sonuc = _isim_tani_v11(kelime)
        if isim_sonuc:
            kok, ek, idi, grup = isim_sonuc
            if idi and not idi_destekle:
                isim_sonuc = None
            else:
                uygun_yler = []
                for g in grup:
                    if g == kok or " " in g or _kok_temizde_var_mi(g, temiz_kucuk):
                        continue
                    y_kelime = _isim_ek_uygula_v11(g, ek, idi)
                    if y_kelime != tr_lower(kelime) and not _kelime_temizde_var_mi(y_kelime, temiz_kucuk):
                        uygun_yler.append(y_kelime)
                if len(uygun_yler) >= en_az_y:
                    kategori = "gun" if grup is GUNLER else ("ay" if grup is AYLAR else "isim_sifat")
                    adaylar.append((m.start(), m.end(), kelime, uygun_yler, kategori))
                    continue

        fiil_sonuc = _fiil_tani_v11(kelime)
        if fiil_sonuc:
            kok, kalip, grup = fiil_sonuc
            uygun_yler = []
            for y_kok in grup:
                if y_kok == kok or _kok_temizde_var_mi(y_kok, temiz_kucuk):
                    continue
                y_kelime = _fiil_cekimle_v11(y_kok, kalip)
                if y_kelime != tr_lower(kelime) and not _kelime_temizde_var_mi(y_kelime, temiz_kucuk):
                    uygun_yler.append(y_kelime)
            if len(uygun_yler) >= en_az_y:
                adaylar.append((m.start(), m.end(), kelime, uygun_yler, "fiil"))

    return adaylar


def _zincir_birlestir(
    y_gosterler: Sequence[str],
    isaretler: Sequence[str],
    x_goster: str,
    rng: random.Random,
) -> str:
    """Y1 <m1> Y2 <m2> ... X dizilimini doğal Türkçe noktalama varyasyonuyla kurar."""
    virgullu = rng.random() < 0.35
    parcalar: list[str] = []
    for y, isaret in zip(y_gosterler, isaretler):
        parcalar.append(y)
        if virgullu and not isaret.startswith("değil"):
            parcalar.append(f", {isaret}, ")
        else:
            parcalar.append(f" {isaret} ")
    parcalar.append(x_goster)
    return "".join(parcalar)


def _duzeltme_zincir_uygula(
    metin: str,
    temiz_referans: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    terim_havuzu: Any,
    rng: random.Random,
    yasak_araliklar: list[tuple[int, int]],
    *,
    adim_sayisi: int | None = None,
) -> tuple[str, dict[str, Any] | None]:
    """2–3 adımlı zincir düzeltme: 'Y1 <işaret> Y2 <işaret> X'."""
    hedef_min = 3 if adim_sayisi == 3 else 2
    adaylar = _coklu_adaylari_topla(
        metin, temiz_referans, kullanilan_terimler, terim_havuzu, rng, yasak_araliklar, en_az_y=hedef_min
    )
    if not adaylar:
        if adim_sayisi is None:
            return metin, None
        adaylar = _coklu_adaylari_topla(
            metin, temiz_referans, kullanilan_terimler, terim_havuzu, rng, yasak_araliklar, en_az_y=2
        )
        if not adaylar:
            return metin, None

    bas, bit, x_metin, uygun_yler, kategori = rng.choice(adaylar)
    if adim_sayisi is not None:
        adim = min(max(2, adim_sayisi), min(3, len(uygun_yler)))
    else:
        adim = 3 if (len(uygun_yler) >= 3 and rng.random() < 0.28) else 2

    secilen_yler = rng.sample(uygun_yler, k=adim)
    isaretler: list[str] = []
    for i in range(adim):
        havuz = ZINCIR_SON_ISARETLER if i == adim - 1 else ZINCIR_ILK_ISARETLER
        aday_isaret = [m for m in havuz if not isaretler or m != isaretler[-1]]
        isaretler.append(rng.choice(aday_isaret or havuz))

    cumle_basi = _cumle_basinda_mi(metin, bas)
    y_gosterler = [
        tr_capitalize(y) if (idx == 0 and cumle_basi) else y
        for idx, y in enumerate(secilen_yler)
    ]
    x_goster = x_metin
    if cumle_basi and kategori != "terim" and x_goster and not _camel_veya_kisaltma_mi(x_goster):
        x_goster = _tr_uncapitalize_first(x_goster)

    sablon = _zincir_birlestir(y_gosterler, isaretler, x_goster, rng)
    yeni_metin = metin[:bas] + sablon + metin[bit:]
    return yeni_metin, {
        "tur": "duzeltme_zincir",
        "kategori": kategori,
        "yanlis": y_gosterler[0],
        "yanlislar": y_gosterler,
        "isaret": isaretler[-1],
        "isaretler": isaretler,
        "dogru": x_metin,
        "adim_sayisi": adim,
        "eklenen": sablon,
    }


def _sayi_adaylari_bul(
    metin: str,
    temiz_kucuk: str,
    engeller: Sequence[tuple[int, int]],
    rng: random.Random,
) -> list[tuple[int, int, str, list[str], str]]:
    """Metindeki rakamlı veya yazılı (çok kelimeli dahil) sayı/miktar adaylarını bulur."""
    adaylar: list[tuple[int, int, str, list[str], str]] = []
    kullanilan_araliklar: list[tuple[int, int]] = []

    # 1) Saat (HH:MM)
    for m in re.finditer(r"(?<!\d)(\d{1,2}):(\d{2})(?!\d)", metin):
        if _aralik_cakisir_mi(m.start(), m.end(), engeller):
            continue
        saat, dk = int(m.group(1)), int(m.group(2))
        if not (0 <= saat <= 23 and 0 <= dk <= 59):
            continue
        sifirli = len(m.group(1)) == 2 and m.group(1).startswith("0")
        aday_saatler = [
            ((saat - 1) % 24, dk),
            ((saat + 1) % 24, dk),
            ((saat - 2) % 24, dk),
            ((saat + 2) % 24, dk),
            (saat, (dk + 15) % 60),
            (saat, (dk - 15) % 60),
            (saat, (dk + 30) % 60),
        ]
        rng.shuffle(aday_saatler)
        uygun: list[str] = []
        for s_y, d_y in aday_saatler:
            if (s_y, d_y) == (saat, dk):
                continue
            bicim = f"{s_y:02d}:{d_y:02d}" if sifirli else f"{s_y}:{d_y:02d}"
            if bicim not in uygun and not _kelime_temizde_var_mi(bicim, temiz_kucuk):
                uygun.append(bicim)
        if uygun:
            adaylar.append((m.start(), m.end(), m.group(0), uygun, "saat"))
            kullanilan_araliklar.append((m.start(), m.end()))

    # 2) Yüzde (%25 veya %25'i)
    for m in re.finditer(r"%(\d{1,3})(?:'([a-zçğıöşü]+))?(?!\w)", metin):
        if _aralik_cakisir_mi(m.start(), m.end(), engeller) or _aralik_cakisir_mi(m.start(), m.end(), kullanilan_araliklar):
            continue
        deger = int(m.group(1))
        ek_yuzey = m.group(2)
        ek_kod = None
        if ek_yuzey:
            eski_ok = _sayi_okunus(deger)
            for k in GECERLI_EKLER:
                if ek_olustur(eski_ok, k) == tr_lower(ek_yuzey):
                    ek_kod = k
                    break
            if ek_kod is None:
                continue
        uygun = []
        for yeni_d in _sayi_alternatifleri_uret(deger, rng):
            if yeni_d > 100:
                continue
            y_govde = f"%{yeni_d}"
            y_tam = ek_ekle(y_govde, _sayi_okunus(yeni_d), ek_kod, kesme=True) if ek_kod else y_govde
            if not _kelime_temizde_var_mi(y_tam, temiz_kucuk) and not _kelime_temizde_var_mi(str(yeni_d), temiz_kucuk):
                uygun.append(y_tam)
        if uygun:
            adaylar.append((m.start(), m.end(), m.group(0), uygun, "yuzde"))
            kullanilan_araliklar.append((m.start(), m.end()))

    # 3) Binlik noktalı tam sayı (ör. 1.500, 2.400, 12.500)
    for m in re.finditer(r"(?<!\w)(\d{1,3}(?:\.\d{3})+)(?:'([a-zçğıöşü]+))?(?!\w)", metin):
        if _aralik_cakisir_mi(m.start(), m.end(), engeller) or _aralik_cakisir_mi(m.start(), m.end(), kullanilan_araliklar):
            continue
        deger = int(m.group(1).replace(".", ""))
        ek_yuzey = m.group(2)
        ek_kod = None
        if ek_yuzey:
            eski_ok = _sayi_okunus(deger)
            for k in GECERLI_EKLER:
                if ek_olustur(eski_ok, k) == tr_lower(ek_yuzey):
                    ek_kod = k
                    break
            if ek_kod is None:
                continue
        uygun = []
        for yeni_d in _sayi_alternatifleri_uret(deger, rng):
            if yeni_d < 1000:
                continue
            y_str = f"{yeni_d:,}".replace(",", ".")
            y_tam = ek_ekle(y_str, _sayi_okunus(yeni_d), ek_kod, kesme=True) if ek_kod else y_str
            if not _kelime_temizde_var_mi(y_tam, temiz_kucuk) and not _kelime_temizde_var_mi(y_str, temiz_kucuk):
                uygun.append(y_tam)
        if uygun:
            adaylar.append((m.start(), m.end(), m.group(0), uygun, "rakam"))
            kullanilan_araliklar.append((m.start(), m.end()))

    # 4) Düz rakam sayıları (ekli, -deydi/-teydi veya eksiz)
    for m in re.finditer(r"(?<!\w)(\d{1,6})(?:'([a-zçğıöşü]+))?(?!\w)", metin):
        if _aralik_cakisir_mi(m.start(), m.end(), engeller) or _aralik_cakisir_mi(m.start(), m.end(), kullanilan_araliklar):
            continue
        if (m.start() > 0 and metin[m.start() - 1] in ".,:%") or (m.end() < len(metin) and metin[m.end()] in ".,:"):
            continue
        deger = int(m.group(1))
        ek_yuzey = m.group(2)
        ek_kod = None
        idi = False
        if ek_yuzey:
            ek_kucuk = tr_lower(ek_yuzey)
            eski_ok = _sayi_okunus(deger)
            if ek_kucuk in {"deydi", "daydı", "teydi", "taydı"}:
                ek_de = ek_olustur(eski_ok, "de")
                if ek_kucuk == ek_de + ("ydı" if ek_de.endswith("a") else "ydi"):
                    ek_kod = "de"
                    idi = True
                else:
                    continue
            else:
                for k in GECERLI_EKLER:
                    if ek_olustur(eski_ok, k) == ek_kucuk:
                        ek_kod = k
                        break
                if ek_kod is None:
                    continue
        uygun = []
        for yeni_d in _sayi_alternatifleri_uret(deger, rng):
            y_str = str(yeni_d)
            if _kelime_temizde_var_mi(y_str, temiz_kucuk):
                continue
            if ek_kod:
                ek_str = ek_olustur(_sayi_okunus(yeni_d), ek_kod)
                if idi:
                    y_tam = f"{y_str}'{ek_str}{'ydı' if ek_str.endswith('a') else 'ydi'}"
                else:
                    y_tam = f"{y_str}'{ek_str}"
            else:
                y_tam = y_str
            if not _kelime_temizde_var_mi(y_tam, temiz_kucuk):
                uygun.append(y_tam)
        if uygun:
            adaylar.append((m.start(), m.end(), m.group(0), uygun, "rakam"))
            kullanilan_araliklar.append((m.start(), m.end()))

    # 5) Yazılı sayılar (tek kelimeli ve çok kelimeli: "beş yüz elli", "iki bin dört yüz", "iki buçuk", "yüzde yirmi", "on üç otuz")
    kelime_eslesmeleri = list(re.finditer(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", metin))
    i = 0
    while i < len(kelime_eslesmeleri):
        m_i = kelime_eslesmeleri[i]
        w_i = tr_lower(m_i.group(0))

        # "yüzde <sayı>" kalıbı
        yuzde_on = False
        bas_idx = i
        if w_i == "yüzde" and i + 1 < len(kelime_eslesmeleri):
            ara_bosluk = metin[m_i.end() : kelime_eslesmeleri[i + 1].start()]
            if ara_bosluk.strip() == "" and "\n" not in ara_bosluk and tr_lower(kelime_eslesmeleri[i + 1].group(0)) in _SAYI_KELIMELERI:
                yuzde_on = True
                i += 1
                m_i = kelime_eslesmeleri[i]
                w_i = tr_lower(m_i.group(0))

        if w_i not in _SAYI_KELIMELERI:
            i += 1
            continue

        # En uzun geçerli ardışık Türkçe sayı öbeğini topla
        en_uzun_j = -1
        en_uzun_deger: int | None = None
        for j in range(i, min(len(kelime_eslesmeleri), i + 8)):
            if j > i:
                ara = metin[kelime_eslesmeleri[j - 1].end() : kelime_eslesmeleri[j].start()]
                if ara.strip() != "" or "\n" in ara:
                    break
            wj = tr_lower(kelime_eslesmeleri[j].group(0))
            if wj not in _SAYI_KELIMELERI:
                break
            d = _turkce_yazi_sayi_coz([km.group(0) for km in kelime_eslesmeleri[i : j + 1]])
            if d is not None:
                en_uzun_j = j
                en_uzun_deger = d

        if en_uzun_j < i or en_uzun_deger is None:
            i += 1
            continue

        # Önceki kelime (yalnız boşlukla ayrılmışsa)
        onceki_kelime = ""
        if bas_idx > 0:
            ara_once = metin[kelime_eslesmeleri[bas_idx - 1].end() : kelime_eslesmeleri[bas_idx].start()]
            if ara_once.strip() == "" and "\n" not in ara_once:
                onceki_kelime = tr_lower(kelime_eslesmeleri[bas_idx - 1].group(0))

        # Yazılı saat öbeği kontrolü: "on üç otuz", "on dört kırk beş", "dokuz otuz", "sıfır dokuz otuz", "on dokuz sıfır beş"
        if not yuzde_on:
            saat_val = en_uzun_deger
            saat_son_j = en_uzun_j
            saat_sifirli = False
            if (
                w_i == "sıfır"
                and en_uzun_j == i
                and i + 1 < len(kelime_eslesmeleri)
            ):
                ara_s = metin[kelime_eslesmeleri[i].end() : kelime_eslesmeleri[i + 1].start()]
                w_sonra_s = tr_lower(kelime_eslesmeleri[i + 1].group(0))
                if (
                    ara_s.strip() == ""
                    and "\n" not in ara_s
                    and w_sonra_s in _SAYI_BIRLER_SOZLUK
                    and _SAYI_BIRLER_SOZLUK[w_sonra_s] >= 1
                ):
                    saat_val = _SAYI_BIRLER_SOZLUK[w_sonra_s]
                    saat_son_j = i + 1
                    saat_sifirli = True

            if 0 <= saat_val <= 23 and saat_son_j + 1 < len(kelime_eslesmeleri):
                ara_dk = metin[kelime_eslesmeleri[saat_son_j].end() : kelime_eslesmeleri[saat_son_j + 1].start()]
                if ara_dk.strip() == "" and "\n" not in ara_dk:
                    dk_bas = saat_son_j + 1
                    w_dk = tr_lower(kelime_eslesmeleri[dk_bas].group(0))
                    dk_son_j = -1
                    dk_val: int | None = None
                    dk_sifirli = False

                    if w_dk == "sıfır" and dk_bas + 1 < len(kelime_eslesmeleri):
                        ara_dk2 = metin[kelime_eslesmeleri[dk_bas].end() : kelime_eslesmeleri[dk_bas + 1].start()]
                        w_dk2 = tr_lower(kelime_eslesmeleri[dk_bas + 1].group(0))
                        if ara_dk2.strip() == "" and "\n" not in ara_dk2:
                            if w_dk2 == "sıfır" and onceki_kelime == "saat":
                                dk_val = 0
                                dk_son_j = dk_bas + 1
                                dk_sifirli = True
                            elif w_dk2 in _SAYI_BIRLER_SOZLUK and _SAYI_BIRLER_SOZLUK[w_dk2] >= 1:
                                dk_val = _SAYI_BIRLER_SOZLUK[w_dk2]
                                dk_son_j = dk_bas + 1
                                dk_sifirli = True
                    elif w_dk in _SAYI_ONLAR_SOZLUK:
                        dk_val = _SAYI_ONLAR_SOZLUK[w_dk]
                        dk_son_j = dk_bas
                        if dk_bas + 1 < len(kelime_eslesmeleri):
                            ara_dk2 = metin[kelime_eslesmeleri[dk_bas].end() : kelime_eslesmeleri[dk_bas + 1].start()]
                            w_dk2 = tr_lower(kelime_eslesmeleri[dk_bas + 1].group(0))
                            if (
                                ara_dk2.strip() == ""
                                and "\n" not in ara_dk2
                                and w_dk2 in _SAYI_BIRLER_SOZLUK
                                and _SAYI_BIRLER_SOZLUK[w_dk2] >= 1
                            ):
                                d2 = dk_val + _SAYI_BIRLER_SOZLUK[w_dk2]
                                if d2 <= 59:
                                    dk_val = d2
                                    dk_son_j = dk_bas + 1

                    if dk_val is not None and dk_son_j >= dk_bas and (dk_val <= 59):
                        sonraki_dk = ""
                        if dk_son_j + 1 < len(kelime_eslesmeleri):
                            ara_sonra_dk = metin[
                                kelime_eslesmeleri[dk_son_j].end() : kelime_eslesmeleri[dk_son_j + 1].start()
                            ]
                            if ara_sonra_dk.strip() == "" and "\n" not in ara_sonra_dk:
                                sonraki_dk = tr_lower(kelime_eslesmeleri[dk_son_j + 1].group(0))

                        saat_ipucu = onceki_kelime == "saat"
                        gecerli_saat = False
                        if sonraki_dk not in _SAYI_BIRIMLERI:
                            if saat_ipucu:
                                gecerli_saat = True
                            elif (saat_val, dk_val) not in _SAAT_YAKLASIK_CIFTLER:
                                if dk_sifirli or (dk_val % 5 == 0 and (dk_val >= 15 or (dk_val == 10 and saat_val >= 7))):
                                    gecerli_saat = True

                        if gecerli_saat:
                            bas_pos = kelime_eslesmeleri[bas_idx].start()
                            bit_pos = kelime_eslesmeleri[dk_son_j].end()
                            if not (
                                _aralik_cakisir_mi(bas_pos, bit_pos, engeller)
                                or _aralik_cakisir_mi(bas_pos, bit_pos, kullanilan_araliklar)
                            ):
                                x_yuzey = metin[bas_pos:bit_pos]
                                uygun_saat = [
                                    y_tam
                                    for y_tam in _yazi_saat_alternatifleri_uret(
                                        saat_val, dk_val, saat_sifirli, dk_sifirli, rng
                                    )
                                    if tr_lower(y_tam) != tr_lower(x_yuzey) and _y_gecerli_mi(y_tam, temiz_kucuk)
                                ]
                                if uygun_saat:
                                    adaylar.append((bas_pos, bit_pos, x_yuzey, uygun_saat, "yazi"))
                                    kullanilan_araliklar.append((bas_pos, bit_pos))
                                    i = dk_son_j + 1
                                    continue

        # Sonraki kelime "buçuk" mu?
        bucuk = False
        son_j = en_uzun_j
        if (
            not yuzde_on
            and son_j + 1 < len(kelime_eslesmeleri)
            and metin[kelime_eslesmeleri[son_j].end() : kelime_eslesmeleri[son_j + 1].start()].strip() == ""
            and "\n" not in metin[kelime_eslesmeleri[son_j].end() : kelime_eslesmeleri[son_j + 1].start()]
            and tr_lower(kelime_eslesmeleri[son_j + 1].group(0)) == "buçuk"
            and en_uzun_deger <= 20
        ):
            bucuk = True
            son_j += 1

        # Tek başına belirsiz "bir" veya "yüz": yalnız hemen ardından uygun ölçü/sayılabilir birim geliyorsa sayı say
        sonraki_kelime = ""
        if son_j + 1 < len(kelime_eslesmeleri):
            ara_sonra = metin[kelime_eslesmeleri[son_j].end() : kelime_eslesmeleri[son_j + 1].start()]
            if ara_sonra.strip() == "" and "\n" not in ara_sonra:
                sonraki_kelime = tr_lower(kelime_eslesmeleri[son_j + 1].group(0))

        tek_kelime = (son_j == i) and not yuzde_on
        if tek_kelime and w_i == "bir":
            if onceki_kelime in _BIR_ONCESI_YASAK or sonraki_kelime not in _BIR_BIRIMLERI:
                i = son_j + 1
                continue
        elif tek_kelime and w_i == "yüz" and sonraki_kelime not in _SAYI_BIRIMLERI:
            i = son_j + 1
            continue

        bas_pos = kelime_eslesmeleri[bas_idx].start()
        bit_pos = kelime_eslesmeleri[son_j].end()
        if _aralik_cakisir_mi(bas_pos, bit_pos, engeller) or _aralik_cakisir_mi(bas_pos, bit_pos, kullanilan_araliklar):
            i = son_j + 1
            continue

        x_yuzey = metin[bas_pos:bit_pos]
        cok_kelimeli_hedef = len(x_yuzey.split()) >= 2
        alt_min, alt_max = _buyukluk_araligi(en_uzun_deger) if en_uzun_deger > 0 else (1, 9)
        uygun = []
        for yeni_d in _sayi_alternatifleri_uret(en_uzun_deger, rng):
            if yuzde_on and yeni_d > 100:
                continue
            if en_uzun_deger > 0 and not (alt_min <= yeni_d <= alt_max):
                continue
            y_temel = _int_to_turkce(yeni_d)
            if yuzde_on:
                y_tam = f"yüzde {y_temel}"
            elif bucuk:
                y_tam = f"{y_temel} buçuk"
            else:
                y_tam = y_temel
            if cok_kelimeli_hedef and len(y_tam.split()) < 2:
                continue
            if tr_lower(y_tam) == tr_lower(x_yuzey):
                continue
            if _y_gecerli_mi(y_tam, temiz_kucuk):
                uygun.append(y_tam)

        if uygun:
            adaylar.append((bas_pos, bit_pos, x_yuzey, uygun, "yazi"))
            kullanilan_araliklar.append((bas_pos, bit_pos))
        i = son_j + 1

    return adaylar


def _sayi_duzeltme_uygula(
    metin: str,
    temiz_referans: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    rng: random.Random,
    yasak_araliklar: list[tuple[int, int]],
    *,
    zincir_uzunluk: int | None = None,
) -> tuple[str, dict[str, Any] | None]:
    """Sayı veya miktar (rakam/yazı, çok kelimeli dahil) için tekli veya zincir düzeltme uygular."""
    temiz_kucuk = tr_lower(temiz_referans)
    terim_araliklari = _korunan_araliklar_bul(
        metin, _tum_terim_yuzeyleri(kullanilan_terimler)
    )
    engeller = list(yasak_araliklar) + terim_araliklari + _sey_korunan_araliklar(metin)
    adaylar = _sayi_adaylari_bul(metin, temiz_kucuk, engeller, rng)
    if not adaylar:
        return metin, None

    # Eğer zincir istendiyse yeterli Y'ye sahip adayları öne al
    if zincir_uzunluk is not None and zincir_uzunluk >= 2:
        yeterli = [a for a in adaylar if len(a[3]) >= zincir_uzunluk]
        if yeterli:
            adaylar = yeterli

    # Çok kelimeli sayı hedefi varsa tek kelimelik hedefe göre öncelik ver
    cok_kelimeli = [a for a in adaylar if len(a[2].split()) >= 2]
    if cok_kelimeli:
        adaylar = cok_kelimeli

    bas, bit, x_metin, uygun_yler, alt_tur = rng.choice(adaylar)
    if zincir_uzunluk is not None:
        adim = min(max(1, zincir_uzunluk), min(3, len(uygun_yler)))
    else:
        r = rng.random()
        if len(uygun_yler) >= 3 and r < 0.16:
            adim = 3
        elif len(uygun_yler) >= 2 and r < 0.58:
            adim = 2
        else:
            adim = 1

    secilen_yler = rng.sample(uygun_yler, k=adim)
    if adim == 1:
        tek_havuz = ["yok", "yok dur", "pardon", "hayır", "değil pardon", "bekle", "yanlış söyledim", "yok yok"]
        isaretler = [rng.choice(tek_havuz)]
    elif adim == 2 and rng.random() < 0.45:
        # Özellikle doğal "Y1 yok Y2 yok dur X" biçimini sık üret
        isaretler = ["yok", rng.choice(["yok dur", "hatta dur", "pardon", "yok yok"])]
    else:
        isaretler = []
        for idx in range(adim):
            havuz = ZINCIR_SON_ISARETLER if idx == adim - 1 else ZINCIR_ILK_ISARETLER
            aday_m = [m for m in havuz if not isaretler or m != isaretler[-1]]
            isaretler.append(rng.choice(aday_m or havuz))

    cumle_basi = _cumle_basinda_mi(metin, bas)
    y_gosterler = [
        tr_capitalize(y) if (idx == 0 and cumle_basi) else y
        for idx, y in enumerate(secilen_yler)
    ]
    x_goster = x_metin
    if cumle_basi and x_goster and x_goster[0].isalpha() and not _camel_veya_kisaltma_mi(x_goster):
        x_goster = _tr_uncapitalize_first(x_goster)

    sablon = _zincir_birlestir(y_gosterler, isaretler, x_goster, rng)
    yeni_metin = metin[:bas] + sablon + metin[bit:]
    return yeni_metin, {
        "tur": "sayi_duzeltme",
        "alt_tur": alt_tur,
        "yanlis": y_gosterler[0],
        "yanlislar": y_gosterler,
        "isaret": isaretler[-1],
        "isaretler": isaretler,
        "dogru": x_metin,
        "adim_sayisi": adim,
        "eklenen": sablon,
    }


def _cumle_kipini_sez(cumle: str) -> str:
    """Cümledeki son fiilin çekim kalıbını döndürür (bulunamazsa 'i1p')."""
    kelimeler = re.findall(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", cumle)
    for k in reversed(kelimeler):
        fiil = _fiil_tani_v11(k)
        if fiil:
            return fiil[1]
    return "i1p"


def _vazgecilen_cumle_uret(
    cumle: str,
    temiz_kucuk: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    terim_havuzu: Any,
    rng: random.Random,
) -> tuple[str, list[str]] | None:
    """Temiz cümlenin konusuna uyan, yüklemi/nesnesi değiştirilmiş ama temizde olmayan bir öneri üretir."""
    kelimeler = re.findall(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", cumle)
    if len(kelimeler) < 2:
        return None
    kip = _cumle_kipini_sez(cumle)
    hedef_kip = kip if kip in {"i1p", "i1s", "f1p", "f1s", "s1p", "s1s", "r1p", "r1s", "g1p", "g1s", "imp2s"} else "i1p"

    adaylar: list[tuple[str, list[str], int]] = []  # (metin, yeni_kelimeler, ortak_sayisi)

    # 1) Doğrudan cümle içi kelime/yüklem/nesne dönüşümü (kısa-orta cümlelerde)
    if len(kelimeler) <= 9:
        yeni_sozler: list[str] = []
        degisen: list[str] = []
        fiil_degisti = False
        for k in kelimeler:
            if _sey_ailesi_mi(k):
                yeni_sozler.append(k)
                continue
            isim = _isim_tani_v11(k)
            if isim:
                kok, ek, idi, grup = isim
                uygun = [
                    _isim_ek_uygula_v11(g, ek, idi)
                    for g in grup
                    if g != kok and " " not in g and not _kok_temizde_var_mi(g, temiz_kucuk)
                ]
                uygun = [u for u in uygun if not _kelime_temizde_var_mi(u, temiz_kucuk)]
                if uygun:
                    sec = rng.choice(uygun)
                    yeni_sozler.append(sec)
                    degisen.append(sec)
                    continue
            fiil = _fiil_tani_v11(k)
            if fiil:
                kok, f_kalip, grup = fiil
                uygun = []
                for g in grup:
                    if g == kok or _kok_temizde_var_mi(g, temiz_kucuk):
                        continue
                    cek = _fiil_cekimle_v11(g, f_kalip)
                    if cek != tr_lower(k) and not _kelime_temizde_var_mi(cek, temiz_kucuk):
                        uygun.append(cek)
                if uygun:
                    sec = rng.choice(uygun)
                    yeni_sozler.append(sec)
                    degisen.append(sec)
                    fiil_degisti = True
                    continue
            yeni_sozler.append(k)

        if len(degisen) >= 2 or (fiil_degisti and len(degisen) >= 1 and len(kelimeler) <= 4):
            taslak = " ".join(yeni_sozler)
            if not _kelime_temizde_var_mi(taslak, temiz_kucuk):
                ortak = sum(
                    1 for w in yeni_sozler
                    if len(w) >= 3 and _kelime_temizde_var_mi(w, temiz_kucuk)
                )
                adaylar.append((taslak, degisen, ortak))

    # 2) Cümlenin konu/yüklem anahtar sözcüklerinden türetilen aynı konu önerileri (sıfır örtüşme öncelikli)
    cumle_kokler: set[str] = {tr_lower(k) for k in kelimeler}
    for k in kelimeler:
        isim = _isim_tani_v11(k)
        if isim:
            cumle_kokler.add(isim[0])
        fiil = _fiil_tani_v11(k)
        if fiil:
            cumle_kokler.add(fiil[0])

    eslesen_oneriler: list[tuple[str, str]] = []
    for anahtarlar, oneriler in _KONU_VAZGECME_ONERILERI:
        if cumle_kokler & anahtarlar:
            eslesen_oneriler.extend(oneriler)
    if not eslesen_oneriler:
        eslesen_oneriler = list(_GENEL_VAZGECME_ONERILERI)

    for nesne, fiil_kok in eslesen_oneriler:
        if _kok_temizde_var_mi(fiil_kok, temiz_kucuk):
            continue
        fiil_yuzey = _fiil_cekimle_v11(fiil_kok, hedef_kip)
        oneri = f"{nesne} {fiil_yuzey}".strip()
        if _kelime_temizde_var_mi(oneri, temiz_kucuk):
            continue
        parcalar = re.findall(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", oneri)
        if any(len(p) >= 3 and _kelime_temizde_var_mi(p, temiz_kucuk) for p in parcalar):
            continue
        adaylar.append((oneri, parcalar, 0))

    if not adaylar:
        return None

    sifir_ortak = [a for a in adaylar if a[2] == 0]
    secim_havuzu = sifir_ortak if sifir_ortak else adaylar
    metin_sec, degisen_sec, _ = rng.choice(secim_havuzu)
    return metin_sec, degisen_sec


def _obek_vazgecme_uygula(
    metin: str,
    temiz_referans: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    terim_havuzu: Any,
    rng: random.Random,
    yasak_araliklar: list[tuple[int, int]],
    *,
    v12: bool = False,
) -> tuple[str, dict[str, Any] | None]:
    """Cümle düzeyinde vazgeçme: '<vazgeçilen öneri> <vazgeçme işareti> <asıl cümle>'."""
    temiz_kucuk = tr_lower(temiz_referans)
    if v12:
        cumle_araliklari = _cumlelere_bol(metin)
    else:
        cumle_araliklari = [(cm.start(), cm.end(), cm.group(0).strip()) for cm in re.finditer(r"[^.?!\n]+[.?!]?", metin)]
    uygun: list[tuple[int, int, str, str, list[str]]] = []

    for c_bas, c_bit, s in cumle_araliklari:
        if _aralik_cakisir_mi(c_bas, c_bit, yasak_araliklar):
            continue
        if len(s.split()) < 2:
            continue
        sonuc = _vazgecilen_cumle_uret(s, temiz_kucuk, kullanilan_terimler, terim_havuzu, rng)
        if sonuc:
            uygun.append((c_bas, c_bit, s, sonuc[0], sonuc[1]))

    if not uygun:
        return metin, None

    c_bas, c_bit, s, vazgecilen, yanlis_kelimeler = rng.choice(uygun)
    isaret = rng.choice(VAZGECME_ISARETLERI_V12 if v12 else VAZGECME_ISARETLERI)
    vazgecilen_goster = tr_capitalize(vazgecilen)

    ilk_kelime_m = re.match(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", s)
    terim_basi = _terimle_baslar_mi(s, kullanilan_terimler)
    s_kucuk = s
    if ilk_kelime_m and not terim_basi and not _camel_veya_kisaltma_mi(ilk_kelime_m.group(0)):
        s_kucuk = _tr_uncapitalize_first(s)

    stil = rng.choice(["bosluk", "virgul", "nokta"])
    if stil == "bosluk":
        eklenen = f"{vazgecilen_goster} {isaret} {s_kucuk}"
    elif stil == "virgul":
        eklenen = f"{vazgecilen_goster}, {isaret}, {s_kucuk}"
    else:
        eklenen = f"{vazgecilen_goster}. {tr_capitalize(isaret)}, {s_kucuk}"

    ham_parca = metin[c_bas:c_bit]
    bas_bosluk = ham_parca[: len(ham_parca) - len(ham_parca.lstrip())]
    yeni_metin = metin[:c_bas] + bas_bosluk + eklenen + metin[c_bit:]
    return yeni_metin, {
        "tur": "obek_vazgecme",
        "yanlis": vazgecilen_goster,
        "yanlislar": [vazgecilen_goster],
        "yanlis_kelimeler": yanlis_kelimeler,
        "isaret": isaret,
        "dogru": s,
        "eklenen": eklenen,
    }


# --- v1.4: Gerçek içerikli vazgeçme, sonda silme komutu ve seçenek zinciri ---

ISIM_GRUPLARI_V14 = ISIM_GRUPLARI_V11 + [
    ["çay", "kahve", "ıhlamur", "su", "limonata", "ayran", "soda", "salep", "türk kahvesi", "filtre kahve", "meyve suyu"],
    ["makarna", "pilav", "çorba", "salata", "börek", "tost", "pizza", "döner", "sandviç"],
    ["elma", "armut", "muz", "portakal", "domates", "salatalık", "patates", "soğan"],
]

YER_GRUPLARI_V14 = [
    ["İstanbul", "Ankara", "İzmir", "Bursa", "Antalya", "Eskişehir", "Bodrum", "Çeşme"],
    ["Kadıköy", "Beşiktaş", "Üsküdar", "Taksim", "Bakırköy", "Moda", "Karaköy"],
]

_ISIM_SOZLUK_GRUPLARI_V14: dict[str, list[str]] = dict(_ISIM_SOZLUK_GRUPLARI_V11)
for _g in ISIM_GRUPLARI_V14:
    for _k in _g:
        if " " not in _k:
            _ISIM_SOZLUK_GRUPLARI_V14[_k] = _g

_ISIM_CEKIM_SOZLUK_V14: dict[str, tuple[str, str | None, bool, list[str]]] = dict(_ISIM_CEKIM_SOZLUK_V11)
for _kok, _grup in _ISIM_SOZLUK_GRUPLARI_V14.items():
    _ISIM_CEKIM_SOZLUK_V14[_kok] = (_kok, None, False, _grup)
    for _ek in _ISIM_EK_LISTESI:
        _b1 = ek_ekle(_kok, _kok, _ek, kesme=False, yumusat=True)
        _b2 = ek_ekle(_kok, _kok, _ek, kesme=False, yumusat=False)
        _ISIM_CEKIM_SOZLUK_V14[_b1] = (_kok, _ek, False, _grup)
        _ISIM_CEKIM_SOZLUK_V14.setdefault(_b2, (_kok, _ek, False, _grup))
        if _ek == "de":
            _idi1 = _b1 + ("ydı" if _b1.endswith("a") else "ydi")
            _idi2 = _b2 + ("ydı" if _b2.endswith("a") else "ydi")
            _ISIM_CEKIM_SOZLUK_V14[_idi1] = (_kok, "de", True, _grup)
            _ISIM_CEKIM_SOZLUK_V14.setdefault(_idi2, (_kok, "de", True, _grup))

_YER_AD_GRUPLARI_V14: dict[str, list[str]] = {}
for _yg in YER_GRUPLARI_V14:
    for _y in _yg:
        _YER_AD_GRUPLARI_V14[tr_lower(_y)] = _yg


def _isim_tani_v14(kelime: str) -> tuple[str, str | None, bool, list[str]] | None:
    """v1.4: genişletilmiş isim/içecek/yiyecek/gün/sıfat gruplarıyla ek çözümleme."""
    return _ISIM_CEKIM_SOZLUK_V14.get(tr_lower(kelime))


_DONOR_BAS_YASAK = {
    "merhaba", "selam", "arkadaşlar", "kanka", "hocam", "teşekkür", "teşekkürler",
    "görüşürüz", "hoşça", "evet", "hayır", "tamam", "peki", "bunun", "dolayısıyla",
    "ayrıca", "sonuç", "özetle", "kısacası", "ondan", "bundan", "böylece", "şimdiden",
}
_DONOR_ICERIK_YASAK = (
    "boş ver", "vazgeçtim", "onu sil", "bunu sil", "bunu yazma", "onu yazma",
    "son cümleyi", "unut onu", "onu geç", "pardon", "yanlış dedim", "yanlış söyledim",
)
_TR_ISLEV_KELIMELERI = {
    "için", "daha", "sonra", "önce", "fakat", "çünkü", "ancak", "olarak", "kadar",
    "gibi", "böyle", "şöyle", "bunu", "şunu", "oraya", "burada", "şimdi", "zaten",
    "biraz", "hemen", "tekrar", "birlikte", "sadece", "yalnız", "belki", "acaba",
    "diye", "göre", "karşı", "doğru", "kendi", "diğer", "başka", "bütün", "tüm",
    "herkes", "hiçbir", "birkaç", "birçok", "aynı", "yine", "hala", "hâlâ", "artık",
    "eğer", "şayet", "gerçi", "olsa", "olur", "oldu", "olan", "var", "yok", "değil",
}


def _donor_cumle_uygun_mu(cumle: str) -> bool:
    """Başka paragraftan alınacak donor cümlenin kişi/yer uyumsuzluğu yaratmadan tek başına durabilmesini denetler."""
    s = cumle.strip()
    if not s or s.endswith("?"):
        return False
    if "{kisi" in s or "{yer" in s:
        return False
    sozler = s.split()
    if not (5 <= len(sozler) <= 15):
        return False
    ilk_temiz = re.sub(r"[^A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]", "", tr_lower(sozler[0]))
    if not ilk_temiz or ilk_temiz in _DONOR_BAS_YASAK:
        return False
    sk = tr_lower(s)
    if sk.startswith(("bu yüzden", "o yüzden", "bu nedenle", "o nedenle", "bunun için", "bunun üzerine")):
        return False
    if any(yasak in sk for yasak in _DONOR_ICERIK_YASAK):
        return False
    # Cümle ortasında yuva dışı büyük harfli özel ad (kişi/yer adı) varsa uyumsuzluk riski nedeniyle atla
    yuvasiz = YUVA_RE.sub("yuva", s)
    y_sozler = yuvasiz.split()
    for w in y_sozler[1:]:
        temiz_w = re.sub(r"^[^A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", "", w)
        if temiz_w and temiz_w[0].isupper() and not _camel_veya_kisaltma_mi(temiz_w):
            return False
    return True


def cumle_havuzu_olustur(paragraflar: Sequence[dict[str, Any] | str]) -> dict[str, Any]:
    """v1.4: Aynı bölümdeki paragraflardan türe göre indekslenmiş gerçek donor cümle havuzu kurar."""
    tur_haritasi: dict[str, list[tuple[str | None, str]]] = {}
    tumu: list[tuple[str | None, str | None, str]] = []
    for idx, p in enumerate(paragraflar):
        if isinstance(p, str):
            pid: str | None = f"str-{idx}"
            ptur: str | None = None
            metin = p
        else:
            pid = p.get("id")
            ptur = p.get("tur")
            metin = p.get("metin", "")
        for _, _, cumle in _cumlelere_bol(metin):
            if not _donor_cumle_uygun_mu(cumle):
                continue
            tumu.append((pid, ptur, cumle))
            if ptur:
                tur_haritasi.setdefault(ptur, []).append((pid, cumle))
    return {"tur_haritasi": tur_haritasi, "tumu": tumu}


def _icerik_kelimeleri(metin: str) -> list[str]:
    return [
        w
        for w in re.findall(r"[a-zçğıöşüâîû]+", tr_lower(metin))
        if len(w) >= 4 and w not in _TR_ISLEV_KELIMELERI
    ]


def _donordan_vazgecilen_cumle_sec(
    kaynak_id: str | None,
    kaynak_tur: str | None,
    cumle_havuzu: dict[str, Any] | None,
    temiz_kucuk: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    terim_havuzu: Any,
    rng: random.Random,
) -> tuple[str, list[str]] | None:
    """Aynı bölümdeki/türdeki başka bir paragraftan 5–15 kelimelik, temizde geçmeyen gerçek cümle seçer."""
    if not cumle_havuzu:
        return None
    tur_haritasi = cumle_havuzu.get("tur_haritasi") or {}
    tumu = cumle_havuzu.get("tumu") or []
    aday_kaynak = [
        (pid, c) for pid, c in tur_haritasi.get(kaynak_tur, []) if kaynak_id is None or pid != kaynak_id
    ]
    if len(aday_kaynak) < 3:
        aday_kaynak = [(pid, c) for pid, _, c in tumu if kaynak_id is None or pid != kaynak_id]
    if not aday_kaynak:
        return None

    kullanilan_adlar = {tr_lower(t["terim"]) for t in kullanilan_terimler if t.get("terim")}
    tum_havuz = _tum_havuz_listesi(terim_havuzu) if terim_havuzu else []
    filtrelenmis_havuz = [
        h
        for h in tum_havuz
        if tr_lower(h["terim"]) not in kullanilan_adlar
        and not _kelime_temizde_var_mi(h["terim"], temiz_kucuk)
    ]

    ornek_adet = min(24, len(aday_kaynak))
    secilen_indeksler = rng.sample(range(len(aday_kaynak)), k=ornek_adet)
    for idx in secilen_indeksler:
        _, ham_cumle = aday_kaynak[idx]
        if "{" in ham_cumle:
            if not filtrelenmis_havuz:
                continue
            try:
                dolu, _ = doldur(ham_cumle, filtrelenmis_havuz, rng)
            except ValueError:
                continue
        else:
            dolu = ham_cumle

        obek = dolu.strip().rstrip(".!").strip()
        sozler = obek.split()
        if not (5 <= len(sozler) <= 15):
            continue
        if "{" in obek:
            continue
        if _terim_icerir_mi(obek, kullanilan_terimler):
            continue
        if _kelime_temizde_var_mi(obek, temiz_kucuk) or tr_lower(obek) in temiz_kucuk:
            continue

        icerik = _icerik_kelimeleri(obek)
        if len(icerik) < 2:
            continue
        ayirt_edici = [w for w in icerik if not _kelime_temizde_var_mi(w, temiz_kucuk)]
        ortak_oran = 1.0 - (len(ayirt_edici) / len(icerik))
        if len(ayirt_edici) < 2 or ortak_oran > 0.35:
            continue
        # Tekrarsız ayırt edici kelimeler
        benzersiz_ayirt: list[str] = []
        for w in ayirt_edici:
            if w not in benzersiz_ayirt:
                benzersiz_ayirt.append(w)
        return obek, benzersiz_ayirt

    return None


_PLAN_ZAMAN_ONEKLERI_V14 = [
    "yarın sabah",
    "yarın akşam",
    "hafta sonu",
    "öğleden sonra",
    "akşam üstü",
    "bir ara",
    "önce erkenden",
]


def _cumle_degistirerek_vazgecilen_uret_v14(
    cumle: str,
    temiz_kucuk: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    terim_havuzu: Any,
    rng: random.Random,
) -> tuple[str, list[str]] | None:
    """v1.4: Hedef cümlenin/yan cümlenin nesne, yer, gün, sayı veya yüklemini değiştirerek 5–15 kelimelik öbek üretir."""
    temiz_c = cumle.strip().rstrip(".?!").strip()
    if not temiz_c:
        return None
    # Çok uzun cümlelerde anlamlı bir yan cümle/kesit seç (5–14 kelime)
    sozler_ham = temiz_c.split()
    aday_parcalar: list[str] = []
    if 3 <= len(sozler_ham) <= 15:
        aday_parcalar.append(temiz_c)
    if len(sozler_ham) > 12:
        for klauz in re.split(r"[,;]", temiz_c):
            ks = klauz.strip()
            if 5 <= len(ks.split()) <= 15:
                aday_parcalar.append(ks)
    if not aday_parcalar:
        return None

    turlere_gore = _havuzu_normallestir(terim_havuzu) if terim_havuzu else {}
    duyulan_yasak = {
        tr_lower(d) for t in kullanilan_terimler for d in t.get("duyulan", [])
    }

    rng.shuffle(aday_parcalar)
    for parca in aday_parcalar:
        metin_calis = parca
        degisen: list[str] = []
        fiil_degisti = False

        # Önce varsa kullanılan terimleri başka terimlerle değiştir
        terim_temizlendi = True
        for t in kullanilan_terimler:
            tur = t.get("tur", "urun")
            havuz_aday = list(turlere_gore.get(tur, [])) + list(YEDEK_TERIMLER.get(tur, []))
            for yuzey, ek in _terim_gecis_ciftleri(t):
                if yuzey and re.search(rf"(?<!\w){re.escape(yuzey)}(?!\w)", metin_calis):
                    alternatifler = []
                    for h in havuz_aday:
                        h_ad = h["terim"]
                        if tr_lower(h_ad) == tr_lower(t["terim"]) or tr_lower(h_ad) in duyulan_yasak:
                            continue
                        if _kelime_temizde_var_mi(h_ad, temiz_kucuk):
                            continue
                        y_yuz = ek_ekle(
                            h_ad, h.get("okunus") or tr_lower(h_ad), ek, kesme=True, iyelik=bool(h.get("iyelik", False))
                        )
                        if not _kelime_temizde_var_mi(y_yuz, temiz_kucuk):
                            alternatifler.append(y_yuz)
                    if not alternatifler:
                        terim_temizlendi = False
                        break
                    sec_t = rng.choice(alternatifler)
                    metin_calis = re.sub(rf"(?<!\w){re.escape(yuzey)}(?!\w)", sec_t, metin_calis)
                    degisen.append(sec_t)
            if not terim_temizlendi:
                break
        if not terim_temizlendi or _terim_icerir_mi(metin_calis, kullanilan_terimler):
            continue

        # Sözcük düzeyinde isim/yer/gün/sıfat/fiil ve rakam değiştirme
        yeni_tokenlar: list[str] = []
        for token in metin_calis.split():
            # Önce kesmeli yer adı kontrolü (ör. Kadıköy'de -> Beşiktaş'ta)
            yer_m = re.match(r"^([A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+)(?:'([a-zçğıöşü]+))?([,;:]*)$", token)
            if yer_m and tr_lower(yer_m.group(1)) in _YER_AD_GRUPLARI_V14:
                y_govde, y_ek_str, y_nokt = yer_m.group(1), yer_m.group(2), yer_m.group(3)
                y_grup = _YER_AD_GRUPLARI_V14[tr_lower(y_govde)]
                ek_kod = None
                if y_ek_str:
                    for k_ek in GECERLI_EKLER:
                        if ek_olustur(y_govde, k_ek) == tr_lower(y_ek_str):
                            ek_kod = k_ek
                            break
                if not y_ek_str or ek_kod is not None:
                    uygun_y = []
                    for aday_y in y_grup:
                        if tr_lower(aday_y) == tr_lower(y_govde) or _kelime_temizde_var_mi(aday_y, temiz_kucuk):
                            continue
                        b_y = ek_ekle(aday_y, tr_lower(aday_y), ek_kod, kesme=True) if ek_kod else aday_y
                        if not _kelime_temizde_var_mi(b_y, temiz_kucuk):
                            uygun_y.append(b_y)
                    if uygun_y:
                        sec = rng.choice(uygun_y)
                        yeni_tokenlar.append(sec + y_nokt)
                        degisen.append(sec)
                        continue

            # Rakam (ör. 15'te -> 17'de)
            rak_m = re.match(r"^(\d{1,4})(?:'([a-zçğıöşü]+))?([,;:]*)$", token)
            if rak_m:
                deger = int(rak_m.group(1))
                r_ek_str, r_nokt = rak_m.group(2), rak_m.group(3)
                ek_kod = None
                if r_ek_str:
                    for k_ek in GECERLI_EKLER:
                        if ek_olustur(_sayi_okunus(deger), k_ek) == tr_lower(r_ek_str):
                            ek_kod = k_ek
                            break
                if not r_ek_str or ek_kod is not None:
                    alts = _sayi_alternatifleri_uret(deger, rng)
                    sec_r = None
                    for yd in alts:
                        ys = str(yd)
                        if _kelime_temizde_var_mi(ys, temiz_kucuk):
                            continue
                        yt = ek_ekle(ys, _sayi_okunus(yd), ek_kod, kesme=True) if ek_kod else ys
                        if not _kelime_temizde_var_mi(yt, temiz_kucuk):
                            sec_r = yt
                            break
                    if sec_r:
                        yeni_tokenlar.append(sec_r + r_nokt)
                        degisen.append(sec_r)
                        continue

            kel_m = re.match(r"^([A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+)([,;:]*)$", token)
            if not kel_m:
                yeni_tokenlar.append(token)
                continue
            k, nokt = kel_m.group(1), kel_m.group(2)
            if _sey_ailesi_mi(k):
                yeni_tokenlar.append(token)
                continue

            isim = _isim_tani_v14(k)
            if isim:
                kok, ek, idi, grup = isim
                uygun = [
                    _isim_ek_uygula_v11(g, ek, idi)
                    for g in grup
                    if g != kok and " " not in g and not _kok_temizde_var_mi(g, temiz_kucuk)
                ]
                uygun = [u for u in uygun if not _kelime_temizde_var_mi(u, temiz_kucuk)]
                if uygun:
                    sec = rng.choice(uygun)
                    if k[0].isupper() and not _camel_veya_kisaltma_mi(k):
                        sec = tr_capitalize(sec)
                    yeni_tokenlar.append(sec + nokt)
                    degisen.append(sec)
                    continue

            fiil = _fiil_tani_v11(k)
            if fiil:
                kok, f_kalip, grup = fiil
                uygun = []
                for g in grup:
                    if g == kok or _kok_temizde_var_mi(g, temiz_kucuk):
                        continue
                    cek = _fiil_cekimle_v11(g, f_kalip)
                    if cek != tr_lower(k) and not _kelime_temizde_var_mi(cek, temiz_kucuk):
                        uygun.append(cek)
                if uygun:
                    sec = rng.choice(uygun)
                    if k[0].isupper() and not _camel_veya_kisaltma_mi(k):
                        sec = tr_capitalize(sec)
                    yeni_tokenlar.append(sec + nokt)
                    degisen.append(sec)
                    fiil_degisti = True
                    continue

            yeni_tokenlar.append(token)

        if len(degisen) < 2 and not (fiil_degisti and len(degisen) >= 1):
            continue

        # Kısa (3–4 kelimelik) cümleyi doğal zaman/bağlam önekiyle 5+ kelimeye tamamla
        if len(yeni_tokenlar) < 5:
            uygun_onek = [
                o for o in _PLAN_ZAMAN_ONEKLERI_V14
                if not any(_kelime_temizde_var_mi(p, temiz_kucuk) for p in o.split())
            ]
            if uygun_onek:
                onek = rng.choice(uygun_onek)
                if yeni_tokenlar and yeni_tokenlar[0][0].isupper() and not _camel_veya_kisaltma_mi(yeni_tokenlar[0]):
                    yeni_tokenlar[0] = _tr_uncapitalize_first(yeni_tokenlar[0])
                yeni_tokenlar = onek.split() + yeni_tokenlar
                degisen.extend(onek.split())

        if not (5 <= len(yeni_tokenlar) <= 15):
            continue

        taslak = " ".join(yeni_tokenlar).strip(",;:")
        if not _kelime_temizde_var_mi(taslak, temiz_kucuk) and tr_lower(taslak) not in temiz_kucuk:
            ayirt = [w for w in degisen if len(w) >= 2 and not _kelime_temizde_var_mi(w, temiz_kucuk)]
            if ayirt:
                return taslak, ayirt

    return None


def _obek_vazgecme_uygula_v14(
    metin: str,
    temiz_referans: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    terim_havuzu: Any,
    rng: random.Random,
    yasak_araliklar: list[tuple[int, int]],
    ayar: dict[str, Any],
    *,
    sonda_silme_var: bool = False,
    konum_zorla: str | None = None,
) -> tuple[str, dict[str, Any] | None]:
    """v1.4 gerçek içerikli vazgeçme: donor cümle / değiştirilmiş cümle (5–15 kelime) + ~%40 sonda silme komutu."""
    temiz_kucuk = tr_lower(temiz_referans)
    cumle_araliklari = _cumlelere_bol(metin)
    if not cumle_araliklari:
        return metin, None

    kaynak_id = ayar.get("_kaynak_id")
    kaynak_tur = ayar.get("_kaynak_tur")
    cumle_havuzu = ayar.get("cumle_havuzu")
    if cumle_havuzu is None and ayar.get("paragraf_havuzu"):
        cumle_havuzu = cumle_havuzu_olustur(ayar["paragraf_havuzu"])

    # Konum seçimi: ~%40 metnin sonunda silme komutu, ~%35 cümle içi, ~%25 alternatif plan öncesi
    son_cumle_metin = cumle_araliklari[-1][2]
    son_izinli = (not sonda_silme_var) and (son_cumle_metin not in _SORU_KORUMA_SONU_SET)

    if konum_zorla in ("son", "cumle_ici", "plan_oncesi"):
        konum = konum_zorla
        if konum == "son" and not son_izinli:
            return metin, None
    else:
        r_konum = rng.random()
        if son_izinli and r_konum < 0.35:
            konum = "son"
        elif r_konum < 0.70:
            konum = "cumle_ici"
        else:
            konum = "plan_oncesi"

    # Hedef cümle seçimi
    if konum == "son":
        hedef_c_bas, hedef_c_bit, hedef_s = cumle_araliklari[-1]
    else:
        uygun_cumleler = [
            (cb, ce, cs)
            for cb, ce, cs in cumle_araliklari
            if len(cs.split()) >= 2 and not _aralik_cakisir_mi(cb, ce, yasak_araliklar)
        ]
        if not uygun_cumleler:
            if son_izinli and konum_zorla is None:
                konum = "son"
                hedef_c_bas, hedef_c_bit, hedef_s = cumle_araliklari[-1]
            else:
                return metin, None
        else:
            hedef_c_bas, hedef_c_bit, hedef_s = rng.choice(uygun_cumleler)

    # Vazgeçilecek öbeğin kaynağı: donor (~%58), değiştirilmiş (~%31), hazır kalıp (<= ~%11)
    kaynak_zorla = ayar.get("vazgecme_kaynagi")
    if kaynak_zorla in ("donor", "degistirilmis", "hazir_kalip"):
        sira = [kaynak_zorla]
    elif cumle_havuzu:
        r_kaynak = rng.random()
        if konum == "plan_oncesi":
            if r_kaynak < 0.48:
                sira = ["degistirilmis", "donor", "hazir_kalip"]
            elif r_kaynak < 0.89:
                sira = ["donor", "degistirilmis", "hazir_kalip"]
            else:
                sira = ["hazir_kalip", "degistirilmis", "donor"]
        else:
            if r_kaynak < 0.60:
                sira = ["donor", "degistirilmis", "hazir_kalip"]
            elif r_kaynak < 0.89:
                sira = ["degistirilmis", "donor", "hazir_kalip"]
            else:
                sira = ["hazir_kalip", "donor", "degistirilmis"]
    else:
        if rng.random() < 0.88:
            sira = ["degistirilmis", "hazir_kalip"]
        else:
            sira = ["hazir_kalip", "degistirilmis"]

    vazgecilen: str | None = None
    yanlis_kelimeler: list[str] = []
    secilen_kaynak = ""

    for k_tur in sira:
        if k_tur == "donor":
            sonuc = _donordan_vazgecilen_cumle_sec(
                kaynak_id, kaynak_tur, cumle_havuzu, temiz_kucuk, kullanilan_terimler, terim_havuzu, rng
            )
            if sonuc:
                vazgecilen, yanlis_kelimeler = sonuc
                secilen_kaynak = "donor"
                break
        elif k_tur == "degistirilmis":
            # Önce hedef cümlede dene, olmazsa paragraftaki diğer cümlelerde dene
            denenecek_cumleler = [hedef_s] + [cs for _, _, cs in cumle_araliklari if cs != hedef_s]
            for dc in denenecek_cumleler:
                sonuc = _cumle_degistirerek_vazgecilen_uret_v14(
                    dc, temiz_kucuk, kullanilan_terimler, terim_havuzu, rng
                )
                if sonuc:
                    vazgecilen, yanlis_kelimeler = sonuc
                    secilen_kaynak = "degistirilmis"
                    break
            if vazgecilen:
                break
        else:
            sonuc = _vazgecilen_cumle_uret(hedef_s, temiz_kucuk, kullanilan_terimler, terim_havuzu, rng)
            if sonuc:
                vazgecilen, yanlis_kelimeler = sonuc
                secilen_kaynak = "hazir_kalip"
                break

    if not vazgecilen:
        return metin, None

    vazgecilen_goster = tr_capitalize(vazgecilen.strip().rstrip(".?!"))

    if konum == "son":
        # Metnin son cümlesinden sonra vazgeçilen öbek + silme komutu ekle
        kalip_secenekleri = [
            ("diyecektim ama boş ver onu sil", f"{vazgecilen_goster} diyecektim ama boş ver onu sil."),
            ("diyecektim ama boş ver onu sil", f"{vazgecilen_goster} diyecektim ama boş ver, onu sil."),
            ("neyse bunu yazma", f"{vazgecilen_goster}, neyse bunu yazma."),
            ("neyse boş ver bunu yazma", f"{vazgecilen_goster}, neyse boş ver bunu yazma."),
            ("bunu sil", f"{vazgecilen_goster}. Bunu sil."),
            ("son cümleyi sil", f"{vazgecilen_goster}. Son cümleyi sil."),
            ("son cümleyi sil", f"{vazgecilen_goster}, son cümleyi sil."),
            ("onu yazma", f"{vazgecilen_goster}. Onu yazma."),
            ("onu yazma", f"{vazgecilen_goster}, onu yazma."),
            ("boş ver onu sil", f"{vazgecilen_goster}, boş ver onu sil."),
        ]
        isaret, eklenen = rng.choice(kalip_secenekleri)
        onceki = metin.rstrip()
        ayirici = " " if (onceki and onceki[-1] in ".?!") else ". "
        yeni_metin = f"{onceki}{ayirici}{eklenen}"
        return yeni_metin, {
            "tur": "obek_vazgecme",
            "konum": "son",
            "sonda_silme": True,
            "obek_kaynagi": secilen_kaynak,
            "yanlis": vazgecilen_goster,
            "yanlislar": [vazgecilen_goster],
            "yanlis_kelimeler": yanlis_kelimeler,
            "isaret": isaret,
            "dogru": hedef_s,
            "eklenen": eklenen,
        }

    # Cümle içi veya alternatif plan öncesi (<öbek> <işaret> <asıl cümle>)
    ilk_kelime_m = re.match(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", hedef_s)
    terim_basi = _terimle_baslar_mi(hedef_s, kullanilan_terimler)
    s_kucuk = hedef_s
    if ilk_kelime_m and not terim_basi and not _camel_veya_kisaltma_mi(ilk_kelime_m.group(0)):
        s_kucuk = _tr_uncapitalize_first(hedef_s)

    if konum == "plan_oncesi":
        isaret = rng.choice(VAZGECME_ISARETLERI_V14_PLAN)
        eklenen = rng.choice(
            [
                f"{vazgecilen_goster} {isaret} {s_kucuk}",
                f"{vazgecilen_goster}, {isaret}, {s_kucuk}",
                f"{vazgecilen_goster}, {isaret}. {hedef_s}",
            ]
        )
    else:
        isaret = rng.choice(VAZGECME_ISARETLERI_V14_ICI)
        if isaret == "neyse onu geç":
            eklenen = rng.choice(
                [
                    f"{vazgecilen_goster}, {isaret}, {s_kucuk}",
                    f"{vazgecilen_goster}, {isaret}. {hedef_s}",
                ]
            )
        else:
            eklenen = rng.choice(
                [
                    f"{vazgecilen_goster} {isaret}, {s_kucuk}",
                    f"{vazgecilen_goster} {isaret}. {hedef_s}",
                    f"{vazgecilen_goster} {isaret} {s_kucuk}",
                ]
            )

    ham_parca = metin[hedef_c_bas:hedef_c_bit]
    bas_bosluk = ham_parca[: len(ham_parca) - len(ham_parca.lstrip())]
    yeni_metin = metin[:hedef_c_bas] + bas_bosluk + eklenen + metin[hedef_c_bit:]
    return yeni_metin, {
        "tur": "obek_vazgecme",
        "konum": konum,
        "sonda_silme": False,
        "obek_kaynagi": secilen_kaynak,
        "yanlis": vazgecilen_goster,
        "yanlislar": [vazgecilen_goster],
        "yanlis_kelimeler": yanlis_kelimeler,
        "isaret": isaret,
        "dogru": hedef_s,
        "eklenen": eklenen,
    }


def _secenek_zinciri_adaylari_topla(
    metin: str,
    temiz_referans: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    terim_havuzu: Any,
    rng: random.Random,
    yasak_araliklar: list[tuple[int, int]],
) -> list[tuple[int, int, str, list[str], str]]:
    """v1.4 seçenek zinciri için isim/nesne, sayı, gün, yer ve terim adaylarını toplar."""
    temiz_kucuk = tr_lower(temiz_referans)
    terim_araliklari = _korunan_araliklar_bul(metin, _tum_terim_yuzeyleri(kullanilan_terimler))
    engeller = list(yasak_araliklar) + _sey_korunan_araliklar(metin)
    adaylar: list[tuple[int, int, str, list[str], str]] = []
    gorulen_aralik: set[tuple[int, int]] = set()

    # 1) Kullanılan terimler
    turlere_gore = _havuzu_normallestir(terim_havuzu) if terim_havuzu else {}
    duyulan_yasak = {tr_lower(d) for t in kullanilan_terimler for d in t.get("duyulan", [])}
    for t in kullanilan_terimler:
        tur = t.get("tur", "urun")
        havuz_aday = list(turlere_gore.get(tur, [])) + list(YEDEK_TERIMLER.get(tur, []))
        for yuzey, gecis_ek in _terim_gecis_ciftleri(t):
            for m in re.finditer(rf"(?<!\w){re.escape(yuzey)}(?!\w)", metin):
                span = (m.start(), m.end())
                if span in gorulen_aralik or _aralik_cakisir_mi(m.start(), m.end(), engeller):
                    continue
                uygun_yler: list[str] = []
                gorulen_h: set[str] = set()
                for h in havuz_aday:
                    h_ad = h["terim"]
                    hk = tr_lower(h_ad)
                    if hk == tr_lower(t["terim"]) or hk in gorulen_h or hk in duyulan_yasak:
                        continue
                    if _kelime_temizde_var_mi(h_ad, temiz_kucuk):
                        continue
                    y_yuz = ek_ekle(
                        h_ad, h.get("okunus") or hk, gecis_ek, kesme=True, iyelik=bool(h.get("iyelik", False))
                    )
                    if not _kelime_temizde_var_mi(y_yuz, temiz_kucuk):
                        gorulen_h.add(hk)
                        uygun_yler.append(y_yuz)
                if uygun_yler:
                    gorulen_aralik.add(span)
                    adaylar.append((m.start(), m.end(), m.group(0), uygun_yler, "terim"))

    # 2) Sayılar (rakam + yazılı)
    for bas, bit, x_metin, uygun_yler, _ in _sayi_adaylari_bul(metin, temiz_kucuk, engeller + terim_araliklari, rng):
        span = (bas, bit)
        if span not in gorulen_aralik and uygun_yler:
            gorulen_aralik.add(span)
            adaylar.append((bas, bit, x_metin, uygun_yler, "sayi"))

    # 3) Özel yer adları (kesmeli veya yalın)
    for m in re.finditer(r"(?<!\w)([A-ZÇĞİÖŞÜ][a-zçğıöşüâîû]+)(?:'([a-zçğıöşü]+))?(?!\w)", metin):
        span = (m.start(), m.end())
        if span in gorulen_aralik or _aralik_cakisir_mi(m.start(), m.end(), engeller + terim_araliklari):
            continue
        govde, ek_str = m.group(1), m.group(2)
        if tr_lower(govde) not in _YER_AD_GRUPLARI_V14:
            continue
        grup = _YER_AD_GRUPLARI_V14[tr_lower(govde)]
        ek_kod = None
        if ek_str:
            for k_ek in GECERLI_EKLER:
                if ek_olustur(govde, k_ek) == tr_lower(ek_str):
                    ek_kod = k_ek
                    break
            if ek_kod is None:
                continue
        uygun_yler = []
        for g in grup:
            if tr_lower(g) == tr_lower(govde) or _kelime_temizde_var_mi(g, temiz_kucuk):
                continue
            y_tam = ek_ekle(g, tr_lower(g), ek_kod, kesme=True) if ek_kod else g
            if not _kelime_temizde_var_mi(y_tam, temiz_kucuk):
                uygun_yler.append(y_tam)
        if uygun_yler:
            gorulen_aralik.add(span)
            adaylar.append((m.start(), m.end(), m.group(0), uygun_yler, "yer"))

    # 4) İsim / nesne / içecek / yiyecek / gün / ay / zaman (_isim_tani_v14)
    for m in re.finditer(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", metin):
        span = (m.start(), m.end())
        if span in gorulen_aralik or _aralik_cakisir_mi(m.start(), m.end(), engeller + terim_araliklari):
            continue
        kelime = m.group(0)
        if len(kelime) < 2 or _sey_ailesi_mi(kelime):
            continue
        isim_sonuc = _isim_tani_v14(kelime)
        if not isim_sonuc:
            continue
        kok, ek, idi, grup = isim_sonuc
        if idi:
            continue
        uygun_yler = []
        for g in grup:
            if g == kok:
                continue
            if " " in g:
                # Çok kelimeli alternatifler (ör. "türk kahvesi") yalnız eksiz bağlamda kullanılsın
                if ek is not None:
                    continue
                if _kelime_temizde_var_mi(g, temiz_kucuk) or any(
                    len(p) >= 4 and _kelime_temizde_var_mi(p, temiz_kucuk) for p in g.split()
                ):
                    continue
                uygun_yler.append(g)
            else:
                if _kok_temizde_var_mi(g, temiz_kucuk):
                    continue
                y_kelime = _isim_ek_uygula_v11(g, ek, False)
                if y_kelime != tr_lower(kelime) and not _kelime_temizde_var_mi(y_kelime, temiz_kucuk):
                    uygun_yler.append(y_kelime)
        if uygun_yler:
            kategori = "gun" if grup is GUNLER else ("ay" if grup is AYLAR else "isim_nesne")
            gorulen_aralik.add(span)
            adaylar.append((m.start(), m.end(), kelime, uygun_yler, kategori))

    return adaylar


def _secenek_zinciri_uygula(
    metin: str,
    temiz_referans: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    terim_havuzu: Any,
    rng: random.Random,
    yasak_araliklar: list[tuple[int, int]],
    *,
    zincir_uzunluk: int | None = None,
    kapsam_zorla: str | None = None,
) -> tuple[str, dict[str, Any] | None]:
    """v1.4 seçenek zinciri: 1–2 aday üretip öbeği veya tam cümleyi/yan cümleyi bağlaçlarla yineler."""
    adaylar = _secenek_zinciri_adaylari_topla(
        metin, temiz_referans, kullanilan_terimler, terim_havuzu, rng, yasak_araliklar
    )
    if not adaylar:
        return metin, None

    if zincir_uzunluk is not None and zincir_uzunluk >= 2:
        yeterli = [a for a in adaylar if len(a[3]) >= 2]
        if yeterli:
            adaylar = yeterli

    bas, bit, x_metin, uygun_yler, kategori = rng.choice(adaylar)
    if zincir_uzunluk is not None:
        adim = min(max(1, zincir_uzunluk), min(2, len(uygun_yler)))
    else:
        adim = 2 if (len(uygun_yler) >= 2 and rng.random() < 0.62) else 1

    secilen_yler = rng.sample(uygun_yler, k=adim)

    # Bağlaç seçimi: en az bir kesin düzeltme bağlacı bulunsun ki yalın "A ya da B" karışmasın
    if adim == 1:
        baglaclar = [rng.choice(_SECENEK_ZINCIRI_KESIN_BAGLACLAR)]
    else:
        b1 = rng.choice(SECENEK_ZINCIRI_BAGLACLARI)
        if b1 == "ya da":
            b2_havuz = [b for b in _SECENEK_ZINCIRI_KESIN_BAGLACLAR if b != b1]
        else:
            b2_havuz = [b for b in SECENEK_ZINCIRI_BAGLACLARI if b != b1]
        b2 = rng.choice(b2_havuz)
        baglaclar = [b1, b2]

    # Kapsam seçimi: ~%55 tam cümle/yan cümle yinelemesi, ~%45 yalnız öbek
    kapsam = kapsam_zorla if kapsam_zorla in ("tam_cumle", "obek") else ("tam_cumle" if rng.random() < 0.55 else "obek")

    # Tam cümle / yüklem öbeği aralığını hesapla
    terim_araliklari = _korunan_araliklar_bul(metin, _tum_terim_yuzeyleri(kullanilan_terimler))
    diger_terimler = [ar for ar in terim_araliklari if not (ar[0] == bas and ar[1] == bit)]

    span_bas, span_bit = bas, bit
    son_nokt = ""
    if kapsam == "tam_cumle":
        # X'in içinde bulunduğu cümleyi bul
        cumle_araligi = None
        for cb, ce, _ in _cumlelere_bol(metin):
            if cb <= bas and bit <= ce:
                cumle_araligi = (cb, ce)
                break
        if cumle_araligi is not None:
            cb, ce = cumle_araligi
            # Virgülle ayrılmış yan cümle sınırlarını bul
            klauz_bas = cb
            for vm in re.finditer(r"[,;:]\s+", metin[cb:bas]):
                klauz_bas = cb + vm.end()
            klauz_bit = ce
            sonra_vm = re.search(r"[,;:]", metin[bit:ce])
            if sonra_vm:
                klauz_bit = bit + sonra_vm.start()

            klauz_metin = metin[klauz_bas:klauz_bit]
            klauz_son_nokt = ""
            if klauz_metin and klauz_metin[-1] in ".?!":
                klauz_son_nokt = klauz_metin[-1]
                klauz_bit -= 1
                klauz_metin = metin[klauz_bas:klauz_bit]

            # Kısa cümleyse (<= 6 kelime) tamamını yinele; uzunsa X'ten yan cümle sonuna (en çok 5 kelime) yinele
            if len(klauz_metin.split()) <= 6:
                aday_bas, aday_bit = klauz_bas, klauz_bit
            else:
                kuyruk_metin = metin[bas:klauz_bit]
                kuyruk_sozler = list(re.finditer(r"\S+", kuyruk_metin))
                if len(kuyruk_sozler) >= 2:
                    son_kel_idx = min(len(kuyruk_sozler) - 1, 4)
                    aday_bas = bas
                    aday_bit = bas + kuyruk_sozler[son_kel_idx].end()
                else:
                    aday_bas, aday_bit = klauz_bas, klauz_bit

            # Yineleme aralığı başka terim veya yasaklı aralık içermemeli ve en az 2 kelime olmalı
            if (
                len(metin[aday_bas:aday_bit].split()) >= 2
                and not _aralik_cakisir_mi(aday_bas, aday_bit, yasak_araliklar)
                and not _aralik_cakisir_mi(aday_bas, aday_bit, diger_terimler)
            ):
                span_bas, span_bit = aday_bas, aday_bit
                if aday_bit == klauz_bit:
                    son_nokt = klauz_son_nokt
            else:
                kapsam = "obek"
        else:
            kapsam = "obek"

    cumle_basi = _cumle_basinda_mi(metin, span_bas)
    parca_asil = metin[span_bas:span_bit]
    ic_bas = bas - span_bas
    ic_bit = bit - span_bas

    y_gosterler: list[str] = []
    parcalar: list[str] = []

    for idx, y_raw in enumerate(secilen_yler):
        y_uygun = y_raw
        if ic_bas == 0 and idx == 0 and cumle_basi:
            y_uygun = tr_capitalize(y_raw)
        elif ic_bas == 0 and x_metin and x_metin[0].isupper() and kategori not in ("terim", "yer") and not cumle_basi:
            y_uygun = y_raw
        y_parca = parca_asil[:ic_bas] + y_uygun + parca_asil[ic_bit:]
        if idx == 0 and cumle_basi:
            if y_parca and not _camel_veya_kisaltma_mi(y_parca.split()[0]):
                y_parca = tr_capitalize(y_parca)
        elif idx > 0 and cumle_basi:
            ilk_w = y_parca.split()[0] if y_parca.split() else ""
            if ilk_w and not _terimle_baslar_mi(y_parca, kullanilan_terimler) and not _camel_veya_kisaltma_mi(ilk_w) and kategori not in ("terim", "yer"):
                y_parca = _tr_uncapitalize_first(y_parca)
        y_gosterler.append(y_uygun)
        parcalar.append(y_parca)
        virgul = ", " if (rng.random() < 0.25 and baglaclar[idx] != "ya da") else " "
        parcalar.append(f"{virgul}{baglaclar[idx]} ")

    son_parca = parca_asil
    if cumle_basi:
        ilk_w = son_parca.split()[0] if son_parca.split() else ""
        if (
            ilk_w
            and not _terimle_baslar_mi(son_parca, kullanilan_terimler)
            and not _camel_veya_kisaltma_mi(ilk_w)
            and not (ic_bas == 0 and kategori in ("terim", "yer"))
        ):
            son_parca = _tr_uncapitalize_first(son_parca)
    parcalar.append(son_parca + son_nokt)

    sablon = "".join(parcalar)
    bit_gercek = span_bit + len(son_nokt)
    yeni_metin = metin[:span_bas] + sablon + metin[bit_gercek:]
    return yeni_metin, {
        "tur": "secenek_zinciri",
        "kapsam": kapsam,
        "kategori": kategori,
        "yanlis": y_gosterler[0],
        "yanlislar": y_gosterler,
        "baglaclar": baglaclar,
        "isaret": baglaclar[-1],
        "isaretler": baglaclar,
        "dogru": x_metin,
        "adim_sayisi": adim,
        "eklenen": sablon,
    }


def _yeniden_baslama_uygula(
    metin: str,
    temiz_referans: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    terim_havuzu: Any,
    rng: random.Random,
    yasak_araliklar: list[tuple[int, int]],
    *,
    v12: bool = False,
) -> tuple[str, dict[str, Any] | None]:
    """Cümlenin ilk 2–6 kelimesi (bazen biraz farklı) + yeniden başlama işareti + tam cümle."""
    temiz_kucuk = tr_lower(temiz_referans)
    terim_araliklari = _korunan_araliklar_bul(
        metin, _tum_terim_yuzeyleri(kullanilan_terimler)
    )
    turlere_gore = _havuzu_normallestir(terim_havuzu) if terim_havuzu else {}
    duyulan_yasak = {
        tr_lower(d)
        for t in kullanilan_terimler
        for d in t.get("duyulan", [])
    }

    if v12:
        cumle_araliklari = _cumlelere_bol(metin)
    else:
        cumle_araliklari = [(cm.start(), cm.end(), cm.group(0).strip()) for cm in re.finditer(r"[^.?!\n]+[.?!]?", metin)]
    uygun_cumleler: list[tuple[int, int, str, list[str]]] = []
    for c_bas, c_bit, s in cumle_araliklari:
        if _aralik_cakisir_mi(c_bas, c_bit, yasak_araliklar):
            continue
        kelimeler = s.split()
        if len(kelimeler) >= 4:
            uygun_cumleler.append((c_bas, c_bit, s, kelimeler))

    if not uygun_cumleler:
        return metin, None

    rng.shuffle(uygun_cumleler)
    for c_bas, c_bit, s, kelimeler in uygun_cumleler:
        ham_parca = metin[c_bas:c_bit]
        bas_bosluk = ham_parca[: len(ham_parca) - len(ham_parca.lstrip())]
        s_bas = c_bas + len(bas_bosluk)

        max_k = min(6, len(kelimeler) - 1)
        if v12:
            k_adaylari = list(range(2, max_k + 1))
            rng.shuffle(k_adaylari)
        else:
            k_adaylari = [rng.randint(2, max_k)]

        secilen_on: tuple[str, list[str], bool] | None = None
        for k in k_adaylari:
            on_kisim = " ".join(kelimeler[:k]).rstrip(",;:")
            on_bit = s_bas + len(on_kisim)
            degisen_kelimeler: list[str] = []
            farkli = False

            # Önekin içinde kullanılan terim varsa ya başka terimle değiştir ya da başka k dene
            if _aralik_cakisir_mi(s_bas, on_bit, terim_araliklari):
                duzeltildi = False
                for t in kullanilan_terimler:
                    for yuzey, ek in _terim_gecis_ciftleri(t):
                        if yuzey and yuzey in on_kisim:
                            tur = t.get("tur", "urun")
                            havuz_aday = list(turlere_gore.get(tur, [])) + list(YEDEK_TERIMLER.get(tur, []))
                            alternatifler = []
                            for h in havuz_aday:
                                h_ad = h["terim"]
                                if tr_lower(h_ad) == tr_lower(t["terim"]) or tr_lower(h_ad) in duyulan_yasak:
                                    continue
                                if _kelime_temizde_var_mi(h_ad, temiz_kucuk):
                                    continue
                                y_yuzey = ek_ekle(
                                    h_ad, h.get("okunus") or tr_lower(h_ad), ek, kesme=True, iyelik=bool(h.get("iyelik", False))
                                )
                                if v12 and len(on_kisim.replace(yuzey, y_yuzey, 1).split()) > 6:
                                    continue
                                if not _kelime_temizde_var_mi(y_yuzey, temiz_kucuk):
                                    alternatifler.append(y_yuzey)
                            if alternatifler:
                                y_sec = rng.choice(alternatifler)
                                on_kisim = on_kisim.replace(yuzey, y_sec, 1)
                                degisen_kelimeler.append(y_sec)
                                farkli = True
                                duzeltildi = True
                if not duzeltildi and _aralik_cakisir_mi(s_bas, s_bas + len(on_kisim), terim_araliklari):
                    continue

            if v12 and len(on_kisim.split()) > 6:
                continue
            secilen_on = (on_kisim, degisen_kelimeler, farkli)
            break

        if secilen_on is None:
            continue
        on_kisim, degisen_kelimeler, farkli = secilen_on

        # Bazen (~%45) ön kısımdaki bir sözcüğü biraz farklılaştır
        if not farkli and rng.random() < 0.45:
            on_sozler = on_kisim.split()
            for idx, w in enumerate(on_sozler):
                temiz_w = re.sub(r"[^A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]", "", w)
                if len(temiz_w) < 2 or _sey_ailesi_mi(temiz_w):
                    continue
                isim = _isim_tani_v11(temiz_w)
                if isim:
                    kok, ek, idi, grup = isim
                    uygun = [
                        _isim_ek_uygula_v11(g, ek, idi)
                        for g in grup
                        if g != kok and " " not in g and not _kok_temizde_var_mi(g, temiz_kucuk)
                    ]
                    uygun = [u for u in uygun if not _kelime_temizde_var_mi(u, temiz_kucuk)]
                    if uygun:
                        sec = rng.choice(uygun)
                        if temiz_w[0].isupper():
                            sec = tr_capitalize(sec)
                        on_sozler[idx] = w.replace(temiz_w, sec, 1)
                        degisen_kelimeler.append(sec)
                        farkli = True
                        break
                fiil = _fiil_tani_v11(temiz_w)
                if fiil:
                    kok, f_kalip, grup = fiil
                    uygun = [
                        _fiil_cekimle_v11(g, f_kalip)
                        for g in grup
                        if g != kok and not _kok_temizde_var_mi(g, temiz_kucuk)
                    ]
                    uygun = [u for u in uygun if u != tr_lower(temiz_w) and not _kelime_temizde_var_mi(u, temiz_kucuk)]
                    if uygun:
                        sec = rng.choice(uygun)
                        if temiz_w[0].isupper():
                            sec = tr_capitalize(sec)
                        on_sozler[idx] = w.replace(temiz_w, sec, 1)
                        degisen_kelimeler.append(sec)
                        farkli = True
                        break
            on_kisim = " ".join(on_sozler)

        isaret = rng.choice(YENIDEN_BASLAMA_ISARETLERI)
        terim_basi = _terimle_baslar_mi(s, kullanilan_terimler)
        ilk_m = re.match(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", s)
        s_devam = (
            _tr_uncapitalize_first(s)
            if ilk_m and not terim_basi and not _camel_veya_kisaltma_mi(ilk_m.group(0))
            else s
        )

        eklenen = rng.choice(
            [
                f"{on_kisim}, {isaret}, {s_devam}",
                f"{on_kisim} {isaret} {s_devam}",
                f"{on_kisim}... {isaret}, {s_devam}",
                f"{on_kisim}, {isaret}: {s_devam}",
            ]
        )
        yeni_metin = metin[:c_bas] + bas_bosluk + eklenen + metin[c_bit:]
        return yeni_metin, {
            "tur": "yeniden_baslama",
            "on_kisim": on_kisim,
            "yanlis": on_kisim,
            "yanlislar": degisen_kelimeler,
            "yanlis_kelimeler": degisen_kelimeler,
            "isaret": isaret,
            "dogru": s,
            "farkli": farkli,
            "eklenen": eklenen,
        }

    return metin, None


def _cumle_arasi_duzeltme_uygula(
    metin: str,
    temiz_referans: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    terim_havuzu: Any,
    rng: random.Random,
    yasak_araliklar: list[tuple[int, int]],
) -> tuple[str, dict[str, Any] | None]:
    """Cümle sınırını aşan kendini düzeltme: '... Y. Pardon. X.' veya 'Y dedim ya, yanlış, X.'"""
    adaylar = _coklu_adaylari_topla(
        metin,
        temiz_referans,
        kullanilan_terimler,
        terim_havuzu,
        rng,
        yasak_araliklar,
        en_az_y=1,
        idi_destekle=True,
    )
    if not adaylar:
        return metin, None

    cumleler = list(re.finditer(r"[^.?!\n]+[.?!]?", metin))
    eslesen_adaylar: list[tuple[re.Match[str], int, int, str, list[str], str]] = []
    for bas, bit, x_metin, uygun_yler, kategori in adaylar:
        # Sonraki kelime soru eki (mi/mı/mu/mü) ise uyum bozulmasın diye atla
        sonraki_m = re.match(r"\s+([A-Za-zÇĞİÖŞÜçğıöşü]+)", metin[bit:])
        if sonraki_m and tr_lower(sonraki_m.group(1)) in {"mi", "mı", "mu", "mü"}:
            continue
        for cm in cumleler:
            if cm.start() <= bas and bit <= cm.end():
                if not _aralik_cakisir_mi(cm.start(), cm.end(), yasak_araliklar):
                    eslesen_adaylar.append((cm, bas, bit, x_metin, uygun_yler, kategori))
                break

    if not eslesen_adaylar:
        return metin, None

    cm, bas, bit, x_metin, uygun_yler, kategori = rng.choice(eslesen_adaylar)
    y_metin = rng.choice(uygun_yler)
    cumle_basi = _cumle_basinda_mi(metin, bas)
    y_goster = tr_capitalize(y_metin) if cumle_basi else y_metin

    x_ic = x_metin
    if cumle_basi and kategori != "terim" and x_ic and not _camel_veya_kisaltma_mi(x_ic):
        x_ic = _tr_uncapitalize_first(x_ic)

    # Küçük harfli teknik terimi (ör. 'fine-tune') büyütme ki terim_duyulma eşleşebilsin
    kucuk_terim = kategori == "terim" and bool(x_metin) and x_metin[0].islower()

    if rng.random() < 0.65:
        # Biçim A: cümle içinde X yerine Y, cümle sonuna nokta + düzeltme cümlesi ekle
        ham_cumle = metin[cm.start() : cm.end()]
        bas_bosluk = ham_cumle[: len(ham_cumle) - len(ham_cumle.lstrip())]
        ic_bas = bas - cm.start()
        ic_bit = bit - cm.start()
        y_cumle = ham_cumle[:ic_bas] + y_goster + ham_cumle[ic_bit:]
        y_cumle_temiz = y_cumle.strip()
        son_nokt = y_cumle_temiz[-1] if y_cumle_temiz and y_cumle_temiz[-1] in ".?!" else "."
        if not y_cumle_temiz or y_cumle_temiz[-1] not in ".?!":
            y_cumle_temiz = y_cumle_temiz + "."

        stil = rng.choice(["pardon_nokta", "pardon_virgul", "dedim_ya", "demisim"])
        if stil == "pardon_nokta" and not kucuk_terim:
            isaret = rng.choice(CUMLE_ARASI_ISARETLER)
            x_cap = x_metin if _camel_veya_kisaltma_mi(x_metin) else tr_capitalize(x_ic)
            ek_cumle = f" {tr_capitalize(isaret)}. {x_cap}{son_nokt}"
        elif stil == "dedim_ya":
            isaret = "dedim ya, yanlış"
            ek_cumle = f" {tr_capitalize(y_metin)} dedim ya, yanlış, {x_ic}{son_nokt}"
        elif stil == "demisim":
            isaret = "demişim, pardon"
            ek_cumle = f" {tr_capitalize(y_metin)} demişim, pardon, {x_ic}{son_nokt}"
        else:
            isaret = rng.choice(CUMLE_ARASI_ISARETLER)
            ek_cumle = f" {tr_capitalize(isaret)}, {x_ic}{son_nokt}"

        eklenen = y_cumle_temiz + ek_cumle
        yeni_metin = metin[: cm.start()] + bas_bosluk + eklenen + metin[cm.end() :]
    else:
        # Biçim B: yerinde cümle kırılması ("Y. Pardon. X" / "Y dedim ya, yanlış, X")
        x_cap = x_metin if (kucuk_terim or _camel_veya_kisaltma_mi(x_metin)) else tr_capitalize(x_ic)
        if rng.random() < 0.5 or kucuk_terim:
            isaret = "dedim ya, yanlış"
            eklenen = f"{y_goster} dedim ya, yanlış, {x_ic}"
        else:
            isaret = rng.choice(CUMLE_ARASI_ISARETLER)
            eklenen = f"{y_goster}. {tr_capitalize(isaret)}. {x_cap}"
        yeni_metin = metin[:bas] + eklenen + metin[bit:]

    return yeni_metin, {
        "tur": "cumle_arasi_duzeltme",
        "kategori": kategori,
        "yanlis": y_goster,
        "yanlislar": [y_goster],
        "isaret": isaret,
        "dogru": x_metin,
        "eklenen": eklenen,
    }


def _tekrar_uygula(
    metin: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    rng: random.Random,
    yasak_araliklar: list[tuple[int, int]],
) -> tuple[str, dict[str, Any] | None]:
    """Kelime tekrarı, kısa öbek tekrarı veya cümlenin biraz farklı tekrarlanmasını uygular."""
    alt_tur = rng.choices(["kelime", "obek", "cumle_tekrar"], weights=[0.42, 0.33, 0.25], k=1)[0]
    terim_araliklari = _korunan_araliklar_bul(
        metin, _tum_terim_yuzeyleri(kullanilan_terimler)
    )
    engeller = list(yasak_araliklar) + terim_araliklari

    if alt_tur == "cumle_tekrar":
        cumleler = list(re.finditer(r"[^.?!\n]+[.?!]?", metin))
        uygun_cumleler = []
        for cm in cumleler:
            s = cm.group(0).strip()
            kelimeler = s.split()
            if 4 <= len(kelimeler) <= 14 and not _aralik_cakisir_mi(cm.start(), cm.end(), yasak_araliklar):
                uygun_cumleler.append((cm, s, kelimeler))
        if uygun_cumleler:
            cm, s, kelimeler = rng.choice(uygun_cumleler)
            # Cümle sonu fiil varyantı ("Code'la bir açarım. Code'la bir açmış olurum" tarzı)
            son_kelime_temiz = re.sub(r"[.?!,;:]+$", "", kelimeler[-1])
            son_nokt = kelimeler[-1][len(son_kelime_temiz) :]
            fiil_info = _fiil_tani(son_kelime_temiz)
            if fiil_info and rng.random() < 0.55:
                kok, kalip, _ = fiil_info
                alternatif_kaliplar = {
                    "s1s": ["f1s", "g1s"],
                    "f1s": ["s1s"],
                    "g1s": ["m1s", "s1s"],
                    "s1p": ["f1p", "i1p"],
                    "f1p": ["s1p", "i1p"],
                    "i1p": ["f1p", "s1p"],
                    "g1p": ["m1p"],
                    "s3s": ["f3s"],
                    "f3s": ["s3s"],
                }.get(kalip, [])
                if alternatif_kaliplar:
                    yeni_fiil = _fiil_cekimle(kok, rng.choice(alternatif_kaliplar))
                    taslak = " ".join(kelimeler[:-1] + [yeni_fiil + (son_nokt or ".")])
                    bas_bosluk = metin[cm.start() : cm.end() - len(metin[cm.start() : cm.end()].lstrip())]
                    eklenen = f"{taslak} {s}"
                    yeni_metin = metin[: cm.start()] + bas_bosluk + eklenen + metin[cm.end() :]
                    return yeni_metin, {
                        "tur": "tekrar",
                        "alt_tur": "cumle_tekrar",
                        "tekrarlanan": taslak,
                        "asil": s,
                    }

            # Başlangıçtan yarım/kısa tekrar ("Bu dosyayı bir, bu dosyayı bir bakalım.")
            kesme_uz = rng.randint(2, min(4, len(kelimeler) - 1))
            on_kisim = " ".join(kelimeler[:kesme_uz]).rstrip(",;:")
            on_kisim_alt = on_kisim + rng.choice([",", ".", ""])
            s_devam = _tr_uncapitalize_first(s) if on_kisim_alt.endswith(",") and not _camel_veya_kisaltma_mi(kelimeler[0]) else s
            # İlk kelime terimse büyük harfi koru
            if _terimle_baslar_mi(s, kullanilan_terimler):
                s_devam = s
            bas_bosluk = metin[cm.start() : cm.end() - len(metin[cm.start() : cm.end()].lstrip())]
            yeni_metin = metin[: cm.start()] + bas_bosluk + f"{on_kisim_alt} {s_devam}" + metin[cm.end() :]
            return yeni_metin, {
                "tur": "tekrar",
                "alt_tur": "cumle_tekrar",
                "tekrarlanan": on_kisim_alt,
                "asil": s,
            }
        alt_tur = "obek"

    if alt_tur == "obek":
        eslesmeler = list(re.finditer(r"([A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+)\s+([A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+)", metin))
        uygun_obek = []
        for m in eslesmeler:
            if _aralik_cakisir_mi(m.start(), m.end(), engeller):
                continue
            w1, w2 = m.group(1), m.group(2)
            if tr_lower(w1) == tr_lower(w2):
                continue
            if tr_lower(w2) in {"de", "da", "ki", "mi", "mı", "mu", "mü"}:
                continue
            uygun_obek.append(m)
        if uygun_obek:
            m = rng.choice(uygun_obek)
            obek = m.group(0)
            cumle_basi = _cumle_basinda_mi(metin, m.start())
            ikinci = _tr_uncapitalize_first(obek) if cumle_basi else obek
            yeni_metin = metin[: m.start()] + f"{obek} {ikinci}" + metin[m.end() :]
            return yeni_metin, {
                "tur": "tekrar",
                "alt_tur": "obek",
                "tekrarlanan": obek,
            }
        alt_tur = "kelime"

    # Kelime tekrarı ("ben ben")
    kelime_eslesmeleri = []
    for m in re.finditer(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", metin):
        if _aralik_cakisir_mi(m.start(), m.end(), engeller):
            continue
        k = m.group(0)
        kk = tr_lower(k)
        if len(kk) < 2 or kk in IKILEME_KELIMELERI or kk in {"de", "da", "ki", "mi", "mı", "mu", "mü"}:
            continue
        kelime_eslesmeleri.append(m)

    if not kelime_eslesmeleri:
        return metin, None

    m = rng.choice(kelime_eslesmeleri)
    k = m.group(0)
    cumle_basi = _cumle_basinda_mi(metin, m.start())
    ikinci = _tr_uncapitalize_first(k) if cumle_basi and not _camel_veya_kisaltma_mi(k) else k
    yeni_metin = metin[: m.start()] + f"{k} {ikinci}" + metin[m.end() :]
    return yeni_metin, {
        "tur": "tekrar",
        "alt_tur": "kelime",
        "tekrarlanan": k,
    }


def _yarim_kelime_oneki(kelime: str) -> str:
    """Türkçe hece sınırına yakın doğal bir yarım kelime öneki üretir."""
    kucuk = tr_lower(kelime)
    # İlk ünlüden sonraki ilk ünsüzü de dahil et (kul- kullan, yap- yapalım, bil- bilgisayar)
    unlu_goruldu = False
    for idx, ch in enumerate(kucuk):
        if ch in TUM_UNLULER:
            unlu_goruldu = True
        elif unlu_goruldu:
            uz = idx + 1
            if 2 <= uz < len(kelime) - 1:
                return kelime[:uz]
            break
    return kelime[: min(3, max(2, len(kelime) // 2))]


def _yarim_kelime_uygula(
    metin: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    rng: random.Random,
    yasak_araliklar: list[tuple[int, int]],
) -> tuple[str, dict[str, Any] | None]:
    """'kul- kullan', 'yap yapalım' biçiminde yarım kelime ekler."""
    terim_araliklari = _korunan_araliklar_bul(
        metin, _tum_terim_yuzeyleri(kullanilan_terimler)
    )
    engeller = list(yasak_araliklar) + terim_araliklari
    adaylar = [
        m
        for m in re.finditer(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]{5,}", metin)
        if not _aralik_cakisir_mi(m.start(), m.end(), engeller)
    ]
    if not adaylar:
        return metin, None

    m = rng.choice(adaylar)
    kelime = m.group(0)
    onek = _yarim_kelime_oneki(kelime)
    cumle_basi = _cumle_basinda_mi(metin, m.start())
    devam = _tr_uncapitalize_first(kelime) if cumle_basi and not _camel_veya_kisaltma_mi(kelime) else kelime
    ayirici = rng.choices(["- ", " ", "... "], weights=[0.55, 0.38, 0.07], k=1)[0]
    yeni_parca = f"{onek}{ayirici}{devam}"
    yeni_metin = metin[: m.start()] + yeni_parca + metin[m.end() :]
    return yeni_metin, {
        "tur": "yarim_kelime",
        "onek": onek,
        "kelime": kelime,
        "yeni": yeni_parca,
    }


def _dolgu_uygula(
    metin: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    rng: random.Random,
    yasak_araliklar: list[tuple[int, int]],
    *,
    v11: bool = False,
    v12: bool = False,
) -> tuple[str, dict[str, Any] | None]:
    """Cümle başı, virgül yeri, cümle arası veya cümle sonuna dolgu ekler."""
    dolgu_kelimeleri = _DOLGU_KELIMELERI_V12 if v12 else _DOLGU_KELIMELERI
    terim_araliklari = _korunan_araliklar_bul(
        metin, _tum_terim_yuzeyleri(kullanilan_terimler)
    )
    engeller = list(yasak_araliklar) + terim_araliklari

    konum_turu = rng.choices(["cumle_basi", "virgul_veya_ara", "cumle_sonu"], weights=[0.35, 0.55, 0.10], k=1)[0]

    # 1) Cümle başı
    if konum_turu == "cumle_basi":
        baslangiclar = [0] + [m.end() for m in re.finditer(r"[.?!]\s+", metin)]
        uygun = []
        for pos in baslangiclar:
            if pos >= len(metin) or _aralik_cakisir_mi(pos, pos + 1, yasak_araliklar):
                continue
            ilk_m = re.match(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", metin[pos:])
            if ilk_m and tr_lower(ilk_m.group(0)) in dolgu_kelimeleri:
                continue
            uygun.append(pos)
        if uygun:
            pos = rng.choice(uygun)
            kalan = metin[pos:]
            dolgu_adaylari = list(DOLGULAR_BASI)
            if v11:
                ilk_ikili = re.findall(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", kalan[:40])
                sey_yakini = False
                if ilk_ikili and _sey_ailesi_mi(ilk_ikili[0]):
                    sey_yakini = True
                elif len(ilk_ikili) >= 2 and tr_lower(ilk_ikili[0]) in _SEY_ONCESI_YASAK and _sey_ailesi_mi(ilk_ikili[1]):
                    sey_yakini = True
                if sey_yakini:
                    dolgu_adaylari = [d for d in dolgu_adaylari if "şey" not in d.split()]
            dolgu = rng.choice(dolgu_adaylari)
            ilk_kelime_m = re.match(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", kalan)
            if ilk_kelime_m:
                ilk_kelime = ilk_kelime_m.group(0)
                terim_basi = _terimle_baslar_mi(kalan, kullanilan_terimler)
                dolgu_buyuk = tr_capitalize(dolgu)
                if not terim_basi and not _camel_veya_kisaltma_mi(ilk_kelime):
                    kalan = _tr_uncapitalize_first(kalan)
                ayirici = rng.choice([" ", ", "])
                yeni_metin = metin[:pos] + dolgu_buyuk + ayirici + kalan
                return yeni_metin, {
                    "tur": "dolgu",
                    "konum": "cumle_basi",
                    "dolgu": dolgu,
                }

    # 2) Cümle sonu ("öyle yani", "yani", "işte")
    if konum_turu == "cumle_sonu":
        sonlar = list(re.finditer(r"([.?!])(\s|$)", metin))
        uygun_son = []
        for m in sonlar:
            if _aralik_cakisir_mi(m.start() - 1, m.end(), yasak_araliklar):
                continue
            onceki_kel = re.search(r"([A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+)\s*$", metin[: m.start()])
            if onceki_kel and tr_lower(onceki_kel.group(1)) in dolgu_kelimeleri:
                continue
            uygun_son.append(m)
        if uygun_son:
            m = rng.choice(uygun_son)
            dolgu = rng.choice(DOLGULAR_SONU)
            ayirici = rng.choice([", ", " "])
            yeni_metin = metin[: m.start()] + ayirici + dolgu + metin[m.start() :]
            return yeni_metin, {
                "tur": "dolgu",
                "konum": "cumle_sonu",
                "dolgu": dolgu,
            }

    # 3) Virgül yeri veya cümle arası
    aday_konumlar: list[tuple[int, str, str]] = []  # (pos, onceki_kelime, sonraki_kelime)
    # Virgül sonrası
    for m in re.finditer(r",\s+", metin):
        if _aralik_cakisir_mi(m.start(), m.end(), engeller):
            continue
        onceki_m = re.search(r"([A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+)\s*$", metin[: m.start()])
        sonraki_m = re.match(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", metin[m.end() :])
        if sonraki_m:
            w_prev = tr_lower(onceki_m.group(1)) if onceki_m else ""
            w_next = tr_lower(sonraki_m.group(0))
            if w_prev in dolgu_kelimeleri or w_next in dolgu_kelimeleri:
                continue
            aday_konumlar.append((m.end(), ",", w_next))

    # Kelimeler arası boşluk
    for m in re.finditer(r"([A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+)\s+([A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+)", metin):
        bosluk_pos = m.start() + len(m.group(1)) + 1
        if _aralik_cakisir_mi(bosluk_pos - 1, bosluk_pos + 1, engeller):
            continue
        w1, w2 = tr_lower(m.group(1)), tr_lower(m.group(2))
        if w2 in {"de", "da", "ki", "mi", "mı", "mu", "mü"}:
            continue
        if (w1, w2) in _BOLUNMEZ_IKILILER or w1 in dolgu_kelimeleri or w2 in dolgu_kelimeleri:
            continue
        if v11 and w1 in _SEY_ONCESI_YASAK and _sey_ailesi_mi(w2):
            continue
        aday_konumlar.append((bosluk_pos, w1, w2))

    if not aday_konumlar:
        return metin, None

    metin_kucuk = tr_lower(metin) if v12 else ""
    rng.shuffle(aday_konumlar)
    for pos, w1, w2 in aday_konumlar:
        if v12:
            uygun_dolgular = [
                d for d in DOLGULAR_ICI_V12
                if not (d in DOLGULAR_ICI_V12_EK and d in metin_kucuk)
            ]
        else:
            uygun_dolgular = list(DOLGULAR_ICI)
        if v11:
            onceki_gercek_m = re.search(r"([A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+)\W*$", metin[:pos])
            onceki_gercek = tr_lower(onceki_gercek_m.group(1)) if onceki_gercek_m else ""
            sonraki_ikili = re.findall(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", metin[pos : pos + 40])
            w3 = tr_lower(sonraki_ikili[1]) if len(sonraki_ikili) >= 2 else ""
            sey_komsu = (
                w1 in _SEY_ONCESI_YASAK
                or _sey_ailesi_mi(onceki_gercek)
                or _sey_ailesi_mi(w2)
                or (w2 in _SEY_ONCESI_YASAK and _sey_ailesi_mi(w3))
            )
            if sey_komsu:
                uygun_dolgular = [d for d in uygun_dolgular if "şey" not in d.split()]
        elif w1 in _SEY_ONCESI_YASAK or w2 == "şey":
            uygun_dolgular = [d for d in uygun_dolgular if d != "şey"]
        if w1 in _ISTE_ONCESI_YASAK or w2 == "işte":
            uygun_dolgular = [d for d in uygun_dolgular if d != "işte"]
        if not uygun_dolgular:
            continue
        dolgu = rng.choice(uygun_dolgular)
        if w1 == ",":
            ek = f"{dolgu}, " if rng.random() < 0.4 else f"{dolgu} "
        else:
            ek = f"{dolgu} " if rng.random() < 0.7 else f"{dolgu}, "
        yeni_metin = metin[:pos] + ek + metin[pos:]
        return yeni_metin, {
            "tur": "dolgu",
            "konum": "virgul" if w1 == "," else "cumle_ici",
            "dolgu": dolgu,
        }

    return metin, None


def _terim_duyulma_uygula(
    metin: str,
    terim_bilgi: dict[str, Any],
    rng: random.Random,
) -> tuple[str, dict[str, Any] | None]:
    """Kullanılan terimi `duyulan` listesinden bir biçimle, ekini bitişik yazarak değiştirir."""
    duyulan_liste = [d for d in terim_bilgi.get("duyulan", []) if d and tr_lower(d) != tr_lower(terim_bilgi["terim"])]
    if not duyulan_liste:
        return metin, None

    temiz_bicim = terim_bilgi.get("yuzey") or terim_bilgi["terim"]
    ek = terim_bilgi.get("ek")
    iyelik = bool(terim_bilgi.get("iyelik", False))
    eslesme = re.search(rf"(?<!\w){re.escape(temiz_bicim)}(?!\w)", metin)
    if not eslesme:
        # Eğer ham metinde ek belirtilmeden ham terim dict verilmişse 'ekli hâli ara
        eslesme = re.search(rf"(?<!\w){re.escape(terim_bilgi['terim'])}(?:'([a-zçğıöşü]+))?(?!\w)", metin)
        if not eslesme:
            return metin, None
        temiz_bicim = eslesme.group(0)
        if eslesme.group(1) and not ek:
            ok = terim_bilgi.get("okunus") or tr_lower(terim_bilgi["terim"])
            for k in GECERLI_EKLER:
                if ek_olustur(ok, k, iyelik=iyelik) == tr_lower(eslesme.group(1)):
                    ek = k
                    break

    secilen_duyulan = rng.choice(duyulan_liste)
    if _duyulan_turkce_fonetik_mi(secilen_duyulan):
        ek_okunus = tr_lower(secilen_duyulan)
    else:
        ek_okunus = terim_bilgi.get("okunus") or tr_lower(terim_bilgi["terim"])

    ham_bicim = ek_ekle(secilen_duyulan, ek_okunus, ek, kesme=False, yumusat=True, iyelik=iyelik)
    yeni_metin = metin[: eslesme.start()] + ham_bicim + metin[eslesme.end() :]
    return yeni_metin, {
        "tur": "terim_duyulma",
        "terim": terim_bilgi["terim"],
        "terim_turu": terim_bilgi.get("tur"),
        "ek": ek,
        "temiz_bicim": temiz_bicim,
        "duyulan": secilen_duyulan,
        "duyulan_bicim": ham_bicim,
    }


def _duyulan_yuzey_olustur(
    secilen_duyulan: str,
    terim_bilgi: dict[str, Any],
    ek: str | None,
    iyelik: bool,
    cumle_basi: bool,
) -> tuple[str, str]:
    """Duyulan biçime bitişik ek + cümle başı büyük harfi uygular; (ham_bicim, temel_bicim) döndürür."""
    if _duyulan_turkce_fonetik_mi(secilen_duyulan):
        ek_okunus = tr_lower(secilen_duyulan)
    else:
        ek_okunus = terim_bilgi.get("okunus") or tr_lower(terim_bilgi["terim"])
    temel = ek_ekle(secilen_duyulan, ek_okunus, ek, kesme=False, yumusat=True, iyelik=iyelik)
    ham = tr_capitalize(temel) if cumle_basi else temel
    return ham, temel


def _terim_duyulma_uygula_v13(
    metin: str,
    terim_bilgi: dict[str, Any],
    rng: random.Random,
    *,
    mod_zorla: str | None = None,
    korunan_araliklar: Sequence[tuple[int, int]] | None = None,
) -> tuple[str, dict[str, Any] | None]:
    """v1.3: Terimin metindeki tüm geçişlerine gerçekçi dağılımla duyulma uygular.

    Tekrarlı geçişlerde (n >= 2):
      - ~%65 ("ayni"): bütün geçişler aynı duyulan biçimle bozulur.
      - ~%25 ("farkli"): geçişlerde birden çok farklı duyulan biçim kullanılır.
      - ~%10 ("kismi_dogru"): bazı geçişler zaten doğru yazılmış kalır, en az biri bozulur.
    Cümle başındaki duyulan biçim büyük harfle başlar ("Mega zeka sayı", "Klod kod").
    """
    terim = terim_bilgi["terim"]
    duyulan_liste = [d for d in terim_bilgi.get("duyulan", []) if d and tr_lower(d) != tr_lower(terim)]
    if not duyulan_liste:
        return metin, None

    ok = terim_bilgi.get("okunus") or tr_lower(terim)
    iyelik = bool(terim_bilgi.get("iyelik", False))

    bazlar = [terim]
    terim_cap = tr_capitalize(terim)
    if terim_cap != terim:
        bazlar.append(terim_cap)
    bazlar.sort(key=len, reverse=True)
    baz_desen = "|".join(re.escape(b) for b in bazlar)
    tum_re = re.compile(rf"(?<!\w)(?:{baz_desen})(?:'([a-zçğıöşü]+))?(?!\w)")

    yuzey_ek_harita: dict[str, str | None] = {}
    for g in terim_bilgi.get("gecisler", []):
        if g.get("yuzey"):
            yuzey_ek_harita[g["yuzey"]] = g.get("ek")
    if terim_bilgi.get("yuzey") and terim_bilgi["yuzey"] not in yuzey_ek_harita:
        yuzey_ek_harita[terim_bilgi["yuzey"]] = terim_bilgi.get("ek")

    eslesmeler: list[tuple[int, int, str, str | None]] = []
    for m in tum_re.finditer(metin):
        if korunan_araliklar and _aralik_cakisir_mi(m.start(), m.end(), korunan_araliklar):
            continue
        temiz_bicim = m.group(0)
        ek_str = m.group(1)
        if temiz_bicim in yuzey_ek_harita:
            ek = yuzey_ek_harita[temiz_bicim]
        elif ek_str:
            ek = None
            ek_kucuk = tr_lower(ek_str)
            for k in GECERLI_EKLER:
                if ek_olustur(ok, k, iyelik=iyelik) == ek_kucuk:
                    ek = k
                    break
            if ek is None:
                continue
        else:
            ek = None
        eslesmeler.append((m.start(), m.end(), temiz_bicim, ek))

    if not eslesmeler:
        return metin, None

    n = len(eslesmeler)
    if n == 1:
        mod = "ayni"
    elif mod_zorla in ("ayni", "farkli", "kismi_dogru"):
        mod = mod_zorla
    else:
        r = rng.random()
        if r < 0.65:
            mod = "ayni"
        elif r < 0.90:
            mod = "farkli"
        else:
            mod = "kismi_dogru"

    secimler: list[str | None]
    if mod == "ayni":
        tek = rng.choice(duyulan_liste)
        secimler = [tek] * n
    elif mod == "farkli":
        benzersiz_duyulan: list[str] = []
        gorulen_d: set[str] = set()
        for d in duyulan_liste:
            dk = tr_lower(d)
            if dk not in gorulen_d:
                gorulen_d.add(dk)
                benzersiz_duyulan.append(d)
        if len(benzersiz_duyulan) < 2:
            mod = "ayni"
            secimler = [benzersiz_duyulan[0]] * n
        else:
            ilk_iki = rng.sample(benzersiz_duyulan, k=2)
            secimler = list(ilk_iki)
            for _ in range(n - 2):
                secimler.append(rng.choice(benzersiz_duyulan))
            rng.shuffle(secimler)
    else:  # kismi_dogru
        bozulacak_adet = rng.randint(1, n - 1)
        bozulacak_idx = set(rng.sample(range(n), k=bozulacak_adet))
        ana_duyulan = rng.choice(duyulan_liste)
        farkli_karistir = len(duyulan_liste) >= 2 and rng.random() < 0.25
        secimler = []
        for idx in range(n):
            if idx in bozulacak_idx:
                secimler.append(rng.choice(duyulan_liste) if farkli_karistir else ana_duyulan)
            else:
                secimler.append(None)

    parcalar: list[str] = []
    son_pos = 0
    gecis_kayitlari: list[dict[str, Any]] = []
    duyulanlar_benzersiz: list[str] = []
    duyulanlar_set: set[str] = set()

    for (bas, bit, temiz_bicim, ek), secilen_d in zip(eslesmeler, secimler):
        parcalar.append(metin[son_pos:bas])
        cumle_basi = _cumle_basinda_mi(metin, bas)
        if secilen_d is None:
            parcalar.append(temiz_bicim)
            gecis_kayitlari.append(
                {
                    "temiz_bicim": temiz_bicim,
                    "ek": ek,
                    "bozuldu": False,
                    "duyulan": None,
                    "duyulan_bicim": temiz_bicim,
                    "duyulan_bicim_temel": temiz_bicim,
                    "cumle_basi": cumle_basi,
                }
            )
        else:
            ham_bicim, temel_bicim = _duyulan_yuzey_olustur(secilen_d, terim_bilgi, ek, iyelik, cumle_basi)
            parcalar.append(ham_bicim)
            if tr_lower(secilen_d) not in duyulanlar_set:
                duyulanlar_set.add(tr_lower(secilen_d))
                duyulanlar_benzersiz.append(secilen_d)
            gecis_kayitlari.append(
                {
                    "temiz_bicim": temiz_bicim,
                    "ek": ek,
                    "bozuldu": True,
                    "duyulan": secilen_d,
                    "duyulan_bicim": ham_bicim,
                    "duyulan_bicim_temel": temel_bicim,
                    "cumle_basi": cumle_basi,
                }
            )
        son_pos = bit

    parcalar.append(metin[son_pos:])
    yeni_metin = "".join(parcalar)

    ilk_bozulan = next((g for g in gecis_kayitlari if g["bozuldu"]), None)
    if ilk_bozulan is None:
        return metin, None

    return yeni_metin, {
        "tur": "terim_duyulma",
        "terim": terim,
        "terim_turu": terim_bilgi.get("tur"),
        "ek": ilk_bozulan["ek"],
        "temiz_bicim": ilk_bozulan["temiz_bicim"],
        "duyulan": ilk_bozulan["duyulan"],
        "duyulan_bicim": ilk_bozulan["duyulan_bicim"],
        "dagilim_modu": mod,
        "duyulanlar": duyulanlar_benzersiz,
        "gecisler": gecis_kayitlari,
    }


def _duyulan_yuzey_olustur_v15(
    secilen_duyulan: str,
    terim_bilgi: dict[str, Any],
    ek: str | None,
    iyelik: bool,
    cumle_basi: bool,
    *,
    whisper_kaynak: bool = False,
    kesme_tercih: bool = False,
) -> tuple[str, str]:
    """v1.5 duyulan yüzey üretici: normal Türkçe fonetik biçim veya Whisper İngilizce yazılımlı biçim."""
    if not whisper_kaynak:
        return _duyulan_yuzey_olustur(secilen_duyulan, terim_bilgi, ek, iyelik, cumle_basi)

    ek_okunus = terim_bilgi.get("okunus") or tr_lower(terim_bilgi["terim"])
    if not ek:
        temel = secilen_duyulan
        ham = tr_capitalize(temel) if cumle_basi else temel
        return ham, temel

    son_yazi = _son_kelime_okunus(secilen_duyulan)
    son_ok = _son_kelime_okunus(ek_okunus)
    yazi_unlu = bool(son_yazi) and son_yazi[-1] in TUM_UNLULER
    ok_unlu = bool(son_ok) and son_ok[-1] in TUM_UNLULER
    kesme_kullan = (
        kesme_tercih
        or (yazi_unlu != ok_unlu)
        or (not _duyulan_turkce_fonetik_mi(secilen_duyulan))
    )
    temel = ek_ekle(
        secilen_duyulan,
        ek_okunus,
        ek,
        kesme=kesme_kullan,
        yumusat=(not kesme_kullan),
        iyelik=iyelik,
    )
    ham = tr_capitalize(temel) if cumle_basi else temel
    return ham, temel


def _terim_duyulma_uygula_v15(
    metin: str,
    terim_bilgi: dict[str, Any],
    rng: random.Random,
    *,
    mod_zorla: str | None = None,
    korunan_araliklar: Sequence[tuple[int, int]] | None = None,
    whisper_zorla: bool | None = None,
    whisper_olasiligi: float = 0.43,
    tercih_index: int | None = None,
    tum_gecisler_zorla: bool = False,
    zorunlu_duyulan: str | None = None,
    ham_harf_tercih: str | None = None,
    tire_koruma: bool = False,
) -> tuple[str, dict[str, Any] | None]:
    """v1.5/v1.6: ~%40 duyulan_whisper desteği + uzun-önce koruma + iç içe notta tüm geçişleri düzeltme."""
    terim = terim_bilgi["terim"]
    duyulan_normal = [d for d in terim_bilgi.get("duyulan", []) if d and tr_lower(d) != tr_lower(terim)]
    duyulan_whisper = [d for d in terim_bilgi.get("duyulan_whisper", []) if d and tr_lower(d) != tr_lower(terim)]

    if whisper_zorla is True:
        whisper_kullan = bool(duyulan_whisper) if zorunlu_duyulan is None else True
    elif whisper_zorla is False:
        whisper_kullan = False
    else:
        whisper_kullan = bool(duyulan_whisper) and (rng.random() < whisper_olasiligi)

    if zorunlu_duyulan is not None:
        duyulan_liste = [zorunlu_duyulan]
    else:
        duyulan_liste = duyulan_whisper if whisper_kullan else duyulan_normal
        if not duyulan_liste:
            if duyulan_normal:
                whisper_kullan = False
                duyulan_liste = duyulan_normal
            elif duyulan_whisper:
                whisper_kullan = True
                duyulan_liste = duyulan_whisper
            else:
                return metin, None

    ok = terim_bilgi.get("okunus") or tr_lower(terim)
    iyelik = bool(terim_bilgi.get("iyelik", False))

    bazlar = [terim]
    terim_cap = tr_capitalize(terim)
    if terim_cap != terim:
        bazlar.append(terim_cap)
    bazlar.sort(key=len, reverse=True)
    baz_desen = "|".join(re.escape(b) for b in bazlar)
    tum_re = re.compile(rf"(?<!\w)(?:{baz_desen})(?:'([a-zçğıöşü]+))?(?!\w)")

    yuzey_ek_harita: dict[str, str | None] = {}
    for g in terim_bilgi.get("gecisler", []):
        if g.get("yuzey"):
            yuzey_ek_harita[g["yuzey"]] = g.get("ek")
    if terim_bilgi.get("yuzey") and terim_bilgi["yuzey"] not in yuzey_ek_harita:
        yuzey_ek_harita[terim_bilgi["yuzey"]] = terim_bilgi.get("ek")

    eslesmeler: list[tuple[int, int, str, str | None]] = []
    for m in tum_re.finditer(metin):
        if korunan_araliklar and _aralik_cakisir_mi(m.start(), m.end(), korunan_araliklar):
            continue
        if tire_koruma and m.end() < len(metin) and metin[m.end()] == "-" and (m.end() + 1 < len(metin) and metin[m.end() + 1].isalnum()):
            continue
        temiz_bicim = m.group(0)
        ek_str = m.group(1)
        if temiz_bicim in yuzey_ek_harita:
            ek = yuzey_ek_harita[temiz_bicim]
        elif ek_str:
            ek = None
            ek_kucuk = tr_lower(ek_str)
            for k in GECERLI_EKLER:
                if ek_olustur(ok, k, iyelik=iyelik) == ek_kucuk:
                    ek = k
                    break
            if ek is None:
                continue
        else:
            ek = None
        eslesmeler.append((m.start(), m.end(), temiz_bicim, ek))

    if not eslesmeler:
        return metin, None

    n = len(eslesmeler)
    if zorunlu_duyulan is not None:
        mod = "ayni"
    elif n == 1:
        mod = "ayni"
    elif mod_zorla in ("ayni", "farkli", "kismi_dogru"):
        mod = mod_zorla
    elif tum_gecisler_zorla:
        mod = "ayni" if rng.random() < 0.72 else "farkli"
    else:
        r = rng.random()
        if r < 0.65:
            mod = "ayni"
        elif r < 0.90:
            mod = "farkli"
        else:
            mod = "kismi_dogru"

    secimler: list[str | None]
    if mod == "ayni":
        if tercih_index is not None:
            tek = duyulan_liste[tercih_index % len(duyulan_liste)]
        else:
            tek = rng.choice(duyulan_liste)
        secimler = [tek] * n
    elif mod == "farkli":
        benzersiz_duyulan: list[str] = []
        gorulen_d: set[str] = set()
        for d in duyulan_liste:
            dk = tr_lower(d)
            if dk not in gorulen_d:
                gorulen_d.add(dk)
                benzersiz_duyulan.append(d)
        if len(benzersiz_duyulan) < 2:
            mod = "ayni"
            secimler = [benzersiz_duyulan[0]] * n
        else:
            if tercih_index is not None:
                birinci = benzersiz_duyulan[tercih_index % len(benzersiz_duyulan)]
                digerleri = [x for x in benzersiz_duyulan if x != birinci]
                ikinci = rng.choice(digerleri)
                secimler = [birinci, ikinci]
            else:
                secimler = list(rng.sample(benzersiz_duyulan, k=2))
            for _ in range(n - 2):
                secimler.append(rng.choice(benzersiz_duyulan))
            rng.shuffle(secimler)
    else:  # kismi_dogru
        bozulacak_adet = rng.randint(1, n - 1)
        bozulacak_idx = set(rng.sample(range(n), k=bozulacak_adet))
        ana_duyulan = (
            duyulan_liste[tercih_index % len(duyulan_liste)]
            if tercih_index is not None
            else rng.choice(duyulan_liste)
        )
        farkli_karistir = len(duyulan_liste) >= 2 and rng.random() < 0.25
        secimler = []
        for idx in range(n):
            if idx in bozulacak_idx:
                secimler.append(rng.choice(duyulan_liste) if farkli_karistir else ana_duyulan)
            else:
                secimler.append(None)

    kesme_tercih = whisper_kullan and (rng.random() < 0.65)
    parcalar: list[str] = []
    son_pos = 0
    gecis_kayitlari: list[dict[str, Any]] = []
    duyulanlar_benzersiz: list[str] = []
    duyulanlar_set: set[str] = set()

    for (bas, bit, temiz_bicim, ek), secilen_d in zip(eslesmeler, secimler):
        parcalar.append(metin[son_pos:bas])
        cumle_basi = _cumle_basinda_mi(metin, bas)
        if secilen_d is None:
            parcalar.append(temiz_bicim)
            gecis_kayitlari.append(
                {
                    "temiz_bicim": temiz_bicim,
                    "ek": ek,
                    "bozuldu": False,
                    "duyulan": None,
                    "duyulan_bicim": temiz_bicim,
                    "duyulan_bicim_temel": temiz_bicim,
                    "cumle_basi": cumle_basi,
                    "duyulma_kaynagi": "whisper" if whisper_kullan else "normal",
                }
            )
        else:
            ham_bicim, temel_bicim = _duyulan_yuzey_olustur_v15(
                secilen_d,
                terim_bilgi,
                ek,
                iyelik,
                cumle_basi,
                whisper_kaynak=whisper_kullan,
                kesme_tercih=kesme_tercih,
            )
            if ham_harf_tercih == "buyuk":
                parca_w = temel_bicim.split()
                if len(parca_w) >= 2 and rng.random() < 0.50:
                    # İlk 2 kelime baş harfi büyük ("Yıldız Harita üç de") veya tamamı baş harfi büyük
                    sinir_w = 2 if (len(parca_w) >= 3 and rng.random() < 0.55) else len(parca_w)
                    ham_bicim = " ".join(
                        (tr_capitalize(p) if wi < sinir_w else p) for wi, p in enumerate(parca_w)
                    )
                else:
                    ham_bicim = tr_capitalize(temel_bicim)
            elif ham_harf_tercih == "kucuk":
                kucuk_temel = tr_lower(temel_bicim)
                if cumle_basi and rng.random() < 0.60:
                    ham_bicim = tr_capitalize(kucuk_temel)
                else:
                    ham_bicim = kucuk_temel
            parcalar.append(ham_bicim)
            if tr_lower(secilen_d) not in duyulanlar_set:
                duyulanlar_set.add(tr_lower(secilen_d))
                duyulanlar_benzersiz.append(secilen_d)
            gecis_kayitlari.append(
                {
                    "temiz_bicim": temiz_bicim,
                    "ek": ek,
                    "bozuldu": True,
                    "duyulan": secilen_d,
                    "duyulan_bicim": ham_bicim,
                    "duyulan_bicim_temel": temel_bicim,
                    "cumle_basi": cumle_basi,
                    "duyulma_kaynagi": "whisper" if whisper_kullan else "normal",
                }
            )
        son_pos = bit

    parcalar.append(metin[son_pos:])
    yeni_metin = "".join(parcalar)

    ilk_bozulan = next((g for g in gecis_kayitlari if g["bozuldu"]), None)
    if ilk_bozulan is None:
        return metin, None

    return yeni_metin, {
        "tur": "terim_duyulma",
        "terim": terim,
        "terim_turu": terim_bilgi.get("tur"),
        "ek": ilk_bozulan["ek"],
        "temiz_bicim": ilk_bozulan["temiz_bicim"],
        "duyulan": ilk_bozulan["duyulan"],
        "duyulan_bicim": ilk_bozulan["duyulan_bicim"],
        "dagilim_modu": mod,
        "duyulanlar": duyulanlar_benzersiz,
        "duyulma_kaynagi": "whisper" if whisper_kullan else "normal",
        "gecisler": gecis_kayitlari,
    }


# --- ASR biçim bozmaları ---

def _asr_kesme_atma(metin: str, rng: random.Random) -> tuple[str, dict[str, Any] | None]:
    kalip = re.compile(
        r"((?:[A-ZÇĞİÖŞÜ][A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû0-9.\-]+\s+)*[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû0-9]+)'([a-zçğıöşü]+)"
    )
    if not kalip.search(metin):
        return metin, None
    degisen: list[str] = []

    def _degistir(m: re.Match[str]) -> str:
        govde, ek = m.group(1), m.group(2)
        birlesik = f"{govde}{ek}"
        if rng.random() < 0.65:
            birlesik = tr_lower(birlesik)
        degisen.append(f"{m.group(0)}->{birlesik}")
        return birlesik

    yeni = kalip.sub(_degistir, metin)
    if yeni == metin:
        return metin, None
    return yeni, {"tur": "asr_bicim", "alt_tur": "kesme_atma", "degisen": degisen}


def _asr_de_da_bitistirme(
    metin: str,
    rng: random.Random,
    *,
    v11: bool = False,
    yasak_araliklar: Sequence[tuple[int, int]] | None = None,
) -> tuple[str, dict[str, Any] | None]:
    yasak_onceki = {"ee", "ıı", "şey", "yok", "dur", "hayır", "pardon", "yani", "işte", "neyse", "bak", "hani"}
    eslesmeler = [
        m
        for m in re.finditer(r"(?<!\w)([A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+)\s+(de|da)(?!\w)", metin)
        if tr_lower(m.group(1)) not in yasak_onceki
        and not (v11 and _sey_ailesi_mi(m.group(1)))
        and not (yasak_araliklar and _aralik_cakisir_mi(m.start(), m.end(), yasak_araliklar))
    ]
    if not eslesmeler:
        return metin, None
    secilen = rng.choice(eslesmeler)
    eski = secilen.group(0)
    yeni_parca = secilen.group(1) + secilen.group(2)
    yeni = metin[: secilen.start()] + yeni_parca + metin[secilen.end() :]
    return yeni, {"tur": "asr_bicim", "alt_tur": "de_da_bitistirme", "eski": eski, "yeni": yeni_parca}


def _asr_ki_bitistirme(
    metin: str,
    rng: random.Random,
    *,
    v11: bool = False,
    yasak_araliklar: Sequence[tuple[int, int]] | None = None,
) -> tuple[str, dict[str, Any] | None]:
    yasak_onceki = {"ee", "ıı", "şey", "yok", "dur", "hayır", "pardon", "yani", "işte"}
    eslesmeler = [
        m
        for m in re.finditer(r"(?<!\w)([A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+)\s+(ki)(?!\w)", metin)
        if tr_lower(m.group(1)) not in yasak_onceki
        and not (v11 and _sey_ailesi_mi(m.group(1)))
        and not (yasak_araliklar and _aralik_cakisir_mi(m.start(), m.end(), yasak_araliklar))
    ]
    if not eslesmeler:
        return metin, None
    secilen = rng.choice(eslesmeler)
    eski = secilen.group(0)
    yeni_parca = secilen.group(1) + secilen.group(2)
    yeni = metin[: secilen.start()] + yeni_parca + metin[secilen.end() :]
    return yeni, {"tur": "asr_bicim", "alt_tur": "ki_bitistirme", "eski": eski, "yeni": yeni_parca}


def _asr_mi_bitistirme(
    metin: str,
    rng: random.Random,
    *,
    v11: bool = False,
    yasak_araliklar: Sequence[tuple[int, int]] | None = None,
) -> tuple[str, dict[str, Any] | None]:
    mi_re = re.compile(
        r"(?<!\w)([A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+)\s+"
        r"(m[ıiuü](?:y[ıiuü]m|s[ıiuü]n|y[ıiuü]z|s[ıiuü]n[ıiuü]z|yd[ıiuü]|ym[ıiuü]ş|d[ıiuü]r)?)(?!\w)"
    )
    eslesmeler = [
        m for m in mi_re.finditer(metin)
        if not (v11 and _sey_ailesi_mi(m.group(1)))
        and not (yasak_araliklar and _aralik_cakisir_mi(m.start(), m.end(), yasak_araliklar))
    ]
    if not eslesmeler:
        return metin, None
    secilen = rng.choice(eslesmeler)
    eski = secilen.group(0)
    yeni_parca = secilen.group(1) + secilen.group(2)
    yeni = metin[: secilen.start()] + yeni_parca + metin[secilen.end() :]
    return yeni, {"tur": "asr_bicim", "alt_tur": "mi_bitistirme", "eski": eski, "yeni": yeni_parca}


def _asr_sapka_dusmesi(metin: str, _rng: random.Random) -> tuple[str, dict[str, Any] | None]:
    if not any(ch in "âîûÂÎÛ" for ch in metin):
        return metin, None
    yeni = metin.translate(_SAPKA_MAP)
    return yeni, {"tur": "asr_bicim", "alt_tur": "sapka_dusmesi"}


def _asr_ses_hatasi(
    metin: str,
    rng: random.Random,
    *,
    v11: bool = False,
    yasak_araliklar: Sequence[tuple[int, int]] | None = None,
) -> tuple[str, dict[str, Any] | None]:
    adaylar: list[tuple[re.Match[str], str, str]] = []
    for dogru, yanlislar in ASR_SES_HATALARI:
        if v11 and "şey" in tr_lower(dogru):
            continue
        for m in re.finditer(rf"(?<!\w){re.escape(dogru)}(?!\w)", metin, flags=re.IGNORECASE):
            if yasak_araliklar and _aralik_cakisir_mi(m.start(), m.end(), yasak_araliklar):
                continue
            # Türkçe İ/I eşleşmesini doğrula
            if tr_lower(m.group(0)) == tr_lower(dogru):
                adaylar.append((m, m.group(0), rng.choice(yanlislar)))
    if not adaylar:
        return metin, None
    m, eski, yanlis = rng.choice(adaylar)
    if eski[0].isupper():
        yanlis = tr_capitalize(yanlis)
    yeni = metin[: m.start()] + yanlis + metin[m.end() :]
    return yeni, {"tur": "asr_bicim", "alt_tur": "asr_ses_hatasi", "eski": eski, "yeni": yanlis}


def _asr_noktalama_silme(metin: str, rng: random.Random) -> tuple[str, dict[str, Any] | None]:
    # Ondalık sayılardaki noktaya dokunma: (?<!\d)\.(?!\d)
    nokt_re = re.compile(r"(?<!\d)\.(?!\d)|[,?!;:]")
    eslesmeler = list(nokt_re.finditer(metin))
    if not eslesmeler:
        return metin, None

    mod = rng.choice(["tumu", "kismi"])
    if mod == "tumu":
        yeni = nokt_re.sub("", metin)
    else:
        silinecek_idx = set(rng.sample(range(len(eslesmeler)), k=max(1, len(eslesmeler) // 2)))
        parcalar = []
        son = 0
        for idx, m in enumerate(eslesmeler):
            parcalar.append(metin[son : m.start()])
            if idx not in silinecek_idx:
                parcalar.append(m.group(0))
            son = m.end()
        parcalar.append(metin[son:])
        yeni = "".join(parcalar)

    yeni = re.sub(r"[ \t]{2,}", " ", yeni).strip()
    if yeni == metin:
        return metin, None
    return yeni, {"tur": "asr_bicim", "alt_tur": "noktalama_silme", "mod": mod}


def _asr_yanlis_noktalama(
    metin: str,
    rng: random.Random,
    *,
    v11: bool = False,
    yasak_araliklar: Sequence[tuple[int, int]] | None = None,
    v16: bool = False,
) -> tuple[str, dict[str, Any] | None]:
    # İki normal kelime arasına yanlış nokta veya virgül koy (ASR duraksaması gibi)
    eslesmeler = [
        m
        for m in re.finditer(r"([A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]{3,})\s+([A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]{3,})", metin)
        if not (
            v11
            and (
                (tr_lower(m.group(1)) in _SEY_ONCESI_YASAK and _sey_ailesi_mi(m.group(2)))
                or _sey_ailesi_mi(m.group(1))
                or _sey_ailesi_mi(m.group(2))
            )
        )
        and not (yasak_araliklar and _aralik_cakisir_mi(m.start(), m.end(), yasak_araliklar))
    ]
    if len(eslesmeler) < 2:
        return metin, None
    m = rng.choice(eslesmeler)
    w1, w2 = m.group(1), m.group(2)
    if v16:
        isaret = "." if rng.random() < 0.62 else ","
        w2_yeni = tr_capitalize(w2) if isaret == "." and rng.random() < 0.85 else w2
    else:
        isaret = rng.choice([".", ","])
        w2_yeni = tr_capitalize(w2) if isaret == "." and rng.random() < 0.6 else w2
    yeni_parca = f"{w1}{isaret} {w2_yeni}"
    yeni = metin[: m.start()] + yeni_parca + metin[m.end() :]
    kayit: dict[str, Any] = {"tur": "asr_bicim", "alt_tur": "yanlis_noktalama", "eklenen": isaret}
    if v16 and isaret == ".":
        kayit["_parca"] = yeni_parca
    return yeni, kayit


def _asr_buyuk_harf_kucultme(metin: str, rng: random.Random) -> tuple[str, dict[str, Any] | None]:
    if not any(ch.isupper() for ch in metin):
        return metin, None
    mod = rng.choices(["tumu", "kismi"], weights=[0.65, 0.35], k=1)[0]
    if mod == "tumu":
        yeni = tr_lower(metin)
    else:
        buyuk_kelimeler = [m for m in re.finditer(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+", metin) if any(c.isupper() for c in m.group(0))]
        if not buyuk_kelimeler:
            return metin, None
        secilen_idx = set(rng.sample(range(len(buyuk_kelimeler)), k=max(1, len(buyuk_kelimeler) // 2)))
        parcalar = []
        son = 0
        for idx, m in enumerate(buyuk_kelimeler):
            parcalar.append(metin[son : m.start()])
            parcalar.append(tr_lower(m.group(0)) if idx in secilen_idx else m.group(0))
            son = m.end()
        parcalar.append(metin[son:])
        yeni = "".join(parcalar)
    if yeni == metin:
        return metin, None
    return yeni, {"tur": "asr_bicim", "alt_tur": "buyuk_harf_kucultme", "mod": mod}


WHISPER_DOLGU_PARCALARI = [
    "Yani.",
    "Neyse.",
    "İşte.",
    "Şey.",
    "Öyle.",
]


def _asr_kesme_atma_v15(
    metin: str,
    rng: random.Random,
    *,
    yasak_araliklar: Sequence[tuple[int, int]] | None = None,
) -> tuple[str, dict[str, Any] | None]:
    """v1.5 kesme atma: Whisper duyulan kesmeli biçimleri (`Jemini'ye`, `Gugle'a`) koruyabilir."""
    kalip = re.compile(
        r"((?:[A-ZÇĞİÖŞÜ][A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû0-9.\-]+\s+)*[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû0-9]+)'([a-zçğıöşü]+)"
    )
    eslesmeler = [
        m
        for m in kalip.finditer(metin)
        if not (yasak_araliklar and _aralik_cakisir_mi(m.start(), m.end(), yasak_araliklar))
    ]
    if not eslesmeler:
        return metin, None
    degisen: list[str] = []
    parcalar: list[str] = []
    son = 0
    for m in eslesmeler:
        parcalar.append(metin[son : m.start()])
        govde, ek = m.group(1), m.group(2)
        birlesik = f"{govde}{ek}"
        if rng.random() < 0.65:
            birlesik = tr_lower(birlesik)
        degisen.append(f"{m.group(0)}->{birlesik}")
        parcalar.append(birlesik)
        son = m.end()
    parcalar.append(metin[son:])
    yeni = "".join(parcalar)
    if yeni == metin:
        return metin, None
    return yeni, {"tur": "asr_bicim", "alt_tur": "kesme_atma", "degisen": degisen}


def _asr_whisper_parca(
    metin: str,
    rng: random.Random,
    *,
    bolunmez_araliklar: Sequence[tuple[int, int]] | None = None,
) -> tuple[str, dict[str, Any] | None]:
    """v1.5 Whisper parça gürültüsü: 2–8 kelimelik parçalara böl, cümle ortasına '. Büyük' ve tek kelimelik dolgu parçaları ekle.

    Gerçek cümle sonlarını (., ?, !) bozmaz; soru işaretlerini korur.
    """
    tokenlar = [(m.start(), m.end(), m.group(0)) for m in re.finditer(r"\S+", metin)]
    n = len(tokenlar)
    if n < 4:
        return metin, None

    def _sinir_bolunmez_mi(b_idx: int) -> bool:
        if not bolunmez_araliklar or b_idx < 0 or b_idx >= n - 1:
            return False
        ara_bas = tokenlar[b_idx][1]
        ara_bit = tokenlar[b_idx + 1][0]
        for a_bas, a_bit in bolunmez_araliklar:
            if a_bas < ara_bas and ara_bit < a_bit:
                return True
        return False

    def _nokta_konulabilir_mi(b_idx: int) -> bool:
        if b_idx < 0 or b_idx >= n - 1:
            return False
        if _sinir_bolunmez_mi(b_idx):
            return False
        tok = tokenlar[b_idx][2]
        if not tok:
            return False
        if tok[-1] in ".?!:;\"'(-–—":
            return False
        temiz_tok = re.sub(r"[^A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû0-9]", "", tok)
        if len(temiz_tok) < 2:
            return False
        sonraki = tokenlar[b_idx + 1][2]
        if not sonraki or not sonraki[0].isalpha():
            return False
        return True

    def _dolgu_sec(sol_tok: str | None, sag_tok: str | None) -> str | None:
        sol_k = tr_lower(re.sub(r"[^\wçğıöşü]", "", sol_tok or ""))
        sag_k = tr_lower(re.sub(r"[^\wçğıöşü]", "", sag_tok or ""))
        if sol_k in _SEY_ONCESI_YASAK:
            return None
        adaylar = [
            d
            for d in WHISPER_DOLGU_PARCALARI
            if tr_lower(d[:-1]) not in {sol_k, sag_k}
        ]
        return rng.choice(adaylar) if adaylar else None

    # 2–8 kelimelik parça sınırlarını seç
    sinirlar: list[int] = []
    idx = 0
    while idx < n - 1:
        uzunluk = rng.randint(2, 8)
        b = min(n - 1, idx + uzunluk - 1)
        if b >= n - 1:
            break
        kaydir = 0
        while b < n - 1 and _sinir_bolunmez_mi(b) and kaydir < 3:
            b += 1
            kaydir += 1
        if b >= n - 1:
            break
        if not _sinir_bolunmez_mi(b):
            sinirlar.append(b)
        idx = b + 1

    kelimeler = [t[2] for t in tokenlar]
    araya_dolgu: dict[int, str] = {}
    eklenen_dolgular: list[str] = []
    bolunen_sinir = 0

    for b in sinirlar:
        sol = kelimeler[b]
        sag = kelimeler[b + 1]
        if sol[-1] in ".?!":
            # Gerçek cümle sonunu (özellikle ? ve !) koru; arada tek kelimelik dolgu parçası ekle
            if len(eklenen_dolgular) < 4 and rng.random() < 0.25:
                d = _dolgu_sec(sol, sag)
                if d:
                    araya_dolgu[b] = d
                    eklenen_dolgular.append(d)
        elif _nokta_konulabilir_mi(b) and rng.random() < 0.68:
            if sol.endswith(","):
                kelimeler[b] = sol[:-1] + "."
            else:
                kelimeler[b] = sol + "."
            if sag and sag[0].isalpha() and not _camel_veya_kisaltma_mi(sag):
                kelimeler[b + 1] = tr_capitalize(sag)
            bolunen_sinir += 1
            if len(eklenen_dolgular) < 4 and rng.random() < 0.24:
                d = _dolgu_sec(sol, sag)
                if d:
                    araya_dolgu[b] = d
                    eklenen_dolgular.append(d)

    # En az bir cümle ortası '. Büyük' sınırı oluşmasını garanti et
    if bolunen_sinir == 0:
        uygun_sinirlar = [b for b in range(1, n - 1) if _nokta_konulabilir_mi(b)]
        if uygun_sinirlar:
            b = rng.choice(uygun_sinirlar)
            sol = kelimeler[b]
            sag = kelimeler[b + 1]
            kelimeler[b] = (sol[:-1] + ".") if sol.endswith(",") else (sol + ".")
            if sag and sag[0].isalpha() and not _camel_veya_kisaltma_mi(sag):
                kelimeler[b + 1] = tr_capitalize(sag)
            bolunen_sinir += 1
            if not eklenen_dolgular and rng.random() < 0.45:
                d = _dolgu_sec(sol, sag)
                if d:
                    araya_dolgu[b] = d
                    eklenen_dolgular.append(d)

    # Başta tek kelimelik dolgu parçası (~%32, ör. "Yani. Bizim model. İyi bence.")
    bas_dolgu: str | None = None
    if rng.random() < 0.32 or (not eklenen_dolgular and rng.random() < 0.50):
        bas_dolgu = _dolgu_sec(None, kelimeler[0])
        if bas_dolgu:
            eklenen_dolgular.insert(0, bas_dolgu)
            if kelimeler[0] and kelimeler[0][0].isalpha() and not _camel_veya_kisaltma_mi(kelimeler[0]):
                kelimeler[0] = tr_capitalize(kelimeler[0])

    if bolunen_sinir == 0 and not eklenen_dolgular:
        return metin, None

    cikti_parcalar: list[str] = []
    if bas_dolgu:
        cikti_parcalar.append(bas_dolgu)
    for i, k in enumerate(kelimeler):
        cikti_parcalar.append(k)
        if i in araya_dolgu:
            cikti_parcalar.append(araya_dolgu[i])

    yeni = " ".join(cikti_parcalar)
    if yeni == metin:
        return metin, None
    return yeni, {
        "tur": "whisper_parca",
        "bolunen_sinir": bolunen_sinir,
        "dolgu_parca": eklenen_dolgular,
        "parca_sayisi": len(sinirlar) + 1,
    }


TEK_KELIME_DOLGU_CUMLELERI = [
    "Öyle.",
    "Yani.",
    "Neyse.",
    "İşte.",
    "Şey.",
]


def _tek_kelime_dolgu_cumlesi_uygula(
    metin: str,
    rng: random.Random,
    *,
    yasak_araliklar: Sequence[tuple[int, int]] | None = None,
    uzun_paragraf: bool = False,
) -> tuple[str, dict[str, Any] | None]:
    """v1.6 temiz tek kelimelik dolgu cümlesi: yalnızca gerçek cümle sınırlarına 1 veya 2 kez ekler.

    Hiçbir gerçek cümlenin ortasına nokta koymaz, hiçbir virgülü noktaya çevirmez, soru işaretlerini bozmaz.
    """
    if not metin or len(metin.split()) < 3:
        return metin, None

    ilk_m = re.match(r"^\s*(\S+)", metin)
    if not ilk_m:
        return metin, None

    adaylar: list[tuple[str, int, str | None, str | None]] = [
        ("bas", 0, None, ilk_m.group(1))
    ]

    for m in re.finditer(r"(\S+)(?<!\d)([.?!])(\s+)(\S+)", metin):
        nokta_pos = m.start(2)
        if yasak_araliklar and _aralik_cakisir_mi(nokta_pos, m.end(3), yasak_araliklar):
            continue
        sol_tok = m.group(1)
        sag_tok = m.group(4)
        sol_harf = re.sub(r"[^A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû0-9]", "", sol_tok)
        if len(sol_harf) < 2:
            continue
        adaylar.append(("cumle_arasi", m.end(2), sol_tok, sag_tok))

    if not adaylar:
        return metin, None

    if len(adaylar) >= 2 and rng.random() < (0.52 if uzun_paragraf else 0.38):
        hedef_adet = 2
    else:
        hedef_adet = 1

    if hedef_adet == 1:
        if len(adaylar) > 1 and rng.random() < 0.60:
            secilen_adaylar = [rng.choice(adaylar[1:])]
        else:
            secilen_adaylar = [adaylar[0]]
    else:
        secilen_adaylar = rng.sample(adaylar, k=2)

    secilen_adaylar.sort(key=lambda x: x[1])

    def _dolgu_sec(sol_tok: str | None, sag_tok: str | None, kullanilan: set[str]) -> str | None:
        sol_k = tr_lower(re.sub(r"[^\wçğıöşü]", "", sol_tok or ""))
        sag_k = tr_lower(re.sub(r"[^\wçğıöşü]", "", sag_tok or ""))
        aday_d = [
            d
            for d in TEK_KELIME_DOLGU_CUMLELERI
            if tr_lower(d[:-1]) not in {sol_k, sag_k}
            and not (d == "Şey." and (sol_k in _SEY_ONCESI_YASAK or sag_k == "şey"))
        ]
        tercih = [d for d in aday_d if d not in kullanilan]
        havuz_d = tercih if tercih else aday_d
        return rng.choice(havuz_d) if havuz_d else None

    eklenenler: list[tuple[int, str, str]] = []
    kullanilan_dolgular: set[str] = set()
    for tur, ins_idx, sol_tok, sag_tok in secilen_adaylar:
        d = _dolgu_sec(sol_tok, sag_tok, kullanilan_dolgular)
        if d:
            kullanilan_dolgular.add(d)
            eklenenler.append((ins_idx, tur, d))

    if not eklenenler:
        return metin, None

    yeni = metin
    for ins_idx, tur, d in reversed(eklenenler):
        if tur == "bas":
            yeni = f"{d} {yeni}"
        else:
            yeni = f"{yeni[:ins_idx]} {d}{yeni[ins_idx:]}"

    return yeni, {
        "tur": "tek_kelime_dolgu_cumlesi",
        "eklenenler": [d for _, _, d in eklenenler],
        "konumlar": [tur for _, tur, _ in eklenenler],
    }


def _bosluk_duzenle(metin: str) -> str:
    metin = re.sub(r"[ \t]{2,}", " ", metin)
    metin = re.sub(r"\s+([,?!;:])", r"\1", metin)
    return metin.strip()


# --- 2. kirlet ---

def _agirlikli_sirala(ogeler: Sequence[tuple[str, float]], rng: random.Random) -> list[str]:
    """Ağırlıklı, tekrarsız rastgele sıralama."""
    kalan = list(ogeler)
    sirali: list[str] = []
    while kalan:
        toplam = sum(w for _, w in kalan)
        r = rng.random() * toplam
        birikim = 0.0
        sec_idx = len(kalan) - 1
        for idx, (_, w) in enumerate(kalan):
            birikim += w
            if r <= birikim:
                sec_idx = idx
                break
        sirali.append(kalan.pop(sec_idx)[0])
    return sirali


def _v11_duzeltme_uygula(
    metin: str,
    temiz: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    terim_havuzu: Any,
    rng: random.Random,
    yasak_araliklar: list[tuple[int, int]],
    ayar: dict[str, Any],
) -> tuple[str, dict[str, Any] | None]:
    """v1.1 kendini düzeltme seçici: ~%60 yeni türler (1-5), ~%40 klasik (yeni işaretlerle)."""
    zorunlu_tur = ayar.get("duzeltme_turu")
    zincir_uz = ayar.get("zincir_uzunluk")
    v12 = ayar.get("surum") in ("v1.2", "v1.3")

    def _calistir(tur_adi: str) -> tuple[str, dict[str, Any] | None]:
        if tur_adi == "duzeltme_zincir":
            return _duzeltme_zincir_uygula(
                metin, temiz, kullanilan_terimler, terim_havuzu, rng, yasak_araliklar, adim_sayisi=zincir_uz
            )
        if tur_adi == "sayi_duzeltme":
            return _sayi_duzeltme_uygula(
                metin, temiz, kullanilan_terimler, rng, yasak_araliklar, zincir_uzunluk=zincir_uz
            )
        if tur_adi == "obek_vazgecme":
            return _obek_vazgecme_uygula(metin, temiz, kullanilan_terimler, terim_havuzu, rng, yasak_araliklar, v12=v12)
        if tur_adi == "yeniden_baslama":
            return _yeniden_baslama_uygula(metin, temiz, kullanilan_terimler, terim_havuzu, rng, yasak_araliklar, v12=v12)
        if tur_adi == "cumle_arasi_duzeltme":
            return _cumle_arasi_duzeltme_uygula(metin, temiz, kullanilan_terimler, terim_havuzu, rng, yasak_araliklar)
        # Klasik tekli kendini düzeltme (v1.1: yeni işaretlerle ve genişletilmiş adaylarla)
        adaylar = _coklu_adaylari_topla(
            metin, temiz, kullanilan_terimler, terim_havuzu, rng, yasak_araliklar, en_az_y=1
        )
        if not adaylar:
            return metin, None
        bas, bit, x_metin, uygun_yler, kategori = rng.choice(adaylar)
        y_metin = rng.choice(uygun_yler)
        isaret = rng.choice(DUZELTME_ISARETLERI_V11)
        cumle_basi = _cumle_basinda_mi(metin, bas)
        y_goster = tr_capitalize(y_metin) if cumle_basi else y_metin
        x_goster = x_metin
        if cumle_basi and kategori != "terim" and x_goster and not _camel_veya_kisaltma_mi(x_goster):
            x_goster = _tr_uncapitalize_first(x_goster)
        if isaret.startswith("değil"):
            sablon = rng.choice([f"{y_goster} {isaret} {x_goster}", f"{y_goster} {isaret}, {x_goster}"])
        else:
            sablon = rng.choice(
                [
                    f"{y_goster}, {isaret} {x_goster}",
                    f"{y_goster} {isaret} {x_goster}",
                    f"{y_goster}, {isaret}, {x_goster}",
                ]
            )
        return metin[:bas] + sablon + metin[bit:], {
            "tur": "kendini_duzeltme",
            "kategori": kategori,
            "yanlis": y_goster,
            "isaret": isaret,
            "dogru": x_metin,
            "eklenen": sablon,
        }

    if zorunlu_tur:
        return _calistir(zorunlu_tur)

    yeni_turler = [
        ("duzeltme_zincir", 0.22),
        ("sayi_duzeltme", 0.24),
        ("obek_vazgecme", 0.18),
        ("yeniden_baslama", 0.18),
        ("cumle_arasi_duzeltme", 0.18),
    ]

    if rng.random() < 0.56:
        deneme_sirasi = _agirlikli_sirala(yeni_turler, rng) + ["kendini_duzeltme"]
    else:
        deneme_sirasi = ["kendini_duzeltme"] + _agirlikli_sirala(yeni_turler, rng)

    for tur_adi in deneme_sirasi:
        yeni_metin, kayit = _calistir(tur_adi)
        if kayit:
            return yeni_metin, kayit
    return metin, None


def _v14_duzeltme_uygula(
    metin: str,
    temiz: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    terim_havuzu: Any,
    rng: random.Random,
    yasak_araliklar: list[tuple[int, int]],
    ayar: dict[str, Any],
    *,
    sonda_silme_var: bool = False,
) -> tuple[str, dict[str, Any] | None]:
    """v1.4 kendini düzeltme seçici: obek_vazgecme+sonda silme (~%30), secenek_zinciri (~%15), mevcut türler (~%55)."""
    zorunlu_tur = ayar.get("duzeltme_turu")
    zincir_uz = ayar.get("zincir_uzunluk")

    def _calistir(tur_adi: str) -> tuple[str, dict[str, Any] | None]:
        if tur_adi == "sonda_silme":
            return _obek_vazgecme_uygula_v14(
                metin,
                temiz,
                kullanilan_terimler,
                terim_havuzu,
                rng,
                yasak_araliklar,
                ayar,
                sonda_silme_var=sonda_silme_var,
                konum_zorla="son",
            )
        if tur_adi == "obek_vazgecme":
            return _obek_vazgecme_uygula_v14(
                metin,
                temiz,
                kullanilan_terimler,
                terim_havuzu,
                rng,
                yasak_araliklar,
                ayar,
                sonda_silme_var=sonda_silme_var,
                konum_zorla=ayar.get("vazgecme_konum"),
            )
        if tur_adi == "secenek_zinciri":
            return _secenek_zinciri_uygula(
                metin,
                temiz,
                kullanilan_terimler,
                terim_havuzu,
                rng,
                yasak_araliklar,
                zincir_uzunluk=zincir_uz,
                kapsam_zorla=ayar.get("secenek_kapsam"),
            )
        alt_ayar = dict(ayar)
        alt_ayar["surum"] = "v1.3"
        alt_ayar["duzeltme_turu"] = tur_adi
        return _v11_duzeltme_uygula(metin, temiz, kullanilan_terimler, terim_havuzu, rng, yasak_araliklar, alt_ayar)

    if zorunlu_tur:
        return _calistir(zorunlu_tur)

    v14_turler = [
        ("obek_vazgecme", 0.275),
        ("secenek_zinciri", 0.135),
        ("kendini_duzeltme", 0.22),
        ("duzeltme_zincir", 0.09),
        ("sayi_duzeltme", 0.12),
        ("yeniden_baslama", 0.08),
        ("cumle_arasi_duzeltme", 0.08),
    ]
    for tur_adi in _agirlikli_sirala(v14_turler, rng):
        yeni_metin, kayit = _calistir(tur_adi)
        if kayit:
            return yeni_metin, kayit
    return metin, None


def _kirlet_v1(
    temiz: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    rng: random.Random,
    ayar: dict[str, Any],
) -> tuple[str, list[dict[str, Any]]]:
    """v1 uyumluluğu: aynı tohumla v1 çıktısını birebir korur."""
    kelime_sayisi = len(temiz.split())
    agir = bool(ayar.get("agir", False))
    terim_havuzu = ayar.get("terim_havuzu")

    if "hedef_islem_sayisi" in ayar and ayar["hedef_islem_sayisi"] is not None:
        hedef_islem = int(ayar["hedef_islem_sayisi"])
    elif agir:
        hedef_islem = rng.randint(8, 11)
    elif kelime_sayisi < 22:
        hedef_islem = rng.randint(2, 4)
    elif kelime_sayisi < 55:
        hedef_islem = rng.randint(3, 5)
    elif kelime_sayisi < 95:
        hedef_islem = rng.randint(4, 6)
    else:
        hedef_islem = rng.randint(5, 7)

    kd_zorla = ayar.get("kendini_duzeltme")
    if kd_zorla is None:
        kd_sayisi = 0
        if agir:
            kd_sayisi = 2 if rng.random() < 0.45 else (1 if rng.random() < 0.75 else 0)
        elif rng.random() < 0.38:
            kd_sayisi = 1
    else:
        kd_sayisi = int(kd_zorla) if isinstance(kd_zorla, int) and not isinstance(kd_zorla, bool) else (1 if kd_zorla else 0)

    metin = temiz
    islemler: list[dict[str, Any]] = []
    yasak_araliklar: list[tuple[int, int]] = []

    for _ in range(kd_sayisi):
        yeni_metin, kayit = _kendini_duzeltme_uygula(
            metin, temiz, kullanilan_terimler, terim_havuzu, rng, yasak_araliklar, v11=False
        )
        if kayit:
            konum = yeni_metin.find(kayit["eklenen"])
            if konum >= 0:
                yasak_araliklar.append((konum, konum + len(kayit["eklenen"])))
            metin = yeni_metin
            islemler.append(kayit)

    duyulma_olasiligi = ayar.get("terim_duyulma_olasiligi", 0.9 if agir else 0.75)
    duyulan_uygulanan_terimler: list[str] = []
    for t in kullanilan_terimler:
        if not t.get("duyulan"):
            continue
        if rng.random() < duyulma_olasiligi:
            yeni_metin, kayit = _terim_duyulma_uygula(metin, t, rng)
            if kayit:
                metin = yeni_metin
                islemler.append(kayit)
                duyulan_uygulanan_terimler.append(kayit["duyulan_bicim"])

    def _guncel_yasaklar() -> list[tuple[int, int]]:
        korunacak_metinler = list(duyulan_uygulanan_terimler) + [
            i["eklenen"] for i in islemler if i["tur"] == "kendini_duzeltme"
        ]
        return _korunan_araliklar_bul(metin, korunacak_metinler)

    kalan = max(1, hedef_islem - len(islemler))
    if agir:
        konusma_hedef = rng.randint(4, 6)
    else:
        konusma_hedef = max(1, min(kalan, rng.randint(1, max(2, kalan - 1))))

    konusma_plan: list[str] = []
    for _ in range(konusma_hedef):
        konusma_plan.append(rng.choices(["dolgu", "tekrar", "yarim_kelime"], weights=[0.55, 0.27, 0.18], k=1)[0])

    for adim in konusma_plan:
        yasak = _guncel_yasaklar()
        if adim == "dolgu":
            yeni_metin, kayit = _dolgu_uygula(metin, kullanilan_terimler, rng, yasak, v11=False)
        elif adim == "tekrar":
            yeni_metin, kayit = _tekrar_uygula(metin, kullanilan_terimler, rng, yasak)
        else:
            yeni_metin, kayit = _yarim_kelime_uygula(metin, kullanilan_terimler, rng, yasak)
        if kayit:
            metin = yeni_metin
            islemler.append(kayit)

    asr_fonksiyonlari = [
        ("kesme_atma", _asr_kesme_atma),
        ("de_da_bitistirme", _asr_de_da_bitistirme),
        ("ki_bitistirme", _asr_ki_bitistirme),
        ("mi_bitistirme", _asr_mi_bitistirme),
        ("sapka_dusmesi", _asr_sapka_dusmesi),
        ("asr_ses_hatasi", _asr_ses_hatasi),
        ("yanlis_noktalama", _asr_yanlis_noktalama),
        ("noktalama_silme", _asr_noktalama_silme),
        ("buyuk_harf_kucultme", _asr_buyuk_harf_kucultme),
    ]
    ozel_asr = asr_fonksiyonlari[:-3]
    genel_asr = asr_fonksiyonlari[-3:]
    rng.shuffle(ozel_asr)
    rng.shuffle(genel_asr)
    sirali_asr = ozel_asr + genel_asr

    asr_hedef = max(1, hedef_islem - len(islemler))
    uygulanan_asr = 0
    for _, fn in sirali_asr:
        if uygulanan_asr >= asr_hedef and not (agir and len(islemler) < 8):
            break
        yeni_metin, kayit = fn(metin, rng)
        if kayit:
            metin = yeni_metin
            islemler.append(kayit)
            uygulanan_asr += 1

    deneme = 0
    while agir and len(islemler) < 8 and deneme < 10:
        deneme += 1
        yasak = _guncel_yasaklar()
        secim = rng.choice(["dolgu", "tekrar", "yarim_kelime"])
        if secim == "dolgu":
            yeni_metin, kayit = _dolgu_uygula(metin, kullanilan_terimler, rng, yasak, v11=False)
        elif secim == "tekrar":
            yeni_metin, kayit = _tekrar_uygula(metin, kullanilan_terimler, rng, yasak)
        else:
            yeni_metin, kayit = _yarim_kelime_uygula(metin, kullanilan_terimler, rng, yasak)
        if kayit:
            metin = yeni_metin
            islemler.append(kayit)

    metin = _bosluk_duzenle(metin)
    return metin, islemler


def kirlet(
    temiz: str,
    kullanilan_terimler: Sequence[dict[str, Any]],
    rng: random.Random,
    ayar: dict[str, Any] | None = None,
) -> tuple[str, list[dict[str, Any]]]:
    """Temiz metni dikte edilmiş gibi bozar; uygulanan her işlemi kaydeder."""
    ayar = dict(ayar or {})
    if ayar.get("temiz_birak"):
        return temiz, []

    surum = ayar.get("surum")
    if surum == "v1":
        return _kirlet_v1(temiz, kullanilan_terimler, rng, ayar)

    v16 = surum == "v1.6"
    v15_only = surum == "v1.5"
    v15 = surum in ("v1.5", "v1.6")
    v14 = surum in ("v1.4", "v1.5", "v1.6")
    v13 = surum in ("v1.3", "v1.4", "v1.5", "v1.6")
    v12 = surum in ("v1.2", "v1.3", "v1.4", "v1.5", "v1.6")
    korunan_metinler: list[str] = list(ayar.get("_korunan_metinler") or []) if v12 else []

    kelime_sayisi = len(temiz.split())
    uzun_paragraf = v13 and kelime_sayisi >= 100
    agir = bool(ayar.get("agir", False))
    terim_havuzu = ayar.get("terim_havuzu")

    # Hedef işlem sayısı (kısa paragrafta az, uzunda çok; ağırda 8+)
    if "hedef_islem_sayisi" in ayar and ayar["hedef_islem_sayisi"] is not None:
        hedef_islem = int(ayar["hedef_islem_sayisi"])
    elif uzun_paragraf:
        hedef_islem = rng.randint(9, 13) if agir else rng.randint(6, 9)
    elif agir:
        hedef_islem = rng.randint(8, 11)
    elif kelime_sayisi < 22:
        hedef_islem = rng.randint(2, 4)
    elif kelime_sayisi < 55:
        hedef_islem = rng.randint(3, 5)
    elif kelime_sayisi < 95:
        hedef_islem = rng.randint(4, 6)
    else:
        hedef_islem = rng.randint(5, 7)

    # Kendini düzeltme olasılığı (v1.1: ~%45; v1.2: ~%40; v1.3: ~%46; v1.4: ~%48)
    kd_zorla = ayar.get("kendini_duzeltme")
    if kd_zorla is None:
        if ayar.get("duzeltme_turu"):
            kd_sayisi = 1
        elif surum == "v1.2":
            if agir:
                kd_sayisi = 2 if rng.random() < 0.40 else (1 if rng.random() < 0.78 else 0)
            elif rng.random() < 0.36:
                kd_sayisi = 1
            else:
                kd_sayisi = 0
        elif v14:
            if uzun_paragraf:
                if agir:
                    kd_sayisi = 2 if rng.random() < 0.65 else (1 if rng.random() < 0.88 else 0)
                elif rng.random() < 0.45:
                    kd_sayisi = 2 if rng.random() < 0.42 else 1
                else:
                    kd_sayisi = 0
            elif agir:
                kd_sayisi = 2 if rng.random() < 0.46 else (1 if rng.random() < 0.84 else 0)
            elif rng.random() < 0.425:
                kd_sayisi = 1
            else:
                kd_sayisi = 0
        elif uzun_paragraf:
            if agir:
                kd_sayisi = 2 if rng.random() < 0.65 else (1 if rng.random() < 0.86 else 0)
            elif rng.random() < 0.42:
                kd_sayisi = 2 if rng.random() < 0.40 else 1
            else:
                kd_sayisi = 0
        elif agir:
            kd_sayisi = 2 if rng.random() < 0.45 else (1 if rng.random() < 0.82 else 0)
        elif rng.random() < 0.42:
            kd_sayisi = 1
        else:
            kd_sayisi = 0
    else:
        kd_sayisi = int(kd_zorla) if isinstance(kd_zorla, int) and not isinstance(kd_zorla, bool) else (1 if kd_zorla else 0)

    metin = temiz
    islemler: list[dict[str, Any]] = []

    def _asama1_yasaklar(guncel_metin: str) -> list[tuple[int, int]]:
        kd_ekler = [i["eklenen"] for i in islemler if i["tur"] in KENDINI_DUZELTME_TURLERI]
        araliklar = _korunan_araliklar_bul(guncel_metin, kd_ekler)
        if v12:
            if korunan_metinler:
                araliklar.extend(_korunan_araliklar_bul(guncel_metin, korunan_metinler))
            araliklar.extend(_anlamli_isaret_araliklari(guncel_metin, haric_araliklar=araliklar))
        return araliklar

    yasak_araliklar: list[tuple[int, int]] = _asama1_yasaklar(metin) if v12 else []

    # Aşama 1: Kendini düzeltme (v1.1/v1.2/v1.3: klasik + 5 yeni tür; v1.4: gerçek içerikli vazgeçme + seçenek zinciri)
    for _ in range(kd_sayisi):
        if v14:
            yeni_metin, kayit = _v14_duzeltme_uygula(
                metin,
                temiz,
                kullanilan_terimler,
                terim_havuzu,
                rng,
                yasak_araliklar,
                ayar,
                sonda_silme_var=any(i.get("sonda_silme") for i in islemler),
            )
        else:
            yeni_metin, kayit = _v11_duzeltme_uygula(
                metin, temiz, kullanilan_terimler, terim_havuzu, rng, yasak_araliklar, ayar
            )
        if kayit:
            metin = yeni_metin
            islemler.append(kayit)
            yasak_araliklar = _asama1_yasaklar(metin)

    # Aşama 2: Terim duyulma (kullanılan terimler varsa)
    duyulan_uygulanan_terimler: list[str] = []
    whisper_duyulan_yuzeyler: list[str] = []
    if v16:
        aile_plani = ayar.get("_aile_plani")
        aile_adlari = {u["terim"] for u in aile_plani["not_uyeleri"]} if aile_plani else set()
        whisper_zorla = ayar.get("whisper_duyulma")
        whisper_olasiligi = float(ayar.get("whisper_duyulma_olasiligi", 0.42))
        aile_whisper_kaynak: bool | None = None
        aile_duyulan_plani: dict[str, str] = {}
        aile_ham_harf: str | None = None
        if aile_plani:
            if whisper_zorla is not None:
                aile_whisper_kaynak = bool(whisper_zorla)
            else:
                aile_whisper_kaynak = rng.random() < whisper_olasiligi
            aile_duyulan_plani = _aile_duyulan_plani_olustur(aile_plani, aile_whisper_kaynak, rng)
            aile_plani["duyulan_plani"] = aile_duyulan_plani
            aile_plani["whisper_kaynak"] = aile_whisper_kaynak
            harf_rejimi = aile_plani.get("harf_rejimi")
            if harf_rejimi == "not_kucuk_ham_buyuk":
                aile_ham_harf = "buyuk"
            elif harf_rejimi == "not_buyuk_ham_kucuk":
                aile_ham_harf = "kucuk"

        duyulma_olasiligi = ayar.get("terim_duyulma_olasiligi", 0.94 if agir else (0.91 if uzun_paragraf else 0.86))
        mod_zorla = ayar.get("terim_duyulma_modu")
        sirali_terimler = sorted(kullanilan_terimler, key=lambda item: len(item.get("terim", "")), reverse=True)
        for t in sirali_terimler:
            if not t.get("duyulan") and not t.get("duyulan_whisper"):
                continue
            aile_uyesi = t["terim"] in aile_adlari
            etkin_olasilik = 1.0 if (aile_uyesi and float(duyulma_olasiligi) > 0.0) else float(duyulma_olasiligi)
            if rng.random() < etkin_olasilik:
                uzun_diger = [
                    y
                    for t2 in kullanilan_terimler
                    if t2["terim"] != t["terim"] and len(t2["terim"]) > len(t["terim"])
                    for y in _terim_yuzeyleri(t2)
                ]
                korunacak_liste = uzun_diger + list(duyulan_uygulanan_terimler)
                diger_araliklar = _korunan_araliklar_bul(metin, korunacak_liste) if korunacak_liste else None
                yeni_metin, kayit = _terim_duyulma_uygula_v15(
                    metin,
                    t,
                    rng,
                    mod_zorla=mod_zorla,
                    korunan_araliklar=diger_araliklar,
                    whisper_zorla=(aile_whisper_kaynak if aile_uyesi else whisper_zorla),
                    whisper_olasiligi=whisper_olasiligi,
                    tum_gecisler_zorla=aile_uyesi,
                    zorunlu_duyulan=(aile_duyulan_plani.get(t["terim"]) if aile_uyesi else None),
                    ham_harf_tercih=(aile_ham_harf if aile_uyesi else None),
                    tire_koruma=True,
                )
                if kayit:
                    metin = yeni_metin
                    islemler.append(kayit)
                    for g in kayit.get("gecisler", []):
                        if g.get("bozuldu") and g.get("duyulan_bicim"):
                            duyulan_uygulanan_terimler.append(g["duyulan_bicim"])
                            if g.get("duyulma_kaynagi") == "whisper":
                                whisper_duyulan_yuzeyler.append(g["duyulan_bicim"])
    elif v15_only:
        aile_plani = ayar.get("_aile_plani")
        aile_adlari = {u["terim"] for u in aile_plani["not_uyeleri"]} if aile_plani else set()
        whisper_zorla = ayar.get("whisper_duyulma")
        whisper_olasiligi = float(ayar.get("whisper_duyulma_olasiligi", 0.42))
        aile_whisper_kaynak: bool | None = None
        aile_tercih_idx: int | None = None
        if aile_plani:
            if whisper_zorla is not None:
                aile_whisper_kaynak = bool(whisper_zorla)
            else:
                aile_whisper_kaynak = rng.random() < whisper_olasiligi
            aile_tercih_idx = rng.randint(0, 2)

        duyulma_olasiligi = ayar.get("terim_duyulma_olasiligi", 0.94 if agir else (0.91 if uzun_paragraf else 0.86))
        mod_zorla = ayar.get("terim_duyulma_modu")
        sirali_terimler = sorted(kullanilan_terimler, key=lambda item: len(item.get("terim", "")), reverse=True)
        for t in sirali_terimler:
            if not t.get("duyulan") and not t.get("duyulan_whisper"):
                continue
            aile_uyesi = t["terim"] in aile_adlari
            etkin_olasilik = 1.0 if (aile_uyesi and float(duyulma_olasiligi) > 0.0) else float(duyulma_olasiligi)
            if rng.random() < etkin_olasilik:
                uzun_diger = [
                    y
                    for t2 in kullanilan_terimler
                    if t2["terim"] != t["terim"] and len(t2["terim"]) > len(t["terim"])
                    for y in _terim_yuzeyleri(t2)
                ]
                korunacak_liste = uzun_diger + list(duyulan_uygulanan_terimler)
                diger_araliklar = _korunan_araliklar_bul(metin, korunacak_liste) if korunacak_liste else None
                yeni_metin, kayit = _terim_duyulma_uygula_v15(
                    metin,
                    t,
                    rng,
                    mod_zorla=mod_zorla,
                    korunan_araliklar=diger_araliklar,
                    whisper_zorla=(aile_whisper_kaynak if aile_uyesi else whisper_zorla),
                    whisper_olasiligi=whisper_olasiligi,
                    tercih_index=(aile_tercih_idx if aile_uyesi else None),
                    tum_gecisler_zorla=aile_uyesi,
                )
                if kayit:
                    metin = yeni_metin
                    islemler.append(kayit)
                    for g in kayit.get("gecisler", []):
                        if g.get("bozuldu") and g.get("duyulan_bicim"):
                            duyulan_uygulanan_terimler.append(g["duyulan_bicim"])
                            if g.get("duyulma_kaynagi") == "whisper":
                                whisper_duyulan_yuzeyler.append(g["duyulan_bicim"])
    elif v13:
        duyulma_olasiligi = ayar.get("terim_duyulma_olasiligi", 0.9 if agir else (0.85 if uzun_paragraf else 0.75))
        mod_zorla = ayar.get("terim_duyulma_modu")
        sirali_terimler = sorted(kullanilan_terimler, key=lambda item: len(item.get("terim", "")), reverse=True)
        for t in sirali_terimler:
            if not t.get("duyulan"):
                continue
            if rng.random() < duyulma_olasiligi:
                uzun_diger = [
                    y
                    for t2 in kullanilan_terimler
                    if t2["terim"] != t["terim"] and len(t2["terim"]) > len(t["terim"])
                    for y in _terim_yuzeyleri(t2)
                ]
                diger_araliklar = _korunan_araliklar_bul(metin, uzun_diger) if uzun_diger else None
                yeni_metin, kayit = _terim_duyulma_uygula_v13(
                    metin, t, rng, mod_zorla=mod_zorla, korunan_araliklar=diger_araliklar
                )
                if kayit:
                    metin = yeni_metin
                    islemler.append(kayit)
                    for g in kayit.get("gecisler", []):
                        if g.get("bozuldu") and g.get("duyulan_bicim"):
                            duyulan_uygulanan_terimler.append(g["duyulan_bicim"])
    else:
        duyulma_olasiligi = ayar.get("terim_duyulma_olasiligi", 0.9 if agir else 0.75)
        for t in kullanilan_terimler:
            if not t.get("duyulan"):
                continue
            if rng.random() < duyulma_olasiligi:
                yeni_metin, kayit = _terim_duyulma_uygula(metin, t, rng)
                if kayit:
                    metin = yeni_metin
                    islemler.append(kayit)
                    duyulan_uygulanan_terimler.append(kayit["duyulan_bicim"])

    # Korunan aralıkları güncel metne göre yenile (büyük/küçük harf duyarsız + anlamlı "şey" öbekleri)
    def _guncel_yasaklar() -> list[tuple[int, int]]:
        korunacak_metinler: list[str] = list(duyulan_uygulanan_terimler)
        if v12 and korunan_metinler:
            korunacak_metinler.extend(korunan_metinler)
        for i in islemler:
            if v12 and i["tur"] == "dolgu" and i.get("dolgu") in DOLGULAR_ICI_V12_EK:
                korunacak_metinler.append(i["dolgu"])
            if i["tur"] in KENDINI_DUZELTME_TURLERI:
                if i.get("eklenen"):
                    korunacak_metinler.append(i["eklenen"])
                if isinstance(i.get("isaret"), str):
                    korunacak_metinler.append(i["isaret"])
                for isr in i.get("isaretler", []):
                    korunacak_metinler.append(isr)
                if isinstance(i.get("yanlis"), str):
                    korunacak_metinler.append(i["yanlis"])
                for ynl in i.get("yanlislar", []):
                    korunacak_metinler.append(ynl)
        metin_kucuk = tr_lower(metin)
        araliklar = _korunan_araliklar_bul(metin, korunacak_metinler)
        for yuzey in korunacak_metinler:
            yk = tr_lower(yuzey).strip()
            if not yk:
                continue
            for m in re.finditer(rf"(?<!\w){re.escape(yk)}(?!\w)", metin_kucuk):
                araliklar.append((m.start(), m.end()))
            if v12:
                metin_sapkasiz = metin_kucuk.translate(_SAPKA_MAP)
                yk_kelimeler = re.findall(r"[a-zçğıöşü0-9]+", yk.translate(_SAPKA_MAP))
                if len(yk_kelimeler) >= 2:
                    esnek_re = r"(?<!\w)" + r"[\s,.;:?!'\-]*".join(re.escape(w) for w in yk_kelimeler) + r"[.?!]?(?!\w)"
                    for m in re.finditer(esnek_re, metin_sapkasiz):
                        araliklar.append((m.start(), m.end()))
        if v12:
            araliklar.extend(_anlamli_isaret_araliklari(metin, haric_araliklar=araliklar))
        return araliklar + _sey_korunan_araliklar(metin)

    # Aşama 3: Konuşma akış bozulmaları (dolgu, tekrar, yarım kelime)
    kalan = max(1, hedef_islem - len(islemler))
    if uzun_paragraf:
        konusma_hedef = rng.randint(4, 7) if agir else max(2, min(kalan, rng.randint(2, max(3, min(5, kalan)))))
    elif agir:
        konusma_hedef = rng.randint(4, 6)
    else:
        konusma_hedef = max(1, min(kalan, rng.randint(1, max(2, kalan - 1))))

    konusma_plan: list[str] = []
    for _ in range(konusma_hedef):
        konusma_plan.append(rng.choices(["dolgu", "tekrar", "yarim_kelime"], weights=[0.55, 0.27, 0.18], k=1)[0])

    for adim in konusma_plan:
        yasak = _guncel_yasaklar()
        if adim == "dolgu":
            yeni_metin, kayit = _dolgu_uygula(metin, kullanilan_terimler, rng, yasak, v11=True, v12=v12)
        elif adim == "tekrar":
            yeni_metin, kayit = _tekrar_uygula(metin, kullanilan_terimler, rng, yasak)
        else:
            yeni_metin, kayit = _yarim_kelime_uygula(metin, kullanilan_terimler, rng, yasak)
        if kayit:
            metin = yeni_metin
            islemler.append(kayit)

    # Aşama 4: Seyrek tamamı büyük harf (%2) + ASR biçim bozmaları (+ v1.5 whisper_parca / v1.6 tek_kelime_dolgu_cumlesi)
    whisper_parca_uygula = False
    if v15_only:
        if "whisper_parca" in ayar and ayar["whisper_parca"] is not None:
            whisper_parca_uygula = bool(ayar["whisper_parca"])
        else:
            wp_olasilik = float(ayar.get("whisper_parca_olasiligi", 0.35 if uzun_paragraf else 0.18))
            whisper_parca_uygula = rng.random() < wp_olasilik

    if "buyuk_harf" in ayar and ayar["buyuk_harf"] is not None:
        buyuk_harf_uygula = bool(ayar["buyuk_harf"])
    elif whisper_parca_uygula:
        buyuk_harf_uygula = False
    else:
        buyuk_harf_uygula = rng.random() < float(ayar.get("buyuk_harf_olasiligi", 0.022))

    if v16:
        def _whisper_kesme_yasaklari_v16(guncel_m: str) -> list[tuple[int, int]]:
            if not whisper_duyulan_yuzeyler:
                return []
            return _korunan_araliklar_bul(guncel_m, whisper_duyulan_yuzeyler)

        asr_fonksiyonlari = [
            ("kesme_atma", lambda m, r: _asr_kesme_atma_v15(m, r, yasak_araliklar=_whisper_kesme_yasaklari_v16(m))),
            ("de_da_bitistirme", lambda m, r: _asr_de_da_bitistirme(m, r, v11=True, yasak_araliklar=_guncel_yasaklar())),
            ("ki_bitistirme", lambda m, r: _asr_ki_bitistirme(m, r, v11=True, yasak_araliklar=_guncel_yasaklar())),
            ("mi_bitistirme", lambda m, r: _asr_mi_bitistirme(m, r, v11=True, yasak_araliklar=_guncel_yasaklar())),
            ("sapka_dusmesi", _asr_sapka_dusmesi),
            ("asr_ses_hatasi", lambda m, r: _asr_ses_hatasi(m, r, v11=True, yasak_araliklar=_guncel_yasaklar())),
            ("yanlis_noktalama", lambda m, r: _asr_yanlis_noktalama(m, r, v11=True, yasak_araliklar=_guncel_yasaklar(), v16=True)),
            ("noktalama_silme", _asr_noktalama_silme),
        ]
        if not buyuk_harf_uygula:
            asr_fonksiyonlari.append(("buyuk_harf_kucultme", _asr_buyuk_harf_kucultme))
        genel_say = 2 if buyuk_harf_uygula else 3
        ozel_asr = asr_fonksiyonlari[:-genel_say]
        genel_asr = asr_fonksiyonlari[-genel_say:]
        rng.shuffle(ozel_asr)
        rng.shuffle(genel_asr)
        sirali_asr = ozel_asr + genel_asr
    elif v15_only:
        def _whisper_kesme_yasaklari(guncel_m: str) -> list[tuple[int, int]]:
            if not whisper_duyulan_yuzeyler:
                return []
            return _korunan_araliklar_bul(guncel_m, whisper_duyulan_yuzeyler)

        if whisper_parca_uygula:
            asr_fonksiyonlari = [
                ("kesme_atma", lambda m, r: _asr_kesme_atma_v15(m, r, yasak_araliklar=_whisper_kesme_yasaklari(m))),
                ("de_da_bitistirme", lambda m, r: _asr_de_da_bitistirme(m, r, v11=True, yasak_araliklar=_guncel_yasaklar())),
                ("ki_bitistirme", lambda m, r: _asr_ki_bitistirme(m, r, v11=True, yasak_araliklar=_guncel_yasaklar())),
                ("mi_bitistirme", lambda m, r: _asr_mi_bitistirme(m, r, v11=True, yasak_araliklar=_guncel_yasaklar())),
                ("sapka_dusmesi", _asr_sapka_dusmesi),
                ("asr_ses_hatasi", lambda m, r: _asr_ses_hatasi(m, r, v11=True, yasak_araliklar=_guncel_yasaklar())),
            ]
            rng.shuffle(asr_fonksiyonlari)
            sirali_asr = asr_fonksiyonlari
        else:
            asr_fonksiyonlari = [
                ("kesme_atma", lambda m, r: _asr_kesme_atma_v15(m, r, yasak_araliklar=_whisper_kesme_yasaklari(m))),
                ("de_da_bitistirme", lambda m, r: _asr_de_da_bitistirme(m, r, v11=True, yasak_araliklar=_guncel_yasaklar())),
                ("ki_bitistirme", lambda m, r: _asr_ki_bitistirme(m, r, v11=True, yasak_araliklar=_guncel_yasaklar())),
                ("mi_bitistirme", lambda m, r: _asr_mi_bitistirme(m, r, v11=True, yasak_araliklar=_guncel_yasaklar())),
                ("sapka_dusmesi", _asr_sapka_dusmesi),
                ("asr_ses_hatasi", lambda m, r: _asr_ses_hatasi(m, r, v11=True, yasak_araliklar=_guncel_yasaklar())),
                ("yanlis_noktalama", lambda m, r: _asr_yanlis_noktalama(m, r, v11=True, yasak_araliklar=_guncel_yasaklar())),
                ("noktalama_silme", _asr_noktalama_silme),
            ]
            if not buyuk_harf_uygula:
                asr_fonksiyonlari.append(("buyuk_harf_kucultme", _asr_buyuk_harf_kucultme))
            genel_say = 2 if buyuk_harf_uygula else 3
            ozel_asr = asr_fonksiyonlari[:-genel_say]
            genel_asr = asr_fonksiyonlari[-genel_say:]
            rng.shuffle(ozel_asr)
            rng.shuffle(genel_asr)
            sirali_asr = ozel_asr + genel_asr
    elif v12:
        asr_fonksiyonlari = [
            ("kesme_atma", _asr_kesme_atma),
            ("de_da_bitistirme", lambda m, r: _asr_de_da_bitistirme(m, r, v11=True, yasak_araliklar=_guncel_yasaklar())),
            ("ki_bitistirme", lambda m, r: _asr_ki_bitistirme(m, r, v11=True, yasak_araliklar=_guncel_yasaklar())),
            ("mi_bitistirme", lambda m, r: _asr_mi_bitistirme(m, r, v11=True, yasak_araliklar=_guncel_yasaklar())),
            ("sapka_dusmesi", _asr_sapka_dusmesi),
            ("asr_ses_hatasi", lambda m, r: _asr_ses_hatasi(m, r, v11=True, yasak_araliklar=_guncel_yasaklar())),
            ("yanlis_noktalama", lambda m, r: _asr_yanlis_noktalama(m, r, v11=True, yasak_araliklar=_guncel_yasaklar())),
            ("noktalama_silme", _asr_noktalama_silme),
        ]
        if not buyuk_harf_uygula:
            asr_fonksiyonlari.append(("buyuk_harf_kucultme", _asr_buyuk_harf_kucultme))
        genel_say = 2 if buyuk_harf_uygula else 3
        ozel_asr = asr_fonksiyonlari[:-genel_say]
        genel_asr = asr_fonksiyonlari[-genel_say:]
        rng.shuffle(ozel_asr)
        rng.shuffle(genel_asr)
        sirali_asr = ozel_asr + genel_asr
    else:
        asr_fonksiyonlari = [
            ("kesme_atma", _asr_kesme_atma),
            ("de_da_bitistirme", lambda m, r: _asr_de_da_bitistirme(m, r, v11=True)),
            ("ki_bitistirme", lambda m, r: _asr_ki_bitistirme(m, r, v11=True)),
            ("mi_bitistirme", lambda m, r: _asr_mi_bitistirme(m, r, v11=True)),
            ("sapka_dusmesi", _asr_sapka_dusmesi),
            ("asr_ses_hatasi", lambda m, r: _asr_ses_hatasi(m, r, v11=True)),
            ("yanlis_noktalama", lambda m, r: _asr_yanlis_noktalama(m, r, v11=True)),
            ("noktalama_silme", _asr_noktalama_silme),
        ]
        if not buyuk_harf_uygula:
            asr_fonksiyonlari.append(("buyuk_harf_kucultme", _asr_buyuk_harf_kucultme))
        genel_say = 2 if buyuk_harf_uygula else 3
        ozel_asr = asr_fonksiyonlari[:-genel_say]
        genel_asr = asr_fonksiyonlari[-genel_say:]
        rng.shuffle(ozel_asr)
        rng.shuffle(genel_asr)
        sirali_asr = ozel_asr + genel_asr

    asr_hedef = max(1, hedef_islem - len(islemler) - (1 if buyuk_harf_uygula else 0) - (1 if whisper_parca_uygula else 0))
    uygulanan_asr = 0
    yanlis_nokta_parcalari: list[str] = []
    for _, fn in sirali_asr:
        if uygulanan_asr >= asr_hedef and not (agir and len(islemler) < 8):
            break
        yeni_metin, kayit = fn(metin, rng)
        if kayit:
            if v16 and "_parca" in kayit:
                parca_s = kayit.pop("_parca")
                if parca_s:
                    yanlis_nokta_parcalari.append(parca_s)
            metin = yeni_metin
            islemler.append(kayit)
            uygulanan_asr += 1

    # Ağır örneklerde hâlâ 8'in altındaysa ek dolgu/tekrar/yarım kelime ile tamamla
    deneme = 0
    while agir and len(islemler) < 8 and deneme < 10:
        deneme += 1
        yasak = _guncel_yasaklar()
        secim = rng.choice(["dolgu", "tekrar", "yarim_kelime"])
        if secim == "dolgu":
            yeni_metin, kayit = _dolgu_uygula(metin, kullanilan_terimler, rng, yasak, v11=True, v12=v12)
        elif secim == "tekrar":
            yeni_metin, kayit = _tekrar_uygula(metin, kullanilan_terimler, rng, yasak)
        else:
            yeni_metin, kayit = _yarim_kelime_uygula(metin, kullanilan_terimler, rng, yasak)
        if kayit:
            metin = yeni_metin
            islemler.append(kayit)

    # v1.4 vurgu tekrarı: ham girdide yarısı virgülsüz ("bekledik bekledik bekledik"), yarısı virgüllü kalsın
    if v14 and ayar.get("_vurgu_metinler"):
        for v_metin in ayar["_vurgu_metinler"]:
            if v_metin and ", " in v_metin and rng.random() < 0.50:
                virgulsuz = v_metin.replace(", ", " ")
                if v_metin in metin:
                    metin = metin.replace(v_metin, virgulsuz, 1)
                elif tr_lower(v_metin) in metin:
                    metin = metin.replace(tr_lower(v_metin), tr_lower(virgulsuz), 1)

    # v1.5 Whisper parça gürültüsü (v1.6'da kesinlikle çağrılmaz)
    if v15_only and whisper_parca_uygula:
        bolunmez_metinler: list[str] = []
        for s_yuzey in duyulan_uygulanan_terimler:
            if " " in s_yuzey:
                bolunmez_metinler.append(s_yuzey)
        for t in kullanilan_terimler:
            for s_yuzey in _terim_yuzeyleri(t):
                if " " in s_yuzey:
                    bolunmez_metinler.append(s_yuzey)
        for v_metin in ayar.get("_vurgu_metinler") or []:
            if v_metin:
                bolunmez_metinler.append(v_metin)
                bolunmez_metinler.append(v_metin.replace(", ", " "))
        for i in islemler:
            if i["tur"] in KENDINI_DUZELTME_TURLERI:
                if isinstance(i.get("yanlis"), str) and " " in i["yanlis"]:
                    bolunmez_metinler.append(i["yanlis"])
                for ynl in i.get("yanlislar", []):
                    if isinstance(ynl, str) and " " in ynl:
                        bolunmez_metinler.append(ynl)
        bolunmez_araliklar = _korunan_araliklar_bul(metin, bolunmez_metinler)
        bolunmez_araliklar.extend(_sey_korunan_araliklar(metin))
        bolunmez_araliklar.extend(_anlamli_isaret_araliklari(metin, haric_araliklar=bolunmez_araliklar))
        yeni_metin, wp_kayit = _asr_whisper_parca(metin, rng, bolunmez_araliklar=bolunmez_araliklar)
        if wp_kayit:
            metin = yeni_metin
            islemler.append(wp_kayit)

    # v1.6 temiz tek kelimelik dolgu cümlesi (yalnızca gerçek cümle sınırlarına 1–2 kez; buyuk_harf değilse)
    if v16 and not buyuk_harf_uygula:
        if "tek_kelime_dolgu_cumlesi" in ayar and ayar["tek_kelime_dolgu_cumlesi"] is not None:
            tkdc_uygula = bool(ayar["tek_kelime_dolgu_cumlesi"])
        else:
            tkdc_olasilik = float(ayar.get("tek_kelime_dolgu_olasiligi", 0.155 if uzun_paragraf else 0.11))
            tkdc_uygula = rng.random() < tkdc_olasilik
        if tkdc_uygula:
            tkdc_yasak_metinler: list[str] = list(yanlis_nokta_parcalari)
            if korunan_metinler:
                tkdc_yasak_metinler.extend(korunan_metinler)
            for i in islemler:
                if i["tur"] in KENDINI_DUZELTME_TURLERI and i.get("eklenen"):
                    tkdc_yasak_metinler.append(i["eklenen"])
            tkdc_yasaklar = _korunan_araliklar_bul(metin, tkdc_yasak_metinler)
            metin_k = tr_lower(metin)
            for ym in tkdc_yasak_metinler:
                yk = tr_lower(ym).strip()
                if not yk:
                    continue
                for m_y in re.finditer(re.escape(yk), metin_k):
                    tkdc_yasaklar.append((m_y.start(), m_y.end()))
            yeni_metin, tkdc_kayit = _tek_kelime_dolgu_cumlesi_uygula(
                metin,
                rng,
                yasak_araliklar=tkdc_yasaklar,
                uzun_paragraf=uzun_paragraf,
            )
            if tkdc_kayit:
                metin = yeni_metin
                islemler.append(tkdc_kayit)

    metin = _bosluk_duzenle(metin)
    if buyuk_harf_uygula:
        metin = tr_upper(metin)
        islemler.append({"tur": "buyuk_harf"})

    return metin, islemler


# --- 3. sistem_mesaji & not biçimleri ---

def _tekil_not_satiri(
    terim_bilgi: dict[str, Any],
    duyulan_ipucu: str | None,
    kalip_no: int,
    rng: random.Random,
    *,
    duyulan_ipuclari: Sequence[str] | None = None,
    v15: bool = False,
    not_harf_tercih: str | None = None,
) -> str:
    """Tek bir terim için seçilen kalıpta doğal kullanıcı notu üretir."""
    terim = terim_bilgi["terim"]
    okunus = terim_bilgi.get("okunus") or tr_lower(terim)
    tur = terim_bilgi.get("tur", "urun")
    tur_aciklama = TUR_ACIKLAMALARI.get(tur, "özel ad")

    duyulan = duyulan_ipucu
    if not duyulan:
        if v15 and terim_bilgi.get("duyulan_whisper") and rng.random() < 0.40:
            duyulan = rng.choice(terim_bilgi["duyulan_whisper"])
        elif terim_bilgi.get("duyulan"):
            duyulan = rng.choice(terim_bilgi["duyulan"])

    # Ara sıra duyulanı baş harfi büyük göster (gerçek kullanıcı notları gibi)
    duyulan_goster = duyulan
    if duyulan_goster:
        if not_harf_tercih == "kucuk":
            duyulan_goster = tr_lower(duyulan_goster)
        elif not_harf_tercih == "buyuk":
            if rng.random() < 0.65:
                duyulan_goster = " ".join(tr_capitalize(p) for p in duyulan_goster.split())
            else:
                duyulan_goster = tr_capitalize(duyulan_goster)
        elif rng.random() < 0.4:
            duyulan_goster = " ".join(tr_capitalize(p) for p in duyulan_goster.split())

    if duyulan_goster:
        if kalip_no == 1:
            return f'- "{duyulan_goster}" dersem {terim} demek istiyorum.'
        if kalip_no == 2:
            ok = rng.choice(["→", "->"])
            return f"{duyulan_goster} {ok} {terim}"
        if kalip_no == 3:
            return f"{duyulan_goster} dediğim şey {terim}, {tur_aciklama}."
        if kalip_no == 4:
            dir_e = _dir_eki(okunus)
            return f'"{duyulan_goster}" diye bir şey duyarsan {terim}\'{dir_e}.'
        if kalip_no == 5:
            ayrac = rng.choice(["=", ":"])
            return f"- {duyulan_goster} {ayrac} {terim}"
        if kalip_no == 6:
            return f"Mikrofon {duyulan_goster} diye yazıyor ama doğrusu {terim}."
        if kalip_no == 7:
            return f"- {terim} (bazen {duyulan_goster} gibi duyuluyor)"
        if kalip_no == 9:
            return rng.choice(
                [
                    f"{duyulan_goster} diye çıkarsa {terim}",
                    f"- {duyulan_goster} diye çıkarsa {terim}",
                    f"{duyulan_goster} diye çıkarsa {terim}.",
                    f'"{duyulan_goster}" diye çıkarsa {terim}',
                ]
            )
        if kalip_no == 10:
            aday_bicimler: list[str] = []
            gorulen_b: set[str] = set()
            for d in list(duyulan_ipuclari or []) + ([duyulan] if duyulan else []):
                if d and tr_lower(d) != tr_lower(terim) and tr_lower(d) not in gorulen_b:
                    gorulen_b.add(tr_lower(d))
                    aday_bicimler.append(d)
            havuz_kaynak = list(terim_bilgi.get("duyulan", []))
            if v15:
                havuz_kaynak.extend(terim_bilgi.get("duyulan_whisper", []))
            havuz_d = [
                d
                for d in havuz_kaynak
                if d and tr_lower(d) != tr_lower(terim) and tr_lower(d) not in gorulen_b
            ]
            rng.shuffle(havuz_d)
            hedef_adet = 3 if (len(aday_bicimler) + len(havuz_d) >= 3 and rng.random() < 0.30) else 2
            hedef_adet = max(hedef_adet, min(3, len(duyulan_ipuclari or [])))
            for d in havuz_d:
                if len(aday_bicimler) >= hedef_adet:
                    break
                gorulen_b.add(tr_lower(d))
                aday_bicimler.append(d)
            if len(aday_bicimler) >= 2:
                buyut = rng.random() < 0.4
                gosterilen = [
                    (" ".join(tr_capitalize(p) for p in b.split()) if buyut else b)
                    for b in aday_bicimler[:3]
                ]
                birlesik = ", ".join(gosterilen)
                return rng.choice(
                    [
                        f"{birlesik} dersem {terim}",
                        f"{birlesik} dersem {terim}",
                        f"- {birlesik} dersem {terim}",
                        f"{birlesik} dersem {terim} demek istiyorum",
                        f"{birlesik} dersem {terim}.",
                    ]
                )
            return f"{duyulan_goster} dersem {terim}"
        if kalip_no == 11:
            return rng.choice(
                [
                    f"{duyulan_goster} dersem {terim}",
                    f"{duyulan_goster} dersem {terim}",
                    f"- {duyulan_goster} dersem {terim}",
                    f"{duyulan_goster} dersem {terim} demek istiyorum",
                ]
            )

    # Yalnız doğru terimin yazıldığı kalıplar
    if kalip_no % 2 == 0:
        return f"- {terim}"
    return f"* {terim} ({tur_aciklama})"


def _not_metni_olustur(
    not_ogeleri: list[tuple[dict[str, Any], str | None]],
    rng: random.Random,
    *,
    v13: bool = False,
    v15: bool = False,
    v16: bool = False,
    uzun_paragraf: bool = False,
    coklu_duyulma_haritasi: dict[str, list[str]] | None = None,
    not_stili_zorla: str | None = None,
    ic_ice_adlar: set[str] | None = None,
    not_harf_haritasi: dict[str, str] | None = None,
) -> str:
    """En az 8 farklı biçim arasında çeşitlendirerek serbest kullanıcı notu oluşturur."""
    if not not_ogeleri:
        return ""

    if not v13:
        # Tüm terimler için genel not kalıbı seç (10 distinct kalıp)
        stil = rng.choice(
            [
                "tek_satir_sozluk",      # 1. Sözlük: A, B, C
                "cumle_ici",             # 2. Konuşurken A, B gibi terimler geçebilir...
                "madde_yalniz_terim",    # 3. - A \n - B
                "tırnakli_dersem",       # 4. - "X" dersem Y demek istiyorum.
                "ok_isareti",            # 5. X → Y
                "dedigim_sey",           # 6. X dediğim şey Y, ...
                "duyarsan_dir",          # 7. "X" diye bir şey duyarsan Y'dir.
                "esittir_liste",         # 8. - X = Y
                "mikrofon_sikayet",      # 9. Mikrofon X diye yazıyor ama doğrusu Y.
                "karisik_serbest",       # 10. Karışık çok satırlı not + parantezli biçim
            ]
        )
    elif not_stili_zorla:
        stil = not_stili_zorla
    elif v16 and ic_ice_adlar:
        # v1.6 iç içe notlarda %95 açık eşleme biçimleri (kısa/uzun önek eşlemesi net görünür; coklu_dersem dışı)
        if rng.random() < 0.95:
            stil = rng.choice(
                [
                    "tırnakli_dersem",
                    "ok_isareti",
                    "dedigim_sey",
                    "duyarsan_dir",
                    "esittir_liste",
                    "mikrofon_sikayet",
                    "karisik_serbest",
                    "diye_cikarsa",
                    "sade_dersem",
                    "sade_dersem",
                ]
            )
        else:
            stil = "madde_yalniz_terim" if uzun_paragraf else rng.choice(["tek_satir_sozluk", "madde_yalniz_terim"])
    elif v15 and ic_ice_adlar:
        # İç içe notlarda çoğunlukla açık eşleme biçimleri (kısa/uzun önek eşlemesi net görünür)
        if rng.random() < 0.88:
            stil = rng.choice(
                [
                    "tırnakli_dersem",
                    "ok_isareti",
                    "dedigim_sey",
                    "duyarsan_dir",
                    "esittir_liste",
                    "mikrofon_sikayet",
                    "karisik_serbest",
                    "diye_cikarsa",
                    "coklu_dersem",
                    "sade_dersem",
                    "sade_dersem",
                ]
            )
        else:
            stil = "madde_yalniz_terim" if uzun_paragraf else rng.choice(["tek_satir_sozluk", "madde_yalniz_terim"])
    elif uzun_paragraf:
        # Uzun paragraflarda her terim ayrı satırda (3–6 satır)
        stil = rng.choice(
            [
                "madde_yalniz_terim",
                "tırnakli_dersem",
                "ok_isareti",
                "dedigim_sey",
                "duyarsan_dir",
                "esittir_liste",
                "mikrofon_sikayet",
                "karisik_serbest",
                "karisik_serbest",
                "diye_cikarsa",
                "coklu_dersem",
                "sade_dersem",
                "sade_dersem",
            ]
        )
    else:
        stil = rng.choice(
            [
                "tek_satir_sozluk",
                "cumle_ici",
                "madde_yalniz_terim",
                "tırnakli_dersem",
                "ok_isareti",
                "dedigim_sey",
                "duyarsan_dir",
                "esittir_liste",
                "mikrofon_sikayet",
                "karisik_serbest",
                "diye_cikarsa",
                "coklu_dersem",
                "sade_dersem",
            ]
        )

    if stil == "tek_satir_sozluk":
        baslik = rng.choice(["Sözlük:", "Terimler:", "Özel adlar:", "Doğru yazımlar:"])
        adlar = ", ".join(t["terim"] for t, _ in not_ogeleri)
        return f"{baslik} {adlar}"

    if stil == "cumle_ici":
        adlar = ", ".join(t["terim"] for t, _ in not_ogeleri)
        sablon = rng.choice(
            [
                f"Konuşurken {adlar} geçebilir, bunları doğru yaz.",
                f"Metinde {adlar} gibi isimler olabilir, yazımlarını böyle bırak.",
                f"Not olarak ekleyeyim: {adlar} ifadelerini bu şekilde yaz.",
            ]
        )
        return sablon

    if stil == "madde_yalniz_terim":
        isaret = rng.choice(["-", "*"])
        return "\n".join(f"{isaret} {t['terim']}" for t, _ in not_ogeleri)

    kalip_harita = {
        "tırnakli_dersem": 1,
        "ok_isareti": 2,
        "dedigim_sey": 3,
        "duyarsan_dir": 4,
        "esittir_liste": 5,
        "mikrofon_sikayet": 6,
        "diye_cikarsa": 9,
        "coklu_dersem": 10,
        "sade_dersem": 11,
    }
    satirlar: list[str] = []
    for t, duyulan_ipucu in not_ogeleri:
        ipuclari = (coklu_duyulma_haritasi or {}).get(t["terim"]) if v13 else None
        aile_zorunlu_ipucu = bool(v15 and ic_ice_adlar and t["terim"] in ic_ice_adlar)
        harf_t = (not_harf_haritasi or {}).get(t["terim"]) if v16 else None
        if v13 and stil in ("diye_cikarsa", "coklu_dersem", "sade_dersem"):
            gosterilecek_duyulan = duyulan_ipucu
            k_no = kalip_harita[stil]
            if v16 and aile_zorunlu_ipucu and k_no == 10:
                k_no = 11
            elif not_stili_zorla is None and stil != "coklu_dersem" and not (v16 and aile_zorunlu_ipucu) and ipuclari and len(ipuclari) >= 2 and rng.random() < 0.35:
                k_no = 10
        else:
            # Ara sıra duyulan biçimini gizleyip yalnız doğru terimi yaz (iç içe not aile üyelerinde ipucu hep görünür)
            gosterilecek_duyulan = duyulan_ipucu if (aile_zorunlu_ipucu or rng.random() < 0.72) else None
            if stil == "karisik_serbest":
                if v13:
                    if ipuclari and len(ipuclari) >= 2 and not (v16 and aile_zorunlu_ipucu) and rng.random() < 0.65:
                        k_no = 10
                    elif aile_zorunlu_ipucu:
                        k_no = rng.choice([1, 2, 3, 4, 5, 6, 7, 9, 11] if v16 else [1, 2, 3, 4, 5, 6, 7, 9, 10, 11])
                    else:
                        k_no = rng.choice([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11])
                else:
                    k_no = rng.choice([1, 2, 3, 4, 5, 6, 7, 8])
            else:
                k_no = kalip_harita[stil]
                if gosterilecek_duyulan is None and rng.random() < 0.35:
                    k_no = 8
        satirlar.append(
            _tekil_not_satiri(
                t,
                gosterilecek_duyulan,
                k_no,
                rng,
                duyulan_ipuclari=ipuclari,
                v15=v15,
                not_harf_tercih=harf_t,
            )
        )
    return "\n".join(satirlar)


def _sistem_mesaji_detay(
    kullanilan_terimler: Sequence[dict[str, Any]],
    havuz: Sequence[dict[str, Any]] | dict[str, list[dict[str, Any]]],
    rng: random.Random,
    *,
    duyulma_haritasi: dict[str, str] | None = None,
    mod_zorla: str | None = None,
    v13: bool = False,
    v15: bool = False,
    v16: bool = False,
    uzun_paragraf: bool = False,
    coklu_duyulma_haritasi: dict[str, list[str]] | None = None,
    temiz_metin: str | None = None,
    not_stili_zorla: str | None = None,
    aile_plani: dict[str, Any] | None = None,
    duyulma_kaynak_haritasi: dict[str, str] | None = None,
) -> tuple[str | None, dict[str, Any]]:
    """Sistem mesajını ve not meta bilgisini üretir."""
    if mod_zorla is not None:
        mod = mod_zorla
    elif v15:
        r = rng.random()
        if aile_plani is not None:
            if r < 0.94:
                mod = "yonerge_ve_not"
            elif r < 0.97:
                mod = "yalniz_yonerge"
            else:
                mod = "yok"
        elif uzun_paragraf:
            if duyulma_haritasi:
                mod = "yonerge_ve_not" if r < 0.88 else ("yalniz_yonerge" if r < 0.94 else "yok")
            else:
                mod = "yonerge_ve_not" if r < 0.76 else ("yalniz_yonerge" if r < 0.89 else "yok")
        else:
            if duyulma_haritasi:
                mod = "yonerge_ve_not" if r < 0.72 else ("yalniz_yonerge" if r < 0.88 else "yok")
            else:
                mod = "yonerge_ve_not" if r < 0.46 else ("yalniz_yonerge" if r < 0.77 else "yok")
    elif v13 and uzun_paragraf:
        r = rng.random()
        if r < 0.80:
            mod = "yonerge_ve_not"
        elif r < 0.91:
            mod = "yalniz_yonerge"
        else:
            mod = "yok"
    else:
        r = rng.random()
        if r < 0.55:
            mod = "yonerge_ve_not"
        elif r < 0.80:
            mod = "yalniz_yonerge"
        else:
            mod = "yok"

    if mod == "yok":
        return None, {
            "sistem_modu": "yok",
            "not_var": False,
            "nottaki_terimler": [],
            "celdirici_terimler": [],
        }

    if mod == "yalniz_yonerge":
        return SABIT_YONERGE, {
            "sistem_modu": "yalniz_yonerge",
            "not_var": False,
            "nottaki_terimler": [],
            "celdirici_terimler": [],
        }

    # mod == "yonerge_ve_not"
    tum_havuz = _tum_havuz_listesi(havuz)
    kullanilan_benzersiz: list[dict[str, Any]] = []
    gorulen_adlar: set[str] = set()
    for t in kullanilan_terimler:
        ad = t["terim"]
        if ad not in gorulen_adlar:
            gorulen_adlar.add(ad)
            kullanilan_benzersiz.append(t)

    not_ogeleri: list[tuple[dict[str, Any], str | None]] = []
    nottaki_adlar: list[str] = []
    celdirici_adlar: list[str] = []
    ic_ice_adlar: set[str] = set()
    not_harf_haritasi: dict[str, str] = {}

    if v16 and aile_plani is not None:
        temiz_kucuk_kontrol = tr_lower(temiz_metin) if temiz_metin else ""
        duyulan_plani = aile_plani.get("duyulan_plani")
        if not duyulan_plani:
            w_kaynak = bool(aile_plani.get("whisper_kaynak", rng.random() < 0.42))
            duyulan_plani = _aile_duyulan_plani_olustur(aile_plani, w_kaynak, rng)
            aile_plani["duyulan_plani"] = duyulan_plani
            aile_plani["whisper_kaynak"] = w_kaynak
        harf_rejimi = aile_plani.get("harf_rejimi")
        if harf_rejimi == "not_kucuk_ham_buyuk":
            aile_not_harf = "kucuk"
        elif harf_rejimi == "not_buyuk_ham_kucuk":
            aile_not_harf = "buyuk"
        else:
            aile_not_harf = "buyuk" if aile_plani.get("whisper_kaynak") else "kucuk"
        for u in aile_plani["not_uyeleri"]:
            ad = u["terim"]
            ic_ice_adlar.add(ad)
            ipucu: str | None = duyulan_plani.get(ad)
            if not ipucu and duyulma_haritasi and ad in duyulma_haritasi:
                ipucu = duyulma_haritasi[ad]
            not_ogeleri.append((u, ipucu))
            nottaki_adlar.append(ad)
            not_harf_haritasi[ad] = aile_not_harf
            if ad not in gorulen_adlar and (not temiz_kucuk_kontrol or not _kelime_temizde_var_mi(ad, temiz_kucuk_kontrol)):
                celdirici_adlar.append(ad)
    elif v15 and aile_plani is not None:
        temiz_kucuk_kontrol = tr_lower(temiz_metin) if temiz_metin else ""
        # Aile üyelerinin ortak kaynak türünü (whisper vs normal) belirle
        aile_kaynak = "normal"
        if duyulma_kaynak_haritasi:
            for u in aile_plani["not_uyeleri"]:
                if u["terim"] in duyulma_kaynak_haritasi:
                    aile_kaynak = duyulma_kaynak_haritasi[u["terim"]]
                    break
        for u in aile_plani["not_uyeleri"]:
            ad = u["terim"]
            ic_ice_adlar.add(ad)
            if duyulma_haritasi and ad in duyulma_haritasi:
                ipucu: str | None = duyulma_haritasi[ad]
            elif aile_kaynak == "whisper" and u.get("duyulan_whisper"):
                ipucu = rng.choice(u["duyulan_whisper"])
            elif u.get("duyulan"):
                ipucu = rng.choice(u["duyulan"])
            else:
                ipucu = None
            not_ogeleri.append((u, ipucu))
            nottaki_adlar.append(ad)
            if ad not in gorulen_adlar and (not temiz_kucuk_kontrol or not _kelime_temizde_var_mi(ad, temiz_kucuk_kontrol)):
                celdirici_adlar.append(ad)

    for t in kullanilan_benzersiz:
        ad = t["terim"]
        if ad in ic_ice_adlar:
            continue
        if v13 and uzun_paragraf and len(not_ogeleri) >= 5:
            break
        if duyulma_haritasi is not None:
            duyulan_var = ad in duyulma_haritasi
            # Duyulma işlemi uygulanan terimlerin çoğu (v1.3: %85/%88, v1.5: %92/%94) notta yer alır;
            # geri kalanı not dışında kalır ki not-yok kuralı not varken de çalışsın
            if v15:
                olasilik = (0.94 if duyulan_var else 0.62) if uzun_paragraf else (0.92 if duyulan_var else 0.60)
            elif v13 and uzun_paragraf:
                olasilik = 0.88 if duyulan_var else 0.60
            else:
                olasilik = 0.85 if duyulan_var else 0.55
            if rng.random() < olasilik:
                ipucu = duyulma_haritasi.get(ad)
                if ipucu and t.get("duyulan") and rng.random() < (0.15 if v15 else 0.2):
                    if v15 and t.get("duyulan_whisper") and (duyulma_kaynak_haritasi or {}).get(ad) == "whisper":
                        ipucu = rng.choice(t["duyulan_whisper"])
                    else:
                        ipucu = rng.choice(t["duyulan"])
                not_ogeleri.append((t, ipucu))
                nottaki_adlar.append(ad)
        else:
            if rng.random() < 0.85:
                ipucu = rng.choice(t["duyulan"]) if t.get("duyulan") else None
                not_ogeleri.append((t, ipucu))
                nottaki_adlar.append(ad)

    secili_adlar_set = gorulen_adlar | set(nottaki_adlar)
    if v13:
        temiz_kucuk = tr_lower(temiz_metin) if temiz_metin else ""
        aktif_aile = aile_plani["aile"] if (v15 and aile_plani) else None
        celdirici_adaylari = [
            h
            for h in tum_havuz
            if h["terim"] not in secili_adlar_set
            and (not aktif_aile or h.get("aile") != aktif_aile)
            and (not temiz_kucuk or not _kelime_temizde_var_mi(h["terim"], temiz_kucuk))
        ]
    else:
        celdirici_adaylari = [h for h in tum_havuz if h["terim"] not in secili_adlar_set]

    if celdirici_adaylari:
        if v13 and uzun_paragraf:
            # Uzun paragrafta toplam 3–6 satır ve 1–4 dikkat dağıtıcı terim
            m = len(not_ogeleri)
            mevcut_c = len(celdirici_adlar)
            max_c = min(max(0, 4 - mevcut_c), max(0, 6 - m), len(celdirici_adaylari))
            min_c = min(max(1 - mevcut_c, 3 - m, 0), max_c)
            c_adet = rng.randint(min_c, max_c) if max_c > 0 else 0
        else:
            # 0–3 çeldirici terim ekle (eğer henüz hiç terim seçilmediyse en az 1 çeldirici)
            min_c = 1 if not not_ogeleri else 0
            max_c = min(3 if not (v15 and ic_ice_adlar) else 2, len(celdirici_adaylari))
            c_adet = rng.randint(min_c, max_c) if max_c >= min_c else 0
        secilen_celdiriciler = rng.sample(celdirici_adaylari, k=c_adet) if c_adet > 0 else []
        for c in secilen_celdiriciler:
            ipucu_olasilik = 0.75 if (v13 and uzun_paragraf) else 0.6
            if rng.random() < ipucu_olasilik:
                if v15 and c.get("duyulan_whisper") and rng.random() < 0.40:
                    ipucu = rng.choice(c["duyulan_whisper"])
                elif c.get("duyulan"):
                    ipucu = rng.choice(c["duyulan"])
                else:
                    ipucu = None
            else:
                ipucu = None
            not_ogeleri.append((c, ipucu))
            nottaki_adlar.append(c["terim"])
            celdirici_adlar.append(c["terim"])

    if not not_ogeleri:
        return SABIT_YONERGE, {
            "sistem_modu": "yalniz_yonerge",
            "not_var": False,
            "nottaki_terimler": [],
            "celdirici_terimler": [],
        }

    rng.shuffle(not_ogeleri)
    if v16 and aile_plani is not None and ic_ice_adlar:
        # Karışık sıra, kısa not en az %50 olasılıkla uzun nottan önce gelsin (~%58–%62)
        kisa_ad = aile_plani["kisa"]["terim"]
        uzun_adlar_set = {u["terim"] for u in aile_plani["not_uyeleri"] if u["terim"] != kisa_ad}
        kisa_idx = next((idx for idx, (t, _) in enumerate(not_ogeleri) if t["terim"] == kisa_ad), None)
        ilk_uzun_idx = next((idx for idx, (t, _) in enumerate(not_ogeleri) if t["terim"] in uzun_adlar_set), None)
        if kisa_idx is not None and ilk_uzun_idx is not None and kisa_idx > ilk_uzun_idx and rng.random() < 0.35:
            not_ogeleri[kisa_idx], not_ogeleri[ilk_uzun_idx] = not_ogeleri[ilk_uzun_idx], not_ogeleri[kisa_idx]

    not_metni = _not_metni_olustur(
        not_ogeleri,
        rng,
        v13=v13,
        v15=v15,
        v16=v16,
        uzun_paragraf=uzun_paragraf,
        coklu_duyulma_haritasi=coklu_duyulma_haritasi,
        not_stili_zorla=not_stili_zorla,
        ic_ice_adlar=(ic_ice_adlar if (v15 and ic_ice_adlar) else None),
        not_harf_haritasi=(not_harf_haritasi if (v16 and not_harf_haritasi) else None),
    )
    tam_mesaj = f"{SABIT_YONERGE}\n\nKullanıcının notları:\n{not_metni}"
    return tam_mesaj, {
        "sistem_modu": "yonerge_ve_not",
        "not_var": True,
        "nottaki_terimler": nottaki_adlar,
        "celdirici_terimler": celdirici_adlar,
    }


def sistem_mesaji(
    kullanilan_terimler: Sequence[dict[str, Any]],
    havuz: Sequence[dict[str, Any]] | dict[str, list[dict[str, Any]]],
    rng: random.Random,
) -> str | None:
    """SPEC 2. bölüm dağılımına (%55 yönerge+not, %25 yalnız yönerge, %20 yok) göre sistem mesajı üretir."""
    mesaj, _ = _sistem_mesaji_detay(kullanilan_terimler, havuz, rng)
    return mesaj


# --- Not-yok kuralı ---

def not_yok_kuralini_uygula(
    temiz: str,
    sistem_metni: str | None,
    islemler: list[dict[str, Any]],
    nottaki_terimler: set[str] | None = None,
) -> tuple[str, list[dict[str, Any]]]:
    """Not yoksa veya notta ilgili terim yoksa, duyulma uygulanmış terimi hedefte de duyulduğu gibi bırakır.

    Hedef = temiz metin ama o terim yerine duyulan biçim (yalnız noktalama/büyük harf düzeltilmiş hâli).
    Uygulanan her düzeltme `islemler` listesine `not_yok_kurali` olarak eklenir.
    """
    hedef = temiz
    guncel_islemler = list(islemler)

    not_bolumu_var = bool(sistem_metni and "Kullanıcının notları:" in sistem_metni)
    not_metni = ""
    if not_bolumu_var and sistem_metni is not None:
        not_metni = sistem_metni.split("Kullanıcının notları:", 1)[1]

    bilinen_terimler: set[str] = {
        i["terim"] for i in islemler if i.get("tur") == "terim_duyulma" and i.get("terim")
    }
    if nottaki_terimler:
        bilinen_terimler |= set(nottaki_terimler)

    def _uzun_terim_araliklari(guncel_hedef: str, kisa_terim: str) -> list[tuple[int, int]]:
        kisa_k = tr_lower(kisa_terim)
        uzunlar = [
            t2
            for t2 in bilinen_terimler
            if t2 != kisa_terim and len(t2) > len(kisa_terim) and kisa_k in tr_lower(t2)
        ]
        if not uzunlar:
            return []
        araliklar: list[tuple[int, int]] = []
        for u in uzunlar:
            for mu in re.finditer(rf"(?<!\w){re.escape(u)}(?:'[a-zçğıöşü]+)?(?!\w)", guncel_hedef, flags=re.IGNORECASE):
                araliklar.append((mu.start(), mu.end()))
        return araliklar

    for islem in islemler:
        if islem.get("tur") != "terim_duyulma":
            continue
        terim = islem["terim"]
        if not_bolumu_var:
            if nottaki_terimler is not None:
                notta_var = terim in nottaki_terimler
            else:
                notta_var = bool(re.search(rf"(?<!\w){re.escape(terim)}(?!\w)", not_metni))
        else:
            notta_var = False

        if notta_var:
            continue

        if sistem_metni is None:
            neden = "sistem_mesaji_yok"
        elif not not_bolumu_var:
            neden = "not_yok"
        else:
            neden = "terim_notta_yok"

        gecisler = islem.get("gecisler")
        if gecisler:
            arama_bas = 0
            for g in gecisler:
                temiz_bicim = g["temiz_bicim"]
                uzun_araliklar = _uzun_terim_araliklari(hedef, terim)
                eslesme = None
                for m_aday in re.finditer(rf"(?<!\w){re.escape(temiz_bicim)}(?!\w)", hedef[arama_bas:]):
                    a_bas = arama_bas + m_aday.start()
                    a_bit = arama_bas + m_aday.end()
                    if uzun_araliklar and _aralik_cakisir_mi(a_bas, a_bit, uzun_araliklar):
                        continue
                    if a_bit < len(hedef) and hedef[a_bit] == "-" and (a_bit + 1 < len(hedef) and hedef[a_bit + 1].isalnum()):
                        continue
                    eslesme = m_aday
                    break
                if not eslesme:
                    continue
                abs_bas = arama_bas + eslesme.start()
                abs_bit = arama_bas + eslesme.end()
                if not g.get("bozuldu", True):
                    arama_bas = abs_bit
                    continue
                temel = g.get("duyulan_bicim_temel") or g["duyulan_bicim"]
                cumle_basi = _cumle_basinda_mi(hedef, abs_bas)
                hedef_bicim = tr_capitalize(temel) if cumle_basi else temel
                hedef = hedef[:abs_bas] + hedef_bicim + hedef[abs_bit:]
                arama_bas = abs_bas + len(hedef_bicim)
                guncel_islemler.append(
                    {
                        "tur": "not_yok_kurali",
                        "terim": terim,
                        "temiz_bicim": temiz_bicim,
                        "hedef_bicim": hedef_bicim,
                        "neden": neden,
                    }
                )
            continue

        temiz_bicim = islem["temiz_bicim"]
        duyulan_bicim = islem["duyulan_bicim"]
        uzun_araliklar = _uzun_terim_araliklari(hedef, terim)
        eslesme = None
        for m_aday in re.finditer(rf"(?<!\w){re.escape(temiz_bicim)}(?!\w)", hedef):
            if uzun_araliklar and _aralik_cakisir_mi(m_aday.start(), m_aday.end(), uzun_araliklar):
                continue
            eslesme = m_aday
            break
        if not eslesme:
            continue

        cumle_basi = _cumle_basinda_mi(hedef, eslesme.start())
        hedef_bicim = tr_capitalize(duyulan_bicim) if cumle_basi else duyulan_bicim
        hedef = hedef[: eslesme.start()] + hedef_bicim + hedef[eslesme.end() :]

        guncel_islemler.append(
            {
                "tur": "not_yok_kurali",
                "terim": terim,
                "temiz_bicim": temiz_bicim,
                "hedef_bicim": hedef_bicim,
                "neden": neden,
            }
        )

    return hedef, guncel_islemler


# --- 4. ornek_uret ---

def ornek_uret(
    paragraf: dict[str, Any] | str,
    havuz: Sequence[dict[str, Any]] | dict[str, list[dict[str, Any]]],
    rng: random.Random,
    ayar: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """SPEC 2. bölüm biçiminde tek eğitim/değerlendirme örneği + meta üretir."""
    ayar = dict(ayar or {})
    if isinstance(paragraf, str):
        kaynak = {"id": None, "tur": None, "konu": None, "metin": paragraf}
    else:
        kaynak = paragraf

    surum = ayar.get("surum")
    v16 = surum == "v1.6"
    v15_only = surum == "v1.5"
    v15 = surum in ("v1.5", "v1.6")
    v14 = surum in ("v1.4", "v1.5", "v1.6")
    v13 = surum in ("v1.3", "v1.4", "v1.5", "v1.6")

    temiz_orani = float(ayar.get("temiz_orani", 0.08))
    agir_orani = float(ayar.get("agir_orani", 0.15))

    aile_plani: dict[str, Any] | None = None
    if v16:
        temiz_ornek = bool(ayar["temiz_birak"]) if "temiz_birak" in ayar else (rng.random() < temiz_orani)
        agir_ornek = False
        if not temiz_ornek:
            if "agir" in ayar:
                agir_ornek = bool(ayar["agir"])
            else:
                agir_esik = agir_orani / max(1e-6, 1.0 - temiz_orani)
                agir_ornek = rng.random() < agir_esik

        yuvalar_m = list(YUVA_RE.finditer(kaynak["metin"]))
        if "ic_ice_not" in ayar and ayar["ic_ice_not"] is not None:
            ic_ice_uygula = bool(ayar["ic_ice_not"]) and (not temiz_ornek)
        elif temiz_ornek or not yuvalar_m:
            ic_ice_uygula = False
        else:
            # Çok yuvalı ve yalın yuva içeren paragraflarda yüksek öncelik, tek ekli yuvalıda düşük
            yalin_yuva_var = any(m_y.group(3) is None for m_y in yuvalar_m)
            if len(yuvalar_m) >= 2:
                # İki farklı varlık aynı aile çiftine uyuyor mu kontrol et (sıfır ek cümle fırsatı)
                v_list: list[tuple[str, str]] = []
                for idx_m, m_y in enumerate(yuvalar_m):
                    k_v = (m_y.group(1), m_y.group(2)) if m_y.group(2) is not None else (m_y.group(1), f"__u{idx_m}")
                    if k_v not in v_list:
                        v_list.append(k_v)
                cift_uygun = False
                if len(v_list) >= 2:
                    v_turler: dict[str, int] = {}
                    for vt, _ in v_list:
                        v_turler[vt] = v_turler.get(vt, 0) + 1
                    for _, uyeler in _aile_gruplari(havuz).items():
                        kt = uyeler[0].get("tur")
                        for u in uyeler[1:]:
                            ut = u.get("tur")
                            if (kt == ut and v_turler.get(kt, 0) >= 2) or (
                                kt != ut and v_turler.get(kt, 0) >= 1 and v_turler.get(ut, 0) >= 1
                            ):
                                cift_uygun = True
                                break
                        if cift_uygun:
                            break
                if cift_uygun:
                    ic_ice_olasilik = float(ayar.get("ic_ice_not_olasiligi_cift", 0.60 if yalin_yuva_var else 0.50))
                else:
                    ic_ice_olasilik = float(ayar.get("ic_ice_not_olasiligi_coklu", 0.48 if yalin_yuva_var else 0.26))
            else:
                ic_ice_olasilik = float(ayar.get("ic_ice_not_olasiligi_tekil", 0.18 if yalin_yuva_var else 0.04))
            ic_ice_uygula = rng.random() < ic_ice_olasilik
        temiz, kullanilan_terimler, aile_plani = _doldur_v16(
            kaynak["metin"], havuz, rng, ic_ice_not=ic_ice_uygula
        )
    elif v15_only:
        temiz_ornek = bool(ayar["temiz_birak"]) if "temiz_birak" in ayar else (rng.random() < temiz_orani)
        agir_ornek = False
        if not temiz_ornek:
            if "agir" in ayar:
                agir_ornek = bool(ayar["agir"])
            else:
                agir_esik = agir_orani / max(1e-6, 1.0 - temiz_orani)
                agir_ornek = rng.random() < agir_esik

        if "ic_ice_not" in ayar and ayar["ic_ice_not"] is not None:
            ic_ice_uygula = bool(ayar["ic_ice_not"]) and (not temiz_ornek)
        else:
            ic_ice_olasilik = float(ayar.get("ic_ice_not_olasiligi", 0.24))
            ic_ice_uygula = (
                (not temiz_ornek)
                and bool(YUVA_RE.search(kaynak["metin"]))
                and (rng.random() < ic_ice_olasilik)
            )
        temiz, kullanilan_terimler, aile_plani = _doldur_v15(
            kaynak["metin"], havuz, rng, ic_ice_not=ic_ice_uygula
        )
    else:
        temiz, kullanilan_terimler = doldur(kaynak["metin"], havuz, rng)

        temiz_ornek = bool(ayar["temiz_birak"]) if "temiz_birak" in ayar else (rng.random() < temiz_orani)
        agir_ornek = False
        if not temiz_ornek:
            if "agir" in ayar:
                agir_ornek = bool(ayar["agir"])
            else:
                # Genel örneklerin %15'i ağır olacak şekilde kalan paydan oranla
                agir_esik = agir_orani / max(1e-6, 1.0 - temiz_orani)
                agir_ornek = rng.random() < agir_esik

    kirlet_ayar = dict(ayar)
    kirlet_ayar["temiz_birak"] = temiz_ornek
    kirlet_ayar["agir"] = agir_ornek
    kirlet_ayar.setdefault("terim_havuzu", havuz)
    if v14:
        kirlet_ayar["_kaynak_id"] = kaynak.get("id")
        kirlet_ayar["_kaynak_tur"] = kaynak.get("tur")
    if v15 and aile_plani is not None:
        kirlet_ayar["_aile_plani"] = aile_plani

    koruma_islemleri: list[dict[str, Any]] = []
    if v14 and not temiz_ornek:
        temiz, koruma_islemleri, korunan_metinler = _v14_koruma_uygula(
            temiz, kullanilan_terimler, rng, kirlet_ayar, paragraf_tur=kaynak.get("tur")
        )
        if korunan_metinler:
            kirlet_ayar["_korunan_metinler"] = korunan_metinler
        vurgu_metinler = [k["eklenen"] for k in koruma_islemleri if k["tur"] == "vurgu_tekrari"]
        if vurgu_metinler:
            kirlet_ayar["_vurgu_metinler"] = vurgu_metinler
    elif surum in ("v1.2", "v1.3") and not temiz_ornek:
        if v13 and "koruma_olasiligi" not in kirlet_ayar:
            # Genel örneklerin ~%15'inde koruma (temiz %8 hariç payda %92 -> 0.168 * 0.92 ≈ %15.5)
            kirlet_ayar["koruma_olasiligi"] = 0.168
        temiz, koruma_islemleri, korunan_metinler = _v12_koruma_uygula(
            temiz, kullanilan_terimler, rng, kirlet_ayar
        )
        if korunan_metinler:
            kirlet_ayar["_korunan_metinler"] = korunan_metinler

    uzun_paragraf = v13 and len(temiz.split()) >= 100

    ham, islemler = kirlet(temiz, kullanilan_terimler, rng, kirlet_ayar)
    if koruma_islemleri:
        islemler = koruma_islemleri + islemler

    duyulma_haritasi = {
        i["terim"]: i["duyulan"]
        for i in islemler
        if i.get("tur") == "terim_duyulma"
    }

    if v15:
        coklu_duyulma_haritasi = {
            i["terim"]: list(i.get("duyulanlar") or [i["duyulan"]])
            for i in islemler
            if i.get("tur") == "terim_duyulma"
        }
        duyulma_kaynak_haritasi = {
            i["terim"]: str(i.get("duyulma_kaynagi", "normal"))
            for i in islemler
            if i.get("tur") == "terim_duyulma"
        }
        sys_msg, sys_meta = _sistem_mesaji_detay(
            kullanilan_terimler,
            havuz,
            rng,
            duyulma_haritasi=duyulma_haritasi,
            mod_zorla=ayar.get("sistem_modu"),
            v13=True,
            v15=True,
            v16=v16,
            uzun_paragraf=uzun_paragraf,
            coklu_duyulma_haritasi=coklu_duyulma_haritasi,
            temiz_metin=temiz,
            not_stili_zorla=ayar.get("not_stili"),
            aile_plani=aile_plani,
            duyulma_kaynak_haritasi=duyulma_kaynak_haritasi,
        )
    elif v13:
        coklu_duyulma_haritasi = {
            i["terim"]: list(i.get("duyulanlar") or [i["duyulan"]])
            for i in islemler
            if i.get("tur") == "terim_duyulma"
        }
        sys_msg, sys_meta = _sistem_mesaji_detay(
            kullanilan_terimler,
            havuz,
            rng,
            duyulma_haritasi=duyulma_haritasi,
            mod_zorla=ayar.get("sistem_modu"),
            v13=True,
            uzun_paragraf=uzun_paragraf,
            coklu_duyulma_haritasi=coklu_duyulma_haritasi,
            temiz_metin=temiz,
            not_stili_zorla=ayar.get("not_stili"),
        )
    else:
        sys_msg, sys_meta = _sistem_mesaji_detay(
            kullanilan_terimler,
            havuz,
            rng,
            duyulma_haritasi=duyulma_haritasi,
            mod_zorla=ayar.get("sistem_modu"),
        )

    hedef, islemler = not_yok_kuralini_uygula(
        temiz,
        sys_msg,
        islemler,
        nottaki_terimler=set(sys_meta["nottaki_terimler"]),
    )

    messages: list[dict[str, str]] = []
    if sys_msg is not None:
        messages.append({"role": "system", "content": sys_msg})
    messages.append({"role": "user", "content": ham})
    messages.append({"role": "assistant", "content": hedef})

    if v13:
        terimler_meta = [
            {
                "terim": t["terim"],
                "tur": t.get("tur"),
                "ek": t.get("ek"),
                "yuzey": t.get("yuzey"),
                "yuzeyler": list(t.get("yuzeyler") or ([t["yuzey"]] if t.get("yuzey") else [])),
            }
            for t in kullanilan_terimler
        ]
    else:
        terimler_meta = [
            {
                "terim": t["terim"],
                "tur": t.get("tur"),
                "ek": t.get("ek"),
                "yuzey": t.get("yuzey"),
            }
            for t in kullanilan_terimler
        ]

    meta_sonuc: dict[str, Any] = {
        "kaynak_id": kaynak.get("id"),
        "tur": kaynak.get("tur"),
        "konu": kaynak.get("konu"),
        "islemler": islemler,
        "terimler": terimler_meta,
        "not_var": sys_meta["not_var"],
        "sistem_modu": sys_meta["sistem_modu"],
        "nottaki_terimler": sys_meta["nottaki_terimler"],
        "celdirici_terimler": sys_meta["celdirici_terimler"],
        "temiz_ornek": temiz_ornek,
        "agir": agir_ornek,
        "temiz_referans": temiz,
    }
    if v15:
        nottaki_set = set(sys_meta["nottaki_terimler"])
        ic_ice_aktif = bool(
            sys_meta["not_var"]
            and aile_plani is not None
            and sum(1 for u in aile_plani["not_uyeleri"] if u["terim"] in nottaki_set) >= 2
        )
        meta_sonuc["ic_ice_not"] = ic_ice_aktif
        meta_sonuc["ic_ice_aile"] = aile_plani["aile"] if ic_ice_aktif and aile_plani is not None else None
        if v16:
            meta_sonuc["ic_ice_not_ek_cumle"] = bool(
                ic_ice_aktif and aile_plani is not None and aile_plani.get("ek_cumle_eklendi")
            )
            onek_eslesti = False
            if ic_ice_aktif and aile_plani is not None:
                plan = aile_plani.get("duyulan_plani") or {}
                kisa_ad = aile_plani["kisa"]["terim"]
                uzun_adlar = [u["terim"] for u in aile_plani["not_uyeleri"] if u["terim"] != kisa_ad]
                d_kisa = plan.get(kisa_ad)
                if d_kisa and uzun_adlar:
                    onek_k = tr_lower(d_kisa.strip()) + " "
                    plan_uyumlu = all(
                        bool(plan.get(u_ad)) and tr_lower(plan[u_ad]).startswith(onek_k)
                        for u_ad in uzun_adlar
                    )
                    ham_uyumlu = True
                    if kisa_ad in duyulma_haritasi:
                        ham_kisa_onek = tr_lower(duyulma_haritasi[kisa_ad].strip()) + " "
                        for u_ad in uzun_adlar:
                            if u_ad in duyulma_haritasi and not tr_lower(duyulma_haritasi[u_ad]).startswith(ham_kisa_onek):
                                ham_uyumlu = False
                                break
                    not_uyumlu = True
                    if sys_msg and "Kullanıcının notları:\n" in sys_msg:
                        not_bolumu_k = tr_lower(sys_msg.split("Kullanıcının notları:\n", 1)[1])
                        if tr_lower(d_kisa) not in not_bolumu_k or not all(
                            tr_lower(plan[u_ad]) in not_bolumu_k for u_ad in uzun_adlar
                        ):
                            not_uyumlu = False
                    onek_eslesti = plan_uyumlu and ham_uyumlu and not_uyumlu
            meta_sonuc["ic_ice_not_onek_eslesti"] = onek_eslesti
            meta_sonuc["ic_ice_not_harf_rejimi"] = (
                aile_plani.get("harf_rejimi") if ic_ice_aktif and aile_plani is not None else None
            )

    return {
        "messages": messages,
        "meta": meta_sonuc,
    }
