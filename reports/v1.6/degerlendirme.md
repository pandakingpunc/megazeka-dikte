# Megazeka-Dikte v1.6 değerlendirmesi (2026-12-16)

**Veri ve eğitim**

- **Veri:** `data/v1.6/` (commit `8931c44`, Antigravity içinden Neon alt ajanı yazdı, bağımsız denetim + `denetle.py v1.6` geçti). v1.5'te gerçek Whisper gerilemesine yol açan 4 kök neden giderildi:
  - **`whisper_parca` kaldırıldı (0 örnek).** Yerine yalnızca gerçek cümle sınırlarına eklenen temiz `tek_kelime_dolgu_cumlesi` (`Öyle.`, `Yani.`, `Neyse.`, `İşte.`, `Şey.`; genel **%11,40**, uzunlarda **%14,25**) kondu. Tüm eğitimde `ham/hedef [.?!]` oranı **0,9285** (`v1.5`: 1,3924; `v1.4`: 0,9007), sahte orta nokta oranı **%2,34–%3,00** (`v1.5`: %29,3–%31,2).
  - **İç içe notlar (`ic_ice_not`):** `data/kaynak/terimler.jsonl` sonuna 10 yeni özgün tireli bileşik aile (+30 terim; 8 eğitim, 2 yalnız test: `super_nova`, `veri_kupu`; sızıntı 0). Duyulan önek eşleşmesi **%94,77** (`v1.5`: %52,3), ek cümle eklenme oranı **%34,75** (`v1.5`: %89,5; 120+ şablon), geçişler **%31,3 yalın / %68,7 ekli**, iki yönlü büyük/küçük harf çeşitliliği.
  - **Odak terim ek dengesi:** 9 eğitim odak teriminde ekli geçiş **%62,81** (tümü %49,4–%71,6 bandında; `v1.5`'te %90–100'dü).
  - **v1.5 kazanımları korundu:** not uygulanan örnek **%33,10** (uzunlarda **%63,97**), yalnız çeldirici **%30,99**, kendini düzeltme **%47,31**, koruma **%14,55**, `duyulan_whisper` **%38,73**.
  - **Boyut ve doğrulama:** 14.672 train / 600 val / 600 test. 58/58 birim testi OK; `src/denetle.py` artık `gercek4.jsonl`'ı da tarıyor, `denetle.py v1.6` **TEMİZ** (0 hata).
- **Eğitim:** Colab Pro **NVIDIA L4** (23.034 MiB), `unsloth 2026.12.9`, `trl 1.19.0`, `transformers 5.18.0`, `configs/v16-q35-4b.json` (hiperparametreler v1.5 ile aynı: `max_seq_length 1280`, `epochs 2`, efektif batch `16`, `lr 2e-4`, LoRA `r=16, alpha=32`).
  - Duman testi (20 adım): `loss` 0,1415 → 0,0684, `eval_loss` 0,1068 → 0,0722, tepe VRAM 15.255 MiB.
  - Tam eğitim: **1.834 adım**, **2 sa 24 dk 18 sn** (`8.658,1 sn`, `0,2118 adım/sn`), tepe VRAM **15.475 MiB** (`v1.5`: 16.901 MiB).
  - **En iyi doğrulama kaybı:** **1.500. adımda `0,01253`** (`v16-q35-4b-best`). Son adım (1.834): `eval_loss = 0,01349`, `loss = 0,00197`.
  - *(Not: doğrulama kümesi v1.6'ya göre yenilendiği için `eval_loss` eski sürümlerle doğrudan kıyaslanmaz.)*
- **Adaptörler (Drive `MyDrive/megazeka-dikte-colab/models/`):** `v16-q35-4b-best` (1.500. adım) ve `v16-q35-4b` (1.834. adım).
- **Defter:** `colab/megazeka_dikte_v16.ipynb` (`HAFIF=1`, 9,3 KB); ölçüm hücresi `models/v*-q35-4b-best` filtresiyle `pilot-*` modellerini atladı.

**Ölçüm yöntemi**

- **WER:** Kelime hata oranı; parantez içi **kaba WER** büyük harf ve noktalamayı yok sayar.
- **Not sayımı:** v1.5 ile birebir aynı `reports/v1.5/notsay.py` betiği kullanıldı (iç içe terimlerde kısa terimin uzun terim içinde geçtiği yerler düşülür).

## Sonuç tablosu

| Model | gercek4 WER (kaba) · not | agnogad WER (kaba) · not | gercek3 WER (kaba) · not | gercek2 WER (kaba) · not | gercek WER · not | 5 gerçek ort. | kor2 WER | kor2 KD | kor1 WER |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| v1 | 0,181 (0,083) · 17/21 | 0,139 (0,037) | 0,227 (0,142) | 0,149 (0,100) | 0,148 | 0,169 | 0,192 | — | 0,112 |
| v1.1 | 0,182 (0,079) · 19/21 | 0,152 (0,046) | 0,195 (0,106) | 0,177 (0,112) | 0,181 | 0,177 | 0,072 | 0,129 | 0,057 |
| v1.2 | 0,184 (0,074) · 18/21 | 0,150 (0,036) | 0,205 (0,089) | 0,202 (0,119) | 0,149 | 0,178 | 0,123 | — | 0,059 |
| v1.3 | 0,163 (**0,057**) · **20/21** | **0,146 (0,034)** · **19/19** | 0,185 (0,080) · **12/12** | 0,155 (0,118) · **24/25** | 0,158 · 26/28 | 0,161 | 0,138 | 0,356 | 0,071 |
| v1.4 | **0,158** (0,064) · 19/21 | 0,148 (0,039) · 18/19 | 0,168 (**0,076**) · 10/12 | 0,168 (0,103) · 21/25 | 0,152 · **27/28** | 0,159 | 0,085 | 0,187 | 0,061 |
| v1.5 | 0,234 (0,070) · **20/21** | 0,220 (0,044) · 17/19 | 0,292 (0,099) · 10/12 | 0,294 (0,159) · 18/25 | 0,155 · **27/28** | 0,239 | **0,057** | **0,095** | **0,053** |
| **v1.6-best** *(1.500)* | 0,167 (0,063) · **20/21** | 0,150 (0,041) · 15/19 | 0,177 (0,094) · **12/12** | **0,142** (**0,103**) · **24/25** | 0,141 · 26/28 | **0,155** | 0,073 | 0,136 | 0,070 |
| **v1.6-final** *(1.834)* | 0,176 (0,069) · **20/21** | 0,163 (0,042) · 15/19 | **0,165** (0,078) · **12/12** | 0,162 (0,110) · **24/25** | **0,135** · 26/28 | 0,160 | 0,063 | 0,111 | 0,065 |

- **Sentetik `data/v1.6/test.jsonl` (600 örnek):** `v1.6-best` WER **0,013** (kaba 0,008, tam eşleşme **%75,2**); `v1.6-final` WER **0,013** (kaba 0,008, tam eşleşme **%76,5**).
- **Kalan dolgu ve Türkçe dışı:** Tüm 8 kümede her iki v1.6 adaptöründe de **0,000**.
- **Uydurma (gerçek kümeler):** `v1.6-best` `agnogad`, `gercek3` ve `gercek2`'de **0**; `gercek4`'te 1/25 (`d013: ['muyuz?']`, soru eki ayrımı); `gercek`'te 1/22 (`g015: ['bunla', 'duysın', 'işyiz']`, ham metindeki klavye yazım hatalarından). `v1.6-final` ek olarak `gercek g005`'te `['dlağa']` (ham: `dlaga`).
- **Not sayımı toplamı (`notsay.py`):**
  - 5 gerçek küme toplamı (`/105`): `v1.3` **101**, `v1.6` **97**, `v1.4` **95**, `v1.5` **92**.
  - Mustafa'nın 4 gerçek kümesi (`/86`, `agnogad` hariç): `v1.3` **82/86**, **`v1.6` 82/86** (rekorla eşit, v1.4'ten +5, v1.5'ten +7), `v1.4` 77/86, `v1.5` 75/86.
- **`kor2` kategori kırılımı (`v1.4` → `v1.6-best` / `v1.6-final`):**
  - `kendini_duzeltme`: 0,187 → **0,136** / **0,111** (`v1.5`: 0,095)
  - `uzun_karisik`: 0,046 → **0,044** / **0,036**
  - `dolgu_tekrar`: 0,030 → **0,024** / **0,024**
  - `celdirici_not`: 0,041 → **0,041** / **0,041**
  - `temiz`: 0,000 → **0,000** / **0,000**
  - `anlamli_dolgu`: 0,127 → 0,137 / **0,118**

## Ne oldu (örneklerle)

1. **v1.5'teki noktalama çöküşü tamamen giderildi.**
   - 5 gerçek küme ortalama WER `0,239`'dan `v1.6-best`'te **`0,1553`**'e düştü — **şimdiye kadarki en iyi 5 gerçek küme ortalaması** (`v1.4`: `0,1589`, `v1.3`: `0,1613`).
   - `gercek4` `0,234 → 0,167` (kaba WER `0,063`, v1.4'ün `0,064`'ünden iyi), `agnogad` `0,220 → 0,150` (CER `0,0408`, v1.4'ün `0,0422`'sinden iyi), `gercek3` `0,292 → 0,177` (`v1.6-final`: **`0,165`**, tüm zamanların en iyisi), `gercek2` `0,294 →` **`0,142`** (tüm zamanların en iyisi), `gercek` `0,155 → 0,141` (`v1.6-final`: **`0,135`**, tüm zamanların en iyisi).
   - `agnogad a5-06`'da hem gerçek kısa cümle noktaları korundu hem sahte orta noktalar (`Euro dolardan. Daha değerli.` → `Euro dolardan daha değerli.`, `Fiyat performans. Mükemmel.` → `Fiyat performans mükemmel.`) düzgün birleştirildi; v1.5'in sildiği `Lan` ve küçük bıraktığı `Hydrogen`/`Karbon` büyük harfleri düzeldi.

2. **İç içe not ve tek kelimelik dolgu cümleleri hedefi tam tuttu.**
   - `gercek2` `18/25` → **`24/25`** (`kalan=0`), `gercek3` `10/12` → **`12/12`** (`kalan=0`), `gercek4` **`20/21`** (`kalan=0`).
   - `gercek2 h002` (v1.5'te 0/3 `Megazeka`, 0/2 `Megazeka-Sayı`, 0/3 `ByT5`, cümle tekrarı ve virgül birleştirme vardı):
     > **v1.6-best:** Onlar sayıları harf olarak söylüyor ya. Onu alıyor, sayıya dönüştürüyor. Bunlar Google Byte, Megazeka, Google ByT5-base'in üstüne kurulu. Megazeka-Sayı da Google ByT5-base'in üzerine kurulu. Megazeka'nın 4 versiyonu var. 4'ten önceki versiyonlar Small'ın üstüne kuruluydu. Bayağıdır Megazeka'nın yeni sürümünü yapmadık. Megazeka-Sayı da şu an V3'te. Ondan önceki sürümlerde şeyin üstüne kuruluydu. Google ByT5-small üzerine kuruluydu.
     - Üç `Öyle.` cümlesinin tamamı gerçek noktalar bozulmadan silindi; `Megazeka` 3/3, `Megazeka-Sayı` 2/2, `ByT5` 3/3, tekrar **0**.
   - `gercek2 h003`: v1.5 `Kimi Code. Codex kullanıyorum.` cümlesini silmiş ve `Cloud`u düzeltmemişti; `v1.6-best` hepsini korudu ve düzeltti. `notsay.py`'daki tek eksik (`Megazeka-Kesir 1/2`), modelin `"Bir de mega zeka var. Mega zeka kesir. Mega zeka kesir de..."` tekrarını tek `"Bir de Megazeka-Kesir de..."` olarak toparlamasından geliyor.

3. **`gercek3 s001` düzeldi ama ufak ek kalıntıları kaldı.**
   - v1.5'teki `"Megazeka-Dikte'yi diktiği için"` bozulması kalktı; `v1.6`'da `"Megazeka-Dikte'i için"` çıktı (Whisper'ın `"dikte"` yerine `"diktiği"` yazmasından kaynaklanan tek kesmeli `'i` kalıntısı). Benzer biçimde `gercek4 d001`'de `"mega zeka dikteği için"` → `"Megazeka-Dikte'ği için"` ve `agnogad a5-06`'da `"gemine 4.1"` → `"Gemini'e 4.1"` kaldı.

4. **Kalan 3 açık (v1.7 için adaylar):**
   - **Sayıya bitişik kısaltma notları (`agnogad a5-01`, 0/3):** Not `QN dersem Qwen.` iken ham metinde `QN4` bitişik (boşluksuz) geçince `v1.6` değiştirmedi (`agnogad` not puanı bu yüzden `15/19`).
   - **Nadir fazla silme (`v1.6-best`):** `gercek3 s011`'de metin sonundaki `"Ama onlar farklı bir isim vermişti. Unuttum."` cümlesi (muhtemelen `"Unuttum."` → `unut onu` benzerliğinden) ve `s010`'da `"onlar Fransa'da mıydı Almanya'da mıydı bilmiyorum."` ara cümlesi silindi. **`v1.6-final` (1.834) bu iki cümleyi de korudu.**
   - **`kor1` hafif gerileme:** `v1.4` 0,061 → `v1.6-best` 0,070 / `v1.6-final` 0,065 (`kisa_komut` 0,053 → 0,073, `kendini_duzeltme` 0,093 → 0,127).

## `v1.6-best` mi `v1.6-final` mı?

- **`v1.6-best` (1.500. adım):** 5 gerçek küme ortalamasında en iyi (**0,1553**), `gercek2` (**0,142**), `gercek4` (0,167, kaba 0,063) ve `agnogad` (0,150, CER 0,0408) daha iyi; gerçek noktalama daha disiplinli. Bedeli: `gercek3 s010/s011`'de iki fazla silme ve `kor2` 0,073.
- **`v1.6-final` (1.834. adım):** `gercek3` (**0,165**), `gercek` (**0,135**), `kor2` (**0,063**, KD **0,111**, uzun karışık **0,036**) ve `kor1` (0,065) daha iyi; `s010/s011` cümlelerini silmiyor. Bedeli: `gercek2/gercek4/agnogad` ortalaması biraz daha yüksek (5 gerçek ort. 0,1601).

## Sonuç ve öneri

`v1.6` yayına **aday**; v1.5'teki noktalama çöküşünü tamamen düzeltti, iç içe notları ve tek kelimelik dolgu cümlelerini çözdü ve `v1.4`'ün önüne geçti. **Henüz yayınlanmadı, push yapılmadı ve yeni eğitim başlatılmadı** (karar Mustafa'nın).

- **Öneri:** Genel dengede **`v1.6-best` (1.500. adım)** ilk yayın adayı; ancak canlı masaüstü uygulamasında `v1.6-best` ile `v1.6-final` arasında karar vermeden önce ikisinin de `Q4_K_M` GGUF'u çıkarılıp kısa kulak/göz kontrolü yapılabilir (özellikle `"Unuttum."` gibi son cümlelerin korunup korunmadığı).
