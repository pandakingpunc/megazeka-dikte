# Megazeka-Dikte v1.1 değerlendirmesi (2026-11-27)

Veri: 12.400 / 600 / 600 (3.100 paragraf; p13 anlamlı "şey", p14 çok kelimeli sayılar). Kirletici v1.1 (Neon):
zincir, sayı, öbek vazgeçme, yeniden başlama, cümleler arası düzeltme; örneklerin %46'sında kendini düzeltme.
Eğitim: v1 ayarları, 1.550 adım, Colab L4, 2 sa 2 dk (eval 125 adımda bir). Doğrulama kaybı 750'de 0,0121,
1125'te 0,0114, 1500'de 0,0108; **en iyi = son adım** (v1'deki ikinci epoch bozulması yok). VRAM 4,8 GB.
Adaptör Drive `MyDrive/megazeka-dikte-colab/models/v11-q35-4b` (= `-best`).

## Kör küme kor2 (ana ölçüt; 150, Neon ayrı oturum, 2026-11-27 donduruldu, sha256 960614a4…)

| Model | WER tam | WER kaba | Birebir | Uydurma |
|---|---:|---:|---:|---:|
| Hiç dokunma | 0,800 | 0,488 | %6,7 | – |
| Qwen3.5-4B taban | 0,407 | 0,360 | %24,0 | %46 |
| v1 (750) | 0,192 | 0,163 | %62,0 | %2,0 |
| **v1.1** | **0,072** | **0,041** | **%68,7** | %2,0 |

Kendini düzeltme (45): taban 0,669 · v1 0,517 · **v1.1 0,129**. Diğer kategoriler v1 ile yakın
(dolgu 0,024 → 0,030, notlu terim 0,034 → 0,043, çeldirici 0,052 → 0,063, anlamlı dolgu 0,151 → 0,118, temiz 0 → 0).

## kor1 (ikincil: hatalarına v1.1 verisi yazılmadan önce bakıldı, tam kör değil)

v1 0,112 → v1.1 0,057; kendini düzeltme 0,283 → 0,073. Temiz kategoride bir örnek değişti (0 → 0,017).

## Gerçek küme (Mustafa'nın 22 diktesi) — gerileme

| Model | WER tam | Uydurma | Ort. içerik kaybı | >%15 içerik kaybı |
|---|---:|---:|---:|---:|
| v1 (750) | **0,148** | %9,1 | 0,029 | 0 |
| v1.1 | 0,181 | %0 | 0,050 | **2** |

v1.1 gerçek konuşmada **fazla siliyor**: tekrar eden fikirleri ya da sorulara benzeyen ifadeleri düzeltme sanıyor.
- g014: "Ama bunun çözümü komünizm midir onu bilmiyorum. (...) distopik bir dünyaya geçeriz. Ama bunun çözümü komünizm mi?"
  → iki soru arasındaki bütün içerik silindi (ikinci tekrarı "baştan başlama" sanmış).
- g016: sondaki gerçek soru "Ne diyeyim?" silindi ("şöyle diyeyim" işaretiyle karıştı).
- g017: "video başlığı açıklamayı" kısmı düştü.
İyileşenler: g015 (büyük harf) 0,65 → 0,53, g019 (cümleler arası "Pardon") 0,34 → 0,24.
kor2 ve kor1'de içerik kaybı v1 ile aynı (0,014 / 0,013): kayıp yapay kör kümelerde görünmüyor, gerçek konuşmada çıkıyor.

## Karar için öneri (v1.2)

1. Kirleticiye **koruma örnekleri**: işaret olmadan tekrar eden fikir/soru (ikisi de kalır), "ne diyeyim?", "nasıl diyeyim"
   gibi gerçek sorular, "yok" / "değil" / "hayır"ın düzeltme değil anlam taşıdığı cümleler ("Bende yok.", "Gelmiyor değil.").
   Silme yalnız açık işaretin hemen öncesindeki öbeğe uygulanır; cümle silme yalnız "vazgeçtim / boş ver / unut" ile.
2. Gerçek küme artık kirli (hatalarına bakıldı). Yeni gerçek küme: Mustafa'nın birkaç dakikalık yeni diktesi
   (doğal konuşma), altın Neon + Claude denetimi. Bu, yayın kararı için ana ölçüt olmalı.
