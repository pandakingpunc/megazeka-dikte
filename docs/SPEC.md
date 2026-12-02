# Megazeka-Dikte · v1 tasarımı

Mikrofonla söylenmiş, konuşmadan yazıya (ASR) çevrilmiş Türkçe metni temize çeken model.
Taban: **Qwen3.5-4B** (Apache-2.0), QLoRA. Eğitim Colab L4'te, Megazeka-Kesir v2.0 hattıyla.

Karar sahibi Mustafa (2026-11-25). Ad: Megazeka-Dikte. İş bölümü: rutin işler GPT-6.2 Sol (Codex CLI),
kritik işler Gemini 4 Neon (Antigravity CLI), Claude ana oturum yönetir ve her çıktıyı denetler.

## 1. Model ne yapar

Girdi örneği (Mustafa'nın gerçek diktesi, 2026-11-25):

> Mesela bu modele şöyle bir özellik eklersek bence daha da ayrışırız. (...) zaten QN 3.54b kullanırız. Neyse böyle bir prompt verebilirsek

Beklenen çıktı (kullanıcı notunda "Qwen 3.5 4B" varken):

> Bu modele şöyle bir özellik eklersek bence daha da ayrışırız. (...) Zaten Qwen 3.5 4B kullanırız. Böyle bir prompt verebilirsek

Tam örnek: `degerlendirme/ozel/gercek.jsonl` m001 (yerel, yayınlanmaz).

v1'in yaptığı işler:

1. **Dolgu atma:** "ee", "ıı", "şey", "yani" (dolgu olarak), "ne bileyim", "işte" (dolgu olarak), "neyse", "hani", "öyle yani", "atıyorum".
   Anlam taşıyan "yani", "işte", "şey" korunur ("Şu şeyi getir").
2. **Tekrar ve kekeleme birleştirme:** "Code'la bir açarım. Code'la bir açmış olurum" → tek cümle; "ben ben gittim" → "ben gittim"; yarım kelime "kul- kullan" → "kullan".
3. **Kendini düzeltme:** "Gemini'ye verelim, yok yok GPT'ye" → "GPT'ye verelim". Son karar tutulur, vazgeçilen atılır.
   İşaretler: "yok yok", "pardon", "yani şey", "hayır", "dur", "aslında", "demek istediğim", "ay yanlış dedim".
4. **Noktalama, büyük harf, yazım:** cümle sınırları, virgül, soru işareti, özel ad büyük harfi, kesme işareti
   (Claude Code'a), ayrı yazılan "de/da", "ki", "mi" ekleri, yaygın ASR yazım hataları.
5. **Kullanıcı notuyla terim düzeltme (ayrıştırıcı özellik):** sistem mesajında kullanıcı "şuna benzer bir şey
   dersem şunu kastediyorum" diye not verebilir. Model, girdide notla örtüşen yanlış duyulmuş ifadeyi nottaki
   doğru yazımla değiştirir ("Klod Kod" → "Claude Code", "QN 3.54b" → "Qwen 3.5 4B").

Yapmadıkları (bilerek):

- **Bilgi eklemez, anlamı değiştirmez, tonu kurumsallaştırmaz.** "kanka", argo ve günlük dil kalır.
- Not yokken emin olmadığı yanlış duyulmuş kelimeyi uydurmaz, olduğu gibi bırakır.
- Not varken, notla ilgisiz kelimeye dokunmaz (not "Gemini" diyor diye "geminin" sözcüğünü değiştirmez).
- Sayıları yazıdan rakama çevirmez (o iş Megazeka-Sayı'nın). Girdide nasılsa öyle kalır.
- Zaten temiz girdiyi değiştirmez.

## 2. Mesaj biçimi

```json
{"messages": [
  {"role": "system", "content": "<SABİT YÖNERGE>\n\nKullanıcının notları:\n<NOTLAR>"},
  {"role": "user", "content": "<ham dikte>"},
  {"role": "assistant", "content": "<temiz metin>"}
]}
```

SABİT YÖNERGE (birebir):

> Sen Megazeka-Dikte'sin. Kullanıcının mikrofonla söyleyip yazıya dökülen metnini temize çek: dolguları ve tekrarları at, kendini düzelttiği yerde son söylediğini tut, noktalama ve yazımı düzelt. Anlamı, tonu ve bilgiyi değiştirme, yeni bilgi ekleme. Yalnız düzeltilmiş metni yaz.

Dağılım: %55 yönerge + not, %25 yalnız yönerge, %20 sistem mesajı yok (çıplak girdi; Kesir'de yönergesiz girdide
dil kaydı yaşandı, bu yüzden çıplak biçim de eğitilir).

Notlar serbest metindir; eğitimde biçim çeşitlenir ki kullanıcı nasıl yazarsa yazsın çalışsın:

- `- "Klod Kod" dersem Claude Code demek istiyorum.`
- `Sözlük: Claude Code, Qwen 3.5 4B, Gemini 4 Neon`
- `kuen → Qwen`
- `Sol dediğim şey GPT 6.2 Sol, model adı.`

Notların bir kısmı **çeldiricidir** (girdide geçmeyen terimler). Model yalnız girdide gerçekten karşılığı olan notu uygular.
Thinking kapalı (`enable_thinking=False`).

## 3. Veri

Hedef: ~12.000 eğitim, 600 doğrulama, 600 sentetik test + bağımsız kör küme.

| Parça | Ne | Kim | Neden o |
|---|---|---|---|
| A. Temiz kaynak | Konuşma dilinde, yazıya dökülmüş gibi ama temiz Türkçe paragraflar (yapay zekâya mesaj, WhatsApp, e-posta, not, iş planı, ders, günlük konular). 20–150 kelime. | Sol | Hacimli ama denetlenebilir rutin üretim |
| B. Terim listesi | Teknoloji, marka, kişi, yer adları + Türkçe kulakla duyulmuş biçimleri ("Claude Code" → "klod kod", "kılod kod") | Sol yazar, Neon denetler | Liste rutin, doğruluk kritik |
| C. Kirletici | A'daki temiz metne etiketi bozmadan dolgu, tekrar, kendini düzeltme, yarım kelime, noktalama/büyük harf kaybı, ASR yazım hatası, terimin duyulmuş biçimi ekleyen deterministik kod. Temiz metin hedef olur. | Neon | Etiket kalitesi buna bağlı |
| D. Kör küme | Gerçekçi dikte + altın düzeltme, 150 örnek. Üreticiyi görmeyen ayrı bir Neon oturumu yazar. | Neon (ayrı oturum) | Ölçümün dürüstlüğü |
| E. Gerçek küme | Mustafa'nın kendi dikteleri, altını elle düzeltilmiş. İlk örnek bu sohbetten. | Mustafa + Claude | Asıl hedef kullanım |

Kurallar:

- Bölme kaynak paragraf kimliğine göre yapılır; aynı paragrafın varyantları farklı bölümlere düşmez.
- Terim listesi bölünür: testteki terimlerin bir kısmı eğitimde hiç görülmez. Böylece model terimi ezberlemiş mi,
  notu okuyup uygulamayı mı öğrenmiş, ayrı ölçülür.
- Kendini düzeltme örneklerinde vazgeçilen parça hedefte kesinlikle yer almaz; denetleyici bunu ayrıca kontrol eder.
- Hedef metin, girdideki içerik kelimelerinin alt kümesidir (not terimleri ve yazım düzeltmeleri hariç).
  Denetleyici, hedefte girdide olmayan içerik kelimesi arar (uydurma kontrolü).
- Paragrafların %8'i hiç kirletilmez (temiz girdi = temiz çıktı).

## 4. Ölçüm

Tam eşleşme tek başına yetmez (aynı temiz metnin birden çok doğru yazımı var). Ayrı sayılır:

- Altın metne kelime hata oranı (WER) ve karakter hata oranı.
- Dolgu kalma oranı, tekrar kalma oranı.
- Kendini düzeltme: vazgeçilen parça çıktıda kalmış mı, son karar var mı.
- Not terimi doğruluğu: eğitimde görülen ve görülmeyen terimler ayrı.
- Uydurma: çıktıda girdide ve notta olmayan içerik kelimesi.
- Temiz girdiye dokunmama oranı.
- Türkçe çıktı oranı (Kesir dersi).

Kıyas: aynı yönergeyle Qwen3.5-4B tabanı.

## 5. Eğitim

Megazeka-Kesir v2.0 hattı: Unsloth + TRL, `training/train.py`, yalnız asistan yanıtında kayıp,
`response_part = "<|im_start|>assistant\n<think>\n\n</think>\n\n"`. QLoRA r16/α32, lr 2e-4, 2 epoch,
mikro batch 8 × birikim 2, max_seq 1024. Colab **L4** (bf16). T4 kullanılmaz: bf16 yok, Qwen3.5 fp32'ye düşer.

## 6. Dosya biçimleri

`data/kaynak/terimler.jsonl` (bir satır bir terim):

```json
{"terim": "Claude Code", "tur": "urun", "okunus": "klod kod", "duyulan": ["klod kod", "kılod kod", "clod kod", "klot kot"]}
```

- `tur`: `urun` (yazılım, uygulama, yapay zekâ modeli), `marka`, `kisi`, `yer`, `kurum`, `kavram` (teknik terim: LoRA, fine-tune, deploy).
- `okunus`: Türkçe konuşan birinin terimi söyleyişi, Türkçe harflerle. Ek uyumu buna göre hesaplanır ("Claude Code" → "kod" → "Claude Code'u").
- `duyulan`: ASR'nin yazabileceği yanlış biçimler (2–5 tane).

`data/kaynak/temiz_<parti>.jsonl` (bir satır bir paragraf):

```json
{"id": "p03-0042", "tur": "yapay_zekaya_mesaj", "konu": "proje planı", "metin": "Dün {urun:i} kurdum ama {kavram} kısmında takıldım."}
```

- Yuvalar `{tur}` veya `{tur:ek}`. `ek`: `i` (belirtme), `e` (yönelme), `de` (bulunma), `den` (ayrılma), `in` (ilgi), `le` (araç/birliktelik).
  Kod yuvayı terimle doldurur, kesme işareti + uyumlu ek ekler ("{urun:e}" + Claude Code → "Claude Code'a").
- Paragrafların ~%40'ında 1–3 yuva olur, kalanında hiç olmaz.
