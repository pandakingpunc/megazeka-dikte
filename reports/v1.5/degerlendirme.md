# Megazeka-Dikte v1.5 değerlendirmesi (2026-12-13)

**Veri ve eğitim**

- **Veri:** v1.4 + kirletici v1.5 (Gemini 4 Neon yazdı, Claude denetledi). Yenilikler:
  - İç içe not aileleri, uzun eşleşme önce.
  - Ek okunuşa göre ("Claude Code'a").
  - Not sinyali geri getirildi: girdide notu uygulayan örnek %22,5 → %33,2.
  - `whisper_parca`: Whisper'ın cümle ortasına koyduğu nokta ve büyük harf; örneklerin %21'i.
  - 14.652 eğitim örneği. 53 test geçiyor, sızıntı denetimi TEMİZ.
- **Eğitim:** Colab L4, 1.832 adım, 2 sa 23 dk, VRAM tepe 16.901 MiB. En iyi doğrulama kaybı 1.625. adımda 0,0141. Doğrulama kümesi değiştiği için v1.4'ün 0,0105'iyle kıyaslanamaz.
- **Adaptör:** Drive `models/v15-q35-4b-best`.

**Yeni ölçüm kümesi gercek4.** Mustafa'nın 13,3 dakikalık kaydı.

- Döküm: Whisper large-v3, GPU'da. 25 parça, 1.340 ham kelime.
- 12 parçada not var.
- 23 tanıma hatası ham metinden de altından da çıkarıldı.
- Altını Neon yazdı; Claude denetledi, Mustafa belirsiz yerleri netleştirdi.
- Eğitimde yok, yayınlanmaz.
- v1–v1.4 adaptörleri de aynı oturumda bu kümede ölçüldü.

**Ölçüm yöntemi**

- **WER:** Kelime hata oranı. Parantez içindeki kaba WER büyük harfi ve noktalamayı saymaz.
- **Not sayımı:** Bu raporda yeniden hesaplandı (`reports/v1.5/notsay.py`). İç içe notlarda kısa terimin uzun terimin içinde geçtiği yerler sayılmıyor; örneğin "Megazeka-Sayı" içindeki "Megazeka". Bu yüzden gercek2'nin paydası 25 oldu; v1.4 raporunda 31'di.
- **Eski modeller:** Yeni yöntemle yalnız v1.3 ve v1.4 yeniden sayıldı.

| Model | gercek4 WER (kaba) · not | agnogad WER (kaba) · not | gercek3 WER (kaba) · not | gercek2 WER (kaba) · not | gercek WER · not | kor2 WER | kor2 kendini düzeltme | kor1 WER |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v1 | 0,181 (0,083) · 17/21 | | | | | | | |
| v1.1 | 0,182 (0,079) · 19/21 | | | | | | | |
| v1.2 | 0,184 (0,074) · 18/21 | | | | | | | |
| v1.3 | 0,163 (**0,057**) · **20/21** | **0,146 (0,034)** · **19/19** | 0,185 (0,080) · **12/12** | **0,155** (0,118) · **24/25** | 0,158 · 26/28 | 0,138 | 0,356 | 0,071 |
| v1.4 | **0,158** (0,064) · 19/21 | 0,148 (0,039) · 18/19 | **0,168 (0,076)** · 10/12 | 0,168 (**0,103**) · 21/25 | 0,152 · **27/28** | 0,085 | 0,187 | 0,061 |
| **v1.5** | 0,234 (0,070) · **20/21** | 0,220 (0,044) · 17/19 | 0,292 (0,099) · 10/12 | 0,294 (0,159) · 18/25 | 0,155 (0,088) · **27/28** | **0,057** | **0,095** | **0,053** |

- **v1.5 test kümesi:** 600 sentetik örnek, WER 0,012. Kalan dolgu her yerde 0.
- **gercek2 uydurma:** 12 parçanın 3'ünde ("da", "mı?", "okula").

## Ne oldu

- **Sentetik ve kör kümelerde en iyi sürüm.**
  - kor2 kendini düzeltme: 0,187 → 0,095. v1.1'in 0,129'unu da geçti.
  - kor2 genel: 0,085 → 0,057.
  - kor1: 0,061 → 0,053.
- **Gerçek Whisper dökümünde açıkça geriledi.** Tam WER her gerçek kümede yükseldi:
  - gercek4: 0,158 → 0,234
  - gercek3: 0,168 → 0,292
  - gercek2: 0,168 → 0,294
  - agnogad: 0,148 → 0,220

  Kaba WER daha az kötüleşti. Bu, kaybın çoğunun noktalama ve cümle bölmeden geldiğini gösteriyor.
- **Nedeni büyük olasılıkla `whisper_parca`.** Model Whisper'ın yanlış noktalarını silmeyi öğrenmiş, ama doğru noktaları da siliyor. Cümleleri virgülle birleştirip uzun cümleler kuruyor.

  Örnek, gercek3 s002. Altın:
  > Hastayım bu aralar. Savaş Atı filmi şöyle.

  v1.5:
  > Hastayım, bu aralar savaş atı filmi şöyle bir yılı …

  Bir yan etkisi daha var: dolgu ve büyük harf kalıntıları artmış ("falan da işte Kirasına ödeyemiyor").
- **İçerik bozulmaları.**
  - "Megazeka-Dikte için" iki kez "Megazeka-Dikte'yi diktiği için" olmuş (gercek3 s001).
  - gercek2 h002'de notları hiç uygulamadı ("Mega zeka sayı" kaldı) ve bir cümleyi tekrarladı ("Ondan önceki sürümler de şu an V3'te").
- **İç içe not hedefi tutmadı.** gercek2'de "Megazeka" 0/3, "Megazeka-Sayı" 0/2. gercek4'te 20/21 ile en iyi sonuca ulaştı ama v1.3 de aynı düzeyde. Kalan tek kaçak d001'de "Megazeka-Dikte"nin ikinci geçişi; bütün sürümlerde ortak.

## Sonuç

v1.5 yayına uygun değil. Kör ve sentetik kümelerde en iyi sürüm, ama asıl kullanım olan gerçek Whisper dökümünde v1.3 ve v1.4'ün belirgin gerisinde. Gerçek dikte için hâlâ en iyi seçenek v1.4 (gercek3, gercek4) ya da v1.3 (not uygulama, agnogad). Yayın ve yeniden eğitim kararı Mustafa'nın.

## v1.6 için öneriler (uygulanmadı)

1. **`whisper_parca` düzeltilsin.** Yalnız cümle ortasındaki, dilbilgisi açısından yanlış noktalar silinsin; gerçek cümle sonları korunsun. Oranı %21'den düşürmek de denenebilir. Altında cümle uzunluğu dağılımı gercek3/gercek4 altınlarıyla karşılaştırılmalı.
2. **gercek2 h002 sınıfı vakaya örnek örnek bakılsın.** Not hiç uygulanmıyor ve çıktı tekrar ediyor; iç içe not ailesi verisinin örnekleri gözle denetlenmeli.
3. **Bir seçenek:** v1.4 verisine yalnız v1.5'in okunuşa göre ek ve iç içe not düzeltmeleri eklensin, `whisper_parca` olmadan.
