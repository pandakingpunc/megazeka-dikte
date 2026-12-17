# Megazeka-Dikte · Türkçe dikte temizleme

Whisper, Windows dikte veya başka bir konuşma tanıma aracıyla yazıya döktüğünüz Türkçe metni Megazeka-Dikte’ye verin. Model “ıı”, “şey”, “yani” gibi dolgu sözlerini, tek kelimelik dolgu cümlelerini (“Öyle.”, “Yani.”), takılmaları, gereksiz tekrarları ve yarım kelimeleri temizler. “Yok”, “pardon” veya “boş ver onu sil” diyerek fikrinizi değiştirdiğinizde son kararınızı bırakır. Anlamı, tonu ve bilgiyi koruyarak yazımı ve noktalamayı düzeltmek üzere eğitildi.

“Klod Kod dersem Claude Code” gibi bir kullanıcı notu ekleyerek yanlış duyulan adların nasıl yazılacağını söyleyebilirsiniz. Not, ham dikteye eşlik eden sistem mesajına yazılır.

**Güncel sürüm: v1.6** (`v16-q35-4b-best`, 1.500. adım). [GitHub](https://github.com/pandakingpunc/megazeka-dikte) · [LoRA adaptörü](https://huggingface.co/pandakingpunc/megazeka-dikte-tr) · [GGUF](https://huggingface.co/pandakingpunc/megazeka-dikte-tr-GGUF) · [Veri kümesi](https://huggingface.co/datasets/pandakingpunc/megazeka-dikte-tr-pairs) · [Windows uygulaması](https://github.com/pandakingpunc/megazeka-dikte-app)

## v1.6’da ne değişti?

- **İç içe (önek paylaşan) notlar güçlendirildi:** 10 özgün tireli bileşik terim ailesi (+30 terim) eklendi; kısa ve uzun terimin duyulan biçimleri önek paylaşacak şekilde hizalandı (`%94,8`), yalın/ekli ve iki yönlü büyük/küçük harf çeşitliliği dengelendi.
- **Okunuşa göre ek ve Whisper duyulan biçimleri:** Yazım-okunuş sonu farklı terimlerde ek oranı `%49–%72` bandında dengelendi; İngilizce yazılımlı duyulan biçimler (`duyulan_whisper`, `%38,7`) eklendi.
- **Tek kelimelik dolgu cümleleri:** Gerçek cümle sınırlarına dokunmadan `Öyle.`, `Yani.`, `Neyse.`, `İşte.`, `Şey.` gibi bağımsız dolgu cümlelerini temizler (iç sürüm v1.5’te noktalama bozulmasına yol açan agresif `whisper_parca` kırpması kaldırıldı).
- **Lisans güncellemesi (2026-12-13 politikası):** Kodlar **MIT** lisanslıdır. v1.6’dan itibaren model ağırlıkları ve v1.6 veri kümesi **CC BY-NC-SA 4.0** lisanslıdır. Önceki `v1.4` etiketi eski MIT lisansıyla kalır.

## Model nasıl cevap veriyor?

Aşağıdakiler kör test kümesi `kor2`’de kaydedilen v1.6 çıktılarıdır.

| Söylenen (ham) | Not | v1.6 çıktısı |
|---|---|---|
| raporu müdüre gönderdim bir de muhasebeye kopya atayım diyecektim ama boş ver onu sil | — | Raporu müdüre gönderdim. |
| yarın sabah erken kalkıp pazara giderim yok vazgeçtim marketten sipariş veririm | — | Marketten sipariş veririm. |
| müşteri yine ödeme tarihini erteledi açıkçası bu firmayla çalışmak istemiyorum neyse boş ver bunu yazma | — | Müşteri yine ödeme tarihini erteledi. |
| yemekten sonra çay içelim yok türk kahvesi içelim ya da boş ver ıhlamur içelim | — | Yemekten sonra ıhlamur içelim. |
| ee doktor hanım ıı bu bu ağrı genelde akşamları akşamları artıyor işte öyle yani | — | Doktor hanım, bu ağrı genelde akşamları artıyor. |
| kul- kullanma kılavuzunu bul- bulamadım da internetten bak- bakacağım | — | Kullanma kılavuzunu bulamadım da internetten bakacağım. |
| dün akşam klod kodu kurdum ve ilk testi çalıştırdım | Klod Kod dersem Claude Code | Dün akşam Claude Code'u kurdum ve ilk testi çalıştırdım. |
| kodları gitapa attım verçelde otomatik yayınlandı | Hosting: Vercel, depo: GitHub | Kodları GitHub'a attım, Vercel'de otomatik yayınlandı. |
| günlük notlarımı obsityende tutuyorum reykestten de hızlıca arıyorum | Kişisel bilgi tabanı: Obsidian, başlatıcı: Raycast | Günlük notlarımı Obsidian'da tutuyorum, Raycast'ten de hızlıca arıyorum. |

**Bilinen hata.** “toplantı 09.30 da yok 10.15 te başlayacakmış” girdisine v1.6 “Toplantı 09.30 da yok, 10.15 te başlayacakmış.” yazdı. Doğrusu “Toplantı 10.15'te başlayacakmış.”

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

Qwen3.5-4B ve v1.6 LoRA birleştirilmiş olarak yaklaşık 2,8 GB’lık tek GGUF dosyasına sığar (`Q4_K_M`). Dosyayı indirip bulunduğu dizinde sunucuyu başlatın. [GGUF deposu](https://huggingface.co/pandakingpunc/megazeka-dikte-tr-GGUF) · [llama.cpp sunucu belgesi](https://github.com/ggml-org/llama.cpp/tree/master/tools/server)

```shell
llama-server --jinja -m megazeka-dikte-v1.6-q4_k_m.gguf --alias megazeka-dikte-v1.6
```

Aşağıdaki OpenAI uyumlu istek örneğini depo kökünden çalıştırın. `mesajlar()`, yukarıdaki sistem ve kullanıcı mesajlarını aynı biçimde hazırlar.

```python
import json
from urllib.request import Request, urlopen

from src.ortak import mesajlar

payload = {
    "model": "megazeka-dikte-v1.6",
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

Qwen3.5-4B tabanı QLoRA ile eğitildi (r = 16, alfa = 32). 14.672 sentetik eğitim örneğindeki temiz paragrafları yapay zekâ yazdı (3.800 benzersiz paragraf, 438 terim, 87’si yalnız testte). `src/kirlet.py`, dikte hatalarına benzeyen bozulmaları kurallarla ekledi. Eğitim Colab Pro L4’te 1.834 adım (2 epoch, 2 saat 24 dakika) sürdü; en düşük doğrulama kaybı 1.500. adımda (`0,01253`) alındı ve yayınlanan ağırlık bu kontrol noktasıdır (`v16-q35-4b-best`). Eğitim verisi `data/v1.6/` dizininde ve Hugging Face’te ([Veri kümesi](https://huggingface.co/datasets/pandakingpunc/megazeka-dikte-tr-pairs)) sunulur. [Veri](data/v1.6/) · [Kirletici](src/kirlet.py) · [Eğitim ayarları](configs/v16-q35-4b.json)

## Ölçüm sonuçları

WER (kelime hata oranı), çıktıyı referans metne çevirmek için gereken en az kelime ekleme, silme ve değiştirme sayısının referanstaki kelime sayısına oranıdır. Ölçüm, örneklerin hata oranlarını ortalar. Kaba WER’de büyük harf ve noktalama hesaba katılmaz. Düşük değer daha iyidir.

| Sürüm | kor1 WER | kor2 WER | kor2 kendini düzeltme WER | Sentetik test WER |
|---|---:|---:|---:|---:|
| v1 | 0,112 | 0,192 | 0,517 | — |
| v1.1 | 0,057 | 0,072 | 0,129 | — |
| v1.2 | 0,059 | 0,123 | 0,292 | — |
| v1.3 | 0,071 | 0,138 | 0,356 | 0,043 |
| v1.4 | 0,061 | 0,085 | 0,187 | **0,011** |
| v1.5 | **0,053** | **0,057** | **0,095** | 0,012 |
| **v1.6** | 0,070 | 0,073 | 0,136 | 0,013 |

v1–v1.3 ve v1.5 yayımlanmamış iç sürümlerdir. v1.5 kör kümelerde en düşük hatayı verse de gerçek Whisper dökümlerinde noktalama çöküşü (ortalama WER `0,239`) nedeniyle yayımlanmadı. Sentetik test sütununda her sürüm kendi 600 örneklik sentetik test kümesinde ölçülmüştür.

Yerel ve yayımlanmayan `gercek`, `gercek2`, `gercek3`, `gercek4` ve `agnogad` kümeleri Mustafa’nın gerçek diktelerinden ve izinle gönderilmiş doğal konuşmalardan oluşur. 5 gerçek küme ortalamasında v1.6 (`0,155`), tüm sürümler arasında en düşük hatayı verdi (`v1.4`: `0,159`, `v1.3`: `0,161`, `v1.5`: `0,239`). Not sayımı iç içe terimlerde kısa terimin uzun terim içinde geçtiği yerleri düşen `reports/v1.5/notsay.py` yöntemiyle hesaplandı.

| Yerel küme | v1.4 WER (kaba) · not | v1.6 WER (kaba) · not |
|---|---:|---:|
| `gercek` | 0,152 (0,096) · **27/28** | **0,141** (0,097) · 26/28 |
| `gercek2` | 0,168 (0,103) · 21/25 | **0,142** (0,103) · **24/25** |
| `gercek3` | **0,168** (**0,076**) · 10/12 | 0,177 (0,094) · **12/12** |
| `gercek4` | **0,158** (0,064) · 19/21 | 0,167 (**0,063**) · **20/21** |
| `agnogad` | **0,148** (**0,039**) · **18/19** | 0,150 (0,041) · 15/19 |
| **5 küme ortalaması** | 0,159 | **0,155** |

[v1.6 değerlendirme raporu](reports/v1.6/degerlendirme.md)

### Ölçümü tekrarlama

CUDA ve Unsloth bulunan bir ortamda depo kökünden çalıştırın. `tahmin.py` eldeki çıktı dosyasını kaldığı yerden sürdürür. Baştan ölçmek için yeni tahmin dosyaları seçin. [kor1](degerlendirme/kor1.jsonl) · [kor2](degerlendirme/kor2.jsonl)

```shell
python -X utf8 src/tahmin.py --model pandakingpunc/megazeka-dikte-tr --kume degerlendirme/kor1.jsonl --cikti tahmin-v16-kor1.jsonl
python -X utf8 src/olc.py --kume degerlendirme/kor1.jsonl --tahmin tahmin-v16-kor1.jsonl
python -X utf8 src/tahmin.py --model pandakingpunc/megazeka-dikte-tr --kume degerlendirme/kor2.jsonl --cikti tahmin-v16-kor2.jsonl
python -X utf8 src/olc.py --kume degerlendirme/kor2.jsonl --tahmin tahmin-v16-kor2.jsonl
```

## Sınırlar

- Sayıya boşluksuz bitişik kısaltma notlarında (ör. `QN4`) model eşleşmeyi kaçırabilir.
- Metin sonundaki anlamlı “Unuttum.” gibi ifadeler bazen silme komutu (“unut onu”) ile karıştırılabilir.
- Ses tanımanın kelimeyi ekli bir Türkçe sözcüğe benzettiği fonetik kaymalarda ufak kesmeli ek kalıntıları kalabilir.
- Saat ve ondalık rakam içeren bazı kendini düzeltmelerde vazgeçilen parça çıktıda kalabilir.
- Ses tanımanın tamamen bozduğu kelimeleri tahmin etmez. Yalnızca Türkçe dikte için eğitildi. Yaklaşık 150 kelimeyi aşan dikteleri parçalara bölün.

## Katkı ve lisans

Değerlendirme kayıtları: [Agnogad](https://github.com/agnogad)’ın izinle paylaştığı doğal konuşmalar (yayınlanmadı, yalnız ölçümde kullanıldı).

Geliştirme: Mustafa Karatüm (pandakingpunc). Kod ve veri üretiminde Claude, GPT ve Gemini yapay zekâ ajanları kullanıldı.

- **Kod:** MIT lisanslıdır ([LICENSE](LICENSE)).
- **v1.6 model ağırlıkları (LoRA, GGUF) ve v1.6 veri kümesi:** [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) lisanslıdır.
- **Önceki sürüm (`v1.4`):** Eski MIT lisansıyla kalır (geriye dönük değiştirilmedi).
- **Taban model (`Qwen3.5-4B`):** Apache-2.0 lisanslıdır ([Qwen3.5-4B lisansı](https://huggingface.co/Qwen/Qwen3.5-4B/blob/main/LICENSE)).

## English summary

Megazeka-Dikte v1.6 is a Qwen3.5-4B LoRA adapter for cleaning up Turkish dictation transcripts (Whisper, Windows dictation, etc.). It removes fillers, standalone filler sentences, repetitions, and half-words, resolves spoken self-corrections, and restores punctuation and spelling while aiming to preserve meaning and tone. Optional user notes supply spellings for misheard names, including nested/prefix-sharing product families. Compared with v1.4, v1.6 improves average WER across five private real-speech benchmarks (0.159 → 0.155), lowers `kor2` WER (0.085 → 0.073; self-correction 0.187 → 0.136), and increases real-speech note accuracy. Code is MIT-licensed; v1.6 weights and dataset are licensed under CC BY-NC-SA 4.0 (base model Qwen3.5-4B is Apache-2.0; prior `v1.4` tag remains MIT).
