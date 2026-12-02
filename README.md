# Megazeka-Dikte · Türkçe dikte temizleme

Whisper, Windows dikte veya başka bir konuşma tanıma aracıyla yazıya döktüğünüz Türkçe metni Megazeka-Dikte’ye verin. Model “ıı”, “şey”, “yani” gibi dolgu sözlerini, takılmaları, gereksiz tekrarları ve yarım kelimeleri temizler. “Yok”, “pardon” veya “boş ver onu sil” diyerek fikrinizi değiştirdiğinizde son kararınızı bırakır. Anlamı, tonu ve bilgiyi koruyarak yazımı ve noktalamayı düzeltmek üzere eğitildi.

“Klod Kod dersem Claude Code” gibi bir kullanıcı notu ekleyerek yanlış duyulan adların nasıl yazılacağını söyleyebilirsiniz. Not, ham dikteye eşlik eden sistem mesajına yazılır.

**v1.4 ilk açık sürümdür.** [GitHub](https://github.com/pandakingpunc/megazeka-dikte) · [LoRA adaptörü](https://huggingface.co/pandakingpunc/megazeka-dikte-tr) · [GGUF](https://huggingface.co/pandakingpunc/megazeka-dikte-tr-GGUF) · [Veri kümesi](https://huggingface.co/datasets/pandakingpunc/megazeka-dikte-tr-pairs) · [Windows uygulaması](https://github.com/pandakingpunc/megazeka-dikte-app)

## Model nasıl cevap veriyor?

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

## Kullanım

### Windows’ta mikrofonla

Megazeka-Dikte App, konuşmanızı Whisper ile yazıya döker ve metni bu modelin GGUF dosyasıyla temizler. [Megazeka-Dikte App](https://github.com/pandakingpunc/megazeka-dikte-app)

### Python ile LoRA adaptörü

Depoyu klonlayıp komutları depo kökünden çalıştırın. Python örneği için `python -m pip install -U torch transformers peft accelerate` komutuyla bağımlılıkları kurun.

Sistem mesajının başına `src/ortak.py` içindeki `SABIT_YONERGE`’yi koyun. Not ekleyecekseniz bir boş satır bırakıp `Kullanıcının notları:` başlığını yazın ve notu alt satıra koyun. Ham dikte `user` mesajına gider. Sohbet şablonunda `enable_thinking=False` kullanın. [Ortak mesaj kodu](src/ortak.py) · [Qwen sohbet şablonu](https://huggingface.co/unsloth/Qwen3.5-4B/blob/main/chat_template.jinja)

```python
import torch
from peft import PeftModel
from transformers import AutoTokenizer, Qwen3_5ForConditionalGeneration

from src.ortak import NOT_BASLIGI, SABIT_YONERGE

base_id = "unsloth/Qwen3.5-4B"
adapter_id = "pandakingpunc/megazeka-dikte-tr"
tokenizer = AutoTokenizer.from_pretrained(base_id)
base = Qwen3_5ForConditionalGeneration.from_pretrained(
    base_id, dtype="auto", device_map="auto"
)
model = PeftModel.from_pretrained(base, adapter_id).eval()

ham = "dün akşam klod kodu kurdum ve ilk testi çalıştırdım"
notlar = "Klod Kod dersem Claude Code"
messages = [
    {"role": "system", "content": f"{SABIT_YONERGE}\n\n{NOT_BASLIGI}\n{notlar}"},
    {"role": "user", "content": ham},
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

### llama.cpp ile GGUF

Qwen3.5-4B ve v1.4 LoRA birleştirilmiş olarak yaklaşık 2,8 GB’lık tek GGUF dosyasına sığar. Dosyayı indirip bulunduğu dizinde sunucuyu başlatın. [GGUF deposu](https://huggingface.co/pandakingpunc/megazeka-dikte-tr-GGUF) · [llama.cpp sunucu belgesi](https://github.com/ggml-org/llama.cpp/tree/master/tools/server)

```shell
llama-server --jinja -m megazeka-dikte-v1.4-q4_k_m.gguf --alias megazeka-dikte-v1.4
```

Aşağıdaki OpenAI uyumlu istek örneğini depo kökünden çalıştırın. `mesajlar()`, yukarıdaki sistem ve kullanıcı mesajlarını aynı biçimde hazırlar.

```python
import json
from urllib.request import Request, urlopen

from src.ortak import mesajlar

payload = {
    "model": "megazeka-dikte-v1.4",
    "messages": mesajlar(
        "dün akşam klod kodu kurdum ve ilk testi çalıştırdım",
        notlar="Klod Kod dersem Claude Code",
    ),
    "chat_template_kwargs": {"enable_thinking": False},
    "temperature": 0,
    "max_tokens": 256,
}
request = Request(
    "http://127.0.0.1:8080/v1/chat/completions",
    data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
    headers={"Content-Type": "application/json"},
)
with urlopen(request) as response:
    print(json.load(response)["choices"][0]["message"]["content"].strip())
```

## Eğitim

Qwen3.5-4B tabanı QLoRA ile eğitildi (r = 16, alfa = 32). 14.632 sentetik eğitim örneğindeki temiz paragrafları yapay zekâ yazdı. `src/kirlet.py`, dikte hatalarına benzeyen bozulmaları kurallarla ekledi. Eğitim Colab L4’te 1.830 adım sürdü ve 2 saat 22 dakikada tamamlandı. Eğitim verisi `data/v1.4/` dizininde ve Hugging Face'te ([Veri kümesi](https://huggingface.co/datasets/pandakingpunc/megazeka-dikte-tr-pairs); kör test kümeleriyle birlikte) MIT lisansıyla sunulur. [Veri](data/v1.4/) · [Kirletici](src/kirlet.py) · [Eğitim ayarları](configs/v14-q35-4b.json)

## Ölçüm sonuçları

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

[Değerlendirme raporu](reports/v1.4/degerlendirme.md)

### Ölçümü tekrarlama

CUDA ve Unsloth bulunan bir ortamda depo kökünden çalıştırın. `tahmin.py` eldeki çıktı dosyasını kaldığı yerden sürdürür. Baştan ölçmek için yeni tahmin dosyaları seçin. [kor1](degerlendirme/kor1.jsonl) · [kor2](degerlendirme/kor2.jsonl)

```shell
python -X utf8 src/tahmin.py --model pandakingpunc/megazeka-dikte-tr --kume degerlendirme/kor1.jsonl --cikti tahmin-v14-kor1.jsonl
python -X utf8 src/olc.py --kume degerlendirme/kor1.jsonl --tahmin tahmin-v14-kor1.jsonl
python -X utf8 src/tahmin.py --model pandakingpunc/megazeka-dikte-tr --kume degerlendirme/kor2.jsonl --cikti tahmin-v14-kor2.jsonl
python -X utf8 src/olc.py --kume degerlendirme/kor2.jsonl --tahmin tahmin-v14-kor2.jsonl
```

## Sınırlar

- “mega zeka” ve “mega zeka sayı” gibi aynı sözlerle başlayan notlar birlikte verilince model bazen kısa olanı uygular.
- Birkaç kez karar değiştirilen cümlelerde vazgeçilen parçalar bazen çıktıda kalır.
- Ses tanımanın tamamen bozduğu kelimeleri tahmin etmez. Yalnızca Türkçe dikte için eğitildi.
- Yaklaşık 150 kelimeyi aşan dikteleri parçalara bölün.

## Katkı ve lisans

Değerlendirme kayıtları: [Agnogad](https://github.com/agnogad)'ın izinle paylaştığı doğal konuşmalar (yayınlanmadı, yalnız ölçümde kullanıldı).

Geliştirme Mustafa Karatüm (pandakingpunc). Kod ve veri üretiminde Claude, GPT ve Gemini yapay zekâ ajanları kullanıldı.

Kod, eğitim verisi ve v1.4 adaptörü MIT lisanslıdır. Qwen3.5-4B tabanının lisansı Apache-2.0’dır. [MIT lisansı](LICENSE) · [Qwen3.5-4B lisansı](https://huggingface.co/Qwen/Qwen3.5-4B/blob/main/LICENSE)

## English summary

Megazeka-Dikte v1.4 is the first public release of a Qwen3.5-4B LoRA adapter for cleaning up Turkish dictation transcripts. It removes fillers and repetitions, resolves spoken self-corrections, and fixes spelling and punctuation while aiming to preserve meaning and tone. Optional user notes supply spellings for misheard names. The project provides synthetic training data, public evaluation sets, a merged GGUF, and a Windows app that combines Whisper with the model.
