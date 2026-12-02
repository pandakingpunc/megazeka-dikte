# Megazeka-Dikte v1.3 değerlendirmesi (2026-11-29)

Veri: v1.2 + numaralı yuvalı uzun paragraflar (p15/p16, 300 paragraf, ~140 kelime, terim başına 2,6–2,9 geçiş; train'de
iki kat varyant), terim duyulmasının tüm geçişlere uygulanması (%65 aynı / %25 karışık / %10 kısmen doğru), yeni not
biçimleri ve çeldirici not terimleri, %46 kendini düzeltme + %15,8 koruma. 14.668 örnek (2.136 tekrarlı terimli, 3.906
tanesi 100+ kelime). Colab L4, 1.834 adım, 2 sa 50 dk, VRAM tepe 5.144 MiB; en iyi val 1.750. adım 0,0107.
Adaptör Drive `models/v13-q35-4b-best`.

Yeni ana ölçüt **gercek3**: Mustafa'nın "Savaş Atı" konuşması (Whisper, 22 parça, 916 ham / 825 altın kelime; tanıma
hatası kısımlar ham ve altından çıkarıldı). Eğitimde yok, yayınlanmaz.

Not terimi sayımı bu raporda yeniden tanımlandı: notlardaki her "X dersem Y" için altında Y'nin geçiş sayısı = payda,
çıktıda en fazla o kadar Y = pay; "kalan" = duyulan X biçiminin çıktıda kalma sayısı. v1.2 raporundaki "x/20" elle sayımdı,
sayılar doğrudan karşılaştırılmaz; aşağıdaki tabloda bütün sürümler aynı yöntemle sayıldı.

| Model | gercek3 WER (kaba) | gercek3 not terimi / kalan | gercek2 WER | gercek2 not terimi / kalan | gercek WER | kor2 WER | kor2 kendini düzeltme | kor1 WER |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Taban | – | – | 0,603 | 4/31 · 21 | 0,522 | 0,407 | 0,669 | 0,502 |
| v1 | 0,227 (0,142) | **12/12 · 0** | **0,149** | 26/31 · 1 | **0,148** | 0,192 | 0,517 | 0,112 |
| v1.1 | 0,195 (0,106) | 9/12 · 3 | 0,177 | 22/31 · 3 | 0,181 | **0,072** | **0,129** | **0,057** |
| v1.2 | 0,205 (0,089) | 10/12 · 2 | 0,202 | 18/31 · 5 | 0,149 | 0,123 | 0,292 | 0,059 |
| **v1.3** | **0,185 (0,080)** | **12/12 · 0** | 0,155 | **30/31 · 0** | 0,158 | 0,138 | 0,356 | 0,071 |

Kalan dolgu her sürümde 0. Uydurma (altında olmayan kelime içeren örnek oranı) v1.3'te gercek3 0, gercek2 0,083, kor2 0.
Çıktı/altın kelime oranı v1.3'te 1,00–1,06 (içerik atmıyor).

v1.3 test kümesi (600 sentetik örnek; v1.2 bu kümenin p15/p16 paragraflarını görmedi): v1.2 0,006, v1.3 0,010. Uzun
p15/p16 örneklerinde v1.3 daha iyi (0,0059 / 0,0092), eski paragraflarda daha kötü (0,0104 / 0,0056). İkisi de tavana yakın.

## Ne oldu

- **Hedef tuttu: uzun gerçek dikte üzerinde not uygulama düzeldi.** gercek2'de 31 not terimi geçişinin 30'u doğru, duyulan
  biçim hiç kalmadı (v1.2: 18/31, 5 kalan). gercek3'te Joey / Megazeka-Dikte / Claude Code / Savaş Atı / gine 12/12.
  gercek3 kaba WER en düşük (0,080); yani kalan farkın çoğu noktalama ve büyük harf.
- **Kendini düzeltme daha da geriledi** (kor2 kategori 0,129 → 0,292 → 0,356). Hata türü belirgin: metnin sonunda gelen
  vazgeçme komutu ("…kopya atayım diyecektim ama boş ver onu sil" → "Raporu müdüre gönderdim.") ve seçenek zinciri
  ("çay içelim yok türk kahvesi içelim ya da boş ver ıhlamur içelim" → "…ıhlamur içelim."). v1.3 ikisinde de silinecek
  kısmı bırakıyor, v1.1 doğru yapıyor. kor2'de v1.3'ün 45 kendini düzeltme örneğinin 13'ünde WER > 0,2 (v1.1: 9).
- **Kök neden veride:** eğitim verisinde vazgeçme işaretinden ("boş ver", "vazgeçtim", "bunu sil") önce silinen öbek hep
  hazır kalıp listesinden geliyor ("planı değiştirelim" 47, "detayları toplayalım" 39, "özeti hazırlayalım" 36 …) ve
  655 işaretin hiçbiri metnin sonunda değil. Model gerçek içeriği silmeyi ve sondaki "onu sil / bunu yazma" komutunu hiç
  görmedi. v1.1'de de aynı kalıplar ve hemen aynı oran vardı (596 işaret / 12.400; v1.3 655 / 14.668), yani v1.1'in neden
  daha iyi genellediği açık değil; v1.2 korumaları ve v1.3 uzun paragrafları olası etkenler (doğrulanmadı).
- gercek3'teki kalan hatalar: Whisper'ın birleştirdiği "siyahat" (notta yok, model ayıramıyor), "Joey'ya" (doğrusu
  "Joey'e"; yabancı ad sonrası ek uyumu), "İyi bakıyor değil aslında" düzeltmesinin yanlış birleştirilmesi, anlatım vurgusu
  olan "kaçıyor, kaçıyor, kaçıyor"un teke indirilmesi (altın vurguyu tutuyor).

## Sonuç

v1.3 gerçek uzun dikte için en iyi sürüm (gercek3 ve gercek2 not terimi), eski gerçek kümede v1/v1.2 düzeyinde. Ama kör
kümelerde v1.1'in gerisinde ve bunun nedeni tek bir veri boşluğu: gerçek içeriği sildiren ve metnin sonunda gelen vazgeçme
komutları. Yayın yok.

## v1.4 önerisi

1. **Gerçek içerikli vazgeçme:** silinen öbek paragrafın kendi cümlesi/yan cümlesi olsun (hazır kalıp değil); işaret metnin
   sonunda da gelsin ("…diyecektim ama boş ver onu sil", "neyse bunu yazma", "son cümleyi sil"); "X diyecektim ama"
   kalıbı.
2. **Seçenek zinciri:** "A yok B ya da boş ver C" → yalnız C; 2–3 halkalı zincirler, kısa ve uzun metinde.
3. **Vurgu tekrarı koruma:** anlatımda üçlü tekrar ("koşuyor, koşuyor, koşuyor") korunur; düz takılma tekrarı birleşir.
4. **Yabancı ad + ek:** "Joey'e", "Joey'i" gibi ünlüyle biten yabancı adlarda ek uyumu (terim havuzuna bu tür adlar).
5. Kaba WER'in ana ölçüt olarak raporlanması (gercek kümelerde noktalama farkı WER'i şişiriyor).
