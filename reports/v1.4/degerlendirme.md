# Megazeka-Dikte v1.4 değerlendirmesi (2026-12-02)

Veri: v1.3 + kirletici v1.4 (Gemini 4 Neon; denetim Claude): vazgeçilen öbek hazır kalıp değil gerçek içerikli cümle
(1.871 farklı öbek; v1.3'te en sık kalıp 47 kez), metnin sonunda gelen silme komutu ("…diyecektim ama boş ver onu sil",
"neyse bunu yazma"; 857 örnek, v1.3'te 0), seçenek zinciri ("bahçeyi, pardon odayı aslında salonu"; 1.204), vurgu tekrarı
koruma ("buldum, buldum, buldum"; 420), okunuşa göre ek alan 36 yeni yabancı ad. 14.632 örnek, kendini düzeltme %47,7,
koruma %14,5; 46 test geçiyor, sızıntı denetimi TEMİZ (agnogad eklendi). Colab L4, 1.830 adım, 2 sa 22 dk, VRAM tepe
16.302 MiB; en iyi val 1.500. adım 0,0105 (v1.3: 0,0107). Adaptör Drive `models/v14-q35-4b-best`.

Yeni ölçüm kümesi **agnogad**: Agnogad'ın (GitHub agnogad) izinle gönderdiği, bir arkadaşının 5 doğal konuşması
(Whisper large-v3, 18 parça, 1.721 kelime; tanıma hatası 18 geçiş ham ve altından çıkarıldı; altın Neon, 3 parça elle
denetlendi). Bir kayıt yayın dışı tutuldu. Eğitimde yok; ses ve metinleri yayınlanmaz.

Not terimi sayımı v1.3 raporundakiyle aynı otomatik yöntem. WER = kelime hata oranı (kaba: büyük harf ve noktalama hariç).

| Model | agnogad WER (kaba) · not | gercek3 WER (kaba) · not | gercek2 WER · not | gercek WER · not | kor2 WER | kor2 kendini düzeltme | kor1 WER |
|---|---:|---:|---:|---:|---:|---:|---:|
| v1 | **0,139** (0,037) · 14/19 | 0,227 (0,142) · 12/12 | **0,149** · 26/31 | **0,148** · 24/28 | 0,192 | 0,517 | 0,112 |
| v1.1 | 0,152 (0,046) · 17/19 | 0,195 (0,106) · 9/12 | 0,177 · 22/31 | 0,181 · 24/28 | **0,072** | **0,129** | **0,057** |
| v1.2 | 0,150 (0,036) · 14/19 | 0,205 (0,089) · 10/12 | 0,202 · 18/31 | 0,149 · 24/28 | 0,123 | 0,292 | 0,059 |
| v1.3 | 0,146 (**0,034**) · **19/19** | 0,185 (0,080) · **12/12** | 0,155 · **30/31** | 0,158 · 26/28 | 0,138 | 0,356 | 0,071 |
| **v1.4** | 0,148 (0,039) · 18/19 | **0,168 (0,076)** · 10/12 | 0,168 · 26/31 | 0,152 · **27/28** | 0,085 | 0,187 | 0,061 |

v1.4 test kümesi (600 sentetik, yeni işlemler dahil): v1.3 0,043, v1.4 0,011. Kalan dolgu her yerde 0; v1.4 çıktı/altın
kelime oranı 1,00–1,09.

## Ne oldu

- **Hedef büyük ölçüde tuttu:** kör kümelerde kendini düzeltme geri geldi. kor2 kategori 0,356 → 0,187 (v1.1 0,129),
  kor2 genel 0,138 → 0,085 (v1.1 0,072), kor1 0,071 → 0,061 (v1.1 0,057). kor1 kısa komut 0,053 (en iyi), kor2 uzun
  karışık 0,046 (en iyi).
- **gercek3 (Savaş Atı) en iyi:** WER 0,168, kaba 0,076, uydurma 0.
- **Not terimi biraz geriledi** (v1.3'ün kazancının bir kısmı gitti): gercek2 30 → 26/31, gercek3 12 → 10/12; gercek
  (eski) 27/28 en iyi. Kaçanlar: iç içe notlar (h002: "mega zeka dersem Megazeka" + "mega zeka sayı dersem Megazeka-Sayı"
  → "Megazeka sayı" kalıyor; h005 "Megazeka-Denklem" yalnız ilk geçişte), gercek3 s021'de "Joe" → "Joey" uygulanmadı.
  h002'de bir "Megazeka" yerine "Bunlar" yazdı (içerik değişikliği).
- **agnogad ayırt etmiyor:** bütün sürümler 0,139–0,152 (kaba 0,034–0,046). Whisper large-v3 dolguyu zaten büyük ölçüde
  atıyor; kalan fark noktalama. Not terimi farkı daha anlamlı (v1.3 19/19, v1.4 18/19, v1/v1.2 14/19).
- kor1 anlamlı dolgu 0,169 (v1.3 0,118) ve dolgu/tekrar 0,090 hafif kötü; küçük kategoriler (10–25 örnek).

## Sonuç

v1.4 şimdiye kadarki en dengeli sürüm: kör kümelerde v1.1'e yakın, gerçek uzun diktede (gercek3) en iyi, not uygulamada
v1.2'den belirgin iyi ama v1.3'ün gerisinde. Hiçbir kümede ciddi düşüş yok. Yayın kararı Mustafa'nın.

## v1.5 için açık noktalar

1. **İç içe/önek paylaşan notlar:** "X dersem A" ve "X Y dersem A-B" birlikte; uzun eşleşme önce uygulanmalı.
2. **Not terimi sinyalini korumak:** v1.4'te not uygulayan uzun örneklerin oranı v1.3 ile aynı tutulmalı (yeni işlemler
   bu sinyali sulandırmış olabilir; doğrulanmadı).
3. kor2 kendini düzeltmede v1.1 ile kalan fark (0,187 / 0,129): örnek örnek bakılmalı.
