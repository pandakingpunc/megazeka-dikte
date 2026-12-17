"""v1 eğitim/doğrulama/test verisini kurar: temiz paragraflar + terim listesi + kirletici (src/kirlet.py).

  python -X utf8 src/veri_olustur.py [--tohum 42]

Bölme kuralları (SPEC 3):
  - Paragraf kimliğine göre bölünür; bir paragrafın bütün varyantları tek bölümde.
  - Terimlerin %20'si "yalnız test" havuzuna ayrılır (Mustafa'nın kullandığı terimler hep eğitim havuzunda).
    Test paragraflarının yarısı bu havuzdan doldurulur: not okuma genellemesi ayrı ölçülür.
  - Temiz metinde tekrar eden paragraflar (aynı metin) tek kimliğe indirgenir.
"""
import argparse
import hashlib
import json
import os
import random
import re
import sys
from collections import Counter
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
import kirlet  # noqa: E402

KORUNAN = {"Claude Code", "Qwen 3.5 4B", "Gemini 4 Neon", "GPT 6.2 Sol", "Google Colab", "Hugging Face",
           "Unsloth", "Obsidian", "Megazeka"}
VARYANT = {"train": 4, "val": 3, "test": 3}
N_VAL, N_TEST = int(os.environ.get('N_VAL', 200)), int(os.environ.get('N_TEST', 200))


def jsonl(yol):
    with open(yol, encoding="utf-8") as f:
        return [json.loads(s) for s in f if s.strip()]


def _parti_sirasi(yol: Path) -> tuple[int, str]:
    m = re.search(r"temiz_p(\d+)\.jsonl$", yol.name)
    return (int(m.group(1)) if m else 10**9, yol.name)


def kelime_dagilimi_hesapla(kelime_sayilari: list[int]) -> dict:
    """Örnek başına kelime sayısı dağılım istatistiklerini ve aralık sayılarını döndürür."""
    if not kelime_sayilari:
        return {
            "min": 0,
            "max": 0,
            "ortalama": 0.0,
            "medyan": 0,
            "p90": 0,
            "uzun_100_plus": 0,
            "araliklar": {
                "0_29": 0,
                "30_59": 0,
                "60_99": 0,
                "100_149": 0,
                "150_plus": 0,
            },
        }
    sirali = sorted(kelime_sayilari)
    n = len(sirali)
    araliklar = {
        "0_29": sum(1 for x in sirali if x < 30),
        "30_59": sum(1 for x in sirali if 30 <= x < 60),
        "60_99": sum(1 for x in sirali if 60 <= x < 100),
        "100_149": sum(1 for x in sirali if 100 <= x < 150),
        "150_plus": sum(1 for x in sirali if x >= 150),
    }
    p90_idx = min(n - 1, int(0.9 * (n - 1)))
    medyan = sirali[n // 2] if n % 2 == 1 else round((sirali[n // 2 - 1] + sirali[n // 2]) / 2, 1)
    return {
        "min": sirali[0],
        "max": sirali[-1],
        "ortalama": round(sum(sirali) / n, 2),
        "medyan": medyan,
        "p90": sirali[p90_idx],
        "uzun_100_plus": araliklar["100_149"] + araliklar["150_plus"],
        "araliklar": araliklar,
    }


def tekrarli_terimli_mi(ornek: dict) -> bool:
    """Örnekte aynı terimin 2 veya daha fazla kez geçip geçmediğini kontrol eder."""
    meta = ornek.get("meta", {})
    terimler_meta = meta.get("terimler", [])
    if any(len(t.get("yuzeyler") or []) >= 2 for t in terimler_meta):
        return True
    adlar = [t.get("terim") for t in terimler_meta if t.get("terim")]
    if len(adlar) != len(set(adlar)):
        return True
    temiz_ref = meta.get("temiz_referans") or ""
    if temiz_ref and terimler_meta and not any("yuzeyler" in t for t in terimler_meta):
        for t in terimler_meta:
            ad = t.get("terim")
            if ad and len(re.findall(rf"(?<!\w){re.escape(ad)}(?!\w)", temiz_ref, flags=re.IGNORECASE)) >= 2:
                return True
    return False


def not_sinyali_hesapla(satirlar: list[dict]) -> dict:
    """4. madde not sinyali oranlarını (genel ve uzun >=100 kelime) hesaplar."""
    toplam = len(satirlar)
    not_var = 0
    not_uygulanan = 0
    yalniz_celdirici = 0
    uzun_toplam = 0
    uzun_not_var = 0
    uzun_not_uygulanan = 0
    uzun_yalniz_celdirici = 0

    for r in satirlar:
        meta = r.get("meta", {})
        hedef = r["messages"][-1]["content"]
        uzun = len(hedef.split()) >= 100
        if uzun:
            uzun_toplam += 1
        nv = bool(meta.get("not_var"))
        nottaki = set(meta.get("nottaki_terimler") or [])
        uygulandi = any(
            isl.get("tur") == "terim_duyulma" and isl.get("terim") in nottaki
            for isl in meta.get("islemler", [])
        )
        if nv:
            not_var += 1
            if uygulandi:
                not_uygulanan += 1
            else:
                yalniz_celdirici += 1
            if uzun:
                uzun_not_var += 1
                if uygulandi:
                    uzun_not_uygulanan += 1
                else:
                    uzun_yalniz_celdirici += 1

    def _oran(pay: int, payda: int) -> float:
        return round(pay / payda, 4) if payda > 0 else 0.0

    return {
        "toplam": toplam,
        "not_var": not_var,
        "not_uygulanan": not_uygulanan,
        "yalniz_celdirici": yalniz_celdirici,
        "not_uygulanan_genel_oran": _oran(not_uygulanan, toplam),
        "not_uygulanan_not_icinde_oran": _oran(not_uygulanan, not_var),
        "uzun_toplam": uzun_toplam,
        "uzun_not_var": uzun_not_var,
        "uzun_not_uygulanan": uzun_not_uygulanan,
        "uzun_yalniz_celdirici": uzun_yalniz_celdirici,
        "uzun_not_uygulanan_genel_oran": _oran(uzun_not_uygulanan, uzun_toplam),
        "uzun_not_uygulanan_not_icinde_oran": _oran(uzun_not_uygulanan, uzun_not_var),
    }


_SON_NOKTALAMA_RE = re.compile(r"(?<!\d)\.(?!\d)|[?!]")
_NOKTA_BUYUK_CIFTI_RE = re.compile(
    r"([A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû0-9]+)\.\s+([A-ZÇĞİÖŞÜÂÎÛ][A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû0-9]*)"
)
_KELIME_KONUM_RE = re.compile(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû0-9]+")


def noktalama_dengesi_hesapla(satirlar: list[dict]) -> dict:
    """Ham/hedef cümle sonu noktalama oranı ve sahte cümle ortası '. Büyük' oranını hesaplar."""
    ham_son = 0
    hedef_son = 0
    gercek_cift = 0
    sahte_cift = 0

    for r in satirlar:
        ham = r["messages"][-2]["content"]
        hedef = r["messages"][-1]["content"]
        ham_son += len(_SON_NOKTALAMA_RE.findall(ham))
        hedef_son += len(_SON_NOKTALAMA_RE.findall(hedef))

        hedef_k = kirlet.tr_lower(hedef)
        kelime_konumlari = [(m.group(0), m.start(), m.end()) for m in _KELIME_KONUM_RE.finditer(hedef_k)]
        gercek_ikililer: set[tuple[str, str]] = set()
        noktasiz_ikililer: set[tuple[str, str]] = set()
        for idx in range(len(kelime_konumlari) - 1):
            w1, _, e1 = kelime_konumlari[idx]
            w2, s2, _ = kelime_konumlari[idx + 1]
            ara = hedef_k[e1:s2]
            if any(ch in ara for ch in ".?!"):
                gercek_ikililer.add((w1, w2))
            else:
                noktasiz_ikililer.add((w1, w2))

        for m in _NOKTA_BUYUK_CIFTI_RE.finditer(ham):
            w1 = kirlet.tr_lower(m.group(1))
            w2 = kirlet.tr_lower(m.group(2))
            if (w1, w2) in gercek_ikililer:
                gercek_cift += 1
            elif (w1, w2) in noktasiz_ikililer:
                sahte_cift += 1

    toplam_cift = gercek_cift + sahte_cift
    return {
        "ham_son_noktalama": ham_son,
        "hedef_son_noktalama": hedef_son,
        "ham_hedef_nokta_orani": round(ham_son / hedef_son, 4) if hedef_son > 0 else 0.0,
        "gercek_nokta_cifti": gercek_cift,
        "sahte_orta_nokta_cifti": sahte_cift,
        "sahte_orta_nokta_orani": round(sahte_cift / toplam_cift, 4) if toplam_cift > 0 else 0.0,
    }


def terim_havuzu_bol_v15(
    terimler: list[dict],
    rng: random.Random,
    *,
    tireli_min_test: int = 0,
) -> tuple[list[dict], list[dict], dict[str, list[str]]]:
    """v1.5/v1.6 terim havuzu bölünmesi: aynı `aile`deki tüm terimler bütün olarak ya eğitimde ya testte kalır."""
    aile_gruplari: dict[str, list[dict]] = {}
    tekiller_tur: dict[str, list[dict]] = {}
    toplam_tur: Counter[str] = Counter()

    for t in terimler:
        toplam_tur[t["tur"]] += 1
        aile = t.get("aile")
        if aile:
            aile_gruplari.setdefault(str(aile), []).append(t)
        else:
            tekiller_tur.setdefault(t["tur"], []).append(t)

    egitim_havuz: list[dict] = []
    test_havuz: list[dict] = []
    egitim_aileler: list[str] = []
    test_aileler: list[str] = []

    korunan_aileler: list[str] = []
    serbest_aileler: list[str] = []
    for aile_adi in sorted(aile_gruplari.keys()):
        uyeler = sorted(aile_gruplari[aile_adi], key=lambda x: x["terim"])
        aile_gruplari[aile_adi] = uyeler
        if any(u["terim"] in KORUNAN for u in uyeler):
            korunan_aileler.append(aile_adi)
        else:
            serbest_aileler.append(aile_adi)

    rng.shuffle(serbest_aileler)
    if aile_gruplari and serbest_aileler:
        k_aile = min(len(serbest_aileler), max(1, round(len(aile_gruplari) * 0.2)))
    else:
        k_aile = 0

    secilen_test_aileler = set(serbest_aileler[:k_aile])
    if tireli_min_test > 0 and k_aile > 0:
        def _aile_tireli(aile_adi: str) -> bool:
            return any("-" in u["terim"] for u in aile_gruplari[aile_adi])

        serbest_tireli = [a for a in serbest_aileler if _aile_tireli(a)]
        hedef_tireli = min(tireli_min_test, len(serbest_tireli), k_aile)
        mevcut_tireli = [a for a in serbest_aileler[:k_aile] if _aile_tireli(a)]
        eksik = hedef_tireli - len(mevcut_tireli)
        if eksik > 0:
            eklenecek_tireli = [a for a in serbest_aileler[k_aile:] if _aile_tireli(a)][:eksik]
            cikarilacak_normal = [a for a in serbest_aileler[:k_aile] if not _aile_tireli(a)][: len(eklenecek_tireli)]
            for a_cikar, a_ekle in zip(cikarilacak_normal, eklenecek_tireli):
                secilen_test_aileler.remove(a_cikar)
                secilen_test_aileler.add(a_ekle)

    for aile_adi in sorted(aile_gruplari.keys()):
        if aile_adi in secilen_test_aileler:
            test_havuz.extend(aile_gruplari[aile_adi])
            test_aileler.append(aile_adi)
        else:
            egitim_havuz.extend(aile_gruplari[aile_adi])
            egitim_aileler.append(aile_adi)

    mevcut_test_tur: Counter[str] = Counter(t["tur"] for t in test_havuz)
    for tur in sorted(toplam_tur.keys()):
        ts = sorted(tekiller_tur.get(tur, []), key=lambda t: t["terim"])
        if not ts:
            continue
        rng.shuffle(ts)
        serbest = [t for t in ts if t["terim"] not in KORUNAN]
        hedef_test = max(1, round(toplam_tur[tur] * 0.2))
        kalan = max(0, hedef_test - mevcut_test_tur[tur])
        secilen_test = serbest[:kalan]
        secilen_adlar = {t["terim"] for t in secilen_test}
        test_havuz.extend(secilen_test)
        egitim_havuz.extend(t for t in ts if t["terim"] not in secilen_adlar)

    return egitim_havuz, test_havuz, {
        "egitim_aileler": sorted(egitim_aileler),
        "test_aileler": sorted(test_aileler),
    }


def _ekli_not_uygulama_say(ornek: dict) -> int:
    """Örnekte notta yer alan ve ekli olarak düzeltilen terim geçiş sayısını döndürür."""
    meta = ornek.get("meta", {})
    if not meta.get("not_var"):
        return 0
    nottaki = set(meta.get("nottaki_terimler") or [])
    if not nottaki:
        return 0
    toplam = 0
    for isl in meta.get("islemler", []):
        if isl.get("tur") == "terim_duyulma" and isl.get("terim") in nottaki:
            gecisler = isl.get("gecisler")
            if gecisler:
                for g in gecisler:
                    if g.get("bozuldu", True) and g.get("ek"):
                        toplam += 1
            elif isl.get("ek"):
                toplam += 1
    return toplam


def olustur(
    surum: str = "v1",
    tohum: int = 42,
    kaynak_dir: Path | None = None,
    cikti_dir: Path | None = None,
    n_val: int = N_VAL,
    n_test: int = N_TEST,
) -> dict:
    rng = random.Random(tohum)
    kaynak_kok = Path(kaynak_dir) if kaynak_dir is not None else (KOK / "data/kaynak")

    terimler = jsonl(kaynak_kok / "terimler.jsonl")
    kaynak_dosyalar = sorted(kaynak_kok.glob("temiz_p*.jsonl"), key=_parti_sirasi)
    paragraflar, gorulen = [], set()
    for p in kaynak_dosyalar:
        for r in jsonl(p):
            anahtar = " ".join(r["metin"].lower().split())
            if anahtar in gorulen:
                continue
            gorulen.add(anahtar)
            paragraflar.append(r)
    print(f"{len(paragraflar)} paragraf, {len(terimler)} terim")

    aile_bolunmesi: dict[str, list[str]] | None = None
    if surum in ("v1.5", "v1.6"):
        egitim_havuz, test_havuz, aile_bolunmesi = terim_havuzu_bol_v15(
            terimler, rng, tireli_min_test=(2 if surum == "v1.6" else 0)
        )
    else:
        tur_grup = {}
        for t in terimler:
            tur_grup.setdefault(t["tur"], []).append(t)
        egitim_havuz, test_havuz = [], []
        for tur, ts in sorted(tur_grup.items()):
            ts = sorted(ts, key=lambda t: t["terim"])
            rng.shuffle(ts)
            serbest = [t for t in ts if t["terim"] not in KORUNAN]
            k = max(1, round(len(ts) * 0.2))
            test_havuz += serbest[:k]
            egitim_havuz += [t for t in ts if t not in serbest[:k]]
    print(f"terim havuzu: eğitim {len(egitim_havuz)}, yalnız test {len(test_havuz)}")

    rng.shuffle(paragraflar)
    bolumler = {"test": paragraflar[:n_test], "val": paragraflar[n_test:n_test + n_val],
                "train": paragraflar[n_test + n_val:]}
    ayar = {} if surum == "v1" else {"surum": surum}
    cikti = Path(cikti_dir) if cikti_dir is not None else (KOK / "data" / surum)
    cikti.mkdir(parents=True, exist_ok=True)
    meta = {
        "surum": surum,
        "tohum": tohum,
        "kaynak_dosyalar": [p.name for p in kaynak_dosyalar],
        "terim_test_havuzu": sorted(t["terim"] for t in test_havuz),
        "bolumler": {},
    }
    if aile_bolunmesi is not None:
        meta["terim_aile_bolunmesi"] = aile_bolunmesi

    tum_kelime_sayilari: list[int] = []
    toplam_tekrarli = 0
    toplam_islem_turleri: Counter[str] = Counter()
    toplam_sonda_silme = 0
    toplam_secenek_zinciri = 0
    toplam_ic_ice_not = 0
    toplam_ic_ice_not_onek_eslesen = 0
    toplam_ic_ice_not_ek_cumle = 0
    toplam_ekli_not_uygulama = 0
    toplam_ekli_not_uygulama_ornek = 0
    toplam_whisper_parca = 0
    toplam_whisper_duyulma = 0
    toplam_tek_kelime_dolgu = 0
    toplam_noktalama = {
        "ham_son_noktalama": 0,
        "hedef_son_noktalama": 0,
        "gercek_nokta_cifti": 0,
        "sahte_orta_nokta_cifti": 0,
    }
    train_not_sinyali: dict | None = None

    for ad, ps in bolumler.items():
        satirlar, sayac = [], Counter()
        bolum_kelime_sayilari: list[int] = []
        bolum_tekrarli = 0
        bolum_islem_turleri: Counter[str] = Counter()
        bolum_sonda_silme = 0
        bolum_secenek_zinciri = 0
        bolum_ic_ice_not = 0
        bolum_ic_ice_not_onek_eslesen = 0
        bolum_ic_ice_not_ek_cumle = 0
        bolum_ekli_not_uygulama = 0
        bolum_ekli_not_uygulama_ornek = 0
        bolum_whisper_parca = 0
        bolum_whisper_duyulma = 0
        bolum_tek_kelime_dolgu = 0
        ayar_bolum = {**ayar, "cumle_havuzu": kirlet.cumle_havuzu_olustur(ps)} if surum in ("v1.4", "v1.5", "v1.6") else ayar
        for i, p in enumerate(ps):
            n_var = VARYANT[ad] * (
                2 if (surum in ("v1.3", "v1.4", "v1.5", "v1.6") and ad == "train" and p["id"][:3] in ("p15", "p16")) else 1
            )  # v1.3..v1.6: uzun tekrarli-terim paragraflari egitimde 2 kat
            for v in range(n_var):
                havuz = test_havuz if (ad == "test" and (i + v) % 2 == 0) else egitim_havuz
                ornek = kirlet.ornek_uret(p, havuz, rng, ayar_bolum)
                ornek["id"] = f"{ad}-{p['id']}-{v}"
                ornek.setdefault("meta", {})["terim_havuzu"] = "test" if havuz is test_havuz else "egitim"
                satirlar.append(ornek)
                roller = tuple(m["role"] for m in ornek["messages"])
                sayac["sistem_yok" if roller[0] != "system" else ("not_var" if "notları:" in ornek["messages"][0]["content"] else "yalniz_yonerge")] += 1
                hedef_metin = ornek["messages"][-1]["content"]
                bolum_kelime_sayilari.append(len(hedef_metin.split()))
                if tekrarli_terimli_mi(ornek):
                    bolum_tekrarli += 1
                if ornek.get("meta", {}).get("ic_ice_not"):
                    bolum_ic_ice_not += 1
                    if ornek["meta"].get("ic_ice_not_onek_eslesti"):
                        bolum_ic_ice_not_onek_eslesen += 1
                    if ornek["meta"].get("ic_ice_not_ek_cumle"):
                        bolum_ic_ice_not_ek_cumle += 1
                ekli_say = _ekli_not_uygulama_say(ornek)
                if ekli_say > 0:
                    bolum_ekli_not_uygulama += ekli_say
                    bolum_ekli_not_uygulama_ornek += 1
                for isl in ornek.get("meta", {}).get("islemler", []):
                    tur_adi = isl.get("tur")
                    if tur_adi:
                        bolum_islem_turleri[tur_adi] += 1
                    if isl.get("sonda_silme"):
                        bolum_sonda_silme += 1
                    if tur_adi == "secenek_zinciri":
                        bolum_secenek_zinciri += 1
                    if tur_adi == "whisper_parca":
                        bolum_whisper_parca += 1
                    if tur_adi == "tek_kelime_dolgu_cumlesi":
                        bolum_tek_kelime_dolgu += 1
                    if tur_adi == "terim_duyulma" and isl.get("duyulma_kaynagi") == "whisper":
                        bolum_whisper_duyulma += 1
        rng.shuffle(satirlar)
        yol = cikti / f"{ad}.jsonl"
        with open(yol, "w", encoding="utf-8") as f:
            for s in satirlar:
                f.write(json.dumps(s, ensure_ascii=False) + "\n")
        tum_kelime_sayilari.extend(bolum_kelime_sayilari)
        toplam_tekrarli += bolum_tekrarli
        toplam_islem_turleri.update(bolum_islem_turleri)
        toplam_sonda_silme += bolum_sonda_silme
        toplam_secenek_zinciri += bolum_secenek_zinciri
        toplam_ic_ice_not += bolum_ic_ice_not
        toplam_ic_ice_not_onek_eslesen += bolum_ic_ice_not_onek_eslesen
        toplam_ic_ice_not_ek_cumle += bolum_ic_ice_not_ek_cumle
        toplam_ekli_not_uygulama += bolum_ekli_not_uygulama
        toplam_ekli_not_uygulama_ornek += bolum_ekli_not_uygulama_ornek
        toplam_whisper_parca += bolum_whisper_parca
        toplam_whisper_duyulma += bolum_whisper_duyulma
        toplam_tek_kelime_dolgu += bolum_tek_kelime_dolgu
        bolum_meta = {
            "paragraf": len(ps),
            "ornek": len(satirlar),
            "sistem": dict(sayac),
            "kelime_sayisi_dagilimi": kelime_dagilimi_hesapla(bolum_kelime_sayilari),
            "tekrarli_terimli_ornek": bolum_tekrarli,
            "islem_turleri": dict(sorted(bolum_islem_turleri.items())),
            "sonda_silme_komutu": bolum_sonda_silme,
            "secenek_zinciri": bolum_secenek_zinciri,
            "sha256": hashlib.sha256(yol.read_bytes()).hexdigest(),
        }
        if surum in ("v1.5", "v1.6"):
            bolum_not_sinyali = not_sinyali_hesapla(satirlar)
            bolum_meta["ic_ice_not_ornek"] = bolum_ic_ice_not
            bolum_meta["ekli_not_uygulama"] = bolum_ekli_not_uygulama
            bolum_meta["ekli_not_uygulama_ornek"] = bolum_ekli_not_uygulama_ornek
            bolum_meta["whisper_parca"] = bolum_whisper_parca
            bolum_meta["whisper_duyulma"] = bolum_whisper_duyulma
            bolum_meta["not_sinyali"] = bolum_not_sinyali
            if ad == "train":
                train_not_sinyali = bolum_not_sinyali
        if surum == "v1.6":
            bolum_noktalama = noktalama_dengesi_hesapla(satirlar)
            for k_n in ("ham_son_noktalama", "hedef_son_noktalama", "gercek_nokta_cifti", "sahte_orta_nokta_cifti"):
                toplam_noktalama[k_n] += bolum_noktalama[k_n]
            bolum_meta["tek_kelime_dolgu_cumlesi"] = bolum_tek_kelime_dolgu
            bolum_meta["ic_ice_not_onek_eslesen"] = bolum_ic_ice_not_onek_eslesen
            bolum_meta["ic_ice_not_onek_eslesen_orani"] = (
                round(bolum_ic_ice_not_onek_eslesen / bolum_ic_ice_not, 4) if bolum_ic_ice_not > 0 else 0.0
            )
            bolum_meta["ic_ice_not_ek_cumle"] = bolum_ic_ice_not_ek_cumle
            bolum_meta["ic_ice_not_ek_cumle_orani"] = (
                round(bolum_ic_ice_not_ek_cumle / bolum_ic_ice_not, 4) if bolum_ic_ice_not > 0 else 0.0
            )
            bolum_meta["noktalama_dengesi"] = bolum_noktalama
        meta["bolumler"][ad] = bolum_meta
        print(ad, meta["bolumler"][ad])
    meta["kelime_sayisi_dagilimi"] = kelime_dagilimi_hesapla(tum_kelime_sayilari)
    meta["tekrarli_terimli_ornek"] = toplam_tekrarli
    meta["islem_turleri"] = dict(sorted(toplam_islem_turleri.items()))
    meta["sonda_silme_komutu"] = toplam_sonda_silme
    meta["secenek_zinciri"] = toplam_secenek_zinciri
    if surum in ("v1.5", "v1.6"):
        meta["ic_ice_not_ornek"] = toplam_ic_ice_not
        meta["ekli_not_uygulama"] = toplam_ekli_not_uygulama
        meta["ekli_not_uygulama_ornek"] = toplam_ekli_not_uygulama_ornek
        meta["whisper_parca"] = toplam_whisper_parca
        meta["whisper_duyulma"] = toplam_whisper_duyulma
        if surum == "v1.6":
            meta["tek_kelime_dolgu_cumlesi"] = toplam_tek_kelime_dolgu
            meta["ic_ice_not_onek_eslesen"] = toplam_ic_ice_not_onek_eslesen
            meta["ic_ice_not_onek_eslesen_orani"] = (
                round(toplam_ic_ice_not_onek_eslesen / toplam_ic_ice_not, 4) if toplam_ic_ice_not > 0 else 0.0
            )
            meta["ic_ice_not_ek_cumle"] = toplam_ic_ice_not_ek_cumle
            meta["ic_ice_not_ek_cumle_orani"] = (
                round(toplam_ic_ice_not_ek_cumle / toplam_ic_ice_not, 4) if toplam_ic_ice_not > 0 else 0.0
            )
            t_ham = toplam_noktalama["ham_son_noktalama"]
            t_hed = toplam_noktalama["hedef_son_noktalama"]
            t_ger = toplam_noktalama["gercek_nokta_cifti"]
            t_sah = toplam_noktalama["sahte_orta_nokta_cifti"]
            meta["noktalama_dengesi"] = {
                "ham_son_noktalama": t_ham,
                "hedef_son_noktalama": t_hed,
                "ham_hedef_nokta_orani": round(t_ham / t_hed, 4) if t_hed > 0 else 0.0,
                "gercek_nokta_cifti": t_ger,
                "sahte_orta_nokta_cifti": t_sah,
                "sahte_orta_nokta_orani": round(t_sah / (t_ger + t_sah), 4) if (t_ger + t_sah) > 0 else 0.0,
            }
        karsilastirma: dict[str, dict] = {}
        ref_surumler = ("v1.3", "v1.4", "v1.5") if surum == "v1.6" else ("v1.3", "v1.4")
        for ref_surum in ref_surumler:
            ref_yol = KOK / "data" / ref_surum / "train.jsonl"
            if ref_yol.exists():
                karsilastirma[ref_surum] = not_sinyali_hesapla(jsonl(ref_yol))
        if train_not_sinyali is not None:
            karsilastirma[surum] = train_not_sinyali
        meta["not_sinyali_karsilastirma"] = karsilastirma
    with open(cikti / "metadata.json", "w", encoding="utf-8") as mf:
        json.dump(meta, mf, ensure_ascii=False, indent=1)
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tohum", type=int, default=42)
    ap.add_argument("--surum", default="v1", help="kirletici sürümü ve çıktı klasörü (data/<surum>)")
    a = ap.parse_args()
    olustur(surum=a.surum, tohum=a.tohum)


if __name__ == "__main__":
    main()
