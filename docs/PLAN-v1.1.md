# v1.1 planı (Mustafa'nın kararı 2026-11-26 19:42: v1 yayınlanmaz, yarın v1.1 eğitilir)

Kaynak: `reports/v1/degerlendirme.md` hata incelemesi.

1. **Kirletici (Neon, kritik):** `src/kirlet.py` kendini düzeltme kalıplarını genişlet:
   - zincir: "iki kilo yok üç kilo hatta dur iki buçuk kilo" (2–3 adım, son karar kalır);
   - sayı zinciri: "bin beş yüz yok iki bin yok dur bin sekiz yüz" (v1 burada sayıyı bozdu, k040);
   - öbek/cümle düzeyi vazgeçme: "dışarıda yiyelim yok vazgeçtim evde makarna yapalım";
   - yeniden başlama: "teklifinizi inceledik ancak dur baştan alayım merhaba teklifiniz için...";
   - işaretler: "değil pardon", "bekle", "hayır hayır", "yanlış söyledim", cümle sınırını aşan ("... değildi. Pardon. ...").
   - tuzak: "şeyde/şeyle/şeyi" (anlamlı "şey" + ek) korunur; tümü büyük harf girdi (küçük oranda).
2. **Kör küme kor2 (Neon, ayrı oturum, üreticiyi görmeden):** 150 örnek, kendini düzeltme ağırlığı artırılmış;
   eğitimden önce dondurulup sha256 kaydedilir. kor1 kirli (hatalarına bakıldı), yalnız ikincil kıyas.
3. **Veri:** aynı 3.000 paragraf + yeni kalıplar; `src/denetle.py` + Neon testleri; paragrafların üstüne yeni kalıp oranı ~%35.
4. **Eğitim:** Colab L4, v1 ayarları; en iyi nokta v1'de ~1,15 epoch'taydı → 1,5 epoch ya da en iyi val noktasını seç.
5. **Ölçüm:** kor2 (ana), gerçek 22, kor1 (ikincil), sentetik; v1-750 ile kıyas.

Colab: MCP kendi boş defterini açar; kod/veri Drive `MyDrive/megazeka-dikte-colab/` üzerinden taşınır (yeni veri için
yine defter yükleyip Drive'dan çıkarma ya da hücreyle kopyalama, bkz. `colab/DEVAM.md`).
