# Colab'da eğitime devam (v1-q35-4b)

Durum (2026-11-25 21:43 TR): eğitim 500/1300 adımda durduruldu. `MyDrive/megazeka-dikte-colab/` içinde kod, veri,
`models/checkpoints/v1-q35-4b/checkpoint-{250,375,500}` (optimizer + scheduler dahil) ve `reports/` var.
Doğrulama kaybı: adım 250 → 0,0137.

Yeni Colab (L4) defterinde (Colab MCP kendi boş defterini açar, sorun değil; her şey Drive'da):

```python
from google.colab import drive; drive.mount('/content/drive')
import os
os.environ['UNSLOTH_COMPILE_LOCATION'] = '/content/unsloth_compiled_cache'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'; os.environ['PYTHONUTF8'] = '1'
os.chdir('/content/drive/MyDrive/megazeka-dikte-colab')
!pip install -q --upgrade unsloth && pip install -q flash-linear-attention
import subprocess
subprocess.Popen("nohup python -X utf8 training/train.py --config configs/v1-q35-4b.json --ad v1-q35-4b --resume >> reports/v1-q35-4b.log 2>&1 &", shell=True)
```

Not: train.py Drive'da yamalı sürüm (isteğe bağlı sistem mesajı), yerel commit 1db6a54 ile aynı (sha256 6335ec93…).
Kalan ~800 adım L4'te ~1 saat. Sonra taban ve v1 için `src/tahmin.py` + `src/olc.py` (kor1, ozel/gercek, data/v1/test).
