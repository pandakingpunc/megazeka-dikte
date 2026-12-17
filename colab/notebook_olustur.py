"""Colab not defterini yerel dosyalardan üretir (Megazeka-Kesir v2.0 not defterinden uyarlandı).

Kullanım (proje kökünden):  python colab/notebook_olustur.py
Çıktı: colab/megazeka_dikte_v1.ipynb
train.py, src/*.py, ayarlar ve veri (gzip + base64, sha256 denetimli) not defterine gömülür; veri dışarı yüklenmez.
"""
import base64
import gzip
import hashlib
import json
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
import os
SURUM = os.environ.get("SURUM", "v1")
CIKTI = KOK / "colab" / f"megazeka_dikte_{SURUM.replace('.', '')}.ipynb"
AYAR_AD = f"{SURUM.replace('.', '')}-q35-4b"
VERI = [f"data/{SURUM}/train.jsonl", f"data/{SURUM}/val.jsonl", f"data/{SURUM}/test.jsonl",
        "degerlendirme/kor1.jsonl", "degerlendirme/ozel/gercek.jsonl"] + (["degerlendirme/kor2.jsonl"] if SURUM != "v1" else []) + (["degerlendirme/ozel/gercek2.jsonl"] if SURUM not in ("v1", "v1.1") else []) + (["degerlendirme/ozel/gercek3.jsonl"] if SURUM not in ("v1", "v1.1", "v1.2") else []) + (["degerlendirme/ozel/agnogad.jsonl"] if SURUM not in ("v1", "v1.1", "v1.2", "v1.3") else []) + (["degerlendirme/ozel/gercek4.jsonl"] if SURUM not in ("v1", "v1.1", "v1.2", "v1.3", "v1.4") else [])
KOD = ["training/train.py", "src/ortak.py", "src/tahmin.py", "src/olc.py"]
# HAFIF=1: veri/kod deftere gömülmez, yerelde bağlı Drive'a kopyalanır (12 MB defter Colab arayüzünü kilitliyordu, 2026-12-13)
HAFIF = os.environ.get("HAFIF") == "1"
DRIVE_KOK = Path(os.environ.get("DRIVE_KOK", "G:/Drive'ım/megazeka-dikte-colab"))


def md(m):
    return {"cell_type": "markdown", "metadata": {}, "source": m.strip("\n").splitlines(True)}


def kod(m):
    m = m.replace("__SURUM__", SURUM)
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": m.strip("\n").splitlines(True)}


def main():
    dosyalar = {}
    for y in KOD + VERI:
        b = (KOK / y).read_bytes()
        if HAFIF:
            hedef = DRIVE_KOK / y
            hedef.parent.mkdir(parents=True, exist_ok=True)
            hedef.write_bytes(b)
            dosyalar[y] = hashlib.sha256(b).hexdigest()
        else:
            dosyalar[y] = {"sha": hashlib.sha256(b).hexdigest(), "veri": base64.b64encode(gzip.compress(b, 9)).decode()}
    ayar = json.loads((KOK / "configs" / f"{AYAR_AD}.json").read_text(encoding="utf-8"))
    n_train = sum(1 for s in open(KOK / ayar["train"], encoding="utf-8") if s.strip())
    adim = -(-(-(-n_train // ayar["batch_size"])) // ayar["gradient_accumulation"]) * ayar["epochs"]
    pilot = {**ayar, "warmup_steps": 5, "eval_steps": 10, "save_steps": 10, "not": "Duman testi: 20 adım."}

    hucreler = [
        md(f"""
# Megazeka-Dikte {SURUM} · Qwen3.5-4B QLoRA (Colab **L4**)

Çalışma zamanı: **L4 GPU**, Python 3. T4 seçme (bf16 yok, Qwen3.5 fp32'ye düşer, ~4 kat yavaş).
Sıra: 1–3 hazırlık → 4 duman testi (birkaç dakika) → 5 tam eğitim ({adim} adım) → 6 tahmin + ölçüm.
Kopma olursa 1–3'ü yeniden çalıştır, 5'te `DEVAM = True`.
Çıktılar Drive: `MyDrive/megazeka-dikte-colab/`. Bu defter `colab/notebook_olustur.py` ile üretildi; elle değil orada düzenle.
"""),
        kod("""
# 1) GPU + Drive
!nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
import os
from google.colab import drive
drive.mount('/content/drive')
KOK = '/content/drive/MyDrive/megazeka-dikte-colab'
for d in ('training', 'src', 'configs', 'data/v1', 'data/v1.1', 'data/v1.2', 'data/v1.3', 'data/v1.4', 'data/v1.5', 'data/__SURUM__', 'degerlendirme/ozel', 'models', 'reports'):
    os.makedirs(f'{KOK}/{d}', exist_ok=True)
os.environ['UNSLOTH_COMPILE_LOCATION'] = '/content/unsloth_compiled_cache'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'
os.environ['PYTHONUTF8'] = '1'
os.chdir(KOK)
print('KOK =', KOK)
"""),
        kod("""
# 2) Kurulum
!pip install -q --upgrade unsloth
!pip install -q flash-linear-attention
import importlib.metadata as im
for p in ('unsloth', 'unsloth_zoo', 'trl', 'transformers', 'peft', 'bitsandbytes', 'torch'):
    try: print(f'{p:16s}', im.version(p))
    except Exception as e: print(f'{p:16s} YOK ({e})')
"""),
        kod(f"""
# 3) Kod, ayar ve veri (Drive'da hazır; sha256 denetimi)
import hashlib, json, time
SHA = {json.dumps(dosyalar)}
for deneme in range(30):
    eksik = [y for y, h in SHA.items() if not os.path.exists(f'{{KOK}}/{{y}}') or hashlib.sha256(open(f'{{KOK}}/{{y}}', 'rb').read()).hexdigest() != h]
    if not eksik: break
    print('Drive senkronu bekleniyor:', eksik, flush=True); time.sleep(20)
assert not eksik, eksik
for y in SHA: print(f"{{y:40s}} OK {{open(f'{{KOK}}/{{y}}', 'rb').read().count(bytes([10]))}} satır")
json.dump({ayar!r}, open(f'{{KOK}}/configs/{AYAR_AD}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
json.dump({pilot!r}, open(f'{{KOK}}/configs/pilot.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
""") if HAFIF else kod(f"""
# 3) Kod, ayar ve veri (gömülü, sha256 denetimli)
import base64, gzip, hashlib, json
DOSYALAR = {json.dumps(dosyalar)}
for yol, d in DOSYALAR.items():
    b = gzip.decompress(base64.b64decode(d['veri']))
    assert hashlib.sha256(b).hexdigest() == d['sha'], yol
    open(f'{{KOK}}/{{yol}}', 'wb').write(b)
    print(f"{{yol:40s}} OK {{b.count(bytes([10]))}} satır")
json.dump({ayar!r}, open(f'{{KOK}}/configs/{AYAR_AD}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
json.dump({pilot!r}, open(f'{{KOK}}/configs/pilot.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
"""),
        kod(f"""
# 4) DUMAN TESTİ: 20 adım, 16 val örneği
!rm -f reports/gecmis-pilot-{AYAR_AD}.jsonl
!python -X utf8 training/train.py --config configs/pilot.json --ad pilot-{AYAR_AD} --max-steps 20 --max-val-examples 16 2>&1 | tee reports/pilot.log | grep -v -E "^\\s*$|it/s\\]$"
a = json.load(open('models/pilot-{AYAR_AD}/egitim_ayari.json'))
print(f"VRAM tepe {{a['vram_tepe_mib']}} MiB · {{1/a['adim_per_sn']:.1f}} sn/adım · tam eğitim ~ {{{adim}/a['adim_per_sn']/3600:.1f}} saat")
"""),
        kod(f"""
# 5) TAM EĞİTİM (arka planda; bu hücre 5 dk'da bir durum yazar)
import subprocess, time
DEVAM = False
ad = '{AYAR_AD}'
log, gecmis = f'reports/{{ad}}.log', f'reports/gecmis-{{ad}}.jsonl'
komut = f"python -X utf8 training/train.py --config configs/{{ad}}.json --ad {{ad}}" + (" --resume" if DEVAM else "")
p = subprocess.Popen(f"{{komut}} >> {{log}} 2>&1", shell=True)
print(time.strftime('%H:%M'), 'başladı', komut, flush=True)
t0 = time.time()
while p.poll() is None:
    time.sleep(300)
    try:
        s = [json.loads(x) for x in open(gecmis, encoding='utf-8') if x.strip()]
        tr = [x for x in s if x.get('loss') is not None]; ev = [x for x in s if x.get('eval_loss') is not None]
        print(time.strftime('%H:%M'), (f"adım {{tr[-1]['adim']}}/{adim} loss {{tr[-1]['loss']:.4f}}" if tr else 'hazırlanıyor'),
              (f"| eval {{ev[-1]['eval_loss']:.4f}}" if ev else ''), f"| {{(time.time()-t0)/60:.0f}} dk", flush=True)
    except Exception as e:
        print('izleme:', e, flush=True)
print('BİTTİ, çıkış kodu', p.returncode)
!grep -E "^\\[(bitti|vram|kayit|en iyi)\\]|HATA|Error" {{log}} | tail -15
"""),
        kod(f"""
# 6) Tahmin + ölçüm: Drive'daki bütün sürümler (eski -best adaptörler + yeni) aynı kümelerde
import glob, os
MODELLER = [m for m in sorted(glob.glob('models/v*-q35-4b-best')) + ['models/{AYAR_AD}'] if os.path.isdir(m)]
KUMELER = [k for k in ('degerlendirme/ozel/gercek4.jsonl', 'degerlendirme/ozel/agnogad.jsonl', 'degerlendirme/ozel/gercek3.jsonl', 'degerlendirme/ozel/gercek2.jsonl', 'degerlendirme/kor2.jsonl',
                       'degerlendirme/ozel/gercek.jsonl', 'degerlendirme/kor1.jsonl', '{VERI[2]}') if os.path.exists(k)]
print(MODELLER, KUMELER)
for model in MODELLER:
    etiket = os.path.basename(model)
    for kume in KUMELER:
        k = kume.split('/')[-1].replace('.jsonl', '')
        if os.path.exists(f'reports/olcum-{{etiket}}-{{k}}.json'): continue
        !python -X utf8 src/tahmin.py --model {{model}} --kume {{kume}} --cikti reports/tahmin-{{etiket}}-{{k}}.jsonl
        !python -X utf8 src/olc.py --kume {{kume}} --tahmin reports/tahmin-{{etiket}}-{{k}}.jsonl --rapor reports/olcum-{{etiket}}-{{k}}.json
"""),
    ]
    nb = {"nbformat": 4, "nbformat_minor": 0,
          "metadata": {"colab": {"provenance": [], "gpuType": "L4", "name": CIKTI.name},
                       "kernelspec": {"name": "python3", "display_name": "Python 3"},
                       "language_info": {"name": "python"}, "accelerator": "GPU"},
          "cells": hucreler}
    CIKTI.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"yazıldı: {CIKTI} ({CIKTI.stat().st_size / 1e6:.1f} MB) · eğitim {n_train} örnek, {adim} adım")


if __name__ == "__main__":
    main()
