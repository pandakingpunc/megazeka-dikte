# Görev (Gemini 4 Neon, kritik): terim listesi denetimi

`data/kaynak/terimler.jsonl` (320 terim) GPT-6.2 Sol tarafından yazıldı. Biçim ve amaç `docs/SPEC.md` 6. bölümde.
`src/kirlet.py` ek uyumunu `okunus` alanının son hecesinden hesaplıyor; yanlış okunuş yanlış ek demek ("Code'u" yerine "Code'ü").

Her kaydı denetle ve dosyayı yerinde düzelt:
1. `okunus` Türkiye'deki yaygın söyleyiş mi? Özellikle son hece ve son ses (ünlü/ünsüz, sert/yumuşak) doğru mu?
2. `duyulan` biçimleri gerçekçi mi; terimin kendisi listede mi (olmamalı); 2–5 tane mi?
3. Genel bir Türkçe kelimeyle karışan terimleri (ör. "Getir", "Hollanda" gibi zaten Türkçe olanlar, "Bim") işaretle: `"turkce_kelime": true` ekle.
   Bunlar kirleticide terim olarak kullanılabilir ama çeldirici testlerinde dikkat ister.
4. Yinelenen ya da çok belirsiz terimi sil.

Değişikliklerin listesini `reports/terim-denetim.md` dosyasına yaz (kayıt, eski, yeni, neden). Sonunda `python -X utf8 -m unittest tests.test_kirlet` çalıştır.
