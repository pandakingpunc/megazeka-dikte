# Görev (Gemini 4 Neon, kritik, küçük): soru_koruma tutarlılığı

`src/kirlet.py` v1.2 `soru_koruma` listesinde "Bunu nasıl söyleyeyim?", "Nasıl anlatayım?" gibi **duraksama/hedge** ifadeleri var.
Bunlar bu projede DOLGU sayılıyor ("nasıl diyeyim", "nasıl denir", "ne bileyim", "şöyle diyeyim" konuşma arasında silinir;
altın cevaplar da böyle). soru_koruma yalnız **karşıdakine yöneltilmiş gerçek sorular** olsun:
"Sence ne olur?", "Sen ne düşünüyorsun?", "Ne yapayım şimdi?", "Bunu kime sorayım?", "Hangisini seçeyim?",
"Yarın gelir misin?", ve mesajın SONUNDA tek başına "Ne diyeyim?" / "Ne cevap vereyim?" (birine ne cevap vereceğini sorma).
Duraksama ifadelerini soru_koruma'dan çıkar; istersen `dolgu` listesine ekle ("nasıl diyeyim", "nasıl denir", "nasıl anlatayım")
— dolgu olarak eklenince hedefte YOK. Mesaj sonunda değil de cümle ortasında "ne diyeyim" geçerse dolgudur.
Testleri güncelle ve çalıştır. `degerlendirme/`, `reports/` açma. `src/` ve `tests/` dışına dokunma.
