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
    tum_kelime_sayilari: list[int] = []
    toplam_tekrarli = 0
    toplam_islem_turleri: Counter[str] = Counter()
    toplam_sonda_silme = 0
    toplam_secenek_zinciri = 0
    for ad, ps in bolumler.items():
        satirlar, sayac = [], Counter()
        bolum_kelime_sayilari: list[int] = []
        bolum_tekrarli = 0
        bolum_islem_turleri: Counter[str] = Counter()
        bolum_sonda_silme = 0
        bolum_secenek_zinciri = 0
        ayar_bolum = {**ayar, "cumle_havuzu": kirlet.cumle_havuzu_olustur(ps)} if surum == "v1.4" else ayar
        for i, p in enumerate(ps):
            n_var = VARYANT[ad] * (
                2 if (surum in ("v1.3", "v1.4") and ad == "train" and p["id"][:3] in ("p15", "p16")) else 1
            )  # v1.3/v1.4: uzun tekrarli-terim paragraflari egitimde 2 kat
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
                for isl in ornek.get("meta", {}).get("islemler", []):
                    tur_adi = isl.get("tur")
                    if tur_adi:
                        bolum_islem_turleri[tur_adi] += 1
                    if isl.get("sonda_silme"):
                        bolum_sonda_silme += 1
                    if tur_adi == "secenek_zinciri":
                        bolum_secenek_zinciri += 1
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
        meta["bolumler"][ad] = {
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
        print(ad, meta["bolumler"][ad])
    meta["kelime_sayisi_dagilimi"] = kelime_dagilimi_hesapla(tum_kelime_sayilari)
    meta["tekrarli_terimli_ornek"] = toplam_tekrarli
    meta["islem_turleri"] = dict(sorted(toplam_islem_turleri.items()))
    meta["sonda_silme_komutu"] = toplam_sonda_silme
    meta["secenek_zinciri"] = toplam_secenek_zinciri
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
