"""Megazeka-Dikte ölçümü: tahminleri altın metinle karşılaştırır.

Kullanım:
  python -X utf8 src/olc.py --kume degerlendirme/kor1.jsonl --tahmin reports/tahmin-v1-kor1.jsonl [--rapor reports/olcum-v1-kor1.json]

Küme satırı: {"id", "kategori", "notlar", "ham", "altin", "alternatif", ...}
  (sentetik test için: {"id", "messages", "meta"} da kabul edilir; altin = asistan mesajı)
Tahmin satırı: {"id", "cikti"}

Ölçütler (SPEC 4. bölüm):
  wer / cer            : altına (ve alternatiflere) en yakın; büyük harf ve noktalama dahil ("tam") ve hariç ("kaba")
  tam_eslesme          : altın ya da alternatiflerden biriyle birebir
  dolgu_kalan          : çıktıda kalan dolgu sayısı (altında olmayan)
  uydurma              : çıktıda olup ham + notlar + altında kökü bulunmayan kelime
  temiz_dokunmama      : kategori "temiz" iken çıktı == ham
  vazgecilen_kalan     : sentetik meta'da kendini düzeltme Y'si çıktıda kaldı mı
  turkce_disi          : CJK/Hangul harfi veya İngilizce ağırlıklı çıktı
"""
import argparse
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

DOLGULAR = ["ıı", "ıııı", "ee", "eee", "ııı", "hmm", "ne bileyim", "neyse", "atıyorum", "öyle yani"]
TR_KUCUK = str.maketrans({"I": "ı", "İ": "i"})
EN_SIK = {"the", "and", "is", "are", "you", "to", "of", "with", "this", "that", "it", "in"}


def kucuk(s):
    return s.translate(TR_KUCUK).lower()


def kelimeler(s, kaba=False):
    s = unicodedata.normalize("NFC", s)
    if kaba:
        s = kucuk(s)
        s = re.sub(r"[^\w\s']", " ", s)
        s = s.replace("'", "").replace("’", "")
    return s.split()


def duzenleme(a, b):
    """Levenshtein uzaklığı (liste ya da karakter dizisi)."""
    if len(a) < len(b):
        a, b = b, a
    onceki = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        simdi = [i]
        for j, y in enumerate(b, 1):
            simdi.append(min(onceki[j] + 1, simdi[j - 1] + 1, onceki[j - 1] + (x != y)))
        onceki = simdi
    return onceki[-1]


def oran(tahmin, altin):
    return duzenleme(tahmin, altin) / max(1, len(altin))


def kok(k):
    k = kucuk(k).strip(".,;:!?\"()[]…-–—")
    k = re.split(r"['’]", k)[0]
    return k[:5]


def kokler(s):
    return {kok(k) for k in kelimeler(s) if kok(k)}


def dolgu_say(metin):
    m = " " + " ".join(kelimeler(metin, kaba=True)) + " "
    return sum(m.count(f" {d} ") for d in DOLGULAR)


def turkce_disi(s):
    if re.search(r"[぀-ヿ一-鿿가-힯]", s):
        return True
    ks = kelimeler(s, kaba=True)
    return len(ks) >= 6 and sum(k in EN_SIK for k in ks) / len(ks) > 0.15


def kume_oku(yol):
    out = []
    for satir in open(yol, encoding="utf-8"):
        if not satir.strip():
            continue
        r = json.loads(satir)
        if "messages" in r:
            m = r["messages"]
            sistem = next((x["content"] for x in m if x["role"] == "system"), None)
            r = {"id": r.get("id") or r["meta"]["id"], "kategori": r.get("meta", {}).get("kategori", "sentetik"),
                 "notlar": sistem, "ham": next(x["content"] for x in m if x["role"] == "user"),
                 "altin": next(x["content"] for x in m if x["role"] == "assistant"), "alternatif": [],
                 "meta": r.get("meta", {})}
        out.append(r)
    return out


def vazgecilenler(meta):
    """Kirletici meta'sından kendini düzeltmede vazgeçilen parçalar (alan adı esnek okunur)."""
    out = []
    for isl in meta.get("islemler", []):
        if isinstance(isl, dict) and isl.get("tur") in ("kendini_duzeltme", "duzeltme"):
            y = isl.get("yanlis") or isl.get("Y") or isl.get("vazgecilen")
            if y:
                out.append(y)
    return out


def olc(kume, tahminler):
    sonuc = defaultdict(lambda: defaultdict(float))
    ornekler = []
    for r in kume:
        t = tahminler.get(r["id"])
        if t is None:
            continue
        altinlar = [r["altin"]] + list(r.get("alternatif") or [])
        wer_tam = min(oran(kelimeler(t), kelimeler(a)) for a in altinlar)
        wer_kaba = min(oran(kelimeler(t, True), kelimeler(a, True)) for a in altinlar)
        cer = min(oran(t, a) for a in altinlar)
        izinli = kokler(r["ham"]) | kokler(r.get("notlar") or "") | set().union(*(kokler(a) for a in altinlar))
        uydurma = sorted({k for k in kelimeler(t) if kok(k) and kok(k) not in izinli})
        dolgu = max(0, dolgu_say(t) - dolgu_say(r["altin"]))
        vaz = [y for y in vazgecilenler(r.get("meta", {})) if kucuk(y) in kucuk(t) and kucuk(y) not in kucuk(r["altin"])]
        d = {
            "wer_tam": wer_tam, "wer_kaba": wer_kaba, "cer": cer,
            "tam_eslesme": float(t.strip() in [a.strip() for a in altinlar]),
            "dolgu_kalan": float(dolgu), "uydurma_var": float(bool(uydurma)),
            "vazgecilen_kalan": float(bool(vaz)), "turkce_disi": float(turkce_disi(t)),
        }
        if r.get("kategori") == "temiz":
            d["temiz_dokunmama"] = float(t.strip() == r["ham"].strip())
        for grup in ("hepsi", r.get("kategori", "?")):
            sonuc[grup]["n"] += 1
            for k, v in d.items():
                sonuc[grup][k] += v
                sonuc[grup]["_n_" + k] += 1
        ornekler.append({"id": r["id"], "kategori": r.get("kategori"), **d, "uydurma": uydurma, "vazgecilen": vaz})
    ozet = {g: {k: (int(v) if k == "n" else round(v / s["_n_" + k], 4)) for k, v in s.items() if not k.startswith("_n_")}
            for g, s in sonuc.items()}
    return ozet, ornekler


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kume", required=True)
    ap.add_argument("--tahmin", required=True)
    ap.add_argument("--rapor")
    a = ap.parse_args()
    kume = kume_oku(a.kume)
    tahmin = {}
    for s in open(a.tahmin, encoding="utf-8"):
        if s.strip():
            x = json.loads(s)
            tahmin[x["id"]] = x["cikti"]
    ozet, ornekler = olc(kume, tahmin)
    eksik = len(kume) - ozet.get("hepsi", {}).get("n", 0)
    print(f"küme {len(kume)} · tahmin {len(tahmin)} · eksik {eksik}")
    alanlar = ["n", "wer_tam", "wer_kaba", "cer", "tam_eslesme", "dolgu_kalan", "uydurma_var", "vazgecilen_kalan", "turkce_disi", "temiz_dokunmama"]
    print("grup".ljust(18) + "".join(f"{x[:10]:>11}" for x in alanlar))
    for g in sorted(ozet, key=lambda g: (g != "hepsi", g)):
        print(g[:17].ljust(18) + "".join(f"{ozet[g].get(x, ''):>11}" for x in alanlar))
    if a.rapor:
        Path(a.rapor).parent.mkdir(parents=True, exist_ok=True)
        json.dump({"ozet": ozet, "ornekler": ornekler, "kume": a.kume, "tahmin": a.tahmin},
                  open(a.rapor, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
