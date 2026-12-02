# Görev (Gemini 4 Neon, kritik): kirletici v1.3 — uzun metinde tekrarlı not terimi + karışım dengesi

Proje: Megazeka-Dikte. `docs/SPEC.md`, `src/kirlet.py`, `src/veri_olustur.py`, `tests/test_kirlet.py`'yi oku.
**Okuma yasağı:** `degerlendirme/`, `reports/`, `docs/PLAN-v1.1.md` (ölçüm cümleleri var).

Sorun: v1.2 kısa sentetik örnekte notu uyguluyor, ama gerçek uzun dikteye (100–200 kelime, aynı ad 2–4 kez geçiyor) notu
ilk geçişlerde uygulayıp sonrakilerde bırakıyor. Sebep veride: `doldur` aynı türde hep farklı terim seçiyor (bir paragrafta
aynı terim hiç tekrar etmiyor) ve `_terim_duyulma_uygula` yalnız ilk geçişi bozuyor. Ayrıca v1.1'in kendini düzeltme
gücü v1.2'de geriledi. `ayar["surum"] == "v1.3"` iken şunları yap (`"v1"`, `"v1.1"`, `"v1.2"` çıktıları aynı tohumla birebir
aynı kalsın):

1. **Numaralı yuva:** `{tur#n}` ve `{tur#n:ek}` sözdizimini destekle (Sol yeni `data/kaynak/temiz_p15.jsonl`,
   `temiz_p16.jsonl` partilerini bu biçimle yazıyor; aynı anda yazılıyor, sen `tests/` içinde kendi örneklerinle çalış).
   Aynı `tur#n` paragraf içinde aynı terimi alır, her geçiş kendi ekiyle (`ek_ekle`) yazılır; cümle başı büyük harf kuralı
   her geçişte ayrı uygulanır. `kullanilan_terimler` içinde terim bir kez, geçişler (`yuzeyler`) liste olarak dursun.
   Numarasız yuvalar eskisi gibi çalışır. Bu sözdizimi eski sürümlerde de bozulmadan doldurulabilmeli (eski partilerde yok).
2. **Tüm geçişlerde duyulma:** Terim duyulma seçildiğinde terimin **bütün** geçişleri bozulsun. Gerçekçi dağılım:
   ~%65 hepsi aynı duyulan biçim; ~%25 geçişlerin bir kısmı farklı duyulan biçim ("Joy", "Joe", "Joem" gibi);
   ~%10 bazı geçişler zaten doğru yazılmış kalsın (ASR bazen doğru duyar). Cümle başındaki duyulan biçim büyük harfle
   başlasın ("Mega zeka sayı", "Klod kod"). Hedefte her geçiş doğru terim + doğru ek.
3. **Not biçimleri (v1.3):** Mevcut 10 kalıba ek olarak: `"X diye çıkarsa Y"`, `"X, Z dersem Y"` (aynı terimin birden
   çok duyulan biçimi tek satırda), Mustafa'nın gerçek yazımına yakın `"X dersem Y"` satırları (tırnaksız, noktasız da olabilir).
   Uzun (≥100 kelime) paragraflarda not 3–6 satır olsun: metindeki terim(ler) + metinde geçmeyen 1–4 dikkat dağıtıcı terim
   (model yalnız metinde geçeni uygulamalı, geçmeyeni metne eklememeli). Uzun paragrafların ~%80'inde not olsun.
4. **Karışım:** v1.3'te kendini düzeltme oranı ~%46 (v1.1 düzeyi), v1.2 koruma işlemleri (yankı, soru, anlamlı işaret,
   silme sınırı) ~%15 oranında aynen kalsın. Uzun paragraflarda bir örnekte birden fazla bozma işlemi olabilir (gerçek
   dikte gibi: dolgu + 1–2 kendini düzeltme + terim duyulma birlikte).
5. **veri_olustur:** `--surum v1.3` eski partilerle birlikte p15/p16'yı da okusun. Uzun paragraflar train/val/test'e
   diğerleri gibi paragraf kimliğiyle bölünsün. `metadata.json`'a örnek başına kelime sayısı dağılımını ve
   "tekrarlı terimli örnek" sayısını ekle.

Testler: numaralı yuva (aynı terim, farklı ekler, cümle başı), tüm geçişlerde duyulma (üç dağılım dalı), dikkat dağıtıcı
notun metne sızmaması, v1/v1.1/v1.2 uyumluluğu (aynı tohumla eski çıktılar değişmiyor). Tüm testleri çalıştır.
Bitince her yeni işlemden 2 örnek (ham, hedef, sistem mesajı) ve test çıktısını yaz. `src/` ve `tests/` dışına dokunma.
