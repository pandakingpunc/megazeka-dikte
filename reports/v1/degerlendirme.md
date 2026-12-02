# Megazeka-Dikte v1 değerlendirmesi (2026-11-26)

Eğitim: Qwen3.5-4B QLoRA r16/α32, 10.400 örnek, 2 epoch, 1.300 adım, Colab L4 bf16, ~59 dk (500. adımda
durdurulup ertesi gün `--resume` ile sürdü). VRAM tepe 4,8 GB. Doğrulama kaybı: 250 → 0,0137, 500 → 0,0098,
**750 → 0,0090 (en iyi)**, 1000 → 0,0103, 1250 → 0,0092, 1300 → 0,0091. Son eğitim kaybı 0,0008: ikinci epoch'ta ezber
belirtisi, ama doğrulama kaybı fazla bozulmadı. Adaptörler Drive `MyDrive/megazeka-dikte-colab/models/`:
`v1-q35-4b` (1300) ve `v1-q35-4b-best` (750).

Ölçüm `src/tahmin.py` (greedy, `enable_thinking=False`, sistem mesajı = SABIT_YONERGE + kümedeki not) ve `src/olc.py`.
WER "tam" büyük harf ve noktalamayı da sayar, "kaba" saymaz. "Hiç dokunma" satırı ham girdinin aynen çıktı sayıldığı alt sınırdır.

## Kör küme (kor1, 150, Neon ayrı oturumda üreticiyi görmeden yazdı)

| Model | WER tam | WER kaba | Birebir | Kalan dolgu | Uydurma içeren çıktı |
|---|---:|---:|---:|---:|---:|
| Hiç dokunma | 0,626 | 0,318 | %6,7 | 0,85 | %0 |
| Qwen3.5-4B taban | 0,502 | 0,435 | %12,7 | 0,05 | **%58,0** |
| v1 son (1300) | 0,117 | 0,071 | %48,7 | 0 | %3,3 |
| **v1 en iyi (750)** | **0,112** | **0,060** | %46,7 | 0 | **%1,3** |

Kategori WER (taban → v1 750): dolgu_tekrar 0,323 → 0,095 · kendini_duzeltme 0,706 → 0,283 · notlu_terim 0,346 → 0,050 ·
notsuz_terim 0,355 → 0,058 · celdirici_not 0,238 → 0,040 · anlamlı_dolgu 0,399 → 0,177 · temiz 0,163 → 0,0 (10/10 dokunulmadı) ·
uzun_karisik 0,903 → 0,066 · kisa_komut 0,963 → 0,173.

## Gerçek küme (Mustafa'nın 22 dikte parçası, yerel, yayınlanmaz)

| Model | WER tam | WER kaba | Uydurma |
|---|---:|---:|---:|
| Hiç dokunma | 0,279 | 0,196 | %0 |
| Taban | 0,522 | 0,463 | %54,5 |
| v1 son | 0,171 | 0,113 | %9,1 |
| **v1 en iyi (750)** | **0,148** | **0,096** | %9,1 |

Taban model hiç dokunmamaktan kötü: metni yeniden yazıyor, bilgi ekliyor. v1 hatayı yarıya indiriyor.

## Sentetik test (600, dağılım içi; v1 son)

WER 0,008, birebir %76,5, kalan dolgu 0. **Not okuma:** notta olan yanlış duyulmuş terim eğitimde görülen terimlerde
53/56, **eğitimde hiç görülmeyen terimlerde 53/57** düzeltildi: model terimi ezberlemiyor, notu okuyor. Not yokken
doğru terimi uydurma 1/58 ve 1/61. Çeldirici not terimi çıktıya 3/588 kez girdi.

## Hatalar (v1 750, elle okundu)

1. **Kendini düzeltme dar.** Eğitimdeki kalıp "Y + işaret + X, aynı türden tek öbek". Kör kümedeki şu biçimleri kaçırıyor:
   - cümle düzeyinde vazgeçme: "dışarıda yiyelim yok vazgeçtim evde makarna yapalım" → ilk öneri kalıyor (k031);
   - zincir: "iki kilo yok üç kilo hatta dur iki buçuk kilo" (k030);
   - "dur baştan alayım" ile yeniden başlama (k045);
   - "değil pardon", "bekle" işaretleri (k047, k042);
   - **anlam bozan hata:** "bin beş yüz yok iki bin yok dur bin sekiz yüz" → "bin beş yüz yok, iki bin sekiz yüz" (k040).
2. **Cümleler arası düzeltme:** "Beyaz delik makalesinde değildi. Pardon. Şeyde kullanmıştık." tutuluyor (g019);
   "şeyde kullandım" → "de kullandım" (g020) anlam kaybı.
3. **Tümü büyük harf** klavye parçası düzeltilmiyor (g015); klavye yazım hataları (g005) kapsam dışı, düzeltilmiyor.
4. Gerçek uzun metinlerde temkinli: "Mesela" gibi dolguların bir kısmı kalıyor (m001), ama notlar (Qwen 3.5 4B,
   Claude Code, Google Colab) doğru uygulanıyor.

## Sonraki adım önerisi (v1.1)

- Kirleticiye yeni kendini düzeltme kalıpları: cümle/öbek düzeyinde vazgeçme ("yok vazgeçtim", "dur baştan alayım"),
  2–3 adımlı zincir, "değil pardon", "bekle", "hayır hayır", sayı zinciri; cümle sınırını aşan düzeltme.
- "şey" + ek (şeyde, şeyle) korunması için tuzak örnekler; tümü büyük harf girdi.
- kor1 artık kirli (hatalarına bakıldı): v1.1 için yeni kör küme kor2 (ayrı Neon oturumu), eğitimden önce dondurulur.
- Epoch: en iyi nokta 750 (≈1,15 epoch). v1.1'de 1,5 epoch ya da en iyi noktayı seçmek yeterli.
