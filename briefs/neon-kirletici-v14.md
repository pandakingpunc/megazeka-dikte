# Görev (Gemini 4 Neon, kritik): kirletici v1.4: gerçek içerikli vazgeçme, sonda gelen silme komutu, seçenek zinciri

Proje: Megazeka-Dikte. `docs/SPEC.md`, `src/kirlet.py`, `src/veri_olustur.py`, `tests/test_kirlet.py`'yi oku.
**Okuma yasağı:** `degerlendirme/`, `reports/`, `docs/PLAN-v1.1.md` (ölçüm cümleleri var).

Sorun (v1.3 ölçümü): model kısa ve uzun metinde kendini düzeltmede geriledi. Gerçek kullanıcılar şöyle konuşuyor ve
model bunları uygulamıyor:
1. "raporu müdüre gönderdim bir de muhasebeye kopya atayım diyecektim ama boş ver onu sil" → "Raporu müdüre gönderdim."
2. "müşteri yine ödeme tarihini erteledi açıkçası bu firmayla çalışmak istemiyorum neyse boş ver bunu yazma"
   → "Müşteri yine ödeme tarihini erteledi."
3. "yemekten sonra çay içelim yok türk kahvesi içelim ya da boş ver ıhlamur içelim" → "Yemekten sonra ıhlamur içelim."
4. "yarın sabah erken kalkıp pazara giderim yok vazgeçtim marketten sipariş veririm" → "Marketten sipariş veririm."
   (vazgeçilen plan bütünüyle gider; sonraki cümle tek başına kalır)
Veri tanısı: v1.3 eğitim verisinde vazgeçme işaretinden önce silinen öbek çoğunlukla `_GENEL_VAZGECME_ONERILERI` gibi
hazır kalıplardan geliyor ("planı değiştirelim" 47, "detayları toplayalım" 39 kez…) ve 655 vazgeçme işaretinin hiçbiri
metnin sonunda değil. Model gerçek içerikli bir cümleyi/yan cümleyi silmeyi ve sondaki "onu sil / bunu yazma" komutunu
hiç görmedi.

`ayar["surum"] == "v1.4"` iken şunları yap (`"v1"`…`"v1.3"` çıktıları aynı tohumla birebir aynı kalsın):

1. **Gerçek içerikli vazgeçilen öbek.** Silinecek öbek hazır kalıp olmasın; gerçekçi, içerik taşıyan bir cümle ya da yan
   cümle olsun (5–15 kelime). Kaynak: aynı partideki/aynı türdeki **başka** bir paragraftan alınmış uygun bir cümle
   (temiz metinde geçmeyen; terim yuvaları doldurulmuş, kişi/yer uyumsuzluğu bariz olmayan), ya da mevcut
   `_vazgecilen_cumle_uret` 1. yolundaki gibi cümlenin nesne/yüklemi değiştirilmiş hâli. Hazır kalıp listesi v1.4'te en
   fazla ~%15 kullanılsın.
2. **Vazgeçme kalıpları (v1.4):** işaret öbekten sonra gelir. Biçimler:
   - cümle içi: "<öbek> diyecektim ama boş ver", "<öbek> yok vazgeçtim", "<öbek>, neyse onu geç", "<öbek> unut onu";
   - **metnin sonunda** (yeni, örneklerin ~%40'ı): son cümleden sonra "<öbek> diyecektim ama boş ver onu sil",
     "<öbek>, neyse bunu yazma", "<öbek>. bunu sil", "son cümleyi sil", "onu yazma" (son cümle silinecek öbektir);
   - vazgeçilen öbek bir planın ilk yarısı olabilir: "yarın sabah erken kalkıp pazara giderim yok vazgeçtim <asıl cümle>"
     (öbek, asıl cümlenin yerine geçen alternatif plandır; hedefte yalnız asıl cümle kalır).
   Hedefte öbek ve işaret tamamen gider; önceki ve sonraki cümlelerin noktalaması düzgün kalır.
3. **Seçenek zinciri (yeni tür `secenek_zinciri`):** temiz cümledeki bir isim/nesne (ya da sayı, gün, yer) için 1–2 aday
   üret (mevcut `_isim_tani_v11` grupları, sayı/gün/yer listeleri) ve cümlenin o kısmını yinele:
   "çay içelim yok türk kahvesi içelim ya da boş ver ıhlamur içelim", "salı gelirim hayır çarşamba hatta perşembe
   gelirim", "üç tane al yok beş tane al". Bağlaçlar: yok, hayır, ya da, ya da boş ver, hatta, aslında, pardon.
   Hedef yalnız son seçeneği taşıyan temiz cümle. Yineleme bazen yalnız öbek ("çay yok kahve ya da ıhlamur içelim"),
   bazen tam cümle olsun.
4. **Vurgu tekrarı koruma (yeni koruma türü `vurgu_tekrari`):** anlatımda vurgulu üçlü tekrar
   ("koşuyor, koşuyor, koşuyor", "bekledik bekledik bekledik", "çok çok çok güzel") hem hamda hem hedefte kalsın
   (hedefte virgüllü). Düz takılma tekrarı ("ben ben gittim") eskisi gibi birleşir. Oran ~%3; yalnız anlatı/samimi
   türlerde ve fiil/zarf üzerinde.
5. **Yabancı ad + ek:** `data/kaynak/terimler.jsonl`'a yazımı ile okunuşu farklı, sonu ünlüyle okunan yabancı kişi/marka
   adları ekle (ör. Joey "coy", Chloe "klo-i", Renault "reno", Bordeaux "bordo", Kanye "kanye", Sony "soni" — en az 25);
   `ek_ekle` ekleri okunuşa göre seçsin ("Joey'e", "Joey'i", "Renault'ya", "Bordeaux'da"). Mevcut terimlerin çıktısı
   değişmesin; yeni terimler `terim_havuzu` bölünmesine (egitim/test) diğerleri gibi girsin.
6. **Karışım (v1.4):** kendini düzeltme toplam ~%48; içinde obek_vazgecme ve sondaki silme komutu birlikte ~%30,
   secenek_zinciri ~%15, geri kalanı mevcut türler. Koruma (v1.2 korumaları + vurgu_tekrari) ~%15. v1.3'ün uzun
   paragraf/terim duyulma/not davranışı aynen kalsın (uzun paragraflarda bu yeni işlemler de geçebilsin).
7. **veri_olustur:** `--surum v1.4` v1.3 ile aynı partileri okusun (p15/p16 dahil, aynı çarpanla); `metadata.json`'a
   tür sayımlarına ek olarak "sonda silme komutu" ve "secenek_zinciri" sayısını yaz.

Testler: her yeni işlem için hedefin temiz referansa eşit olduğu, silinen öbeğin hedefte hiç kalmadığı, sondaki komutun
(“onu sil”, “bunu yazma”) hedefte kalmadığı; vurgu tekrarının hedefte kaldığı; yabancı ad eklerinin okunuşa uyduğu;
v1/v1.1/v1.2/v1.3 uyumluluğu (aynı tohumla eski çıktılar değişmiyor). Tüm testleri çalıştır.
Bitince her yeni işlemden 3 örnek (ham, hedef) ve test çıktısını yaz. `src/`, `tests/` ve `data/kaynak/terimler.jsonl`
dışına dokunma.
