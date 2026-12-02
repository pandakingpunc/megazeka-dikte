# Görev (Gemini 4 Neon, kritik, küçük): sayı düzeltmesinde "bir"

`src/kirlet.py` `sayi_duzeltme` işlemi, belirsiz tanımlık olan "bir"i ("bir örnek", "bir şey", "bir dahaki") sayı sanıp
"on bir yok yok bir örnek" gibi düzeltme üretiyor. "bir"i (ve "Bir") yalnız arkasından ölçü/sayılabilir birim geliyorsa
(saat, dakika, gün, hafta, ay, yıl, kilo, gram, litre, metre, lira, TL, kişi, tane, adet, kez, sefer, buçuk, porsiyon...) ya da
başka bir sayı kelimesiyle birleşikse ("yüz bir", "bin bir") hedef seç. Ayrıca sayı düzeltmesinde çok kelimeli hedef
("bin sekiz yüz", "iki bin yedi yüz elli", "on üç otuz") varsa tek kelimelik hedefe göre öncelik ver; Y'ler de aynı
büyüklükte çok kelimeli olsun ("bin beş yüz yok iki bin yok dur bin sekiz yüz").
Test ekle (bu iki kural + v1 uyumluluğu), tüm testleri çalıştır. `degerlendirme/`, `reports/v1/`, `docs/PLAN-v1.1.md` açma.
`src/` ve `tests/` dışına dokunma. Bitince 3 örnek ve test çıktısını yaz.
