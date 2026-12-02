# Görev (Gemini 4 Neon, kritik): kirletici v1.2 — koruma örnekleri (fazla silmeyi önleme)

Proje: Megazeka-Dikte. `docs/SPEC.md`, `src/kirlet.py`, `tests/test_kirlet.py`'yi oku.
**Okuma yasağı:** `degerlendirme/`, `reports/`, `docs/PLAN-v1.1.md` (ölçüm cümleleri var).

v1.1 ile eğitilen model gerçek konuşmada **fazla siliyor**: (a) aralarında başka cümleler olan, işaretsiz tekrar eden bir
fikri/soruyu "baştan başlama" sanıp ikisi arasındaki bütün içeriği siliyor; (b) "Ne diyeyim?" gibi gerçek bir soruyu
"şöyle diyeyim" işaretiyle karıştırıp siliyor; (c) anlam taşıyan "yok/değil/hayır/pardon"lu cümleleri düzeltme sanıyor.
Bilgi kaybı, dolgu bırakmaktan çok daha kötü. `ayar["surum"] == "v1.2"` iken şu koruma işlemlerini ekle
(`"v1.1"` ve `"v1"` çıktıları aynı tohumla birebir aynı kalsın):

1. **yankı_koruma** — temiz paragrafa, önceki bir cümlenin fikrini kısaca yineleyen doğal bir cümle ekle; aradan 1–3 cümle
   geçsin; işaret YOK ("Ama bunun bir sınırı var mı bilmiyorum. (...) Sınırı var mı yani?" gibi, kendi kelimelerinle).
   Eklenen cümle hem hamda hem hedefte kalır. Yalnız ARDIŞIK birebir tekrar (mevcut `tekrar` işlemi) silinir.
2. **soru_koruma** — paragrafa gerçek soru cümleleri ekle: "Ne diyeyim?", "Nasıl anlatayım?", "Ne yapayım şimdi?",
   "Sence ne olur?", "Bu neydi?"; hem hamda hem hedefte kalır (hedefte soru işaretiyle).
3. **anlamli_isaret** — "yok", "değil", "hayır", "pardon", "dur", "bekle", "aslında" sözcüklerinin düzeltme DEĞİL anlam taşıdığı
   cümleler ekle ya da mevcutları koru: "Bende o kitap yok.", "Hayır, gelmiyorum dedi.", "Pardon diyip geçti.",
   "Biraz bekle, geliyorum.", "Aslında fena değildi." Hem hamda hem hedefte kalır.
4. **Silme sınırı:** v1.2'de `obek_vazgecme` (cümle silme) yalnız açık vazgeçme işaretiyle ("vazgeçtim", "boş ver", "unut onu",
   "bunu sil", "neyse onu geç") yapılsın; `yeniden_baslama`'da yinelenen başlangıç en çok 6 kelime ve hemen ardından gelsin.
5. Oran: örneklerin ~%20'sinde en az bir koruma işlemi; kendini düzeltme oranı ~%40'ta kalsın.

Testler: her koruma türü için 3 elle örnek (eklenen cümle hedefte var), v1/v1.1 uyumluluğu, silme sınırı. Tüm testleri çalıştır.
Bitince her türden 2 örnek ve test çıktısını yaz. `src/` ve `tests/` dışına dokunma.
