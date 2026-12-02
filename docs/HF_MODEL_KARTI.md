---
license: mit
language: [tr]
base_model: unsloth/Qwen3.5-4B
datasets: [pandakingpunc/megazeka-dikte-tr-pairs]
library_name: peft
pipeline_tag: text-generation
tags: [turkish, dictation, asr-post-processing, lora, qlora]
---

# Megazeka-Dikte v1.4 · LoRA adaptörü

Megazeka-Dikte, Whisper veya Windows dikte gibi araçların yazıya döktüğü Türkçe konuşmayı temizler. Dolguları, gereksiz tekrarları, takılmaları ve yarım kelimeleri çıkarır. Bir karardan vazgeçtiğinizde son söylediğinizi tutmaya çalışır. Yazımı ve noktalamayı düzeltirken anlamı, tonu ve bilgiyi korumak üzere eğitildi. Sistem mesajına “Klod Kod dersem Claude Code” gibi bir not eklerseniz model yanlış duyulan adları nottaki yazımla düzeltebilir.

**v1.4 ilk açık sürümdür.** Bu depodaki LoRA adaptörü `unsloth/Qwen3.5-4B` tabanıyla yüklenir. [GitHub](https://github.com/pandakingpunc/megazeka-dikte) · [GGUF](https://huggingface.co/pandakingpunc/megazeka-dikte-tr-GGUF) · [Veri kümesi](https://huggingface.co/datasets/pandakingpunc/megazeka-dikte-tr-pairs) · [Windows uygulaması](https://github.com/pandakingpunc/megazeka-dikte-app)

## Python ile kullanım

`python -m pip install -U torch transformers peft accelerate` komutuyla bağımlılıkları kurun. Örnekteki sistem mesajı, projedeki `SABIT_YONERGE` ile başlar. Bir boş satırın ardından `Kullanıcının notları:` başlığı ve not gelir. Düşünme modu sohbet şablonunda `enable_thinking=False` ile kapatılır. [Mesaj biçimi](https://github.com/pandakingpunc/megazeka-dikte/blob/main/src/ortak.py) · [Qwen sohbet şablonu](https://huggingface.co/unsloth/Qwen3.5-4B/blob/main/chat_template.jinja)

```python
import torch
from peft import PeftModel
from transformers import AutoTokenizer, Qwen3_5ForConditionalGeneration

base_id = "unsloth/Qwen3.5-4B"
adapter_id = "pandakingpunc/megazeka-dikte-tr"
tokenizer = AutoTokenizer.from_pretrained(base_id)
base = Qwen3_5ForConditionalGeneration.from_pretrained(
    base_id, dtype="auto", device_map="auto"
)
model = PeftModel.from_pretrained(base, adapter_id).eval()

system = (
    "Sen Megazeka-Dikte'sin. Kullanıcının mikrofonla söyleyip yazıya dökülen metnini temize çek: "
    "dolguları ve tekrarları at, kendini düzelttiği yerde son söylediğini tut, noktalama ve yazımı düzelt. "
    "Anlamı, tonu ve bilgiyi değiştirme, yeni bilgi ekleme. Yalnız düzeltilmiş metni yaz."
    "\n\nKullanıcının notları:\nKlod Kod dersem Claude Code"
)
messages = [
    {"role": "system", "content": system},
    {"role": "user", "content": "dün akşam klod kodu kurdum ve ilk testi çalıştırdım"},
]

prompt = tokenizer.apply_chat_template(
    messages, tokenize=False, add_generation_prompt=True, enable_thinking=False
)
inputs = tokenizer(prompt, add_special_tokens=False, return_tensors="pt").to(model.device)
with torch.inference_mode():
    output = model.generate(**inputs, max_new_tokens=256, do_sample=False)
new_tokens = output[0, inputs["input_ids"].shape[1]:]
print(tokenizer.decode(new_tokens, skip_special_tokens=True).strip())
```

## Örnek çıktılar

Aşağıdakiler kör test kümesi `kor2`’de kaydedilen v1.4 çıktıları.

| Söylenen (ham) | Not | v1.4 çıktısı |
|---|---|---|
| raporu müdüre gönderdim bir de muhasebeye kopya atayım diyecektim ama boş ver onu sil | — | Raporu müdüre gönderdim. |
| yarın sabah erken kalkıp pazara giderim yok vazgeçtim marketten sipariş veririm | — | Marketten sipariş veririm. |
| müşteri yine ödeme tarihini erteledi açıkçası bu firmayla çalışmak istemiyorum neyse boş ver bunu yazma | — | Müşteri yine ödeme tarihini erteledi. |
| ee doktor hanım ıı bu bu ağrı genelde akşamları akşamları artıyor işte öyle yani | — | Doktor hanım, bu ağrı genelde akşamları artıyor. |
| kul- kullanma kılavuzunu bul- bulamadım da internetten bak- bakacağım | — | Kullanma kılavuzunu bulamadım da internetten bakacağım. |
| dün akşam klod kodu kurdum ve ilk testi çalıştırdım | Klod Kod dersem Claude Code | Dün akşam Claude Code'u kurdum ve ilk testi çalıştırdım. |
| kodları gitapa attım verçelde otomatik yayınlandı | Hosting: Vercel, depo: GitHub | Kodları GitHub'a attım, Vercel'de otomatik yayınlandı. |
| günlük notlarımı obsityende tutuyorum reykestten de hızlıca arıyorum | Kişisel bilgi tabanı: Obsidian, başlatıcı: Raycast | Günlük notlarımı Obsidian'da tutuyorum, Raycast'ten de hızlıca arıyorum. |

**Bilinen hata.** “yemekten sonra çay içelim yok türk kahvesi içelim ya da boş ver ıhlamur içelim” girdisine v1.4 “Yemekten sonra çay içelim, yok ıhlamur içelim.” yazdı. Doğrusu “Yemekten sonra ıhlamur içelim.”

## Eğitim ve ölçüm

Adaptör, Qwen3.5-4B üzerinde QLoRA ile eğitildi (r = 16, alfa = 32). Yapay zekânın yazdığı temiz paragraflar, `src/kirlet.py` ile kural tabanlı olarak bozuldu. 14.632 sentetik eğitim örneğiyle Colab L4’te 1.830 adım süren eğitim 2 saat 22 dakikada tamamlandı. [MIT lisanslı eğitim verisi](https://github.com/pandakingpunc/megazeka-dikte/tree/main/data/v1.4) · [Eğitim ayarları](https://github.com/pandakingpunc/megazeka-dikte/blob/main/configs/v14-q35-4b.json)

WER (kelime hata oranı), çıktıyı referans metne çevirmek için gereken en az kelime ekleme, silme ve değiştirme sayısının referanstaki kelime sayısına oranıdır. Ölçüm, örneklerin hata oranlarını ortalar. Kaba WER’de büyük harf ve noktalama hesaba katılmaz. Düşük değer daha iyidir.

| Sürüm | kor1 WER | kor2 WER | kor2 kendini düzeltme WER | v1.4 sentetik test WER |
|---|---:|---:|---:|---:|
| v1 | 0,112 | 0,192 | 0,517 | — |
| v1.1 | **0,057** | **0,072** | **0,129** | — |
| v1.2 | 0,059 | 0,123 | 0,292 | — |
| v1.3 | 0,071 | 0,138 | 0,356 | 0,043 |
| **v1.4** | 0,061 | 0,085 | 0,187 | **0,011** |

v1–v1.3 yayımlanmamış iç sürümlerdir. Rapor, 600 örneklik v1.4 sentetik testinin sonucunu yalnız v1.3 ve v1.4 için verir. v1.4, kör kümelerde v1.3’e göre daha az hata yaptı. Üç kör test ölçütünde de en düşük hata v1.1’e ait.

Yerel ve yayımlanmayan `gercek`, `gercek2`, `gercek3` ve `agnogad` kümeleri Mustafa’nın gerçek diktelerinden ve izinle gönderilmiş doğal konuşmalardan oluşur. v1.4’ün bu kümelerdeki toplu sonuçları aşağıdadır.

| Yerel küme | WER | Kaba WER | Doğru yazılan not terimi |
|---|---:|---:|---:|
| `gercek` | 0,152 | 0,096 | 27/28 |
| `gercek2` | 0,168 | 0,103 | 26/31 |
| `gercek3` | 0,168 | 0,076 | 10/12 |
| `agnogad` | 0,148 | 0,039 | 18/19 |

Herkese açık `kor1` ve `kor2` kümelerinde ölçümü `src/tahmin.py` ve `src/olc.py` ile tekrarlayabilirsiniz. [Komutlar](https://github.com/pandakingpunc/megazeka-dikte#ölçümü-tekrarlama) · [Değerlendirme raporu](https://github.com/pandakingpunc/megazeka-dikte/blob/main/reports/v1.4/degerlendirme.md)

## Sınırlar

- “mega zeka” ve “mega zeka sayı” gibi aynı sözlerle başlayan notlar birlikte verilince model bazen kısa olanı uygular.
- Birkaç kez karar değiştirilen cümlelerde vazgeçilen parçalar bazen çıktıda kalır.
- Ses tanımanın tamamen bozduğu kelimeleri tahmin etmez. Yalnızca Türkçe dikte için eğitildi.
- Yaklaşık 150 kelimeyi aşan dikteleri parçalara bölün.

## Katkı ve lisans

Değerlendirme kayıtları: [Agnogad](https://github.com/agnogad)'ın izinle paylaştığı doğal konuşmalar (yayınlanmadı, yalnız ölçümde kullanıldı).

Geliştirme Mustafa Karatüm (pandakingpunc). Kod ve veri üretiminde Claude, GPT ve Gemini yapay zekâ ajanları kullanıldı.

Adaptör MIT lisanslıdır. Qwen3.5-4B tabanı Apache-2.0 lisansıyla kullanılır. [MIT lisansı](https://github.com/pandakingpunc/megazeka-dikte/blob/main/LICENSE) · [Taban model lisansı](https://huggingface.co/Qwen/Qwen3.5-4B/blob/main/LICENSE)
