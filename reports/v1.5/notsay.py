import json, re, sys, os
CIKAR = os.environ.get("CIKAR", "1") == "1"
from pathlib import Path
P = Path(os.environ.get("OZEL_DIR", Path(__file__).resolve().parents[2] / "degerlendirme" / "ozel"))
R = Path(os.environ.get("RAPOR_DIR", Path(__file__).resolve().parents[2] / "reports"))

def notlar(s):
    out = []
    for ln in (s or "").split("\n"):
        ln = ln.strip().lstrip("-").strip().rstrip(".")
        m = re.match(r"(.+?) dersem (.+)$", ln)
        if m:
            xs = [x.strip() for x in m.group(1).split(",")]
            out.append((xs, m.group(2).strip()))
    return out

def say(metin, terim, digerleri):
    # terim geçişleri; daha uzun bir başka terimin içinde kalanları sayma
    n = len(re.findall(r"(?<!\w)" + re.escape(terim), metin))
    for d in (digerleri if CIKAR else []):
        if d != terim and terim in d:
            n -= len(re.findall(r"(?<!\w)" + re.escape(d), metin))
    return max(n, 0)

def skor(kume, tahmin_dosyasi):
    altin = {}
    for l in open(P / f"{kume}.jsonl", encoding="utf-8"):
        d = json.loads(l); altin[d["id"]] = d
    tah = {}
    for l in open(R / tahmin_dosyasi, encoding="utf-8"):
        d = json.loads(l); tah[d["id"]] = d.get("cikti", "")
    pay = payda = kalan = 0; kacan = []
    for i, d in altin.items():
        ns = notlar(d.get("notlar"))
        if not ns: continue
        ys = [y for _, y in ns]
        c = tah.get(i, "")
        for xs, y in ns:
            a = say(d["altin"], y, ys)
            if a == 0: continue
            o = min(say(c, y, ys), a)
            payda += a; pay += o
            if o < a: kacan.append(f"{i}:{y} {o}/{a}")
            for x in xs:
                if x.lower() != y.lower():
                    kalan += len(re.findall(r"(?<!\w)" + re.escape(x) + r"(?!\w)", c, flags=re.I))
    return pay, payda, kalan, kacan

if __name__ == "__main__":
    for arg in sys.argv[1:]:
        kume, dosya = arg.split("=")
        p, q, k, kc = skor(kume, dosya)
        print(f"{dosya:45s} {p}/{q} kalan={k}  kaçan: {'; '.join(kc)}")
