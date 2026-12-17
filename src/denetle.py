"""Bağımsız veri denetimi (Claude yazdı; kirleticiyi yazan Neon'dan ayrı).

  python -X utf8 src/denetle.py            # data/v1/*.jsonl
Çıkış kodu 1: kesin hata var. Uyarılar sayılır ve örneklenir, eğitimi durdurmaz.

Kesin hatalar:
  - JSON/rol yapısı bozuk, boş cevap, cevapta '{' yuvası kalmış, CJK/Hangul harfi
  - sistem mesajı varsa SABIT_YONERGE ile başlamıyor (ya da not başlığı yanlış)
  - kendini düzeltmede vazgeçilen kelime, cevapta ama temiz kaynakta yokken geçiyor
  - aynı kaynak paragraf iki bölümde
  - bölümler arası aynı cevap metni
  - kör/gerçek kümelerin altın metinleriyle 8 kelimelik ortak dizi (sızıntı)
Uyarılar:
  - uydurma: cevaptaki kelime ham girdide, notta ve bilinen yazım düzeltmelerinde yok
  - cevap girdiden %15'ten fazla uzun
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
from ortak import NOT_BASLIGI, SABIT_YONERGE  # noqa: E402

TR = str.maketrans({"I": "ı", "İ": "i"})
CJK = re.compile(r"[぀-ヿ一-鿿가-힯]")
SAPKA = str.maketrans("âîû", "aiu")


def kucuk(s):
    return s.translate(TR).lower().translate(SAPKA)


def kelimeler(s):
    return [w for w in re.split(r"[^\wçğıöşü]+", kucuk(s).replace("'", "").replace("’", "")) if w]


def ngramlar(s, n=8):
    w = kelimeler(s)
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def mesaj(r, rol):
    return next((m["content"] for m in r["messages"] if m["role"] == rol), None)


SURUM = sys.argv[1] if len(sys.argv) > 1 else "v1"


def main():
    hatalar, uyarilar = defaultdict(list), defaultdict(list)
    bolum_kaynak, bolum_cevap = defaultdict(set), defaultdict(set)
    disari = set()
    for y in ["degerlendirme/kor1.jsonl", "degerlendirme/kor2.jsonl", "degerlendirme/ozel/gercek.jsonl", "degerlendirme/ozel/gercek2.jsonl", "degerlendirme/ozel/gercek3.jsonl", "degerlendirme/ozel/gercek4.jsonl", "degerlendirme/ozel/agnogad.jsonl"]:
        p = KOK / y
        if p.exists():
            for s in open(p, encoding="utf-8"):
                if s.strip():
                    disari |= ngramlar(json.loads(s)["altin"])
    sayac = Counter()
    for ad in ("train", "val", "test"):
        p = KOK / "data" / SURUM / f"{ad}.jsonl"
        for no, s in enumerate(open(p, encoding="utf-8"), 1):
            yer = f"{ad}:{no}"
            try:
                r = json.loads(s)
                roller = [m["role"] for m in r["messages"]]
                assert roller in (["user", "assistant"], ["system", "user", "assistant"]), roller
            except Exception as e:  # noqa: BLE001
                hatalar["yapi"].append(f"{yer} {e}")
                continue
            sistem, ham, cevap = mesaj(r, "system"), mesaj(r, "user"), mesaj(r, "assistant")
            meta = r.get("meta", {})
            sayac[f"{ad}_ornek"] += 1
            if not cevap.strip():
                hatalar["bos_cevap"].append(yer)
            if "{" in cevap or "{" in ham:
                hatalar["yuva_kaldi"].append(yer)
            if CJK.search(cevap):
                hatalar["cjk"].append(yer)
            if sistem is not None:
                if not sistem.startswith(SABIT_YONERGE) and not sistem.startswith(NOT_BASLIGI):
                    hatalar["sistem_bicimi"].append(yer)
            kaynak_kucuk = kucuk(meta.get("temiz_referans", "") or "")
            for isl in meta.get("islemler", []):
                if isl.get("tur") in ("duzeltme_zincir", "sayi_duzeltme", "obek_vazgecme", "cumle_arasi_duzeltme"):
                    for y in (isl.get("yanlislar") or [isl.get("yanlis")]):
                        yk = kucuk(y or "")
                        desen = rf"(?<!\w){re.escape(yk)}(?!\w)"
                        say = lambda t: len(re.findall(desen, kucuk(t or "")))  # noqa: E731
                        izinli = max(say(kaynak_kucuk), say(ham) - say(isl.get("eklenen")))
                        if yk and say(cevap) > izinli:
                            hatalar["vazgecilen_cevapta_v11"].append(f"{yer} {isl['tur']} '{y}'")
                    sayac[f"v11_{isl['tur']}"] += 1
                if isl.get("tur") == "kendini_duzeltme":
                    yanlis = kucuk(isl.get("yanlis", ""))
                    if yanlis and re.search(rf"\b{re.escape(yanlis)}\b", kucuk(cevap)) and not re.search(
                            rf"\b{re.escape(yanlis)}\b", kaynak_kucuk or kucuk(cevap.replace(isl.get("yanlis", ""), "", 1))):
                        hatalar["vazgecilen_cevapta"].append(f"{yer} '{isl.get('yanlis')}'")
                    sayac["kendini_duzeltme"] += 1
                sayac[f"islem_{isl.get('tur')}"] += 1
            sayac[f"sistem_{meta.get('sistem_modu', 'yok')}"] += 1
            bolum_kaynak[ad].add(meta.get("kaynak_id"))
            bolum_cevap[ad].add(" ".join(kelimeler(cevap)))
            if ngramlar(cevap) & disari:
                hatalar["kor_sizinti"].append(yer)
            # uydurma: cevaptaki kelime hamda/notta yoksa ve hamın boşluksuz hâlinde de geçmiyorsa
            ham_k = set(kelimeler(ham)) | set(kelimeler(sistem or ""))
            ham_bitisik = "".join(kelimeler(ham))
            not_k = [w for w in kelimeler(sistem or "") if len(w) >= 3]
            meta_k = set()
            for isl in meta.get("islemler", []):
                for alan in ("eski", "temiz_bicim", "dogru"):
                    if isinstance(isl.get(alan), str):
                        meta_k |= set(kelimeler(isl[alan]))
            yeni = [w for w in kelimeler(cevap) if w not in ham_k and w not in ham_bitisik and w not in meta_k
                    and not any(w.startswith(n) for n in not_k)]
            if yeni:
                uyarilar["uydurma"].append(f"{yer} {yeni[:5]}")
            if len(cevap) > 1.15 * len(ham) + 10:
                uyarilar["cevap_uzun"].append(yer)
    for a, b in (("train", "val"), ("train", "test"), ("val", "test")):
        ortak = (bolum_kaynak[a] & bolum_kaynak[b]) - {None}
        if ortak:
            hatalar["kaynak_sizinti"].append(f"{a}/{b}: {sorted(ortak)[:5]} ({len(ortak)})")
        ortak_c = bolum_cevap[a] & bolum_cevap[b]
        if ortak_c:
            hatalar["cevap_sizinti"].append(f"{a}/{b}: {len(ortak_c)} aynı cevap")
    print("SAYAÇ:", dict(sorted(sayac.items())))
    for k, v in uyarilar.items():
        print(f"UYARI {k}: {len(v)}  örn: {v[:4]}")
    for k, v in hatalar.items():
        print(f"HATA {k}: {len(v)}  örn: {v[:4]}")
    print("SONUÇ:", "TEMİZ" if not hatalar else "HATA VAR")
    sys.exit(1 if hatalar else 0)


if __name__ == "__main__":
    main()
