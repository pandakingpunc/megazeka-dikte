# Görev (GPT-6.2 Sol): temiz paragraf partisi p01

Proje: Megazeka-Dikte. Önce `docs/SPEC.md` dosyasını oku (özellikle 1., 3. ve 6. bölüm).

`data/kaynak/temiz_p01.jsonl` dosyasını yaz: **250 paragraf**, kimlikler `p01-0001` … `p01-0250`.
Bu partinin türleri ve konuları: **yapay zekâya ve kodlama asistanına verilen talimatlar, yazılım projesi planı anlatma**

Paragraf nasıl olmalı:
- Birinin mikrofona söylediği şeyin **temiz, doğru yazılmış hâli**. Konuşma dili: "kanka", "abi", "bence", "şimdi", soru cümleleri, kısa ve uzun cümle karışık. Kitap dili değil.
- Uzunluk karışık: %30'u 15–40 kelime, %50'si 40–90, %20'si 90–150.
- Noktalama ve yazım kusursuz (de/da, ki, mi ayrı; kesme işareti; özel adlar büyük harf). Bu metin modelin hedef çıktısı olacak.
- İçinde dolgu ("ıı", "şey", "ne bileyim"), tekrar ya da kendini düzeltme **olmasın**; onları kod ekleyecek.
- Paragrafların ~%40'ında 1–3 yuva olsun: `{urun}`, `{marka}`, `{kisi}`, `{yer}`, `{kurum}`, `{kavram}`, ekliyse `{urun:i}`, `{kisi:e}`, `{yer:de}`, `{kurum:den}`, `{urun:in}`, `{kavram:le}`. Yuvaya kesme işareti veya ek yazma; kod ekler. Cümle, hangi terim gelirse gelsin anlamlı olmalı ("{urun:i} açtım" iyi; "{urun:i} yedim" kötü). Yuvasız paragraflarda gerçek özel ad yazma.
- Sayıları rakamla da yazıyla da kullanabilirsin ama abartma.
- Aynı kalıbı tekrarlama: 250 paragrafın açılış cümleleri birbirinden farklı olsun.
- Kişisel veri yok (gerçek telefon, adres, TC kimlik).

Satır biçimi:
{"id": "p01-0001", "tur": "<kısa tür adı>", "konu": "<2-4 kelime>", "metin": "<paragraf>"}

Dosyayı geçerli JSONL olarak yaz (her satır tek JSON, metindeki tırnaklar kaçışlı). Bitince satır sayısını ve yuvalı paragraf sayısını yaz. Başka dosyaya dokunma.
