# Görev (Gemini 4 Neon, kritik): kirletici v1.6 — noktalama gerilemesini gider, iç içe not ve ek dengesini düzelt

Proje: Megazeka-Dikte.
Oku: `docs/SPEC.md`, `src/kirlet.py`, `src/veri_olustur.py`, `src/ortak.py`, `tests/test_kirlet.py`, `data/kaynak/terimler.jsonl`, `data/v1.4/metadata.json`, `data/v1.5/metadata.json`, `configs/v15-q35-4b.json`.

**Okuma yasağı:** `degerlendirme/`, `reports/` (yalnız sonda kendi raporunu `reports/ajan/neon-kirletici-v16.md` olarak yazacaksın), `docs/PLAN-v1.1.md`, `briefs/neon-*-altin.md` dosyalarını KESİNLİKLE okuma.

## v1.5'te Tespit Edilen Kök Nedenler

v1.5 sentetik ve kör test kümelerinde (özellikle kendini düzeltme ve genel WER'de) şimdiye kadarki en iyi sonucu verdi, ancak gerçek Whisper ve dikte dökümlerinde belirgin biçimde geriledi. Veri denetiminde 4 somut kök neden tespit edildi:

1. **`whisper_parca` cümle sonu noktasını aşırı bozdu (ana neden):**
   - v1.5'te `whisper_parca` eğitim örneklerinin %20,8'inde (uzun örneklerin %31,5'inde) uygulandı ve metni her 2–8 kelimede bir `%68` olasılıkla `. Büyük` diye kesti; üstelik gerçek virgülleri (`,`) de `. Büyük` yaptı.
   - Bunun sonucunda `whisper_parca` uygulanan örneklerde `ham[.?!] / hedef[.?!]` oranı **2,91** oldu (tüm eğitim kümesinde **1,39**; oysa v1.4'te **0,90** idi). Tüm eğitim kümesindeki `. Büyük` sınırlarının **%29,3'ü** sahte çıktı (v1.4'te **%2,1**, gerçek Whisper dökümlerinde **%2–3**).
   - Ayrıca `whisper_parca` aktifken `noktalama_silme`, `yanlis_noktalama` ve `buyuk_harf_kucultme` kapatıldığı için model noktasız uzun metne nokta koyma alıştırmasını da kaybetti.
   - Sonuç: doğal kısa konuşma cümlelerinde (4–6 kelimelik gerçek cümleler) model gerçek noktaları silip cümleleri virgülle birleştirmeye başladı.

2. **İç içe not örneklerinde (`ic_ice_not`) 3 yapısal boşluk:**
   - **Duyulan önek çakışması eksik:** v1.5'teki iç içe not örneklerinin neredeyse yarısında (%48) uzun terimin duyulan biçimi kısa terimin duyulan biçimiyle **başlamıyordu** (ör. kısa terim başka bir yazımla, uzun terim bambaşka bir yazımla duyuluyordu). Böylece model gerçek önek çakışmasında "en uzun eşleşme önce" kuralını yeterince zorlanmadan geçti.
   - **Tireli bileşik ve çok-kelime-duyulup-birleşen aileler yok:** 32 terim ailesinde hiç `X` / `X-Y` (tireli) ve kısa terimi iki kelime duyulup tek kelime yazılan (`"yıldız harita"` → `YıldızHarita` ve `"yıldız harita üç de"` → `YıldızHarita-3D` gibi) aile bulunmuyordu.
   - **Kalıp cümle yığılması + hep ekli geçiş:** v1.5'te iç içe not örneklerinin **%89,5'inin** sonuna sadece 5–6 sabit şablondan oluşan ek cümleler eklendi ve bu şablonların tamamı hem kısa hem uzun terime her zaman ek taktı (yalın geçiş neredeyse yoktu). Aynı kalıp cümlelerin 1.300+ kez tekrarlanması gerçek metinlerde tekrar eğilimi ve zayıf genelleme üretti.

3. **Odak terimlerde ek oranı aşırıya kaçtı (%90–100):**
   - v1.5'te yalın geçen odak terimlere `%78` olasılıkla çift ekli tamamlayıcı cümle eklendiği için odak terimlerin notlu geçişlerinde ekli oran %90–100'e çıktı. Model yalın geçen not terimlerine de gereksiz ek takma eğilimi gösterebiliyor.

4. **Tek kelimelik dolgu cümleleri (`Öyle.`, `Yani.`, `Neyse.`, `İşte.`, `Şey.`):**
   - Gerçek Whisper/dikte dökümlerinde sık görülüyor ama v1.5'te yalnızca aşırı nokta ekleyen `whisper_parca` içinde üretildiği için yanlış nokta silme alışkanlığına bağlandı. Bunu gerçek cümle sınırlarına hiç dokunmadan ayrı ve temiz bir işlem olarak tutmak gerekiyor.

## Yapılacaklar (`ayar["surum"] == "v1.6"`; `"v1"`…`"v1.5"` çıktıları aynı tohumla birebir aynı kalsın)

1. **`whisper_parca` kırpma işlemini v1.6'da kaldır; yerine temiz `tek_kelime_dolgu_cumlesi` ekle:**
   - `v1.6`'da `_asr_whisper_parca` **hiç çağrılmasın** (2–8 kelimelik rastgele nokta kesme yok, virgülü noktaya çevirme yok).
   - Standart ASR biçim hattı (`kesme_atma_v15`, `de_da_bitistirme`, `ki_bitistirme`, `mi_bitistirme`, `sapka_dusmesi`, `asr_ses_hatasi`, `yanlis_noktalama`, `noktalama_silme`, `buyuk_harf_kucultme`) tüm kirletilen örneklerde v1.4'teki gibi aktif kalsın.
   - Yeni ve temiz işlem: **`tek_kelime_dolgu_cumlesi`** (örneklerin ~%10'unda, uzun örneklerde ~%14'ünde; `temiz_ornek` veya `buyuk_harf` değilse). Yalnızca gerçek cümle sınırlarına (metnin başına veya mevcut `.` / `?` / `!` sonrasına) 1 veya 2 kez bağımsız tek kelimelik dolgu cümlesi (`"Öyle."`, `"Yani."`, `"Neyse."`, `"İşte."`, `"Şey."`) ekler. **Hiçbir gerçek cümlenin ortasına nokta koymaz, hiçbir virgülü noktaya çevirmez, soru işaretlerini bozmaz.** Hedef metin temiz referans olarak kalır.
   - **Zorunlu sayısal denge ölçütü (`data/v1.6/train.jsonl`):**
     - Tüm eğitim kümesinde `ham[.?!] / hedef[.?!]` oranı **`0,85` – `1,05`** aralığında olmalı (v1.4: `0,90`; v1.5: `1,39` idi).
     - Tüm eğitim kümesinde sahte cümle ortası `. Büyük` oranı (hamdaki `w1. W2` çiftlerinden hedefte noktasız geçenlerin tüm `w1. W2` çiftlerine oranı) **`%1,5` – `%4,5`** aralığında olmalı (v1.4: `%2,1`; v1.5: `%29,3` idi).

2. **Tireli / bileşik sentetik terim aileleri ekle (`data/kaynak/terimler.jsonl`):**
   - Mevcut 408 satırın hiçbir alanına dokunma; dosyanın sonuna **10 yeni özgün sentetik aile** (her ailede 2–3 üye, toplam ~25–30 yeni terim) ekle.
   - Bu yeni ailelerin en az **8'i tireli bileşik biçimde** olsun ve kısa terimi konuşmada 2 kelime duyulup hedefte tek kelime/bileşik yazılan, uzun terimi aynı 2-kelime öneki paylaşıp hedefte tireyle devam eden gerçekçi kurgu adlar olsun. Örnek kurgu kalıplar (tamamen özgün Türkçe/teknoloji ürün adları):
     - `YıldızHarita` (`yıldız harita`) / `YıldızHarita-3D` (`yıldız harita üç de`) / `YıldızHarita-Rota` (`yıldız harita rota`)
     - `KaraKutu` (`kara kutu`) / `KaraKutu-Mini` (`kara kutu mini`) / `KaraKutu-Pro` (`kara kutu pro`)
     - `AkıllıNot` (`akıllı not`) / `AkıllıNot-Ses` (`akıllı not ses`) / `AkıllıNot-Özet` (`akıllı not özet`)
     - `SüperNova` (`süper nova`) / `SüperNova-Pro` (`süper nova pro`)
     - `BulutDefter` (`bulut defter`) / `BulutDefter-Ses` (`bulut defter ses`)
     - `MaviPusula` (`mavi pusula`) / `MaviPusula-Harita` (`mavi pusula harita`)
     - `VeriKüpü` (`veri küpü`) / `VeriKüpü-Lite` (`veri küpü layt`)
     - `HızlıTarif` (`hızlı tarif`) / `HızlıTarif-Kısa` (`hızlı tarif kısa`)
     - `KısaÖzet` (`kısa özet`) / `KısaÖzet-Belge` (`kısa özet belge`)
     - `DenizFeneri` (`deniz feneri`) / `DenizFeneri-Canlı` (`deniz feneri canlı`)
   - Her yeni terimde `terim`, `tur`, `okunus`, `duyulan`, `duyulan_whisper`, `aile` alanları eksiksiz olsun; `ek_olustur` ile 6 ekin (`i, e, de, den, in, le`) hepsi okunuşa uygun doğrulanmış olsun.
   - **Sızıntı yasağı (kesin):** `Megazeka` ailesi, `Claude` ailesi (mevcut `Claude Code` satırı kalır), `Grok`, `Gemma`, `Riemann`, `ByT5`, `Antigravity`, `Gmail`, `Savaş Atı` veya bunların türev/İngilizce yazımlarını kesinlikle ekleme.
   - Aile bölünmesi (`terim_havuzu_bol_v15`) `v1.6`'da da kullanılsın; yeni ailelerin de tamamı bölünmede bütün kalsın (yaklaşık %20'si yalnız test havuzunda, tireli ailelerden en az 2'si test havuzunda, kalanı eğitim havuzunda).

3. **İç içe not (`ic_ice_not`) mekanizmasını v1.6'da kökten iyileştir:**
   - **Duyulan önek çakışmasını garanti et (≥%85):** İç içe not örneğinde hem kısa (`A`) hem uzun (`A B` veya `A-B`) terim seçildiğinde, ikisi için duyulan biçimleri rastgele bağımsız seçme! Önce kısa terimin duyulan biçimini seç (ör. `d_kisa = "noşın"` veya `"yıldız harita"`), sonra uzun terimin `duyulan`/`duyulan_whisper` listesinden **`d_kisa + " "` ile başlayan** bir biçim seç (yoksa uzun terimin mevcut bir duyulanından kalan eki alıp `f"{d_kisa} {kalan}"` olarak türet; not satırında da uzun terimin duyulanı bu önekli biçimle tutarlı gösterilsin).
   - **Kalıp cümle ekleme oranını sertçe düşür (%89,5 → ≤%40):**
     - `ic_ice_not` seçiminde zaten **≥2 eşleşen yuvası olan** (özellikle `p15`, `p16` ve çok yuvalı) paragraflara yüksek öncelik ver; tek yuvalı kısa paragraflarda `ic_ice_not` açma olasılığını düşür (ör. ≥2 yuvalı paragrafta ~%34, 1 yuvalı paragrafta ~%8).
     - Tamamlayıcı cümle gerektiğinde **en çok 1 cümle** ekle (asla arka arkaya 2 kalıp cümle ekleme) ve şablon havuzunu en az **20 farklı doğal konuşma kalıbına** çıkar.
   - **Yalın + ekli geçiş dengesi (~%40 yalın, ~%60 ekli):**
     - Hem tamamlayıcı şablonlarda hem yuva atamalarında kısa ve uzun terimlerin **yalın (eksiz)** ve **ekli** geçişlerini birlikte öğret (ör. `"Yıldız harita üç de de şu an yayında"` → `"YıldızHarita-3D de şu an yayında"` ve `"Yıldız haritanın yeni sürümü"` → `"YıldızHarita'nın yeni sürümü"`).
   - **Not vs ham büyük/küçük harf çeşitliliği:**
     - Sistem notu küçük harfle (`- yıldız harita dersem YıldızHarita.\n- yıldız harita üç de dersem YıldızHarita-3D.`) yazılmışken ham metinde terimin cümle başında veya ASR kaynaklı Baş Harfi Büyük (`Yıldız harita`, `Yıldız Harita üç de`) geçmesini; tersi durumda da notta büyük, hamda küçük geçmesini doğal biçimde kapsa. Not satırlarının sırası karışık olsun (kısa not en az %50 olasılıkla uzun nottan önce gelsin).

4. **Odak terim ek oranını sağlıklı dengeye çek (%50 – %70):**
   - `v1.6`'da `_doldur_v16` içinde yalın geçen odak terimlere zorla çift ekli şablon cümlesi ekleme olasılığını `0.78`'den **`0.30`**'a indir ve tek-cümlelik çeşitlendirilmiş şablonlar kullan (en az 15 farklı şablon; yarısında 1 yalın + 1 ekli geçiş olsun).
   - Böylece yazım-okunuş sonu farklı 10 odak terimin notlu geçişlerinde ekli oran **%45–%75** bandında kalsın (hem okunuşa göre ek güçlü öğretilir hem yalın geçişler bozulmaz).

5. **v1.5'in tüm kazançlarını koru:**
   - Kendini düzeltme (~%48: `sonda_silme_komutu`, `secenek_zinciri`, `obek_vazgecme`, `duzeltme_zincir`, `sayi_duzeltme`, `cumle_arasi_duzeltme`) ve koruma (~%15: `yanki_koruma`, `soru_koruma`, `anlamli_isaret`, `vurgu_tekrari`) aynen korunsun.
   - Not sinyali güçlü kalsın: `train.jsonl` içinde notu olan ve ≥1 notu uygulanan örnek oranı **≥%30** (genel) ve uzun (≥100 kelime) örneklerde **≥%58** olsun; yalnız çeldirici not oranı da **≥%28** kalsın (uydurmama sinyali).
   - `duyulan_whisper` oranı ~%40 korunsun.
   - Toplam ~14.600–15.000 eğitim örneği, 600 val, 600 test (`p15`/`p16` eğitimde 2x çarpanı korunsun).

6. **`src/veri_olustur.py` ve `configs/v16-q35-4b.json`:**
   - `veri_olustur.py --surum v1.6` desteği: `terim_havuzu_bol_v15`, `cumle_havuzu`, `p15`/`p16` 2x çarpanı, `data/v1.6/` çıktısı.
   - `data/v1.6/metadata.json` içine v1.5 sayaçlarına ek olarak şunları yaz:
     - `tek_kelime_dolgu_cumlesi` sayısı
     - `ic_ice_not_onek_eslesen` sayısı ve oranı
     - `ic_ice_not_ek_cumle_orani` (tamamlayıcı cümle eklenen `ic_ice_not` oranı)
     - `noktalama_dengesi`: `ham_son_noktalama`, `hedef_son_noktalama`, `ham_hedef_nokta_orani`, `gercek_nokta_cifti`, `sahte_orta_nokta_cifti`, `sahte_orta_nokta_orani`
     - `not_sinyali_karsilastirma`: v1.3, v1.4, v1.5 ve v1.6 yan yana.
   - `configs/v15-q35-4b.json`'dan `configs/v16-q35-4b.json` üret (veri yolları `data/v1.6/...`, hiperparametreler aynı: `max_seq_length: 1280`, `epochs: 2`, `batch_size: 8`, `gradient_accumulation: 2`, `lr: 0.0002`, `rank: 16`, `alpha: 32`, `eval_steps: 125`, `save_steps: 125`, `seed: 42`).

7. **Testler (`tests/test_kirlet.py`):**
   - `TestKirleticiV16` sınıfını ekle ve şunları test et:
     - v1.6'da `whisper_parca` hiç üretilmez; `tek_kelime_dolgu_cumlesi` yalnızca gerçek cümle sınırlarına eklenir, virgülleri noktaya çevirmez, soru işaretlerini ve hedef referansı korur.
     - İç içe not örneklerinde duyulan önek eşleşmesi ≥%85, tireli bileşik ailelerin en uzun eşleşme + yalın/ekli + büyük/küçük harf çeşitliliği doğrulanır.
     - Yeni 10 ailenin tüm üyelerinde 6 ekin okunuşa uygunluğu + sızıntı yasağı kontrolü + aile bölünmesi bütünlüğü.
     - `v1`–`v1.5` geriye dönük uyumluluk (aynı tohum ve havuzla `v1.4` ve `v1.5` çıktıları değişmez).
     - `veri_olustur.olustur(surum="v1.6", ...)` metadata alanları ve `noktalama_dengesi` sınırları.
   - Tüm testleri çalıştır (`py -3 -X utf8 -m unittest discover -s tests -v`), ardından `py -3 -X utf8 src/veri_olustur.py --surum v1.6` ve `py -3 -X utf8 src/denetle.py v1.6` çalıştır.

## Bitiş Çıktısı

`reports/ajan/neon-kirletici-v16.md` dosyasına şunları yaz:
- Yapılan değişikliklerin özeti
- Noktalama dengesi karşılaştırması (v1.4 vs v1.5 vs v1.6: `ham/hedef [.?!]` oranı ve sahte `. Büyük` oranı)
- İç içe not önek eşleşme oranı, ek cümle eklenme oranı ve yalın/ekli dağılımı
- 10 odak terimde ekli oran tablosu
- Not sinyali karşılaştırma tablosu (v1.3 / v1.4 / v1.5 / v1.6)
- Yeni işlemlerden (tireli iç içe not, tek kelimelik dolgu cümlesi, okunuşa göre ek) 3'er gerçek `train.jsonl` örneği (sistem notu, ham, hedef)
- `denetle.py v1.6` ve `unittest` çıktıları.

**Kısıt:** `src/kirlet.py`, `src/veri_olustur.py`, `tests/test_kirlet.py`, `data/kaynak/terimler.jsonl`, `data/v1.6/`, `configs/v16-q35-4b.json` ve `reports/ajan/neon-kirletici-v16.md` dışındaki dosyalara dokunma; `git commit` veya `git push` atma (denetim ve commit ana oturumda yapılacak).
