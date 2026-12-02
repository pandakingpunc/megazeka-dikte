# Görev (GPT-6.2 Sol): Megazeka-Dikte v1.4 yayın metinleri (README + iki Hugging Face kartı)

Proje: Megazeka-Dikte. Oku: `docs/SPEC.md`, `src/ortak.py`, `src/tahmin.py`, `training/train.py` (yalnız kullanım için),
`configs/v14-q35-4b.json`, `reports/v1.4/degerlendirme.md`, `data/v1.4/metadata.json`, `LICENSE`.
Biçem örneği: `C:/Users/Superuser/Desktop/Projeler/megazeka-kesir/README.md` (yalnız oku; ton ve düzen için).
**Okuma yasağı:** `degerlendirme/ozel/` (kişisel, yayınlanmaz). Oradaki kümelerden metin alıntılama.

Yaz (yalnız bu üç dosya):
1. `README.md` (GitHub, Türkçe, sonda kısa bir English summary bölümü).
2. `docs/HF_MODEL_KARTI.md`: Hugging Face model kartı, LoRA adaptörü deposu `pandakingpunc/megazeka-dikte-tr` için.
   YAML başlığı: `license: mit`, `language: [tr]`, `base_model: unsloth/Qwen3.5-4B`, `library_name: peft`,
   `pipeline_tag: text-generation`, `tags: [turkish, dictation, asr-post-processing, lora, qlora]`.
3. `docs/HF_GGUF_KARTI.md`: GGUF deposu `pandakingpunc/megazeka-dikte-tr-GGUF` için kısa kart (Qwen3.5-4B + v1.4 LoRA
   birleştirilmiş, tek dosya `megazeka-dikte-v1.4-q4_k_m.gguf`, ~2,8 GB; llama.cpp `llama-server --jinja` ile;
   `chat_template_kwargs: {"enable_thinking": false}`; masaüstü uygulaması bu dosyayı kullanır).

İçerik (yalnız aşağıdaki gerçek bilgileri kullan; sayı uydurma):
- Ne yapar: Mikrofonla söylenip yazıya dökülmüş (Whisper, Windows dikte vb.) Türkçe metni temize çeker: dolgu ("ıı",
  "şey", "yani"), takılma ve tekrar, yarım kelime, kendini düzeltme ("yok", "pardon", "boş ver onu sil": son karar kalır),
  noktalama/yazım. Anlamı, tonu, bilgiyi değiştirmez. Kullanıcı notu özelliği: sistem mesajına "klod kod dersem Claude
  Code" gibi satırlar yazılır; model yanlış duyulan adları buna göre düzeltir. İstem biçimi `src/ortak.py`'deki
  `SABIT_YONERGE` + "Kullanıcının notları:" (kodu README'ye örnekle koy). Düşünme kapalı (`enable_thinking=False`).
- Sürüm: **v1.4 ilk açık sürüm**. Taban Qwen3.5-4B, QLoRA (r 16, alpha 32), 14.632 sentetik eğitim örneği
  (temiz paragraflar yapay zekâ ile yazıldı, `src/kirlet.py` kural tabanlı bozdu), Colab L4'te 1.830 adım, 2 sa 22 dk.
  Eğitim verisi bu depoda `data/v1.4/` (MIT).
- Gerçek çıktı örnekleri (v1.4, kör test kümesi kor2; aynen kullan, uydurma ekleme):
  | Söylenen (ham) | Not | v1.4 çıktısı |
  - "raporu müdüre gönderdim bir de muhasebeye kopya atayım diyecektim ama boş ver onu sil" → "Raporu müdüre gönderdim."
  - "yarın sabah erken kalkıp pazara giderim yok vazgeçtim marketten sipariş veririm" → "Marketten sipariş veririm."
  - "müşteri yine ödeme tarihini erteledi açıkçası bu firmayla çalışmak istemiyorum neyse boş ver bunu yazma"
    → "Müşteri yine ödeme tarihini erteledi."
  - "ee doktor hanım ıı bu bu ağrı genelde akşamları akşamları artıyor işte öyle yani"
    → "Doktor hanım, bu ağrı genelde akşamları artıyor."
  - "kul- kullanma kılavuzunu bul- bulamadım da internetten bak- bakacağım"
    → "Kullanma kılavuzunu bulamadım da internetten bakacağım."
  - not "Klod Kod dersem Claude Code": "dün akşam klod kodu kurdum ve ilk testi çalıştırdım"
    → "Dün akşam Claude Code'u kurdum ve ilk testi çalıştırdım."
  - not "Hosting: Vercel, depo: GitHub": "kodları gitapa attım verçelde otomatik yayınlandı"
    → "Kodları GitHub'a attım, Vercel'de otomatik yayınlandı."
  - not "Kişisel bilgi tabanı: Obsidian, başlatıcı: Raycast": "günlük notlarımı obsityende tutuyorum reykestten de
    hızlıca arıyorum" → "Günlük notlarımı Obsidian'da tutuyorum, Raycast'ten de hızlıca arıyorum."
  - Bilinen hata (dürüstçe göster): "yemekten sonra çay içelim yok türk kahvesi içelim ya da boş ver ıhlamur içelim"
    → v1.4: "Yemekten sonra çay içelim, yok ıhlamur içelim." (doğrusu "Yemekten sonra ıhlamur içelim.").
- Sonuç tablosu: `reports/v1.4/degerlendirme.md`'deki tablodan kor1, kor2, kor2 kendini düzeltme ve test sütunlarını
  sürüm sürüm ver (v1, v1.1, v1.2, v1.3, v1.4; v1–v1.3 yayınlanmamış iç sürümler). Kişisel gerçek dikte kümelerinden
  (gercek, gercek2, gercek3, agnogad) yalnız toplu sayı ver, metin verme; bunların yerel ve yayınlanmadığını, Mustafa'nın
  gerçek diktelerinden ve izinle gönderilmiş doğal konuşmalardan oluştuğunu yaz. WER tanımı ve "kaba" (büyük harf +
  noktalama hariç) açıklaması.
- Sınırlar: iç içe/önek paylaşan notlar (ör. "mega zeka" ve "mega zeka sayı" birlikte) bazen kısa olanı uyguluyor;
  çok halkalı seçenek zincirleri ("çay yok kahve ya da boş ver ıhlamur") bazen yarım kalıyor; ses tanımanın tamamen
  bozduğu kelimeleri tahmin etmez; yalnız Türkçe; uzun metinlerde (~150+ kelime) parçalara bölmek önerilir.
- Kullanım: (a) transformers + peft ile adaptör (kısa Python örneği, `src/ortak.py` mesaj biçimi, `enable_thinking=False`
  chat template argümanı); (b) GGUF + llama.cpp `llama-server` (OpenAI uyumlu istek örneği); (c) masaüstü uygulaması
  Megazeka-Dikte App (Whisper + bu model, Windows): https://github.com/pandakingpunc/megazeka-dikte-app.
  Ölçümü tekrarlamak: `src/tahmin.py` + `src/olc.py` komutları, `degerlendirme/kor1.jsonl`, `kor2.jsonl`.
- Katkı: "Değerlendirme kayıtları: [Agnogad](https://github.com/agnogad)'ın izinle paylaştığı doğal konuşmalar
  (yayınlanmadı, yalnız ölçümde kullanıldı)." Geliştirme: Mustafa Karatüm (pandakingpunc); kod ve veri üretiminde
  yapay zekâ ajanları (Claude, GPT, Gemini) kullanıldı.
- Bağlantılar: GitHub https://github.com/pandakingpunc/megazeka-dikte · model
  https://huggingface.co/pandakingpunc/megazeka-dikte-tr · GGUF https://huggingface.co/pandakingpunc/megazeka-dikte-tr-GGUF
- Lisans MIT (taban model Qwen3.5-4B kendi lisansıyla, Apache-2.0).

Dil: günlük, açık Türkçe; okur projeyi bilmiyor. Kısa tut ama örnek ve sayıyla anlat. Kişisel veri yok.
Bitince üç dosyanın yolunu ve kelime sayısını yaz. Başka dosyaya dokunma.
