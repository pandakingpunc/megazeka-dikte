# Megazeka-Dikte v1.2 değerlendirmesi (2026-11-27)

Veri: v1.1 + koruma örnekleri (yankı, gerçek soru, anlamlı yok/dur/bekle), silme sınırı, "nasıl diyeyim" dolgu.
12.400 örnek, %41 kendini düzeltme, %21 koruma. Colab L4, 1.550 adım, 2 sa 3 dk; en iyi val 1500. adım 0,0098
(v1.1: 0,0108). Adaptör Drive `models/v12-q35-4b-best`.

Ana ölçüt **gercek2**: Mustafa'nın 27 Kasım'da verdiği iki yeni dikte (12 parça, ~890 kelime; hiçbir sürümün verisi
bunlar görülmeden yazıldı; tanıma hatası iki cümle Mustafa'nın kararıyla çıkarıldı). İçerik kaybı = altındaki kelimelerin
çıktıda bulunmayan oranı (kök eşleşmesi).

| Model | gercek2 WER | gercek2 not terimi | gercek2 içerik kaybı | kor2 WER | kor2 kendini düzeltme | gercek (22, kirli) WER | gercek kayıp >%15 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Taban | 0,603 | 2/20 | 0,229 (7 parça >%15) | 0,407 | 0,669 | 0,522 | – |
| v1 (750) | **0,149** | **16/20** | 0,010 | 0,192 | 0,517 | **0,148** | 0 |
| v1.1 | 0,177 | 12/20 | 0,018 | **0,072** | **0,129** | 0,181 | 2 |
| v1.2 | 0,202 | 8/20 | 0,014 | 0,123 | 0,292 | 0,149 | 0 |

kor1 (ikincil): v1 0,112 · v1.1 0,057 · v1.2 0,059.

## Ne oldu

- **Fazla silme düzeldi:** eski gerçek kümede v1.2 0,149 (v1.1 0,181), büyük içerik kaybı 2 → 0; kor1'de içerik kaybı en düşük.
- **Kendini düzeltme v1.1'e göre geriledi** (kor2 0,129 → 0,292), ama v1'den iyi. Gerçek dikte h008'de v1 "minibüsüyle… okul
  servisiyle" ikisini de bırakıyor, v1.1 ve v1.2 doğru düzeltiyor.
- **Not uygulama gerçek dikte üzerinde düşüyor:** 20 not terimi geçişinde v1 16, v1.1 12, v1.2 8. Örnek h002: not
  "Byte 5 dersem ByT5", v1.2 "Google Byte 5 Base" ve "Megazeka sayı" bıraktı; v1 düzeltti. Sentetik ve kor2'de not terimi
  sorunsuz (kor2 notlu WER v1.2 0,028) — yani sorun gerçek, uzun ve terimi birden çok kez geçen metinlerde.
- gercek2 yalnız 12 parça; WER farkları (0,149 / 0,177 / 0,202) birkaç düzine kelime. Not terimi ve vazgeçilen kısım
  sayımları daha anlamlı.

## Sonuç

Hiçbir sürüm hepsinde önde değil. v1 gerçek metinde notları en iyi uyguluyor ama kendini düzeltmeyi kaçırıyor; v1.1
düzeltmede en iyi ama gerçek metinde siliyor; v1.2 silmeyi çözdü ama not uygulama ve düzeltme geriledi. Yayın yok.

## v1.3 önerisi

1. Not uygulamayı gerçekçi kılmak: uzun paragraflar (100–200 kelime), aynı terim 2–4 kez ve farklı eklerle, notlar
   "X dersem Y" / "X diye çıkarsa Y" biçiminde 3–6 satır; büyük harfle başlayan duyulmuş biçimler ("Mega zeka sayı").
2. Karışım dengesi: v1.1'in düzeltme oranı (~%46) + v1.2 korumaları (~%15), kayıp metriği olan bir doğrulama.
3. Daha fazla taze gerçek dikte (20–30 parça) — 12 parça karar için az.
