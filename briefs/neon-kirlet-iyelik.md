# Görev (Gemini 4 Neon, kritik): kirletici ek düzeltmesi

`reports/terim-denetim.md` son bölümünde kendin bildirdin: 3. tekil iyelik ekiyle biten terimlerde (`Avrupa Birliği`, `... Üniversitesi`,
`Beyoğlu`, `Yemeksepeti`, `Dünya Sağlık Örgütü` gibi) hâl ekinden önce `-n-` kaynaştırması gerekiyor: `Avrupa Birliği'ni / 'ne / 'nde / 'nden / 'nin`,
araç ekinde `'yle`. Şu an `src/kirlet.py` "Avrupa Birliği'den" üretiyor.

1. `data/kaynak/terimler.jsonl` içinde bu kayıtlara `"iyelik": true` ekle (yalnız gerçekten 3. tekil iyelikle bitenler).
2. `src/kirlet.py` `ek_ekle`/`ek_olustur` yolunu `iyelik` alanını kullanacak şekilde düzelt; `terim_duyulma` için duyulan biçime eklenen ek de aynı kurala uysun ("avrupa birliğinden").
3. `INTERPOL` ince `l` sorununu da düzelt.
4. `tests/test_kirlet.py`'ye iyelikli terimler için 5 terim × 6 ek elle beklenen tablo ekle. Testleri çalıştır.
Başka davranışı değiştirme. Bitince değişen satırları ve test çıktısını özetle.
