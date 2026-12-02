---
license: mit
language: [tr]
base_model: unsloth/Qwen3.5-4B
datasets: [pandakingpunc/megazeka-dikte-tr-pairs]
pipeline_tag: text-generation
tags: [turkish, dictation, asr-post-processing, gguf]
---

# Megazeka-Dikte v1.4 · GGUF

Megazeka-Dikte, konuşma tanıma araçlarının yazıya döktüğü Türkçe dikteleri temizler. Qwen3.5-4B tabanı ile v1.4 LoRA adaptörü yaklaşık 2,8 GB boyutundaki **`megazeka-dikte-v1.4-q4_k_m.gguf`** dosyasında birleştirildi. Windows için Megazeka-Dikte App, konuşmayı Whisper ile yazıya döker ve metni bu dosyayla temizler. [Windows uygulaması](https://github.com/pandakingpunc/megazeka-dikte-app)

## llama.cpp ile kullanım

Dosyanın bulunduğu dizinde sunucuyu başlatın. [llama.cpp sunucu belgesi](https://github.com/ggml-org/llama.cpp/tree/master/tools/server)

```shell
llama-server --jinja -m megazeka-dikte-v1.4-q4_k_m.gguf --alias megazeka-dikte-v1.4
```

Aşağıdaki JSON’u `http://127.0.0.1:8080/v1/chat/completions` adresine OpenAI uyumlu bir POST isteğiyle gönderin. `enable_thinking` ayarı düşünme modunu kapatır. Notlar sistem mesajının sonuna eklenir. [Ortak mesaj kodu](https://github.com/pandakingpunc/megazeka-dikte/blob/main/src/ortak.py)

```json
{
  "model": "megazeka-dikte-v1.4",
  "messages": [
    {
      "role": "system",
      "content": "Sen Megazeka-Dikte'sin. Kullanıcının mikrofonla söyleyip yazıya dökülen metnini temize çek: dolguları ve tekrarları at, kendini düzelttiği yerde son söylediğini tut, noktalama ve yazımı düzelt. Anlamı, tonu ve bilgiyi değiştirme, yeni bilgi ekleme. Yalnız düzeltilmiş metni yaz.\n\nKullanıcının notları:\nKlod Kod dersem Claude Code"
    },
    {
      "role": "user",
      "content": "dün akşam klod kodu kurdum ve ilk testi çalıştırdım"
    }
  ],
  "chat_template_kwargs": {
    "enable_thinking": false
  },
  "temperature": 0
}
```

## Lisans ve bağlantılar

Megazeka-Dikte v1.4 MIT lisanslıdır. Birleştirilmiş modeldeki Qwen3.5-4B tabanı Apache-2.0 lisansını korur. [MIT lisansı](https://github.com/pandakingpunc/megazeka-dikte/blob/main/LICENSE) · [Taban model lisansı](https://huggingface.co/Qwen/Qwen3.5-4B/blob/main/LICENSE)

Eğitim, örnek çıktılar ve sınırlamalar proje belgelerinde yer alır. [GitHub](https://github.com/pandakingpunc/megazeka-dikte) · [LoRA model kartı](https://huggingface.co/pandakingpunc/megazeka-dikte-tr) · [Veri kümesi](https://huggingface.co/datasets/pandakingpunc/megazeka-dikte-tr-pairs)
