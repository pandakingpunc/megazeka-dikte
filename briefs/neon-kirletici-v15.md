# Görev (Gemini 4 Neon, kritik): kirletici v1.5: iç içe notlar, okunuşa göre ek, not sinyali, Whisper biçimli girdi

Proje: Megazeka-Dikte. `docs/SPEC.md`, `src/kirlet.py`, `src/veri_olustur.py`, `src/ortak.py`, `tests/test_kirlet.py`,
`data/kaynak/terimler.jsonl` ve `data/v1.4/metadata.json`'u oku.
**Okuma yasağı:** `degerlendirme/`, `reports/` (yalnız sonda kendi raporunu yazacaksın), `docs/PLAN-v1.1.md`, `briefs/neon-*-altin.md` (ölçüm cümleleri var).

## Sorun (v1.4 ölçümü, gerçek dikte)

1. **İç içe/önek paylaşan notlar uygulanmıyor.** Kullanıcı notunda hem "mega zeka dersem Megazeka" hem "mega zeka sayı
   dersem Megazeka-Sayı" varken model "mega zeka sayı"yı "Megazeka sayı" yapıyor (kısa not önce uygulanıyor). Benzer:
   bir terim uzun metinde yalnız ilk geçişte düzeltiliyor, sonraki geçişler kalıyor.
2. **Ek yazıma göre seçiliyor.** Uygulama motorunda "klod koda" → "Claude Code'e" çıktı (doğrusu "Claude Code'a",
   çünkü okunuş "kod"). Yazımı ünlüyle bitip okunuşu ünsüzle biten (ya da tersi) terimlerde ek okunuşa uymalı.
3. **Not sinyali sulandı.** v1.3 → v1.4'te yeni işlemler eklenince gerçek dikte kümelerinde not terimi uygulama
   30 → 26/31'e düştü. v1.4 verisinde notu gerçekten uygulanan (girdide duyulan biçimi olan) uzun örneklerin oranı
   v1.3'e göre azalmış olabilir; ölç ve geri getir.
4. **Gerçek kullanım Whisper large-v3 çıktısı.** Masaüstü uygulaması Whisper kullanıyor. Whisper uzun konuşmayı kısa
   parçalara bölüyor ve parçaları birleştirince cümle ortasında nokta + büyük harf oluşuyor; yabancı terimleri İngilizce
   harflerle yanlış yazıyor. Uydurma gerçek örnek kalıpları (gerçek kümeden alınmadı, aynı tür):
   - "Benim test verisini aldığım. Kişi söyledi bu arada." → "Benim test verisini aldığım kişi söyledi bu arada."
   - "Yani. Bizim model. İyi bence." → "Bizim model iyi bence."
   - "Mesela Notiın 3. Pardon. Notiın 3 değil Notiın 4." (not: "Notiın dersem Notion") → "Mesela Notion 4."
   - "Jemini'ye soruyor", "Fıgma'da açtım" (not: "Jemini dersem Gemini")
   Yani duyulan biçim İngilizce harflerle yazılmış yanlış bir kelime de olabilir.

## Yapılacaklar (`ayar["surum"] == "v1.5"`; `"v1"`…`"v1.4"` çıktıları aynı tohumla birebir aynı kalsın)

1. **Terim aileleri (iç içe notlar).** `data/kaynak/terimler.jsonl`'a önek paylaşan aileler ekle (en az 20 aile,
   her ailede 2–3 terim), ör.: Notion / Notion AI ("noşın", "noşın ey ay"); Figma / Figma Slides; Gemini / Gemini 4 Neon;
   Qwen / Qwen 3.5 4B; Google / Google Drive; Apple / Apple Watch; Türk Telekom / Türk Telekom Arena;
   kişi adı + soyadı ("Selin" / "Selin Aydın") gibi. Ortak alan `aile` ekle. Mevcut terimlerin satırlarını değiştirme
   (yalnız eksikse `aile` alanı eklenebilir); yeni terimler `terim_havuzu` eğitim/test bölünmesine diğerleri gibi
   girsin, **aileler bölünmede bütün kalsın** (bir ailenin hepsi ya eğitimde ya testte).
2. **İç içe not örnekleri.** v1.5'te notlu örneklerin ~%15'inde nota aynı aileden 2–3 terim girsin; metinde hem kısa
   hem uzun terimin duyulan biçimi geçsin (bazen yalnız biri). Hedefte **en uzun eşleşme önce** uygulanır:
   "noşın ey ay" → "Notion AI", tek başına "noşın" → "Notion". Not satırlarının sırası karışık olsun
   (kısa not bazen önce yazılsın). Aynı terim metinde 2–4 kez geçsin; **her geçiş** düzeltilsin (farklı eklerle).
3. **Okunuşa göre ek.** `ek_ekle`/`ek_olustur` okunuşa göre çalışıyor; v1.5'te notla düzeltilen terimlerde ekli
   geçişleri artır ve özellikle yazım-okunuş sonu farklı terimleri (Claude Code "kod", Google "gugıl", Apple "epıl",
   Chrome "krom", Adobe "ıdobi", Steam "stim", Joey "coy", Renault "reno", YouTube "yutub", Notion "noşın") ekle
   (eksikse terimler dosyasına). Bu terimler notlu örneklerde en az %40 ekli geçsin (yönelme, belirtme, bulunma,
   ayrılma, iyelik/tamlayan, "-la"). Duyulan biçim ekini Türkçe okunuşla alır ("klod koda"); hedef "Claude Code'a". Test: her yeni terim için 6 ekin hedef yazımı okunuşa uygun.
4. **Not sinyalini geri getir.** v1.3 ve v1.4 verilerinde (`data/v1.3`, `data/v1.4` train) "notu olan ve en az bir
   notu girdide gerçekten uygulanan" örneklerin oranını, uzun (≥100 kelime) örneklerde ayrıca, ölç ve raporla.
   v1.5'te her iki oran v1.3'teki değerin altına düşmesin (gerekirse uzun paragraf partilerinin not olasılığını
   artır). Notu olan ama hiç uygulanmayan (yalnız çeldirici) örnekler de sürsün (uydurmama sinyali).
5. **Whisper parça gürültüsü (yeni ASR işlemi `whisper_parca`).** Örneklerin ~%20'sinde (uzun örneklerde daha sık)
   metni 2–8 kelimelik parçalara böl; parça sınırlarının bir kısmına cümle ortası olsa bile nokta koy ve sonraki parçayı
   büyük harfle başlat; arada tek kelimelik dolgu parçaları ("Yani.", "Neyse.", "İşte.", "Şey.", "Öyle.") ekle.
   Hedef temiz metin (cümle sınırı gerçek yerde). Gerçek cümle sonlarını bozma; soru işaretlerini koru.
6. **İngilizce yazımlı duyulan biçimler.** Uygun terimlere Whisper'ın yazacağı İngilizce yazımlı duyulan biçimler ekle
   (ör. "Jemini", "Notiın", "Kuen"; kendin üret), yalnız yeni `duyulan_whisper` alanında (eski
   `duyulan` listelerini değiştirme ki v1–v1.4 çıktıları değişmesin); v1.5 duyulma işleminde ~%40 bu alandan seç.
   **Sızıntı yasağı:** Megazeka ailesi (Megazeka-Sayı, Megazeka-Dikte…), Claude ailesi (Claude, Claude Opus;
   mevcut Claude Code satırı kalır), Grok, Gemma, Riemann ve Cloud'un İngilizce yazımları gibi biçimleri ekleme; bazı gerçek
   ölçüm kümeleri bunları içeriyor, notla genellemeyi ölçmek için eğitimde görülmemeleri gerekiyor.
7. **Karışım (v1.5):** v1.4'ün kendini düzeltme (~%48) ve koruma (~%15) oranları ve türleri aynen kalsın; yukarıdaki
   işlemler bunların üstüne gelir. Toplam ~15.000 eğitim örneği; val/test 600/600 (v1.4 gibi).
8. **veri_olustur:** `--surum v1.5` v1.4 ile aynı partileri okusun, `data/v1.5/` yazsın; `metadata.json`'a v1.4'teki
   sayımlara ek: iç içe not örnek sayısı, ekli not uygulama sayısı, whisper_parca sayısı, 4. maddedeki oranlar
   (v1.3/v1.4/v1.5 yan yana). `src/denetle.py` ile sızıntı denetimi çalıştır (temiz çıkmalı).
9. **Ayar:** `configs/v14-q35-4b.json`'dan `configs/v15-q35-4b.json` üret (veri yolu v1.5, çıktı adları v15; diğer
   hiperparametreler aynı).

Testler: iç içe notta en uzun eşleşme ve her geçişin düzeltilmesi; okunuşa göre ekler (yukarıdaki terimler);
whisper_parca hedefi temiz referansa eşit; duyulan_whisper biçimlerinin hedefte kalmaması; aile bölünmesinin
bütünlüğü; v1/v1.1/v1.2/v1.3/v1.4 uyumluluğu (aynı tohumla eski çıktılar değişmiyor). Tüm testleri çalıştır.

Bitince: her yeni işlemden 3 örnek (sistem notu, ham, hedef), 4. maddedeki oran tablosu, metadata özeti ve test
çıktısını `reports/ajan/neon-kirletici-v15.md`'ye yaz. Yerel git commit at (push yok). `src/`, `tests/`,
`data/kaynak/terimler.jsonl`, `data/v1.5/`, `configs/v15-q35-4b.json` ve o rapor dosyası dışına dokunma.
