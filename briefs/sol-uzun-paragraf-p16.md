# Görev (GPT-6.2 Sol): uzun, terimi tekrar eden temiz paragraflar, parti p16

Proje: Megazeka-Dikte. Önce `docs/SPEC.md` dosyasını (özellikle 1., 3. ve 6. bölüm) ve örnek olarak
`data/kaynak/temiz_p11.jsonl` dosyasının ilk 20 satırını oku. **Okuma yasağı:** `degerlendirme/`, `reports/`.

`data/kaynak/temiz_p16.jsonl` dosyasını yaz: **150 paragraf**, kimlikler `p16-0001` … `p16-0150`.
Bu partinin türleri ve konuları: **bir projeyi, yazılımı, aracı ya da iş akışını anlatma; yapay zekâ, kodlama, okul ödevi, iş toplantısı, ürün karşılaştırma (ürün, marka, kurum ve kavram adları tekrar eder)**

Neden: Model kısa metinde kullanıcının notunu ("klod kod dersem Claude Code") uyguluyor, ama uzun konuşmada aynı terim
3–4 kez geçince ilk birkaçından sonra unutuyor. Bu parti tam bu durumu öğretecek: uzun anlatım, aynı ad tekrar tekrar.

Paragraf nasıl olmalı:
- Birinin mikrofona birkaç dakika konuştuğu şeyin **temiz, doğru yazılmış hâli**. Konuşma dili, anlatı akışı:
  "sonra", "bir de", "ondan sonra", "ama", "çünkü"; kısa ve uzun cümle karışık. Kitap dili değil, edebi değil.
  Samimiyet: en az %50'si gerçekten samimi ("kanka", "aga", "abi", "ya", "valla", "bak şimdi").
- **Uzunluk: her paragraf 100–200 kelime** (ortalama ~140).
- **Her paragrafta 1 ya da 2 terim, her biri 2–4 kez geçsin, farklı eklerle.** Aynı terimi göstermek için numaralı yuva
  kullan: `{tur#n}` ya da `{tur#n:ek}`. Aynı numara = aynı terim. Örnek:
  "Dün {urun#1:i} kurdum. {urun#1} ilk açılışta çok yavaştı, sonra {urun#1:in} ayarlarından önbelleği kapattım.
  {kisi#2} da gelip baktı. {kisi#2:e} sordum, o da {urun#1:le} hiç uğraşmamış."
  Türler: `urun`, `marka`, `kisi`, `yer`, `kurum`, `kavram`. Ekler: `i`, `e`, `de`, `den`, `in`, `le` (ek yoksa yalın).
  İlk geçiş cümlenin başında da ortasında da olabilir; tekrarlar aralara dağılsın (hepsi ardışık cümlede değil).
  İsteğe bağlı: aynı paragrafta numarasız tek seferlik bir yuva daha (`{yer}`, `{kurum:den}`) olabilir.
- Cümle, hangi terim gelirse gelsin anlamlı olmalı. `kisi` yuvası bir kişi adıdır (gerçek ünlü adları gelebilir); ona
  insan gibi davran. `urun` yazılım/uygulama/cihaz/model adıdır ("{urun:i} açtım" iyi; "{urun:i} yedim" kötü).
- Noktalama ve yazım kusursuz (de/da, ki, mi ayrı; özel adlar büyük harf). Bu metin modelin hedef çıktısı olacak.
- İçinde dolgu ("ıı", "şey", "ne bileyim"), tekrar ya da kendini düzeltme **olmasın**; onları kod ekleyecek.
- Yuvalar dışında gerçek özel ad yazma (film, kitap, oyun adı da yuvayla değil, genel sözcükle anlatılsın:
  "izlediğim savaş filmi", "geçen hafta bitirdiğim oyun").
- Açılış cümleleri birbirinden farklı olsun; aynı iskeleti tekrarlama. Kişisel veri yok.

Satır biçimi:
{"id": "p16-0001", "tur": "<kısa tür adı>", "konu": "<2-4 kelime>", "metin": "<paragraf>"}

Geçerli JSONL yaz (her satır tek JSON, metindeki tırnaklar kaçışlı). Bitince satır sayısını, ortalama/min/maks kelime
sayısını ve numaralı yuva başına ortalama geçiş sayısını yaz (küçük bir Python betiğiyle say). Başka dosyaya dokunma.
