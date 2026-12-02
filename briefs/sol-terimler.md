# Görev (GPT-6.2 Sol): terim listesi

Proje: Megazeka-Dikte. Önce `docs/SPEC.md` dosyasını oku (özellikle 1., 3. ve 6. bölüm).

`data/kaynak/terimler.jsonl` dosyasını yaz. Biçim SPEC 6. bölümde. Toplam **320 terim**:

| tur | adet | örnek |
|---|---|---|
| urun | 120 | Claude Code, Visual Studio Code, Photoshop, Notion, WhatsApp, Excel, Gemini, Qwen, Unsloth, Obsidian, Blender, Figma |
| marka | 45 | Samsung, Adidas, Trendyol, Getir, Nvidia |
| kisi | 45 | yabancı ve Türk ünlüler, bilim insanları, sporcular (Türkçe adlar da olsun: ASR'de "Tuğçe", "Çağrı" bozulabilir) |
| yer | 35 | yabancı şehirler, semtler, ülkeler (Kadıköy, Seattle, Zürih) |
| kurum | 30 | Hugging Face, OpenAI, TÜBİTAK, ODTÜ, MEB |
| kavram | 45 | LoRA, fine-tune, deploy, commit, pull request, GPU, API, prompt, token, backend |

Kurallar:
- `terim`: doğru resmî yazım.
- `okunus`: Türkiye'de ortalama birinin söyleyişi, Türkçe harflerle, küçük harf ("Claude Code" → "klod kod", "Nvidia" → "envidya", "GPU" → "ce pe u", "Zürih" → "zürih").
- `duyulan`: Türkçe ASR'nin yazabileceği 2–5 yanlış biçim. Gerçekçi olsun: fonetik Türkçeleştirme ("klod kod"), harf düşmesi, kelimeye bölünme ("hagging feys", "hug in face"), benzer Türkçe kelimeye kayma ("kuen" → "kuen", "Notion" → "noşın", "nosyon"). Terimin kendisini `duyulan` içine koyma.
- Kısaltmalar harf harf okunuyorsa öyle yaz ("API" → "a pe i", "ey pi ay").
- Aynı terim iki kez olmasın. Türkçe genel kelimeyle karışacak kadar kısa terimlerden (ör. "Go" dili) kaçın.
- Şunlar listede mutlaka olsun: Claude Code, Qwen 3.5 4B, Gemini 4 Neon, GPT 6.2 Sol, Google Colab, Hugging Face, Unsloth, Obsidian, Megazeka.

Bitince satır sayısını ve tür dağılımını yaz. Başka dosyaya dokunma.
