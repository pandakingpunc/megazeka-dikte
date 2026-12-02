# Görev (Gemini 4 Neon, kritik): kirletici

Proje: Megazeka-Dikte. Önce `docs/SPEC.md` dosyasını baştan sona oku. Bu görev etiket kalitesini belirler; en çok özen bu dosyada.

`src/kirlet.py` modülünü yaz (yalnız Python standart kütüphanesi). Temiz paragraf + terim listesinden
(ham dikte, temiz hedef, sistem mesajı) üçlüleri üretir. Hedef = temiz metin; girdi = aynı metnin dikte edilmiş, bozulmuş hâli.

## İstenen işlevler

1. `doldur(metin, terim_havuzu, rng) -> (temiz, kullanilan_terimler)`: `{tur}` / `{tur:ek}` yuvalarını havuzdan terimle doldurur, kesme + Türkçe ek ekler. Ek uyumu terimin `okunus` alanının son hecesine göre (büyük ve küçük ünlü uyumu, ünsüz yumuşaması/benzeşmesi: "kod" → "Code'u", "Code'a", "Code'da", "Code'dan", "Code'un", "Code'la"; ünlüyle bitende kaynaştırma: "envidya" → "Nvidia'yı", "Nvidia'ya", "Nvidia'nın", "Nvidia'yla"; sert ünsüzden sonra "-ta/-tan": "Zürih" → "Zürih'te"). Birden çok kelimeli terimde son kelimenin okunuşu esas.
2. `kirlet(temiz, kullanilan_terimler, rng, ayar) -> (ham, islemler)`: temiz metni dikte gibi bozar. Her işlem kaydedilir. İşlem türleri:
   - **dolgu**: "ıı", "ee", "şey", "yani", "işte", "ne bileyim", "hani", "neyse", "atıyorum", "öyle yani", "bak" (cümle başı, arası, virgül yerleri). Sıklık değişken.
   - **tekrar**: kelime tekrarı ("ben ben"), kısa öbek tekrarı, cümlenin biraz farklı tekrarlanması ("Code'la bir açarım. Code'la bir açmış olurum").
   - **yarım kelime**: "kul- kullan", "yap yapalım".
   - **kendini düzeltme**: temizdeki bir kelime/öbek X için ham metne önce yanlış Y, sonra düzeltme işareti ("yok yok", "pardon", "hayır", "yani", "dur", "aslında", "yanlış dedim"), sonra X yazılır. Y, X ile aynı türden olmalı (sayı yerine sayı, gün yerine gün, isim yerine isim, fiil yerine fiil, terim yerine başka terim). Hedefte Y kesinlikle olmamalı.
   - **asr_bicim**: noktalama silme veya yanlış yere koyma, büyük harfleri küçültme, kesme işaretini atma ("claude codeu"), "de/da" ve "ki"yi bitiştirme ("bende geldim" ↔ "ben de geldim"), "mi"yi bitiştirme, şapkalı harf düşmesi, ASR'nin sık yaptığı ses benzeri hatalar (küçük bir liste, abartmadan).
   - **terim_duyulma**: kullanılan terimi `duyulan` listesinden bir biçimle değiştirir, ek de okunuşa göre bitişik yazılır ("klod koda", "klod kodu").
3. `sistem_mesaji(kullanilan_terimler, havuz, rng) -> str | None`: SPEC 2. bölümdeki dağılım (%55 yönerge + not, %25 yalnız yönerge, %20 yok). Not varsa: duyulma işlemi uygulanan terimlerin çoğu için not, 0–3 çeldirici terim. Not biçimlerini çeşitlendir (en az 8 kalıp; SPEC'teki örnekler + "X diye bir şey duyarsan Y'dir", tek satır sözlük, madde listesi, ok işareti, cümle içinde). Notta ara sıra `duyulan` biçimi yazılır, ara sıra yalnız doğru terim.
   - **Önemli:** Not yoksa veya notta o terim yoksa, `terim_duyulma` uygulanmış kelime hedefte de duyulduğu gibi kalmalı (model uyduramaz). Bu durumda hedef = temiz metin ama o terim yerine duyulan biçim (yalnız noktalama/büyük harf düzeltilmiş hâli). Bu kuralı kod açıkça uygulasın ve `islemler` içine yazsın.
4. `ornek_uret(paragraf, havuz, rng, ayar) -> dict`: SPEC 2. bölümdeki `messages` biçiminde tek örnek + `meta` (kaynak id, işlemler, terimler, not var mı).
5. Paragrafların ~%8'i hiç bozulmaz (girdi = hedef).

## Zorluk dengesi
Bir örnekte ortalama 3–6 işlem; kısa paragrafta az, uzunda çok. %15 örnek "ağır" (8+ işlem). Kendini düzeltme örneklerin %30'unda en az bir kez geçsin.

## Kendi testlerin
`tests/test_kirlet.py` yaz (unittest). En az: ek uyumu tablosu (20 terim × 6 ek, elle beklenen değerlerle), kendini düzeltmede Y'nin hedefte olmaması, hedefin her zaman temiz metne (veya not-yok kuralına göre duyulan biçimli hâline) eşit olması, aynı tohumla aynı çıktı.
Örnek veri yoksa testler için kendi küçük örneklerini dosyaya göm; `data/kaynak/` dosyaları başka ajan tarafından yazılıyor, hazır olmayabilir.

Bitince: dosyaları, testlerin çıktısını ve 5 örnek (ham → hedef, sistem mesajı) yaz. `src/` ve `tests/` dışına dokunma.
