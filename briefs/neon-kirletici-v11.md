# Görev (Gemini 4 Neon, kritik): kirletici v1.1 — kendini düzeltme kalıpları

Proje: Megazeka-Dikte. Önce `docs/SPEC.md` ve mevcut `src/kirlet.py` + `tests/test_kirlet.py`'yi oku.
**Okuma yasağı:** `degerlendirme/`, `reports/v1/`, `docs/PLAN-v1.1.md` dosyalarını açma (ölçüm kümesi cümleleri var;
eğitim verisi onlara benzememeli).

v1 modeli yalnız "Y, <işaret> X" (tek öbek, aynı tür) kalıbını öğrendi. Gerçek konuşmada şu kalıplar kaçtı. Hepsini
`kirlet()` içine yeni işlem türleri olarak ekle; hedef her zaman temiz metin, vazgeçilen her parça hedefte YOK.

1. **duzeltme_zincir** — 2–3 adımlı: "Y1 <işaret> Y2 <işaret> X". Örnek (temiz: "Perşembe gelirim."):
   "salı yok çarşamba hatta dur perşembe gelirim". Y'ler X ile aynı türden ve birbirinden farklı.
2. **sayi_duzeltme** — sayı ya da miktar (rakam veya yazı, çok kelimeli "iki bin dört yüz" dahil) için tek ya da zincir
   düzeltme: "dört yüz yok beş yüz elli lira". Hedefte sayı birebir temizdeki gibi; Y sayıları hedefe hiç sızmaz.
   Testte özellikle "Y1 yok Y2 yok dur X" biçiminde X'in tamamen korunduğunu doğrula.
3. **obek_vazgecme** — cümle düzeyinde vazgeçme: temizdeki bir cümlenin önüne, aynı paragrafın konusuna uyan ama
   temizde olmayan bir cümle/öneri + vazgeçme işareti: "boş ver", "yok vazgeçtim", "neyse onu geç", "unut onu",
   "yok bunu sil". Vazgeçilen cümleyi başka bir paragraftan alma; temizdeki cümlenin yüklemini/nesnesini makul bir
   alternatifle değiştirerek üret (ör. temiz "Evde film izleyelim." → ham "sinemaya gidelim yok vazgeçtim evde film izleyelim").
4. **yeniden_baslama** — cümlenin ilk 2–6 kelimesi (bazen biraz farklı) söylenir, sonra "dur baştan alayım",
   "baştan söyleyeyim", "şöyle diyeyim", "yok şöyle", ardından cümlenin tamamı.
5. **cumle_arasi_duzeltme** — düzeltme cümle sınırını aşar: "... Y'deydi. Pardon. X'teydi." / "Y dedim ya, yanlış, X."
6. Yeni işaretler (mevcutlara ek): "değil pardon", "bekle", "hayır hayır", "yanlış söyledim", "pardon pardon",
   "yok dur", "ay pardon", "aslında hayır", "yok yok yok".
7. **buyuk_harf** — çok seyrek (%2): tüm ham girdi büyük harf (klavyede Caps Lock gibi). Hedef normal yazım.
8. **Tuzak (koruma):** anlam taşıyan "şey" + ek ("şeyde", "şeyle", "şeyi", "o şeyi", "bir şey") ham ve hedefte aynen kalır;
   dolgu "şey" eklerken anlamlı "şey"in yanına koyma. Temiz paragraflarda bu kelimeler varsa kirletici onları silmemeli.

Oranlar: örneklerin ~%45'inde en az bir kendini düzeltme olsun; bunların ~%60'ı yeni türlerden (1–5). `ayar` ile
eski davranış korunabilsin (`ayar["surum"] = "v1"` → v1 çıktısı aynı tohumla birebir aynı).

Testler (`tests/test_kirlet.py`'ye ekle): her yeni tür için en az 3 elle örnek; zincir/sayıda vazgeçilen hiçbir parça hedefte
yok; sayı X'i birebir korunur; v1 uyumluluğu (aynı tohum aynı çıktı); şey tuzağı korunur. Tüm testleri çalıştır.
Bitince her yeni türden 2 örnek (ham → hedef) ve test çıktısını yaz. `src/` ve `tests/` dışına dokunma.
