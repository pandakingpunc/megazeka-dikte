"""Megazeka-Dikte src/kirlet.py birim testleri."""

from __future__ import annotations

import os
import random
import re
import sys
import unittest

PROJE_KOKU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJE_KOKU not in sys.path:
    sys.path.insert(0, PROJE_KOKU)

from src import kirlet  # noqa: E402


# Gömülü küçük örnek terim havuzu (data/kaynak/ henüz hazır olmayabilir)
ORNEK_HAVUZ = [
    {"terim": "Claude Code", "tur": "urun", "okunus": "klod kod", "duyulan": ["klod kod", "kılod kod", "klot kot"]},
    {"terim": "Qwen 3.5 4B", "tur": "urun", "okunus": "kuen üç buçuk dört be", "duyulan": ["kuen 3.5 4b", "kuyen 3.54b", "QN 3.54b"]},
    {"terim": "Gemini 4 Neon", "tur": "urun", "okunus": "cemini dört neon", "duyulan": ["cemini dört neon", "gemini 4 neyon"]},
    {"terim": "GPT 6.2 Sol", "tur": "urun", "okunus": "ci pi ti altı nokta iki sol", "duyulan": ["cipiti 6.2 sol", "gepete sol"]},
    {"terim": "Obsidian", "tur": "urun", "okunus": "obsidiyın", "duyulan": ["obsidiyen", "opsidiyın"]},
    {"terim": "Notion", "tur": "urun", "okunus": "noşın", "duyulan": ["noşın", "nosyon"]},
    {"terim": "WhatsApp", "tur": "urun", "okunus": "vatsap", "duyulan": ["vatsap", "vatsapı değil vatsap", "watsap"]},
    {"terim": "Photoshop", "tur": "urun", "okunus": "fotoşop", "duyulan": ["fotoşop", "potoşop"]},
    {"terim": "Unsloth", "tur": "urun", "okunus": "anslot", "duyulan": ["anslot", "unslot"]},
    {"terim": "Google Colab", "tur": "urun", "okunus": "gugıl kolep", "duyulan": ["gugıl kolep", "gugıl kolab"]},
    {"terim": "Nvidia", "tur": "marka", "okunus": "envidya", "duyulan": ["envidya", "envidiya"]},
    {"terim": "Trendyol", "tur": "marka", "okunus": "tirendyol", "duyulan": ["tirendyol", "tırendyol"]},
    {"terim": "Samsung", "tur": "marka", "okunus": "samsung", "duyulan": ["samsunk", "sam sung"]},
    {"terim": "Tuğçe", "tur": "kisi", "okunus": "tuğçe", "duyulan": ["tuçe", "tuğce"]},
    {"terim": "Çağrı", "tur": "kisi", "okunus": "çağrı", "duyulan": ["çarı", "çağır"]},
    {"terim": "Atatürk", "tur": "kisi", "okunus": "atatürk", "duyulan": ["atatük", "ata türk"]},
    {"terim": "Zürih", "tur": "yer", "okunus": "zürih", "duyulan": ["züri", "zürich"]},
    {"terim": "Kadıköy", "tur": "yer", "okunus": "kadıköy", "duyulan": ["kadiköy", "kadı köy"]},
    {"terim": "Seattle", "tur": "yer", "okunus": "sietıl", "duyulan": ["sietıl", "siyatıl"]},
    {"terim": "Hugging Face", "tur": "kurum", "okunus": "haging feys", "duyulan": ["haging feys", "hagging feys", "hug in face"]},
    {"terim": "TÜBİTAK", "tur": "kurum", "okunus": "tübitak", "duyulan": ["tübitak", "tüpitak"]},
    {"terim": "ODTÜ", "tur": "kurum", "okunus": "ot tü", "duyulan": ["ottü", "ot tü"]},
    {"terim": "LoRA", "tur": "kavram", "okunus": "lora", "duyulan": ["lora", "loora"]},
    {"terim": "GPU", "tur": "kavram", "okunus": "ce pe u", "duyulan": ["cepeu", "cipiyu"]},
    {"terim": "API", "tur": "kavram", "okunus": "a pe i", "duyulan": ["apeyi", "eypiay"]},
    {"terim": "fine-tune", "tur": "kavram", "okunus": "fayn tyun", "duyulan": ["fayn tyun", "fayntun"]},
]

# Gömülü küçük örnek paragraflar (kısa, orta, uzun; yuvalı ve yuvasız)
ORNEK_PARAGRAFLAR = [
    {
        "id": "t01-0001",
        "tur": "yapay_zekaya_mesaj",
        "konu": "model kurulumu",
        "metin": "Dün {urun:i} kurdum ama {kavram} kısmında biraz takıldım, sence nereden bakayım?",
    },
    {
        "id": "t01-0002",
        "tur": "whatsapp",
        "konu": "toplantı planı",
        "metin": "Kanka pazartesi sabah {yer:de} toplantı var, {kisi} de gelecekmiş. Sen de geldin mi haber ver, ona göre kahve alalım.",
    },
    {
        "id": "t01-0003",
        "tur": "is_plani",
        "konu": "proje değerlendirme",
        "metin": (
            "Şimdi bizim ekip {urun:le} ilk denemeyi bitirdi ve sonuçlar bayağı iyi görünüyor. "
            "Hâlâ birkaç ufak hata var çünkü eski verileri temizlemeden sisteme yükledik. "
            "Yarın saat 15'te {kurum:den} gelecek raporu inceleyeceğiz, sonra da {marka:in} yeni kartlarıyla "
            "hız testini tekrar çalıştıracağız. Herkes hazırsa akşam notları paylaşırım."
        ),
    },
    {
        "id": "t01-0004",
        "tur": "gunluk_not",
        "konu": "alışveriş ve iş",
        "metin": (
            "Bugün ofiste çok iş birikti, bir şey yetiştiremedim. "
            "Salı günü dokümanları hazırlayıp müdüre göndereceğim, o da inceleyip onaylayacak. "
            "Akşam metroyla eve dönerken markete uğrayıp çay ve ekmek almayı unutmayayım."
        ),
    },
    {
        "id": "t01-0005",
        "tur": "ders_notu",
        "konu": "eğitim ayarları",
        "metin": (
            "{urun:e} geçtikten sonra eğitim süresi yarıya indi. "
            "Başta {kavram:in} ayarlarını tutturamadık ama {kurum:de} paylaşılan rehberi okuyunca "
            "her şey netleşti. Birkaç gün içinde yeni sürümü test edip çıktıları karşılaştıracağız, "
            "bence gayet temiz gidiyor."
        ),
    },
    {
        "id": "t01-0006",
        "tur": "eposta",
        "konu": "uzun proje özeti",
        "metin": (
            "Merhaba arkadaşlar, geçen hafta konuştuğumuz gibi yeni sürümün hazırlıklarını bugün itibarıyla tamamladık. "
            "Özellikle veri temizleme tarafında birkaç önemli iyileştirme yaptık ve artık hatalı satırları anında ayıklayabiliyoruz. "
            "Perşembe sabah saat 10'da kısa bir görüşme yapıp tüm ekranları birlikte kontrol edeceğiz. "
            "Eğer sizin tarafta eklemek istediğiniz bir dosya ya da rapor varsa çarşamba akşamına kadar bana maille iletebilirsiniz. "
            "Böylece cuma günü sunuma sorunsuz çıkarız, şimdiden herkese teşekkür ederim."
        ),
    },
]


class TestTurkceHarfVeEkUyumu(unittest.TestCase):
    def test_turkce_buyuk_kucuk_harf(self):
        self.assertEqual(kirlet.tr_lower("İSTANBUL IĞDIR"), "istanbul ığdır")
        self.assertEqual(kirlet.tr_upper("istanbul ığdır"), "İSTANBUL IĞDIR")
        self.assertEqual(kirlet.tr_capitalize("işte"), "İşte")
        self.assertEqual(kirlet.tr_capitalize("ıspanak"), "Ispanak")

    def test_ek_uyumu_tablosu_20_terim_x_6_ek(self):
        """En az 20 terim × 6 ek (120 elle doğrulanmış beklenti)."""
        tablo = [
            # (terim, okunus, {i, e, de, den, in, le})
            (
                "Claude Code", "klod kod",
                {"i": "Claude Code'u", "e": "Claude Code'a", "de": "Claude Code'da", "den": "Claude Code'dan", "in": "Claude Code'un", "le": "Claude Code'la"},
            ),
            (
                "Nvidia", "envidya",
                {"i": "Nvidia'yı", "e": "Nvidia'ya", "de": "Nvidia'da", "den": "Nvidia'dan", "in": "Nvidia'nın", "le": "Nvidia'yla"},
            ),
            (
                "Zürih", "zürih",
                {"i": "Zürih'i", "e": "Zürih'e", "de": "Zürih'te", "den": "Zürih'ten", "in": "Zürih'in", "le": "Zürih'le"},
            ),
            (
                "Qwen 3.5 4B", "kuen üç buçuk dört be",
                {"i": "Qwen 3.5 4B'yi", "e": "Qwen 3.5 4B'ye", "de": "Qwen 3.5 4B'de", "den": "Qwen 3.5 4B'den", "in": "Qwen 3.5 4B'nin", "le": "Qwen 3.5 4B'yle"},
            ),
            (
                "GPU", "ce pe u",
                {"i": "GPU'yu", "e": "GPU'ya", "de": "GPU'da", "den": "GPU'dan", "in": "GPU'nun", "le": "GPU'yla"},
            ),
            (
                "ODTÜ", "ot tü",
                {"i": "ODTÜ'yü", "e": "ODTÜ'ye", "de": "ODTÜ'de", "den": "ODTÜ'den", "in": "ODTÜ'nün", "le": "ODTÜ'yle"},
            ),
            (
                "TÜBİTAK", "tübitak",
                {"i": "TÜBİTAK'ı", "e": "TÜBİTAK'a", "de": "TÜBİTAK'ta", "den": "TÜBİTAK'tan", "in": "TÜBİTAK'ın", "le": "TÜBİTAK'la"},
            ),
            (
                "WhatsApp", "vatsap",
                {"i": "WhatsApp'ı", "e": "WhatsApp'a", "de": "WhatsApp'ta", "den": "WhatsApp'tan", "in": "WhatsApp'ın", "le": "WhatsApp'la"},
            ),
            (
                "Hugging Face", "haging feys",
                {"i": "Hugging Face'i", "e": "Hugging Face'e", "de": "Hugging Face'te", "den": "Hugging Face'ten", "in": "Hugging Face'in", "le": "Hugging Face'le"},
            ),
            (
                "Photoshop", "fotoşop",
                {"i": "Photoshop'u", "e": "Photoshop'a", "de": "Photoshop'ta", "den": "Photoshop'tan", "in": "Photoshop'un", "le": "Photoshop'la"},
            ),
            (
                "Kadıköy", "kadıköy",
                {"i": "Kadıköy'ü", "e": "Kadıköy'e", "de": "Kadıköy'de", "den": "Kadıköy'den", "in": "Kadıköy'ün", "le": "Kadıköy'le"},
            ),
            (
                "Notion", "noşın",
                {"i": "Notion'ı", "e": "Notion'a", "de": "Notion'da", "den": "Notion'dan", "in": "Notion'ın", "le": "Notion'la"},
            ),
            (
                "Gemini 4 Neon", "cemini dört neon",
                {"i": "Gemini 4 Neon'u", "e": "Gemini 4 Neon'a", "de": "Gemini 4 Neon'da", "den": "Gemini 4 Neon'dan", "in": "Gemini 4 Neon'un", "le": "Gemini 4 Neon'la"},
            ),
            (
                "GPT 6.2 Sol", "ci pi ti altı nokta iki sol",
                {"i": "GPT 6.2 Sol'u", "e": "GPT 6.2 Sol'a", "de": "GPT 6.2 Sol'da", "den": "GPT 6.2 Sol'dan", "in": "GPT 6.2 Sol'un", "le": "GPT 6.2 Sol'la"},
            ),
            (
                "Unsloth", "anslot",
                {"i": "Unsloth'u", "e": "Unsloth'a", "de": "Unsloth'ta", "den": "Unsloth'tan", "in": "Unsloth'un", "le": "Unsloth'la"},
            ),
            (
                "Tuğçe", "tuğçe",
                {"i": "Tuğçe'yi", "e": "Tuğçe'ye", "de": "Tuğçe'de", "den": "Tuğçe'den", "in": "Tuğçe'nin", "le": "Tuğçe'yle"},
            ),
            (
                "Çağrı", "çağrı",
                {"i": "Çağrı'yı", "e": "Çağrı'ya", "de": "Çağrı'da", "den": "Çağrı'dan", "in": "Çağrı'nın", "le": "Çağrı'yla"},
            ),
            (
                "API", "a pe i",
                {"i": "API'yi", "e": "API'ye", "de": "API'de", "den": "API'den", "in": "API'nin", "le": "API'yle"},
            ),
            (
                "LoRA", "lora",
                {"i": "LoRA'yı", "e": "LoRA'ya", "de": "LoRA'da", "den": "LoRA'dan", "in": "LoRA'nın", "le": "LoRA'yla"},
            ),
            (
                "Atatürk", "atatürk",
                {"i": "Atatürk'ü", "e": "Atatürk'e", "de": "Atatürk'te", "den": "Atatürk'ten", "in": "Atatürk'ün", "le": "Atatürk'le"},
            ),
            (
                "Google Colab", "gugıl kolep",
                {"i": "Google Colab'i", "e": "Google Colab'e", "de": "Google Colab'te", "den": "Google Colab'ten", "in": "Google Colab'in", "le": "Google Colab'le"},
            ),
            (
                "Seattle", "sietıl",
                {"i": "Seattle'ı", "e": "Seattle'a", "de": "Seattle'da", "den": "Seattle'dan", "in": "Seattle'ın", "le": "Seattle'la"},
            ),
        ]
        self.assertGreaterEqual(len(tablo), 20)
        for terim, okunus, beklenenler in tablo:
            self.assertEqual(set(beklenenler.keys()), {"i", "e", "de", "den", "in", "le"})
            for ek, beklenen in beklenenler.items():
                with self.subTest(terim=terim, ek=ek):
                    self.assertEqual(kirlet.ek_ekle(terim, okunus, ek, kesme=True), beklenen)

    def test_bitisik_ek_ve_yumusama(self):
        self.assertEqual(kirlet.ek_ekle("klod kod", "klod kod", "e", kesme=False, yumusat=True), "klod koda")
        self.assertEqual(kirlet.ek_ekle("klod kod", "klod kod", "i", kesme=False, yumusat=True), "klod kodu")
        self.assertEqual(kirlet.ek_ekle("envidya", "envidya", "i", kesme=False, yumusat=True), "envidyayı")
        self.assertEqual(kirlet.ek_ekle("zürih", "zürih", "de", kesme=False, yumusat=True), "zürihte")
        self.assertEqual(kirlet.ek_ekle("tübitak", "tübitak", "i", kesme=False, yumusat=True), "tübitağı")
        self.assertEqual(kirlet.ek_ekle("vatsap", "vatsap", "i", kesme=False, yumusat=True), "vatsabı")

    def test_iyelikli_terimler_5_terim_x_6_ek(self):
        """3. tekil iyelik ekiyle biten 5 terim × 6 ek (30 elle doğrulanmış beklenti)."""
        tablo = [
            (
                "Avrupa Birliği", "avrupa birliği",
                {
                    "i": "Avrupa Birliği'ni",
                    "e": "Avrupa Birliği'ne",
                    "de": "Avrupa Birliği'nde",
                    "den": "Avrupa Birliği'nden",
                    "in": "Avrupa Birliği'nin",
                    "le": "Avrupa Birliği'yle",
                },
            ),
            (
                "Boğaziçi Üniversitesi", "boğaziçi üniversitesi",
                {
                    "i": "Boğaziçi Üniversitesi'ni",
                    "e": "Boğaziçi Üniversitesi'ne",
                    "de": "Boğaziçi Üniversitesi'nde",
                    "den": "Boğaziçi Üniversitesi'nden",
                    "in": "Boğaziçi Üniversitesi'nin",
                    "le": "Boğaziçi Üniversitesi'yle",
                },
            ),
            (
                "Beyoğlu", "beyoğlu",
                {
                    "i": "Beyoğlu'nu",
                    "e": "Beyoğlu'na",
                    "de": "Beyoğlu'nda",
                    "den": "Beyoğlu'ndan",
                    "in": "Beyoğlu'nun",
                    "le": "Beyoğlu'yla",
                },
            ),
            (
                "Yemeksepeti", "yemek sepeti",
                {
                    "i": "Yemeksepeti'ni",
                    "e": "Yemeksepeti'ne",
                    "de": "Yemeksepeti'nde",
                    "den": "Yemeksepeti'nden",
                    "in": "Yemeksepeti'nin",
                    "le": "Yemeksepeti'yle",
                },
            ),
            (
                "Dünya Sağlık Örgütü", "dünya sağlık örgütü",
                {
                    "i": "Dünya Sağlık Örgütü'nü",
                    "e": "Dünya Sağlık Örgütü'ne",
                    "de": "Dünya Sağlık Örgütü'nde",
                    "den": "Dünya Sağlık Örgütü'nden",
                    "in": "Dünya Sağlık Örgütü'nün",
                    "le": "Dünya Sağlık Örgütü'yle",
                },
            ),
        ]
        self.assertEqual(len(tablo), 5)
        for terim, okunus, beklenenler in tablo:
            self.assertEqual(set(beklenenler.keys()), {"i", "e", "de", "den", "in", "le"})
            for ek, beklenen in beklenenler.items():
                with self.subTest(terim=terim, ek=ek):
                    self.assertEqual(kirlet.ek_ekle(terim, okunus, ek, kesme=True, iyelik=True), beklenen)

    def test_iyelik_doldur_ve_terim_duyulma(self):
        havuz = [
            {
                "terim": "Avrupa Birliği",
                "tur": "kurum",
                "okunus": "avrupa birliği",
                "duyulan": ["avurpa birliği"],
                "iyelik": True,
            },
            {
                "terim": "Yemeksepeti",
                "tur": "marka",
                "okunus": "yemek sepeti",
                "duyulan": ["yemek sepet"],
                "iyelik": True,
            },
        ]
        temiz, kullanilan = kirlet.doldur(
            "Dün {kurum:den} yeni karar çıktı, akşam da {marka:den} sipariş verdik.",
            havuz,
            random.Random(1),
        )
        self.assertEqual(
            temiz,
            "Dün Avrupa Birliği'nden yeni karar çıktı, akşam da Yemeksepeti'nden sipariş verdik.",
        )
        self.assertTrue(kullanilan[0]["iyelik"])
        self.assertTrue(kullanilan[1]["iyelik"])

        # Duyulan biçim ünlüyle bitiyorsa -n- kaynaştırması uygulanır ("avurpa birliğinden")
        duyulmus, kayit = kirlet._terim_duyulma_uygula(temiz, kullanilan[0], random.Random(1))
        self.assertIsNotNone(kayit)
        self.assertEqual(kayit["duyulan_bicim"], "avurpa birliğinden")
        self.assertIn("avurpa birliğinden", duyulmus)

        # Doğrudan "avrupa birliği" duyulan biçiminde de "avrupa birliğinden" üretilir
        self.assertEqual(
            kirlet.ek_ekle("avrupa birliği", "avrupa birliği", "den", kesme=False, yumusat=True, iyelik=True),
            "avrupa birliğinden",
        )

        # Ünsüzle biten kesik duyulan biçimde ("yemek sepet") -n- eklenmez -> "yemek sepetten"
        duyulmus2, kayit2 = kirlet._terim_duyulma_uygula(temiz, kullanilan[1], random.Random(1))
        self.assertIsNotNone(kayit2)
        self.assertEqual(kayit2["duyulan_bicim"], "yemek sepetten")
        self.assertIn("yemek sepetten", duyulmus2)

    def test_interpol_ince_l(self):
        beklenenler = {
            "i": "INTERPOL'ü",
            "e": "INTERPOL'e",
            "de": "INTERPOL'de",
            "den": "INTERPOL'den",
            "in": "INTERPOL'ün",
            "le": "INTERPOL'le",
        }
        for ek, beklenen in beklenenler.items():
            with self.subTest(ek=ek):
                self.assertEqual(kirlet.ek_ekle("INTERPOL", "interpol", ek, kesme=True), beklenen)

    def test_doldur_yuva_ve_cumle_basi(self):
        tek_havuz = [
            {"terim": "Claude Code", "tur": "urun", "okunus": "klod kod", "duyulan": ["klod kod"]},
            {"terim": "fine-tune", "tur": "kavram", "okunus": "fayn tyun", "duyulan": ["fayn tyun"]},
        ]
        temiz, kullanilan = kirlet.doldur(
            "{kavram} yaparken {urun:e} geçtik.",
            tek_havuz,
            random.Random(7),
        )
        self.assertEqual(temiz, "Fine-tune yaparken Claude Code'a geçtik.")
        self.assertEqual(len(kullanilan), 2)
        self.assertEqual(kullanilan[0]["terim"], "fine-tune")
        self.assertEqual(kullanilan[1]["terim"], "Claude Code")
        self.assertEqual(kullanilan[1]["ek"], "e")
        self.assertEqual(kullanilan[1]["yuzey"], "Claude Code'a")


class TestKirletVeKurallar(unittest.TestCase):
    def test_ayni_tohumla_ayni_cikti(self):
        for p in ORNEK_PARAGRAFLAR:
            c1 = kirlet.ornek_uret(p, ORNEK_HAVUZ, random.Random(12345))
            c2 = kirlet.ornek_uret(p, ORNEK_HAVUZ, random.Random(12345))
            self.assertEqual(c1, c2)

        # Farklı tohumlarla farklı çıktı üretir
        farkli_var = any(
            kirlet.ornek_uret(ORNEK_PARAGRAFLAR[2], ORNEK_HAVUZ, random.Random(s))
            != kirlet.ornek_uret(ORNEK_PARAGRAFLAR[2], ORNEK_HAVUZ, random.Random(s + 1))
            for s in range(10)
        )
        self.assertTrue(farkli_var)

    def test_kendini_duzeltmede_y_hedefte_olmaz(self):
        bulunan_kd = 0
        for seed in range(250):
            rng = random.Random(seed)
            p = ORNEK_PARAGRAFLAR[seed % len(ORNEK_PARAGRAFLAR)]
            ornek = kirlet.ornek_uret(
                p,
                ORNEK_HAVUZ,
                rng,
                ayar={"temiz_birak": False, "kendini_duzeltme": True},
            )
            hedef = ornek["messages"][-1]["content"]
            hedef_kucuk = kirlet.tr_lower(hedef)
            for islem in ornek["meta"]["islemler"]:
                if islem["tur"] in kirlet.KENDINI_DUZELTME_TURLERI:
                    bulunan_kd += 1
                    if islem["tur"] == "yeniden_baslama":
                        kontrol_listesi = islem.get("yanlis_kelimeler", [])
                    else:
                        kontrol_listesi = islem.get("yanlislar") or [islem["yanlis"]]
                    for yanlis_ham in kontrol_listesi:
                        yanlis = kirlet.tr_lower(yanlis_ham)
                        self.assertIsNone(
                            re.search(rf"(?<!\w){re.escape(yanlis)}(?!\w)", hedef_kucuk),
                            f"{islem['tur']} içindeki vazgeçilen Y ({yanlis!r}) hedefte yer aldı: {hedef!r}",
                        )
        self.assertGreater(bulunan_kd, 200)

    def test_not_yok_kurali_tum_senaryolar(self):
        tek_havuz = [
            {"terim": "Claude Code", "tur": "urun", "okunus": "klod kod", "duyulan": ["klod kod"]},
        ]
        p = {"id": "k1", "tur": "test", "konu": "test", "metin": "Dün {urun:e} geçtim."}

        # 1) Sistem mesajı yok -> hedefte duyulan biçim kalmalı + not_yok_kurali yazılmalı
        o_yok = kirlet.ornek_uret(
            p,
            tek_havuz,
            random.Random(42),
            ayar={"temiz_birak": False, "terim_duyulma_olasiligi": 1.0, "sistem_modu": "yok", "kendini_duzeltme": False},
        )
        self.assertEqual(len(o_yok["messages"]), 2)
        self.assertEqual(o_yok["messages"][-1]["content"], "Dün klod koda geçtim.")
        not_yok_kayitlari = [i for i in o_yok["meta"]["islemler"] if i["tur"] == "not_yok_kurali"]
        self.assertEqual(len(not_yok_kayitlari), 1)
        self.assertEqual(not_yok_kayitlari[0]["neden"], "sistem_mesaji_yok")

        # 2) Yalnız yönerge (not yok) -> hedefte duyulan biçim kalmalı
        o_yalniz = kirlet.ornek_uret(
            p,
            tek_havuz,
            random.Random(42),
            ayar={"temiz_birak": False, "terim_duyulma_olasiligi": 1.0, "sistem_modu": "yalniz_yonerge", "kendini_duzeltme": False},
        )
        self.assertEqual(o_yalniz["messages"][0]["content"], kirlet.SABIT_YONERGE)
        self.assertEqual(o_yalniz["messages"][-1]["content"], "Dün klod koda geçtim.")
        not_yok_kayitlari = [i for i in o_yalniz["meta"]["islemler"] if i["tur"] == "not_yok_kurali"]
        self.assertEqual(len(not_yok_kayitlari), 1)
        self.assertEqual(not_yok_kayitlari[0]["neden"], "not_yok")

        # 3) Not var ama ilgili terim notta yok -> hedefte duyulan biçim kalmalı (cümle başı büyük harf!)
        temiz = "Claude Code'a dün geçtim."
        islemler = [
            {
                "tur": "terim_duyulma",
                "terim": "Claude Code",
                "terim_turu": "urun",
                "ek": "e",
                "temiz_bicim": "Claude Code'a",
                "duyulan": "klod kod",
                "duyulan_bicim": "klod koda",
            }
        ]
        sys_baska_not = f"{kirlet.SABIT_YONERGE}\n\nKullanıcının notları:\nSözlük: Obsidian, Nvidia"
        hedef_baska, yeni_isl = kirlet.not_yok_kuralini_uygula(temiz, sys_baska_not, islemler)
        self.assertEqual(hedef_baska, "Klod koda dün geçtim.")
        self.assertEqual(yeni_isl[-1]["tur"], "not_yok_kurali")
        self.assertEqual(yeni_isl[-1]["neden"], "terim_notta_yok")

        # 4) Not var VE terim notta var -> hedef temiz metin olarak kalır
        sys_dogru_not = f"{kirlet.SABIT_YONERGE}\n\nKullanıcının notları:\nSözlük: Claude Code, Obsidian"
        hedef_dogru, yeni_isl2 = kirlet.not_yok_kuralini_uygula(temiz, sys_dogru_not, islemler)
        self.assertEqual(hedef_dogru, temiz)
        self.assertFalse(any(i["tur"] == "not_yok_kurali" for i in yeni_isl2))

    def test_hedef_her_zaman_temiz_veya_not_yok_kuralina_esit(self):
        for seed in range(200):
            rng = random.Random(1000 + seed)
            p = ORNEK_PARAGRAFLAR[seed % len(ORNEK_PARAGRAFLAR)]
            ornek = kirlet.ornek_uret(p, ORNEK_HAVUZ, rng)
            meta = ornek["meta"]
            hedef = ornek["messages"][-1]["content"]
            ham = ornek["messages"][-2]["content"]
            temiz_ref = meta["temiz_referans"]

            if meta["temiz_ornek"]:
                self.assertEqual(ham, temiz_ref)
                self.assertEqual(hedef, temiz_ref)
                self.assertEqual(meta["islemler"], [])
            else:
                # Beklenen hedefi bağımsız olarak temiz_ref + not_yok_kurali kayıtlarından yeniden kur
                beklenen = temiz_ref
                for islem in meta["islemler"]:
                    if islem["tur"] == "not_yok_kurali":
                        beklenen = beklenen.replace(islem["temiz_bicim"], islem["hedef_bicim"], 1)
                self.assertEqual(hedef, beklenen)

    def test_tum_islem_turleri_ve_not_kaliplari_cesitli(self):
        gorulen_turler = set()
        gorulen_asr_alt = set()
        gorulen_not_kaliplari = set()

        for seed in range(300):
            rng = random.Random(2000 + seed)
            p = ORNEK_PARAGRAFLAR[seed % len(ORNEK_PARAGRAFLAR)]
            ornek = kirlet.ornek_uret(p, ORNEK_HAVUZ, rng)
            for islem in ornek["meta"]["islemler"]:
                gorulen_turler.add(islem["tur"])
                if islem["tur"] == "asr_bicim":
                    gorulen_asr_alt.add(islem["alt_tur"])

            if ornek["meta"]["not_var"]:
                not_bolumu = ornek["messages"][0]["content"].split("Kullanıcının notları:\n", 1)[1]
                if any(not_bolumu.startswith(b) for b in ("Sözlük:", "Terimler:", "Özel adlar:", "Doğru yazımlar:")):
                    gorulen_not_kaliplari.add("tek_satir_sozluk")
                if "dersem" in not_bolumu:
                    gorulen_not_kaliplari.add("dersem")
                if "→" in not_bolumu or "->" in not_bolumu:
                    gorulen_not_kaliplari.add("ok_isareti")
                if "dediğim şey" in not_bolumu:
                    gorulen_not_kaliplari.add("dedigim_sey")
                if "diye bir şey duyarsan" in not_bolumu:
                    gorulen_not_kaliplari.add("duyarsan")
                if "Mikrofon " in not_bolumu:
                    gorulen_not_kaliplari.add("mikrofon")
                if "gibi duyuluyor)" in not_bolumu:
                    gorulen_not_kaliplari.add("parantez")
                if any(k in not_bolumu for k in ("Konuşurken ", "Metinde ", "Not olarak ekleyeyim:")):
                    gorulen_not_kaliplari.add("cumle_ici")
                if re.search(r"^- .+ [=:] .+", not_bolumu, flags=re.M):
                    gorulen_not_kaliplari.add("esittir")
                if re.search(r"^[-*] [^\n=:()]+$", not_bolumu, flags=re.M):
                    gorulen_not_kaliplari.add("madde_yalniz")

        beklenen_ana = {"dolgu", "tekrar", "yarim_kelime", "kendini_duzeltme", "asr_bicim", "terim_duyulma", "not_yok_kurali"}
        self.assertTrue(beklenen_ana.issubset(gorulen_turler), f"Eksik işlem türleri: {beklenen_ana - gorulen_turler}")
        self.assertGreaterEqual(len(gorulen_asr_alt), 7)
        self.assertGreaterEqual(len(gorulen_not_kaliplari), 8, f"Bulunan not kalıpları: {gorulen_not_kaliplari}")

    def test_dagilimlar_ve_zorluk_dengesi(self):
        n = 600
        rng = random.Random(2026)
        mod_sayac = {"yonerge_ve_not": 0, "yalniz_yonerge": 0, "yok": 0}
        temiz_sayac = 0
        agir_sayac = 0
        kd_sayac = 0
        islem_sayilari = []
        kisa_sayilari = []
        uzun_sayilari = []

        for i in range(n):
            p = ORNEK_PARAGRAFLAR[i % len(ORNEK_PARAGRAFLAR)]
            ornek = kirlet.ornek_uret(p, ORNEK_HAVUZ, rng)
            meta = ornek["meta"]
            mod_sayac[meta["sistem_modu"]] += 1

            # Mesaj yapısı kontrolü
            msgs = ornek["messages"]
            if meta["sistem_modu"] == "yok":
                self.assertEqual([m["role"] for m in msgs], ["user", "assistant"])
            else:
                self.assertEqual([m["role"] for m in msgs], ["system", "user", "assistant"])
                self.assertTrue(msgs[0]["content"].startswith(kirlet.SABIT_YONERGE))

            bozma_sayisi = sum(1 for isl in meta["islemler"] if isl["tur"] != "not_yok_kurali")
            islem_sayilari.append(bozma_sayisi)
            if meta["temiz_ornek"]:
                temiz_sayac += 1
            else:
                if meta["agir"]:
                    agir_sayac += 1
                    self.assertGreaterEqual(bozma_sayisi, 8)
                else:
                    if p["id"] == "t01-0001":
                        kisa_sayilari.append(bozma_sayisi)
                    elif p["id"] == "t01-0006":
                        uzun_sayilari.append(bozma_sayisi)

            if any(isl["tur"] in kirlet.KENDINI_DUZELTME_TURLERI for isl in meta["islemler"]):
                kd_sayac += 1

        # Sistem mesajı dağılımı: %55 / %25 / %20 (±%6 tolerans)
        self.assertAlmostEqual(mod_sayac["yonerge_ve_not"] / n, 0.55, delta=0.06)
        self.assertAlmostEqual(mod_sayac["yalniz_yonerge"] / n, 0.25, delta=0.06)
        self.assertAlmostEqual(mod_sayac["yok"] / n, 0.20, delta=0.06)

        # %8 temiz (±%4), %15 ağır (±%5)
        self.assertAlmostEqual(temiz_sayac / n, 0.08, delta=0.04)
        self.assertAlmostEqual(agir_sayac / n, 0.15, delta=0.05)

        # Kendini düzeltme >= %30
        self.assertGreaterEqual(kd_sayac / n, 0.30)

        # Ortalama işlem sayısı 3–6 arası; kısa < uzun
        ort = sum(islem_sayilari) / n
        self.assertTrue(3.0 <= ort <= 6.0, f"Ortalama işlem sayısı beklenti dışı: {ort:.2f}")
        self.assertLess(sum(kisa_sayilari) / len(kisa_sayilari), sum(uzun_sayilari) / len(uzun_sayilari))


class TestKirleticiV11(unittest.TestCase):
    def test_duzeltme_zincir_elle_ornekler(self):
        """duzeltme_zincir: en az 3 elle örnek, 2-3 adım, Y'ler birbirinden farklı ve hedefte yok."""
        ornekler = [
            "Perşembe gelirim.",
            "Dün {urun:i} kurdum ama biraz takıldım.",
            "Akşam metroyla ofise geçip yeni raporu inceleyeceğim.",
            "Temmuz ayında küçük bir toplantı planlayalım.",
        ]
        for idx, metin in enumerate(ornekler):
            for adim in (2, 3):
                with self.subTest(ornek=idx, adim=adim):
                    ornek = kirlet.ornek_uret(
                        metin,
                        ORNEK_HAVUZ,
                        random.Random(100 + idx * 10 + adim),
                        ayar={
                            "temiz_birak": False,
                            "duzeltme_turu": "duzeltme_zincir",
                            "zincir_uzunluk": adim,
                            "buyuk_harf": False,
                            "sistem_modu": "yonerge_ve_not",
                        },
                    )
                    hedef = ornek["messages"][-1]["content"]
                    hedef_kucuk = kirlet.tr_lower(hedef)
                    zincirler = [i for i in ornek["meta"]["islemler"] if i["tur"] == "duzeltme_zincir"]
                    self.assertEqual(len(zincirler), 1)
                    z = zincirler[0]
                    self.assertEqual(z["adim_sayisi"], adim)
                    self.assertEqual(len(z["yanlislar"]), adim)
                    self.assertEqual(len({kirlet.tr_lower(y) for y in z["yanlislar"]}), adim)
                    for y in z["yanlislar"]:
                        yk = kirlet.tr_lower(y)
                        self.assertNotEqual(yk, kirlet.tr_lower(z["dogru"]))
                        self.assertIsNone(
                            re.search(rf"(?<!\w){re.escape(yk)}(?!\w)", hedef_kucuk),
                            f"Zincirdeki vazgeçilen {yk!r} hedefte sızdı: {hedef!r}",
                        )

    def test_sayi_duzeltme_elle_ornekler_ve_x_koruma(self):
        """sayi_duzeltme: en az 3 elle örnek (rakam, çok kelimeli yazı, zincir); X birebir korunur, Y sızmaz."""
        # Yazılı sayı çözümleyici ve üretici doğrulaması
        self.assertEqual(kirlet._turkce_yazi_sayi_coz(["iki", "bin", "dört", "yüz"]), 2400)
        self.assertEqual(kirlet._turkce_yazi_sayi_coz(["beş", "yüz", "elli"]), 550)
        self.assertEqual(kirlet._int_to_turkce(2400), "iki bin dört yüz")
        self.assertEqual(kirlet._int_to_turkce(550), "beş yüz elli")
        self.assertIsNone(kirlet._turkce_yazi_sayi_coz(["iki", "üç"]))

        ornekler = [
            ("Beş yüz elli lira ödedik.", "beş yüz elli"),
            ("Projede iki bin dört yüz satır kod yazdık.", "iki bin dört yüz"),
            ("Yarın saat 15'te toplantı başlayacak.", "15'te"),
            ("Toplam 2.400 kişi etkinliğe katıldı.", "2.400"),
            ("Bu ay satışlarda %25 artış gördük.", "%25"),
        ]
        for idx, (metin, beklenen_x) in enumerate(ornekler):
            for zincir_uz in (1, 2):
                with self.subTest(ornek=metin, zincir_uz=zincir_uz):
                    ornek = kirlet.ornek_uret(
                        metin,
                        ORNEK_HAVUZ,
                        random.Random(300 + idx * 17 + zincir_uz),
                        ayar={
                            "temiz_birak": False,
                            "duzeltme_turu": "sayi_duzeltme",
                            "zincir_uzunluk": zincir_uz,
                            "buyuk_harf": False,
                        },
                    )
                    ham = ornek["messages"][-2]["content"]
                    hedef = ornek["messages"][-1]["content"]
                    hedef_kucuk = kirlet.tr_lower(hedef)

                    self.assertEqual(hedef, metin)
                    self.assertIn(beklenen_x, hedef_kucuk)
                    # X sayısı ham metinde de korunur (kesme atılsa bile rakam/yazı gövdesi durur)
                    self.assertIn(beklenen_x.replace("'", ""), kirlet.tr_lower(ham).replace("'", ""))

                    kayitlar = [i for i in ornek["meta"]["islemler"] if i["tur"] == "sayi_duzeltme"]
                    self.assertEqual(len(kayitlar), 1)
                    k = kayitlar[0]
                    self.assertEqual(kirlet.tr_lower(k["dogru"]), beklenen_x)
                    self.assertEqual(len(k["yanlislar"]), zincir_uz)
                    self.assertEqual(len({kirlet.tr_lower(y) for y in k["yanlislar"]}), zincir_uz)
                    for y in k["yanlislar"]:
                        yk = kirlet.tr_lower(y)
                        self.assertIsNone(
                            re.search(rf"(?<!\w){re.escape(yk)}(?!\w)", hedef_kucuk),
                            f"Sayı düzeltmedeki vazgeçilen {yk!r} hedefte sızdı: {hedef!r}",
                        )

        # Özellikle "Y1 yok Y2 yok dur X" biçiminde X'in tamamen korunduğunu doğrula
        yok_dur_goruldu = False
        for seed in range(60):
            yeni, kayit = kirlet._sayi_duzeltme_uygula(
                "Bütçeye iki bin dört yüz lira ayırdık.",
                "Bütçeye iki bin dört yüz lira ayırdık.",
                [],
                random.Random(seed),
                [],
                zincir_uzunluk=2,
            )
            self.assertIsNotNone(kayit)
            self.assertEqual(kayit["dogru"], "iki bin dört yüz")
            self.assertIn("iki bin dört yüz", yeni)
            if kayit["isaretler"] == ["yok", "yok dur"]:
                yok_dur_goruldu = True
                self.assertIn("yok dur", kayit["eklenen"])
                for y in kayit["yanlislar"]:
                    self.assertNotIn(kirlet.tr_lower(y), "bütçeye iki bin dört yüz lira ayırdık.")
        self.assertTrue(yok_dur_goruldu, '"Y1 yok Y2 yok dur X" biçimi üretilmedi.')

    def test_sayi_duzeltme_bir_belirsiz_tanimlik_ve_birimler(self):
        """'bir'/'Bir' belirsiz tanımlıkta hedef olmaz; yalnız ölçü/sayılabilir birim veya birleşik sayıda seçilir."""
        # 1) Belirsiz tanımlık veya yasaklı bağlamlar: sayi_duzeltme hedefi OLMAMALI
        tanimlik_cumleleri = [
            "Bu konuyla ilgili bir örnek verelim.",
            "Bugün bir şey yetiştiremedim.",
            "Bir dahaki sefere daha erken çıkarız.",
            "Kısa bir görüşme yapıp bir soru soralım.",
            "Tek bir kelime bile söylemeden çıktı.",
            "Her bir gün aynı işi yapıyoruz.",
            "Bunu yaparım bir, saat kaç oldu?",
        ]
        for cumle in tanimlik_cumleleri:
            with self.subTest(tanimlik=cumle):
                for seed in range(20):
                    yeni, kayit = kirlet._sayi_duzeltme_uygula(cumle, cumle, [], random.Random(seed), [])
                    self.assertIsNone(kayit, f"Belirsiz 'bir' yanlışlıkla hedef seçildi: {cumle!r} -> {kayit!r}")
                    self.assertEqual(yeni, cumle)

        # 2) Ölçü / sayılabilir birimle 'bir' ve 'Bir': hedef seçilmeli
        birim_cumleleri = [
            ("Bir saat bekledim.", "Bir"),
            ("Yalnız bir dakika sürdü.", "bir"),
            ("İzin bir gün uzadı.", "bir"),
            ("Bir hafta sonra görüşürüz.", "Bir"),
            ("Proje bir ay içinde biter.", "bir"),
            ("Burada bir yıl kaldık.", "bir"),
            ("Manavdan bir kilo elma aldım.", "bir"),
            ("Tarifte bir gram tuz yazıyor.", "bir"),
            ("Dolapta bir litre süt var.", "bir"),
            ("Kumaştan bir metre kestik.", "bir"),
            ("Fiyatı bir lira düştü.", "bir"),
            ("Ücret bir TL arttı.", "bir"),
            ("Salona bir kişi daha geldi.", "bir"),
            ("Masadan bir tane kalem aldım.", "bir"),
            ("Depoda bir adet cihaz kaldı.", "bir"),
            ("Bu yolu bir kez denedik.", "bir"),
            ("Toplantıyı bir sefer erteledik.", "bir"),
            ("Lokantada bir porsiyon çorba söyledik.", "bir"),
            ("Bir buçuk saat yürüdük.", "Bir buçuk"),
        ]
        for cumle, beklenen_x in birim_cumleleri:
            with self.subTest(birim=cumle):
                yeni, kayit = kirlet._sayi_duzeltme_uygula(
                    cumle, cumle, [], random.Random(42), [], zincir_uzunluk=2
                )
                self.assertIsNotNone(kayit, f"Birimli 'bir' hedef seçilmedi: {cumle!r}")
                self.assertEqual(kayit["dogru"], beklenen_x)
                self.assertIn(kirlet.tr_lower(beklenen_x), kirlet.tr_lower(yeni))
                for y in kayit["yanlislar"]:
                    self.assertNotIn(kirlet.tr_lower(y), kirlet.tr_lower(cumle))
                    if beklenen_x.lower() == "bir":
                        # Tek kelimelik 'bir' için Y'ler tek basamaklı (on bir üretmemeli)
                        self.assertEqual(len(y.split()), 1, f"'bir' için çok kelimeli Y üretildi: {y!r}")

        # 3) Başka sayı kelimesiyle birleşik 'bir': "yüz bir", "bin bir", "yirmi bir", "bir milyon"
        birlesik_cumleler = [
            ("Listede yüz bir kayıt var.", "yüz bir", (100, 999)),
            ("Toplam bin bir kişi katıldı.", "bin bir", (1000, 9999)),
            ("Sınıfta yirmi bir öğrenci vardı.", "yirmi bir", (10, 99)),
            ("Bütçe bir milyon lirayı geçti.", "bir milyon", (1_000_000, 999_999_999)),
        ]
        for cumle, beklenen_x, (alt, ust) in birlesik_cumleler:
            with self.subTest(birlesik=cumle):
                for seed in range(15):
                    _, kayit = kirlet._sayi_duzeltme_uygula(
                        cumle, cumle, [], random.Random(seed), [], zincir_uzunluk=2
                    )
                    self.assertIsNotNone(kayit)
                    self.assertEqual(kirlet.tr_lower(kayit["dogru"]), beklenen_x)
                    self.assertEqual(len(kayit["yanlislar"]), 2)
                    for y in kayit["yanlislar"]:
                        self.assertGreaterEqual(len(y.split()), 2, f"Çok kelimeli Y bekleniyordu: {y!r}")
                        y_deger = kirlet._turkce_yazi_sayi_coz(y.split())
                        self.assertIsNotNone(y_deger)
                        self.assertTrue(
                            alt <= y_deger <= ust,
                            f"{beklenen_x!r} için Y ({y!r}={y_deger}) aynı büyüklükte [{alt}, {ust}] değil",
                        )

    def test_sayi_duzeltme_cok_kelimeli_oncelik_ve_ayni_buyukluk(self):
        """Çok kelimeli hedef tek kelimelik hedefe göre öncelikli olur; Y'ler aynı büyüklükte çok kelimelidir."""
        karma_ornekler = [
            ("Bir saat içinde bin sekiz yüz lira harcadık.", "bin sekiz yüz", (1000, 9999)),
            ("Üç kişi iki bin yedi yüz elli lira topladı.", "iki bin yedi yüz elli", (1000, 9999)),
            ("Yarın 5 kişiyle iki bin dört yüz sayfa inceleyeceğiz.", "iki bin dört yüz", (1000, 9999)),
            ("Dört kişi on üç otuz gibi ofiste olacak.", "on üç otuz", None),
            ("Saat on dört kırk beş gibi iki kişi gelecek.", "on dört kırk beş", None),
        ]
        for cumle, beklenen_x, aralik in karma_ornekler:
            with self.subTest(cumle=cumle):
                for seed in range(30):
                    yeni, kayit = kirlet._sayi_duzeltme_uygula(
                        cumle, cumle, [], random.Random(seed), [], zincir_uzunluk=2
                    )
                    self.assertIsNotNone(kayit)
                    self.assertEqual(
                        kirlet.tr_lower(kayit["dogru"]),
                        beklenen_x,
                        f"Çok kelimeli hedef ({beklenen_x!r}) yerine {kayit['dogru']!r} seçildi",
                    )
                    self.assertIn(beklenen_x, kirlet.tr_lower(yeni))
                    self.assertEqual(len(kayit["yanlislar"]), 2)
                    for y in kayit["yanlislar"]:
                        self.assertGreaterEqual(
                            len(y.split()),
                            2,
                            f"Çok kelimeli hedef {beklenen_x!r} için tek kelimelik Y üretildi: {y!r}",
                        )
                        self.assertIsNone(
                            re.search(rf"(?<!\w){re.escape(kirlet.tr_lower(y))}(?!\w)", kirlet.tr_lower(cumle)),
                            f"Y ({y!r}) temiz cümlede sızdı: {cumle!r}",
                        )
                        if aralik is not None:
                            y_val = kirlet._turkce_yazi_sayi_coz(y.split())
                            self.assertIsNotNone(y_val, f"Y sayıya çözülemedi: {y!r}")
                            self.assertTrue(
                                aralik[0] <= y_val <= aralik[1],
                                f"{beklenen_x!r} için Y ({y!r}={y_val}) aynı büyüklük aralığında {aralik} değil",
                            )

        # Yaklaşık aralık ifadeleri ("yirmi otuz kişi", "beş on dakika") saat sanılmamalı
        for yaklasik in ("Yirmi otuz kişi geldi.", "Beş on dakika bekledik."):
            adaylar = kirlet._sayi_adaylari_bul(yaklasik, kirlet.tr_lower(yaklasik), [], random.Random(7))
            hedefler = [kirlet.tr_lower(a[2]) for a in adaylar]
            self.assertNotIn("yirmi otuz", hedefler)
            self.assertNotIn("beş on", hedefler)

        # "bin beş yüz yok iki bin yok dur bin sekiz yüz" benzeri zincir doğrulaması
        zincir_goruldu = False
        for seed in range(60):
            _, kayit = kirlet._sayi_duzeltme_uygula(
                "Fatura bin sekiz yüz lira tuttu.",
                "Fatura bin sekiz yüz lira tuttu.",
                [],
                random.Random(seed),
                [],
                zincir_uzunluk=2,
            )
            self.assertIsNotNone(kayit)
            self.assertEqual(kayit["dogru"], "bin sekiz yüz")
            for y in kayit["yanlislar"]:
                self.assertGreaterEqual(len(y.split()), 2)
                self.assertTrue(1000 <= kirlet._turkce_yazi_sayi_coz(y.split()) <= 9999)
            if kayit["isaretler"] == ["yok", "yok dur"]:
                zincir_goruldu = True
        self.assertTrue(zincir_goruldu)

    def test_obek_vazgecme_elle_ornekler(self):
        """obek_vazgecme: en az 3 elle örnek, vazgeçilen öneri ve işaret hedefte yok."""
        ornekler = [
            "Evde film izleyelim.",
            "Yarın sabah ofiste toplantı yapacağız.",
            "Akşam markete uğrayıp ekmek alacağım.",
            "Yeni raporu akşam ekiple paylaşırım.",
        ]
        gorulen_isaretler = set()
        for idx, metin in enumerate(ornekler):
            for s in range(12):
                ornek = kirlet.ornek_uret(
                    metin,
                    ORNEK_HAVUZ,
                    random.Random(500 + idx * 30 + s),
                    ayar={
                        "temiz_birak": False,
                        "duzeltme_turu": "obek_vazgecme",
                        "buyuk_harf": False,
                    },
                )
                hedef = ornek["messages"][-1]["content"]
                hedef_kucuk = kirlet.tr_lower(hedef)
                self.assertEqual(hedef, metin)
                kayitlar = [i for i in ornek["meta"]["islemler"] if i["tur"] == "obek_vazgecme"]
                self.assertEqual(len(kayitlar), 1)
                k = kayitlar[0]
                self.assertIn(k["isaret"], kirlet.VAZGECME_ISARETLERI)
                gorulen_isaretler.add(k["isaret"])
                self.assertNotIn(kirlet.tr_lower(k["isaret"]), hedef_kucuk)
                self.assertNotIn(kirlet.tr_lower(k["yanlis"]), hedef_kucuk)
                for yk in k["yanlis_kelimeler"]:
                    self.assertIsNone(
                        re.search(rf"(?<!\w){re.escape(kirlet.tr_lower(yk))}(?!\w)", hedef_kucuk),
                        f"Vazgeçilen kelime {yk!r} hedefte yer aldı: {hedef!r}",
                    )
        self.assertEqual(gorulen_isaretler, set(kirlet.VAZGECME_ISARETLERI))

    def test_yeniden_baslama_elle_ornekler(self):
        """yeniden_baslama: en az 3 elle örnek, ilk 2-6 kelime + yeniden başlama işareti + tam cümle."""
        ornekler = [
            "Perşembe sabah saat 10'da kısa bir görüşme yapıp ekranları kontrol edeceğiz.",
            "Bu dosyanın ilk satırındaki sütunları başka ekipten biri anlayacak biçimde açıkla.",
            "Yarın sabah ofise geçip yeni raporu ekiple tek tek inceleyeceğim.",
        ]
        gorulen_isaretler = set()
        farkli_goruldu = False
        for idx, metin in enumerate(ornekler):
            for s in range(15):
                ornek = kirlet.ornek_uret(
                    metin,
                    ORNEK_HAVUZ,
                    random.Random(700 + idx * 40 + s),
                    ayar={
                        "temiz_birak": False,
                        "duzeltme_turu": "yeniden_baslama",
                        "buyuk_harf": False,
                    },
                )
                hedef = ornek["messages"][-1]["content"]
                hedef_kucuk = kirlet.tr_lower(hedef)
                self.assertEqual(hedef, metin)
                kayitlar = [i for i in ornek["meta"]["islemler"] if i["tur"] == "yeniden_baslama"]
                self.assertEqual(len(kayitlar), 1)
                k = kayitlar[0]
                self.assertIn(k["isaret"], kirlet.YENIDEN_BASLAMA_ISARETLERI)
                gorulen_isaretler.add(k["isaret"])
                self.assertTrue(2 <= len(k["on_kisim"].split()) <= 6)
                self.assertNotIn(kirlet.tr_lower(k["isaret"]), hedef_kucuk)
                if k["farkli"]:
                    farkli_goruldu = True
                    for yk in k["yanlis_kelimeler"]:
                        self.assertIsNone(
                            re.search(rf"(?<!\w){re.escape(kirlet.tr_lower(yk))}(?!\w)", hedef_kucuk)
                        )
        self.assertEqual(gorulen_isaretler, set(kirlet.YENIDEN_BASLAMA_ISARETLERI))
        self.assertTrue(farkli_goruldu)

    def test_cumle_arasi_duzeltme_elle_ornekler(self):
        """cumle_arasi_duzeltme: en az 3 elle örnek (-deydi/-teydi ve 'dedim ya, yanlış' dahil)."""
        ornekler = [
            "Toplantı dün Kadıköy'deydi.",
            "Görüşme salı ofisteydi ama erkene çektik.",
            "Dün {urun:i} kurdum, sonuçlar temiz çıktı.",
            "Akşam metroyla eve dönerim.",
        ]
        dedim_ya_goruldu = False
        noktali_goruldu = False
        for idx, metin in enumerate(ornekler):
            for s in range(15):
                ornek = kirlet.ornek_uret(
                    metin,
                    ORNEK_HAVUZ,
                    random.Random(900 + idx * 40 + s),
                    ayar={
                        "temiz_birak": False,
                        "duzeltme_turu": "cumle_arasi_duzeltme",
                        "buyuk_harf": False,
                        "sistem_modu": "yonerge_ve_not",
                    },
                )
                hedef = ornek["messages"][-1]["content"]
                hedef_kucuk = kirlet.tr_lower(hedef)
                kayitlar = [i for i in ornek["meta"]["islemler"] if i["tur"] == "cumle_arasi_duzeltme"]
                self.assertEqual(len(kayitlar), 1)
                k = kayitlar[0]
                yk = kirlet.tr_lower(k["yanlis"])
                self.assertIsNone(
                    re.search(rf"(?<!\w){re.escape(yk)}(?!\w)", hedef_kucuk),
                    f"Cümle arası düzeltmedeki Y ({yk!r}) hedefte yer aldı: {hedef!r}",
                )
                if "dedim ya" in k["eklenen"]:
                    dedim_ya_goruldu = True
                if ". " in k["eklenen"]:
                    noktali_goruldu = True
        self.assertTrue(dedim_ya_goruldu)
        self.assertTrue(noktali_goruldu)

    def test_buyuk_harf_elle_ornekler(self):
        """buyuk_harf: en az 3 elle örnek, tüm ham girdi Türkçe büyük harf, hedef normal yazım."""
        ornekler = [
            "İstanbul'da ılık bir akşam yürüyüşü yaptık.",
            "İşi bitirince ışıkları kapatıp çıkalım.",
            "Perşembe günü raporu müdüre göndereceğim.",
        ]
        for idx, metin in enumerate(ornekler):
            with self.subTest(ornek=metin):
                ornek = kirlet.ornek_uret(
                    metin,
                    ORNEK_HAVUZ,
                    random.Random(1200 + idx),
                    ayar={"temiz_birak": False, "buyuk_harf": True},
                )
                ham = ornek["messages"][-2]["content"]
                hedef = ornek["messages"][-1]["content"]
                self.assertEqual(hedef, metin)
                self.assertEqual(ham, kirlet.tr_upper(ham))
                self.assertNotEqual(hedef, kirlet.tr_upper(hedef))
                self.assertTrue(any(i["tur"] == "buyuk_harf" for i in ornek["meta"]["islemler"]))

    def test_yeni_duzeltme_isaretleri_gorulur(self):
        """Tüm 9 yeni düzeltme işareti v1.1 üretiminde yer alır."""
        gorulen = set()
        rng = random.Random(4242)
        for i in range(600):
            p = ORNEK_PARAGRAFLAR[i % len(ORNEK_PARAGRAFLAR)]
            ornek = kirlet.ornek_uret(
                p,
                ORNEK_HAVUZ,
                rng,
                ayar={"temiz_birak": False, "kendini_duzeltme": True, "buyuk_harf": False},
            )
            for isl in ornek["meta"]["islemler"]:
                if isl["tur"] in kirlet.KENDINI_DUZELTME_TURLERI:
                    if isinstance(isl.get("isaret"), str):
                        gorulen.add(isl["isaret"])
                    for m in isl.get("isaretler", []):
                        gorulen.add(m)
        eksik = set(kirlet.YENI_DUZELTME_ISARETLERI) - gorulen
        self.assertEqual(eksik, set(), f"Üretilmeyen yeni işaretler: {eksik}")

    def test_sey_tuzagi_korunur(self):
        """Anlam taşıyan 'şey' + ek ('şeyde', 'şeyle', 'şeyi', 'o şeyi', 'bir şey') ham ve hedefte korunur."""
        tuzak_cumleler = [
            ("Bu iş o şeyde kaldı, yarın tekrar bakarız.", "şeyde"),
            ("Aynı şeyle uğraşıp durmayalım, hızlıca geçelim.", "şeyle"),
            ("Masadaki şeyi bana uzatır mısın?", "şeyi"),
            ("Dün konuştuğumuz o şeyi unutma lütfen.", "o şeyi"),
            ("Bugün ofiste çok iş birikti, bir şey yetiştiremedim.", "bir şey"),
        ]
        for cumle, hedef_ifade in tuzak_cumleler:
            for seed in range(60):
                ornek = kirlet.ornek_uret(
                    cumle,
                    ORNEK_HAVUZ,
                    random.Random(1500 + seed),
                    ayar={"temiz_birak": False, "hedef_islem_sayisi": 6, "buyuk_harf": False},
                )
                ham_k = kirlet.tr_lower(ornek["messages"][-2]["content"])
                hedef_k = kirlet.tr_lower(ornek["messages"][-1]["content"])
                self.assertEqual(ornek["messages"][-1]["content"], cumle)
                self.assertIn(hedef_ifade, hedef_k)
                self.assertIn(
                    hedef_ifade,
                    ham_k,
                    f"Anlamlı {hedef_ifade!r} ham girdide bozuldu/silindi: {ham_k!r}",
                )
                # Dolgu 'şey' anlamlı 'şey'in hemen yanına gelmemeli
                self.assertIsNone(
                    re.search(r"\bşey[\s,]+(?:(?:o|bu|şu|bir|her|hiçbir)\s+)?şey\w*\b", ham_k),
                    f"Dolgu 'şey' anlamlı 'şey'in önüne eklendi: {ham_k!r}",
                )
                self.assertIsNone(
                    re.search(r"\bşey\w*[\s,]+şey\b", ham_k),
                    f"Dolgu 'şey' anlamlı 'şey'in arkasına eklendi: {ham_k!r}",
                )

    def test_v1_uyumlulugu_ayni_tohum_ayni_cikti(self):
        """ayar['surum'] = 'v1' ile v1 çıktısı aynı tohumla birebir aynı kalır."""
        import hashlib
        import json

        beklenen_v1_ozetler = [
            (0, "708a0c6ebf8e7e31"),
            (1, "d87871f2e4bb1f4c"),
            (2, "ac3ebe281b8379e4"),
            (3, "ad00f4944f30adf1"),
            (4, "708f46a62c4a9fdc"),
            (5, "5ffc7f745f55d2e1"),
            (6, "c5f3a1344f02ea35"),
            (7, "3c56f55df2216d84"),
            (8, "161b3e3f8f08d8b0"),
            (9, "81a66a7084c6c4b3"),
            (10, "f22d7d5471cdca25"),
            (11, "fac413c3e31d4b87"),
        ]
        v11_yalniz_turler = kirlet.YENI_DUZELTME_TURLERI | {"buyuk_harf"}
        for seed, beklenen_h in beklenen_v1_ozetler:
            p = ORNEK_PARAGRAFLAR[seed % len(ORNEK_PARAGRAFLAR)]
            c1 = kirlet.ornek_uret(p, ORNEK_HAVUZ, random.Random(seed), ayar={"surum": "v1"})
            c2 = kirlet.ornek_uret(p, ORNEK_HAVUZ, random.Random(seed), ayar={"surum": "v1"})
            self.assertEqual(c1, c2)
            ozet = hashlib.sha256(
                json.dumps(c1, ensure_ascii=False, sort_keys=True).encode("utf-8")
            ).hexdigest()[:16]
            self.assertEqual(ozet, beklenen_h, f"v1 çıktısı seed={seed} için değişti!")
            for isl in c1["meta"]["islemler"]:
                self.assertNotIn(isl["tur"], v11_yalniz_turler)

    def test_v11_oranlar_ve_tum_yeni_turler(self):
        """v1.1 oranları: ~%45 kendini düzeltme, bunun ~%60'ı yeni türler (1-5), ~%2 buyuk_harf."""
        havuz_paragraflar = list(ORNEK_PARAGRAFLAR) + [
            {
                "id": "t01-0007",
                "tur": "gunluk_not",
                "konu": "bütçe",
                "metin": "Bu ay bütçeye iki bin dört yüz lira ayırdık, beş yüz elli lirasını dün harcadık.",
            },
            {
                "id": "t01-0008",
                "tur": "whatsapp",
                "konu": "akşam planı",
                "metin": "Evde film izleyelim, sonra da saat 21'de kısa bir yürüyüş yaparız.",
            },
        ]
        n = 800
        rng = random.Random(202611)
        kd_ornek = 0
        yeni_ornek = 0
        bh_ornek = 0
        gorulen_turler = set()

        for i in range(n):
            p = havuz_paragraflar[i % len(havuz_paragraflar)]
            ornek = kirlet.ornek_uret(p, ORNEK_HAVUZ, rng)
            islemler = ornek["meta"]["islemler"]
            for isl in islemler:
                gorulen_turler.add(isl["tur"])
            if any(i["tur"] in kirlet.KENDINI_DUZELTME_TURLERI for i in islemler):
                kd_ornek += 1
            if any(i["tur"] in kirlet.YENI_DUZELTME_TURLERI for i in islemler):
                yeni_ornek += 1
            if any(i["tur"] == "buyuk_harf" for i in islemler):
                bh_ornek += 1

        beklenen_yeni = kirlet.YENI_DUZELTME_TURLERI | {"buyuk_harf"}
        self.assertTrue(beklenen_yeni.issubset(gorulen_turler), f"Eksik v1.1 türleri: {beklenen_yeni - gorulen_turler}")
        self.assertAlmostEqual(kd_ornek / n, 0.45, delta=0.06)
        self.assertAlmostEqual(yeni_ornek / max(1, kd_ornek), 0.60, delta=0.08)
        self.assertTrue(0.005 <= bh_ornek / n <= 0.045, f"buyuk_harf oranı beklenti dışı: {bh_ornek / n:.3f}")


def _kelime_dizisi(metin: str) -> str:
    """Kesme işareti ve noktalama olmadan küçük harfli boşluklu kelime dizisi döndürür."""
    norm = kirlet.tr_lower(metin).replace("'", "").replace("’", "")
    return " ".join(re.findall(r"[a-zçğıöşüâîû0-9]+", norm))


class TestKirleticiV12(unittest.TestCase):
    def test_yanki_koruma_elle_ornekler(self):
        """yanki_koruma: 3 elle örnek — 1–3 cümle sonra işaretsiz yankı, hamda ve hedefte kalır."""
        ornekler = [
            (
                "Ama bunun bir sınırı var mı bilmiyorum. "
                "Şimdilik küçük bir veriyle test ediyoruz. "
                "Sonuçlar gelince tabloya bakıp karar vereceğiz. "
                "Akşam raporu ekiple paylaşırım."
            ),
            (
                "Bugün ofiste çok iş birikti, bir şey yetiştiremedim. "
                "Salı günü dokümanları hazırlayıp müdüre göndereceğim. "
                "Akşam metroyla eve dönerken markete uğrayacağım."
            ),
            (
                "Kişi filtresini seçince tablonun altındaki toplamlar değişmiyor. "
                "Önce tarih filtresiyle birlikte nasıl çalıştığına bak. "
                "İki seçim de uygulanmışken sonuçlar doğruysa öbür raporda dene. "
                "Orada birim olarak saat kullanıldığı için hesabı ayrıca gözden geçir."
            ),
        ]
        gorulen_bosluklar = set()
        for idx, metin in enumerate(ornekler):
            for s in range(15):
                tur_adi = "yankı_koruma" if (idx == 0 and s == 0) else "yanki_koruma"
                ornek = kirlet.ornek_uret(
                    metin,
                    ORNEK_HAVUZ,
                    random.Random(2100 + idx * 50 + s),
                    ayar={
                        "surum": "v1.2",
                        "temiz_birak": False,
                        "koruma_turu": tur_adi,
                        "buyuk_harf": False,
                    },
                )
                ham = ornek["messages"][-2]["content"]
                hedef = ornek["messages"][-1]["content"]
                kayitlar = [i for i in ornek["meta"]["islemler"] if i["tur"] == "yanki_koruma"]
                self.assertEqual(len(kayitlar), 1)
                k = kayitlar[0]
                eklenen = k["eklenen"]
                self.assertIn(k["aradaki_cumle_sayisi"], (1, 2, 3))
                gorulen_bosluklar.add(k["aradaki_cumle_sayisi"])
                # Eklenen cümle hedefte birebir ve hamda kelime sırasıyla korunur
                self.assertIn(eklenen, hedef)
                self.assertIn(_kelime_dizisi(eklenen), _kelime_dizisi(ham))
                # Kaynak cümle ve aradaki cümleler de hedefte kalır (silinmez)
                self.assertIn(k["kaynak_cumle"], hedef)
                for orijinal_cumle in (c[2] for c in kirlet._cumlelere_bol(metin)):
                    self.assertIn(orijinal_cumle, hedef)
                # Yankıda yeniden başlama / vazgeçme işareti bulunmaz
                eklenen_k = kirlet.tr_lower(eklenen)
                for yasak_isaret in kirlet.YENIDEN_BASLAMA_ISARETLERI + kirlet.VAZGECME_ISARETLERI_V12:
                    self.assertIsNone(
                        re.search(rf"(?<!\w){re.escape(yasak_isaret)}(?!\w)", eklenen_k),
                        f"yanki_koruma içine yasaklı işaret sızdı ({yasak_isaret!r}): {eklenen!r}",
                    )
        self.assertEqual(gorulen_bosluklar, {1, 2, 3})

    def test_soru_koruma_elle_ornekler(self):
        """soru_koruma: yalnız karşıdakine yöneltilmiş gerçek sorular; duraksama yok; 'Ne diyeyim?'/'Ne cevap vereyim?' yalnız sonda."""
        # Duraksama/hedge ifadeleri soru_koruma havuzunda bulunmamalı
        yasak_duraksamalar = {
            "nasıl anlatayım?",
            "bunu nasıl söyleyeyim?",
            "nasıl diyeyim?",
            "nasıl denir?",
            "ne bileyim?",
            "şöyle diyeyim?",
            "bu neydi?",
        }
        havuz_kucuk = {kirlet.tr_lower(s) for s in kirlet.SORU_KORUMA_CUMLELERI}
        self.assertEqual(havuz_kucuk & yasak_duraksamalar, set())
        self.assertEqual(set(kirlet.SORU_KORUMA_SONU_CUMLELERI), {"Ne diyeyim?", "Ne cevap vereyim?"})

        ornekler = [
            "Dün {urun:i} kurdum ama ayarlarda biraz zorlandım. Yarın tekrar deneyeceğim.",
            "Perşembe sabah saat 10'da kısa bir görüşme yapıp tüm ekranları kontrol edeceğiz. Sonra notları paylaşırız.",
            "Bugün ofiste çok iş birikti. Akşam metroyla eve dönerken markete uğrayacağım.",
        ]
        gorulen_sorular = set()
        for idx, metin in enumerate(ornekler):
            for s in range(60):
                ornek = kirlet.ornek_uret(
                    metin,
                    ORNEK_HAVUZ,
                    random.Random(2500 + idx * 80 + s),
                    ayar={
                        "surum": "v1.2",
                        "temiz_birak": False,
                        "koruma_turu": "soru_koruma",
                        "buyuk_harf": False,
                    },
                )
                ham = ornek["messages"][-2]["content"]
                hedef = ornek["messages"][-1]["content"]
                kayitlar = [i for i in ornek["meta"]["islemler"] if i["tur"] == "soru_koruma"]
                self.assertEqual(len(kayitlar), 1)
                k = kayitlar[0]
                eklenen = k["eklenen"]
                self.assertTrue(eklenen.endswith("?"), f"Soru işareti eksik: {eklenen!r}")
                self.assertNotIn(kirlet.tr_lower(eklenen), yasak_duraksamalar)
                self.assertIn(eklenen, hedef)
                self.assertIn(_kelime_dizisi(eklenen), _kelime_dizisi(ham))
                if eklenen in kirlet.SORU_KORUMA_SONU_CUMLELERI:
                    self.assertEqual(k["konum"], "son")
                    self.assertTrue(
                        hedef.endswith(eklenen),
                        f"Sonda zorunlu soru ({eklenen!r}) mesaj sonunda değil: {hedef!r}",
                    )
                    self.assertEqual(kirlet._cumlelere_bol(hedef)[-1][2], eklenen)
                    self.assertTrue(
                        _kelime_dizisi(ham).endswith(_kelime_dizisi(eklenen)),
                        f"Sonda zorunlu soru ({eklenen!r}) ham girdinin sonunda değil: {ham!r}",
                    )
                gorulen_sorular.add(eklenen)

        brief_sorulari = {
            "Sence ne olur?",
            "Sen ne düşünüyorsun?",
            "Ne yapayım şimdi?",
            "Bunu kime sorayım?",
            "Hangisini seçeyim?",
            "Yarın gelir misin?",
            "Ne diyeyim?",
            "Ne cevap vereyim?",
        }
        self.assertTrue(
            brief_sorulari.issubset(gorulen_sorular),
            f"Üretilmeyen brief soruları: {brief_sorulari - gorulen_sorular}",
        )

        # Çift koruma (koruma=2) uygulandığında da 'Ne diyeyim?' / 'Ne cevap vereyim?' mesajın sonunda kalır
        sonu_soru_cift_koruma = 0
        for s in range(250):
            ornek = kirlet.ornek_uret(
                ornekler[s % len(ornekler)],
                ORNEK_HAVUZ,
                random.Random(9000 + s),
                ayar={
                    "surum": "v1.2",
                    "temiz_birak": False,
                    "koruma": 2,
                    "buyuk_harf": False,
                },
            )
            hedef = ornek["messages"][-1]["content"]
            for isl in ornek["meta"]["islemler"]:
                if isl["tur"] == "soru_koruma" and isl["eklenen"] in kirlet.SORU_KORUMA_SONU_CUMLELERI:
                    sonu_soru_cift_koruma += 1
                    self.assertTrue(
                        hedef.endswith(isl["eklenen"]),
                        f"Çift korumada {isl['eklenen']!r} mesaj sonundan kaydı: {hedef!r}",
                    )
        self.assertGreater(sonu_soru_cift_koruma, 5)

    def test_duraksama_dolgulari_v12_hedefte_yok(self):
        """v1.2 duraksama dolguları ('nasıl diyeyim/denir/anlatayım', orta 'ne diyeyim') hamda var, hedefte yok."""
        beklenen_duraksamalar = {"nasıl diyeyim", "nasıl denir", "nasıl anlatayım", "ne diyeyim"}
        self.assertEqual(set(kirlet.DOLGULAR_ICI_V12_EK), beklenen_duraksamalar)

        paragraflar = [
            "Bugün ofiste çok iş birikti, salı günü dokümanları hazırlayıp müdüre göndereceğim.",
            "Perşembe sabah saat 10'da kısa bir görüşme yapıp tüm ekranları birlikte kontrol edeceğiz.",
            "Yeni sürümün hazırlıklarını bugün itibarıyla tamamladık, yarın ekiple paylaşacağız.",
        ]
        gorulen = set()
        for s in range(300):
            metin = paragraflar[s % len(paragraflar)]
            ornek = kirlet.ornek_uret(
                metin,
                ORNEK_HAVUZ,
                random.Random(7000 + s),
                ayar={
                    "surum": "v1.2",
                    "temiz_birak": False,
                    "koruma": False,
                    "kendini_duzeltme": False,
                    "hedef_islem_sayisi": 6,
                    "buyuk_harf": False,
                },
            )
            ham = ornek["messages"][-2]["content"]
            hedef = ornek["messages"][-1]["content"]
            ham_dizi = _kelime_dizisi(ham)
            hedef_dizi = _kelime_dizisi(hedef)
            for isl in ornek["meta"]["islemler"]:
                if isl["tur"] == "dolgu" and isl["dolgu"] in beklenen_duraksamalar:
                    dolgu = isl["dolgu"]
                    gorulen.add(dolgu)
                    self.assertIn(isl["konum"], ("cumle_ici", "virgul"))
                    self.assertIn(dolgu, ham_dizi)
                    self.assertNotIn(dolgu, hedef_dizi)
                    if dolgu == "ne diyeyim":
                        self.assertFalse(
                            ham_dizi.endswith("ne diyeyim"),
                            f"Dolgu 'ne diyeyim' mesaj sonunda eklendi: {ham!r}",
                        )
        self.assertEqual(gorulen, beklenen_duraksamalar)

    def test_anlamli_isaret_elle_ornekler(self):
        """anlamli_isaret: 3 elle örnek (ekleme) + mevcut cümle koruması, 7 sözcüğün tamamı."""
        ornekler = [
            "Salı günü dokümanları hazırlayıp müdüre göndereceğim. O da inceleyip onaylayacak.",
            "Yeni sürümün hazırlıklarını bugün tamamladık. Cuma günü sunuma çıkacağız.",
            "Dün {urun:i} kurdum, sonuçlar temiz görünüyor. Yarın ekipçe inceleyeceğiz.",
        ]
        gorulen_kelimeler = set()
        for idx, metin in enumerate(ornekler):
            for kel in kirlet.ANLAMLI_ISARET_KELIMELERI:
                with self.subTest(ornek=idx, kelime=kel):
                    ornek = kirlet.ornek_uret(
                        metin,
                        ORNEK_HAVUZ,
                        random.Random(3000 + idx * 30 + kirlet.ANLAMLI_ISARET_KELIMELERI.index(kel)),
                        ayar={
                            "surum": "v1.2",
                            "temiz_birak": False,
                            "koruma_turu": "anlamli_isaret",
                            "anlamli_isaret_modu": "ekleme",
                            "anlamli_isaret_kelime": kel,
                            "buyuk_harf": False,
                        },
                    )
                    ham = ornek["messages"][-2]["content"]
                    hedef = ornek["messages"][-1]["content"]
                    kayitlar = [i for i in ornek["meta"]["islemler"] if i["tur"] == "anlamli_isaret"]
                    self.assertEqual(len(kayitlar), 1)
                    k = kayitlar[0]
                    eklenen = k["eklenen"]
                    self.assertEqual(k["isaret_kelime"], kel)
                    self.assertIn(eklenen, hedef)
                    self.assertIn(_kelime_dizisi(eklenen), _kelime_dizisi(ham))
                    self.assertIsNotNone(
                        re.search(rf"(?<!\w){re.escape(kel)}(?!\w)", kirlet.tr_lower(eklenen))
                    )
                    gorulen_kelimeler.add(kel)
        self.assertEqual(gorulen_kelimeler, set(kirlet.ANLAMLI_ISARET_KELIMELERI))

        # Mevcut anlamlı işaret cümlelerinin hamda ve hedefte bozulmadan korunması
        mevcut_ornekler = [
            ("Bende o kitap yok. Yarın kütüphaneden bakarım.", "Bende o kitap yok.", "yok"),
            ("Hayır, gelmiyorum dedi. Bunun üzerine planı değiştirdik.", "Hayır, gelmiyorum dedi.", "hayır"),
            ("Pardon diyip geçti. Biz de yolumuza devam ettik.", "Pardon diyip geçti.", "pardon"),
            ("Biraz bekle, geliyorum. Çantamı alıp hemen çıkacağım.", "Biraz bekle, geliyorum.", "bekle"),
            ("Aslında fena değildi. Yine de biraz daha iyileştirebiliriz.", "Aslında fena değildi.", "aslında"),
        ]
        for idx, (metin, korunan_cumle, kel) in enumerate(mevcut_ornekler):
            for s in range(15):
                ornek = kirlet.ornek_uret(
                    metin,
                    ORNEK_HAVUZ,
                    random.Random(3500 + idx * 30 + s),
                    ayar={
                        "surum": "v1.2",
                        "temiz_birak": False,
                        "koruma_turu": "anlamli_isaret",
                        "anlamli_isaret_modu": "mevcut_koruma",
                        "anlamli_isaret_kelime": kel,
                        "hedef_islem_sayisi": 6,
                        "buyuk_harf": False,
                    },
                )
                ham = ornek["messages"][-2]["content"]
                hedef = ornek["messages"][-1]["content"]
                self.assertEqual(hedef, metin)
                self.assertIn(korunan_cumle, hedef)
                self.assertIn(_kelime_dizisi(korunan_cumle), _kelime_dizisi(ham))

    def test_silme_siniri_v12(self):
        """v1.2 silme sınırı: obek_vazgecme yalnız 5 açık işaretle; yeniden_baslama <=6 kelime ve hemen ardından."""
        izinli_vazgecme = {"vazgeçtim", "boş ver", "unut onu", "bunu sil", "neyse onu geç"}
        self.assertEqual(set(kirlet.VAZGECME_ISARETLERI_V12), izinli_vazgecme)

        # 1) obek_vazgecme: yalnız izinli 5 açık vazgeçme işareti
        vazgecme_ornekleri = [
            "Evde film izleyelim.",
            "Yarın sabah ofiste toplantı yapacağız.",
            "Yeni raporu akşam ekiple paylaşırım.",
        ]
        gorulen_vazgecme = set()
        for idx, metin in enumerate(vazgecme_ornekleri):
            for s in range(15):
                ornek = kirlet.ornek_uret(
                    metin,
                    ORNEK_HAVUZ,
                    random.Random(4000 + idx * 30 + s),
                    ayar={
                        "surum": "v1.2",
                        "temiz_birak": False,
                        "koruma": False,
                        "duzeltme_turu": "obek_vazgecme",
                        "buyuk_harf": False,
                    },
                )
                kayitlar = [i for i in ornek["meta"]["islemler"] if i["tur"] == "obek_vazgecme"]
                self.assertEqual(len(kayitlar), 1)
                isr = kayitlar[0]["isaret"]
                self.assertIn(isr, izinli_vazgecme)
                self.assertNotIn("yok", isr)
                gorulen_vazgecme.add(isr)
        self.assertEqual(gorulen_vazgecme, izinli_vazgecme)

        # 2) yeniden_baslama: yinelenen başlangıç en çok 6 kelime ve hemen ardından tam cümle gelir
        yb_ornekleri = [
            "Perşembe sabah saat 10'da kısa bir görüşme yapıp tüm ekranları kontrol edeceğiz.",
            "Dün {urun:i} kurdum ve eski verileri temizlemeden sisteme hızlıca yükledik.",
            "Bu dosyanın ilk satırındaki sütunları başka ekipten biri anlayacak biçimde açıkla.",
        ]
        for idx, metin in enumerate(yb_ornekleri):
            for s in range(25):
                ornek = kirlet.ornek_uret(
                    metin,
                    ORNEK_HAVUZ,
                    random.Random(4500 + idx * 50 + s),
                    ayar={
                        "surum": "v1.2",
                        "temiz_birak": False,
                        "koruma": False,
                        "duzeltme_turu": "yeniden_baslama",
                        "terim_duyulma_olasiligi": 0.0,
                        "buyuk_harf": False,
                    },
                )
                ham = ornek["messages"][-2]["content"]
                kayitlar = [i for i in ornek["meta"]["islemler"] if i["tur"] == "yeniden_baslama"]
                self.assertEqual(len(kayitlar), 1)
                k = kayitlar[0]
                on_soz_sayisi = len(k["on_kisim"].split())
                self.assertTrue(
                    2 <= on_soz_sayisi <= 6,
                    f"yeniden_baslama başlangıcı 6 kelimeden uzun: {k['on_kisim']!r}",
                )
                # Hemen ardından geldiğini doğrula: hamda <on_kisim> <isaret> <dogru> bitişik sırada
                beklenen_dizi = _kelime_dizisi(f"{k['on_kisim']} {k['isaret']} {k['dogru']}")
                self.assertIn(
                    beklenen_dizi,
                    _kelime_dizisi(ham),
                    f"yeniden_baslama hemen ardından gelmiyor: beklenen={beklenen_dizi!r}, ham={ham!r}",
                )

    def test_v1_ve_v11_uyumlulugu_ayni_tohum(self):
        """'v1' ve 'v1.1' (varsayılan dahil) çıktıları aynı tohumla v1.2 eklemesinden sonra birebir aynı kalır."""
        import hashlib
        import json

        beklenen_v11_ozetler = [
            (0, "708a0c6ebf8e7e31"),
            (1, "1b9a326f7b4024e6"),
            (2, "4d4a72f116e05ab1"),
            (3, "6e375ffad130db91"),
            (4, "b71003d38afdf12c"),
            (5, "18cd525127cb1223"),
            (6, "5e67f0f9010faf8e"),
            (7, "b161da5c63f46fbb"),
            (8, "3a325fd02e79a16a"),
            (9, "652c7504c63b83a0"),
            (10, "42dd687e5d79ae93"),
            (11, "c76ed97e483b876c"),
        ]
        for seed, beklenen_h in beklenen_v11_ozetler:
            p = ORNEK_PARAGRAFLAR[seed % len(ORNEK_PARAGRAFLAR)]
            c_v11 = kirlet.ornek_uret(p, ORNEK_HAVUZ, random.Random(seed), ayar={"surum": "v1.1"})
            c_varsayilan = kirlet.ornek_uret(p, ORNEK_HAVUZ, random.Random(seed))
            self.assertEqual(c_v11, c_varsayilan)
            ozet = hashlib.sha256(
                json.dumps(c_v11, ensure_ascii=False, sort_keys=True).encode("utf-8")
            ).hexdigest()[:16]
            self.assertEqual(ozet, beklenen_h, f"v1.1 çıktısı seed={seed} için değişti!")
            for isl in c_v11["meta"]["islemler"]:
                self.assertNotIn(isl["tur"], kirlet.KORUMA_TURLERI)

            c_v1 = kirlet.ornek_uret(p, ORNEK_HAVUZ, random.Random(seed), ayar={"surum": "v1"})
            for isl in c_v1["meta"]["islemler"]:
                self.assertNotIn(isl["tur"], kirlet.KORUMA_TURLERI)

    def test_v12_oranlar_ve_tum_koruma_turleri(self):
        """v1.2 oranları: ~%20 koruma işlemi, ~%40 kendini düzeltme, tüm 3 koruma türü ve kurallar sağlam."""
        havuz_paragraflar = list(ORNEK_PARAGRAFLAR) + [
            {
                "id": "t01-0007",
                "tur": "gunluk_not",
                "konu": "bütçe",
                "metin": "Bu ay bütçeye iki bin dört yüz lira ayırdık. Beş yüz elli lirasını dün harcadık. Kalanı yarına bıraktık.",
            },
            {
                "id": "t01-0008",
                "tur": "whatsapp",
                "konu": "akşam planı",
                "metin": "Ama bunun bir sınırı var mı bilmiyorum. Evde film izleyelim. Sonra da saat 21'de kısa bir yürüyüş yaparız.",
            },
        ]
        n = 800
        rng = random.Random(202612)
        koruma_ornek = 0
        kd_ornek = 0
        gorulen_korumalar = set()

        for i in range(n):
            p = havuz_paragraflar[i % len(havuz_paragraflar)]
            ornek = kirlet.ornek_uret(p, ORNEK_HAVUZ, rng, ayar={"surum": "v1.2"})
            meta = ornek["meta"]
            islemler = meta["islemler"]
            hedef = ornek["messages"][-1]["content"]
            hedef_kucuk = kirlet.tr_lower(hedef)

            # Hedef her zaman temiz_referans (+ not_yok_kurali) ile tutarlı
            beklenen = meta["temiz_referans"]
            for isl in islemler:
                if isl["tur"] == "not_yok_kurali":
                    beklenen = beklenen.replace(isl["temiz_bicim"], isl["hedef_bicim"], 1)
            self.assertEqual(hedef, beklenen)

            if any(isl["tur"] in kirlet.KORUMA_TURLERI for isl in islemler):
                koruma_ornek += 1
            if any(isl["tur"] in kirlet.KENDINI_DUZELTME_TURLERI for isl in islemler):
                kd_ornek += 1

            for isl in islemler:
                if isl["tur"] in kirlet.KORUMA_TURLERI:
                    gorulen_korumalar.add(isl["tur"])
                    self.assertIn(isl["eklenen"], hedef)
                    if isl["tur"] == "soru_koruma" and isl["eklenen"] in kirlet.SORU_KORUMA_SONU_CUMLELERI:
                        self.assertTrue(hedef.endswith(isl["eklenen"]))
                if isl["tur"] == "obek_vazgecme":
                    self.assertIn(isl["isaret"], kirlet.VAZGECME_ISARETLERI_V12)
                if isl["tur"] == "yeniden_baslama":
                    self.assertLessEqual(len(isl["on_kisim"].split()), 6)
                if isl["tur"] in kirlet.KENDINI_DUZELTME_TURLERI:
                    kontrol = (
                        isl.get("yanlis_kelimeler", [])
                        if isl["tur"] == "yeniden_baslama"
                        else (isl.get("yanlislar") or [isl["yanlis"]])
                    )
                    for y_ham in kontrol:
                        yk = kirlet.tr_lower(y_ham)
                        self.assertIsNone(
                            re.search(rf"(?<!\w){re.escape(yk)}(?!\w)", hedef_kucuk),
                            f"v1.2'de vazgeçilen Y ({yk!r}) hedefte sızdı: {hedef!r}",
                        )

        self.assertEqual(gorulen_korumalar, kirlet.KORUMA_TURLERI)
        self.assertAlmostEqual(koruma_ornek / n, 0.20, delta=0.05)
        self.assertAlmostEqual(kd_ornek / n, 0.40, delta=0.05)


UZUN_PARAGRAF_TEKRARLI_1 = {
    "id": "t15-0001",
    "tur": "yapay_zekaya_mesaj",
    "konu": "uzun proje diktesi",
    "metin": (
        "Bugün ekip toplantısında {urun#1} üzerine uzun uzun konuştuk ve yeni sürümün yol haritasını çıkardık. "
        "{urun#1:i} geçen haftadan beri gerçek verilerle test ediyoruz ama özellikle uzun diktelerde bazı "
        "tutarsızlıklar gördük. İlk denemede {urun#1:e} verdiğimiz kısa örnekler gayet iyi çalıştı, fakat "
        "yüz kelimenin üzerindeki notlarda performans biraz düştü. Bu yüzden {kavram#1} tarafındaki ayarları "
        "baştan incelemeye karar verdik. Arkadaşlar {kavram#1:in} etkisini görmek için yarın sabah ayrı bir "
        "deneme kümesi hazırlayacak ve sonuçları tabloya dökecek. Akşam saat 18'de tekrar toplanıp {urun#1:de} "
        "yaptığımız değişikliklerin raporunu okuyacağız. Eğer sonuçlar beklediğimiz gibi çıkarsa cuma günü "
        "ekibin geri kalanıyla paylaşırız, herkesin görüşünü aldıktan sonra son hâlini veririz. Hafta sonuna "
        "kadar bütün kayıtları arşivleyip sonraki aşama için temiz bir başlangıç noktası bırakmak istiyoruz."
    ),
}

UZUN_PARAGRAF_TEKRARLI_2 = {
    "id": "t16-0001",
    "tur": "is_plani",
    "konu": "eğitim hattı",
    "metin": (
        "{urun#1} kurulumunu sabah erken saatte tamamladık ama {urun#2:le} karşılaştırma yapmadan karar vermek "
        "istemedik. Öğleden sonra {kisi#1} ofise uğradı ve eski notları birlikte gözden geçirdik. "
        "{kisi#1:e} göre asıl sorun uzun konuşmalarda aynı ürün adının üç dört kez geçmesi ve hepsinin "
        "farklı duyulması. Gerçekten de dün kaydettiğimiz denemede {urun#1:i} ilk cümlede doğru yazmış, "
        "sonraki cümlede bambaşka bir kelimeye çevirmiş. Yarın sabah saat 10'da {yer:de} kısa bir çalışma "
        "yapıp {urun#1:den} aldığımız çıktıları tek tek kontrol edeceğiz. Ayrıca {urun#2:in} yeni sürümünü "
        "de aynı test kümesinde çalıştırıp farkları yazacağız, böylece pazartesi sunumuna sağlam verilerle "
        "çıkarız ve ekibin sorularını rahatça yanıtlarız. Bütün bu adımları bitirince özet bir değerlendirme "
        "raporu hazırlayıp ilgili klasöre yükleyeceğiz, oradan herkes inceleyebilecek."
    ),
}


class TestKirleticiV13(unittest.TestCase):
    def test_numarali_yuva_ayni_terim_farkli_ekler_ve_cumle_basi(self):
        """{tur#n} ve {tur#n:ek}: aynı terim, farklı ekler, cümle başı ayrı, kullanilan_terimler tek kayıt + yuzeyler."""
        havuz = [
            {"terim": "fine-tune", "tur": "kavram", "okunus": "fayn tyun", "duyulan": ["fayn tyun", "fayntun"]},
            {"terim": "LoRA", "tur": "kavram", "okunus": "lora", "duyulan": ["lora", "loora"]},
            {"terim": "Claude Code", "tur": "urun", "okunus": "klod kod", "duyulan": ["klod kod", "kılod kod", "klot kot"]},
            {"terim": "Obsidian", "tur": "urun", "okunus": "obsidiyın", "duyulan": ["obsidiyen", "opsidiyın"]},
        ]
        # Küçük harfli terimle cümle başı / cümle içi ayrımı
        tek_kavram_havuz = [havuz[0]]
        metin_k = "{kavram#1} önemli bir adım. Ben dün {kavram#1:i} denedim. {kavram#1:e} yarın devam edeceğiz."
        temiz_k, kull_k = kirlet.doldur(metin_k, tek_kavram_havuz, random.Random(1))
        self.assertEqual(
            temiz_k,
            "Fine-tune önemli bir adım. Ben dün fine-tune'u denedim. Fine-tune'a yarın devam edeceğiz.",
        )
        self.assertEqual(len(kull_k), 1)
        self.assertEqual(kull_k[0]["terim"], "fine-tune")
        self.assertEqual(kull_k[0]["yuzeyler"], ["Fine-tune", "fine-tune'u", "Fine-tune'a"])
        self.assertEqual([g["cumle_basi"] for g in kull_k[0]["gecisler"]], [True, False, True])
        self.assertEqual([g["ek"] for g in kull_k[0]["gecisler"]], [None, "i", "e"])

        # Aynı türde #1 ve #2 farklı terim alır, #1 tekrarları aynı terimi alır
        metin_u = "Dün {urun#1:i} kurdum, {urun#2:le} kıyasladım. {urun#1} daha hızlı, yarın {urun#1:e} geçiyoruz."
        temiz_u, kull_u = kirlet.doldur(metin_u, havuz, random.Random(7))
        self.assertEqual(len(kull_u), 2)
        self.assertNotEqual(kull_u[0]["terim"], kull_u[1]["terim"])
        self.assertEqual(len(kull_u[0]["yuzeyler"]), 3)
        self.assertEqual(len(kull_u[1]["yuzeyler"]), 1)
        self.assertNotIn("{", temiz_u)

        # Numarasız yuvalar eskisi gibi farklı terimler seçer
        metin_eski = "Dün {urun:i} kurdum, bugün {urun:e} geçtim."
        temiz_e, kull_e = kirlet.doldur(metin_eski, havuz, random.Random(7))
        self.assertEqual(len(kull_e), 2)
        self.assertNotEqual(kull_e[0]["terim"], kull_e[1]["terim"])
        self.assertNotIn("{", temiz_e)

        # Eski sürümlerde (v1, v1.1, v1.2) de numaralı yuva bozulmadan doldurulur
        for surum in ("v1", "v1.1", "v1.2"):
            with self.subTest(surum=surum):
                ornek = kirlet.ornek_uret(metin_u, havuz, random.Random(19), ayar={"surum": surum})
                self.assertNotIn("{", ornek["messages"][-2]["content"])
                self.assertNotIn("{", ornek["messages"][-1]["content"])

    def test_tum_gecislerde_duyulma_uc_dagilim_dali_ve_cumle_basi(self):
        """v1.3 tüm geçişlerde duyulma: ~%65 aynı, ~%25 farklı, ~%10 kısmi doğru + cümle başı büyük harf."""
        havuz = [
            {
                "terim": "Megazeka-Sayı",
                "tur": "urun",
                "okunus": "mega zeka sayı",
                "duyulan": ["mega zeka sayı", "megazeka say", "mega zeka say"],
            },
            {
                "terim": "Claude Code",
                "tur": "urun",
                "okunus": "klod kod",
                "duyulan": ["klod kod", "kılod kod", "klot kot"],
            },
            {"terim": "Obsidian", "tur": "urun", "okunus": "obsidiyın", "duyulan": ["obsidiyen", "opsidiyın"]},
            {"terim": "Nvidia", "tur": "marka", "okunus": "envidya", "duyulan": ["envidya", "envidiya"]},
        ]
        metin = "{urun#1} dün güncellendi. Ben {urun#1:i} kurdum. {urun#1:e} bugün geçiyoruz, yarın {urun#1:de} test var."

        # 1) 'ayni' dalı: tüm 4 geçiş aynı duyulan biçimle bozulur, cümle başı büyük harf olur
        temiz, kull = kirlet.doldur(metin, [havuz[0]], random.Random(1))
        self.assertEqual(
            temiz,
            "Megazeka-Sayı dün güncellendi. Ben Megazeka-Sayı'yı kurdum. Megazeka-Sayı'ya bugün geçiyoruz, yarın Megazeka-Sayı'da test var.",
        )
        ham_ayni, kayit_ayni = kirlet._terim_duyulma_uygula_v13(temiz, kull[0], random.Random(3), mod_zorla="ayni")
        self.assertIsNotNone(kayit_ayni)
        self.assertEqual(kayit_ayni["dagilim_modu"], "ayni")
        self.assertEqual(len(kayit_ayni["gecisler"]), 4)
        self.assertTrue(all(g["bozuldu"] for g in kayit_ayni["gecisler"]))
        self.assertEqual(len(kayit_ayni["duyulanlar"]), 1)
        self.assertNotIn("Megazeka-Sayı", ham_ayni)
        # Cümle başındaki 1. ve 3. geçişler büyük harfle başlamalı ("Mega zeka sayı...")
        self.assertTrue(kayit_ayni["gecisler"][0]["duyulan_bicim"][0].isupper())
        self.assertTrue(kayit_ayni["gecisler"][2]["duyulan_bicim"][0].isupper())
        self.assertTrue(ham_ayni.startswith(kayit_ayni["gecisler"][0]["duyulan_bicim"]))

        # Özellikle "Mega zeka sayı" ve "Klod kod" cümle başı kontrolü
        t_ms = {"terim": "Megazeka-Sayı", "tur": "urun", "okunus": "mega zeka sayı", "duyulan": ["mega zeka sayı"]}
        temiz_ms, kull_ms = kirlet.doldur("{urun#1} çok hızlı çalışıyor.", [t_ms], random.Random(1))
        ham_ms, _ = kirlet._terim_duyulma_uygula_v13(temiz_ms, kull_ms[0], random.Random(1), mod_zorla="ayni")
        self.assertEqual(ham_ms, "Mega zeka sayı çok hızlı çalışıyor.")

        t_cc = {"terim": "Claude Code", "tur": "urun", "okunus": "klod kod", "duyulan": ["klod kod"]}
        temiz_cc, kull_cc = kirlet.doldur("{urun#1} açıldı. Sonra {urun#1:e} geçtik.", [t_cc], random.Random(1))
        ham_cc, _ = kirlet._terim_duyulma_uygula_v13(temiz_cc, kull_cc[0], random.Random(1), mod_zorla="ayni")
        self.assertEqual(ham_cc, "Klod kod açıldı. Sonra klod koda geçtik.")

        # 2) 'farkli' dalı: tüm geçişler bozulur, en az 2 farklı duyulan biçim kullanılır
        temiz2, kull2 = kirlet.doldur(metin, [havuz[1]], random.Random(2))
        ham_farkli, kayit_farkli = kirlet._terim_duyulma_uygula_v13(temiz2, kull2[0], random.Random(5), mod_zorla="farkli")
        self.assertIsNotNone(kayit_farkli)
        self.assertEqual(kayit_farkli["dagilim_modu"], "farkli")
        self.assertTrue(all(g["bozuldu"] for g in kayit_farkli["gecisler"]))
        self.assertGreaterEqual(len(kayit_farkli["duyulanlar"]), 2)
        self.assertNotIn("Claude Code", ham_farkli)

        # 3) 'kismi_dogru' dalı: bazı geçişler doğru kalır, en az biri bozulur
        ham_kismi, kayit_kismi = kirlet._terim_duyulma_uygula_v13(temiz2, kull2[0], random.Random(8), mod_zorla="kismi_dogru")
        self.assertIsNotNone(kayit_kismi)
        self.assertEqual(kayit_kismi["dagilim_modu"], "kismi_dogru")
        bozulan_say = sum(1 for g in kayit_kismi["gecisler"] if g["bozuldu"])
        dogru_say = sum(1 for g in kayit_kismi["gecisler"] if not g["bozuldu"])
        self.assertGreaterEqual(bozulan_say, 1)
        self.assertGreaterEqual(dogru_say, 1)
        self.assertIn("Claude Code", ham_kismi)

        # 4) Not varken hedefte her geçiş doğru terim + doğru ek; not yokken bozulan geçişler duyulduğu gibi kalır
        o_notlu = kirlet.ornek_uret(
            metin,
            [havuz[1], havuz[2], havuz[3]],
            random.Random(21),
            ayar={
                "surum": "v1.3",
                "temiz_birak": False,
                "koruma": False,
                "kendini_duzeltme": False,
                "terim_duyulma_olasiligi": 1.0,
                "terim_duyulma_modu": "farkli",
                "sistem_modu": "yonerge_ve_not",
                "buyuk_harf": False,
            },
        )
        # Eğer Claude Code notta seçildiyse hedefte tüm 4 geçiş doğru terimle kalır
        if "Claude Code" in o_notlu["meta"]["nottaki_terimler"]:
            hedef = o_notlu["messages"][-1]["content"]
            self.assertEqual(hedef, temiz2)

        o_notsuz = kirlet.ornek_uret(
            metin,
            [havuz[1]],
            random.Random(22),
            ayar={
                "surum": "v1.3",
                "temiz_birak": False,
                "koruma": False,
                "kendini_duzeltme": False,
                "terim_duyulma_olasiligi": 1.0,
                "terim_duyulma_modu": "farkli",
                "sistem_modu": "yok",
                "buyuk_harf": False,
            },
        )
        hedef_notsuz = o_notsuz["messages"][-1]["content"]
        self.assertNotIn("Claude Code", hedef_notsuz)
        nyp = [i for i in o_notsuz["meta"]["islemler"] if i["tur"] == "not_yok_kurali"]
        self.assertEqual(len(nyp), 4)

        # 5) İstatistiksel dağılım testi: ~%65 aynı, ~%25 farklı, ~%10 kısmi doğru
        sayac = {"ayni": 0, "farkli": 0, "kismi_dogru": 0}
        rng = random.Random(202613)
        n = 600
        for _ in range(n):
            _, k = kirlet._terim_duyulma_uygula_v13(temiz2, kull2[0], rng)
            self.assertIsNotNone(k)
            sayac[k["dagilim_modu"]] += 1
        self.assertAlmostEqual(sayac["ayni"] / n, 0.65, delta=0.06)
        self.assertAlmostEqual(sayac["farkli"] / n, 0.25, delta=0.06)
        self.assertAlmostEqual(sayac["kismi_dogru"] / n, 0.10, delta=0.05)

    def test_v13_not_bicimleri_ve_uzun_paragraf_dikkat_dagitici_sizmaz(self):
        """v1.3 yeni not kalıpları ('diye çıkarsa', 'X, Z dersem Y', sade 'X dersem Y'), uzun paragrafta 3-6 satır + 1-4 çeldirici + ~%80 not."""
        # 1) Üç yeni kalıbın ayrı ayrı üretildiğini doğrula
        for stil_adi, kontrol in [
            ("diye_cikarsa", lambda s: "diye çıkarsa" in s),
            ("coklu_dersem", lambda s: bool(re.search(r"[^,\n]+,\s+[^,\n]+\s+dersem\s+", s))),
            ("sade_dersem", lambda s: "dersem" in s and '"' not in s),
        ]:
            with self.subTest(not_stili=stil_adi):
                o = kirlet.ornek_uret(
                    UZUN_PARAGRAF_TEKRARLI_1,
                    ORNEK_HAVUZ,
                    random.Random(303),
                    ayar={
                        "surum": "v1.3",
                        "temiz_birak": False,
                        "terim_duyulma_olasiligi": 1.0,
                        "terim_duyulma_modu": "farkli",
                        "sistem_modu": "yonerge_ve_not",
                        "not_stili": stil_adi,
                        "buyuk_harf": False,
                    },
                )
                not_bolumu = o["messages"][0]["content"].split("Kullanıcının notları:\n", 1)[1]
                self.assertTrue(kontrol(not_bolumu), f"{stil_adi} beklentisi sağlanmadı:\n{not_bolumu}")

        # 2) Uzun (>=100 kelime) paragraflarda ~%80 not, 3-6 satır, 1-4 dikkat dağıtıcı ve çeldirici metne sızmaz
        n = 300
        rng = random.Random(202614)
        notlu_say = 0
        gorulen_yeni_kaliplar = set()
        for i in range(n):
            p = UZUN_PARAGRAF_TEKRARLI_1 if i % 2 == 0 else UZUN_PARAGRAF_TEKRARLI_2
            o = kirlet.ornek_uret(p, ORNEK_HAVUZ, rng, ayar={"surum": "v1.3"})
            meta = o["meta"]
            hedef = o["messages"][-1]["content"]
            hedef_k = kirlet.tr_lower(hedef)

            if meta["not_var"]:
                notlu_say += 1
                not_bolumu = o["messages"][0]["content"].split("Kullanıcının notları:\n", 1)[1]
                satirlar = [s for s in not_bolumu.splitlines() if s.strip()]
                self.assertTrue(
                    3 <= len(satirlar) <= 6,
                    f"Uzun paragrafta not 3–6 satır değil ({len(satirlar)}):\n{not_bolumu}",
                )
                celdiriciler = meta["celdirici_terimler"]
                self.assertTrue(
                    1 <= len(celdiriciler) <= 4,
                    f"Uzun paragrafta dikkat dağıtıcı 1–4 arası değil ({len(celdiriciler)}): {celdiriciler}",
                )
                # Dikkat dağıtıcı hiçbir terim hedef metne sızmamalı
                for cel in celdiriciler:
                    self.assertIsNone(
                        re.search(rf"(?<!\w){re.escape(kirlet.tr_lower(cel))}(?!\w)", hedef_k),
                        f"Dikkat dağıtıcı terim ({cel!r}) hedef metne sızdı: {hedef!r}",
                    )
                if "diye çıkarsa" in not_bolumu:
                    gorulen_yeni_kaliplar.add("diye_cikarsa")
                if re.search(r"[^,\n]+,\s+[^,\n]+\s+dersem\s+", not_bolumu):
                    gorulen_yeni_kaliplar.add("coklu_dersem")
                if any("dersem" in s and '"' not in s and "," not in s.split("dersem")[0] for s in satirlar):
                    gorulen_yeni_kaliplar.add("sade_dersem")

        self.assertAlmostEqual(notlu_say / n, 0.80, delta=0.07)
        self.assertEqual(gorulen_yeni_kaliplar, {"diye_cikarsa", "coklu_dersem", "sade_dersem"})

    def test_v13_karisim_dengesi_ve_coklu_bozma(self):
        """v1.3: ~%46 kendini düzeltme, ~%15 v1.2 koruma, uzun paragrafta birden fazla bozma birlikte."""
        havuz_paragraflar = list(ORNEK_PARAGRAFLAR) + [UZUN_PARAGRAF_TEKRARLI_1, UZUN_PARAGRAF_TEKRARLI_2]
        n = 800
        rng = random.Random(202615)
        kd_ornek = 0
        koruma_ornek = 0
        gorulen_korumalar = set()
        uzun_coklu_birlikte = 0
        uzun_cift_kd = 0

        for i in range(n):
            p = havuz_paragraflar[i % len(havuz_paragraflar)]
            o = kirlet.ornek_uret(p, ORNEK_HAVUZ, rng, ayar={"surum": "v1.3"})
            islemler = o["meta"]["islemler"]
            hedef = o["messages"][-1]["content"]
            hedef_k = kirlet.tr_lower(hedef)

            kd_list = [isl for isl in islemler if isl["tur"] in kirlet.KENDINI_DUZELTME_TURLERI]
            koruma_list = [isl for isl in islemler if isl["tur"] in kirlet.KORUMA_TURLERI]
            if kd_list:
                kd_ornek += 1
            if koruma_list:
                koruma_ornek += 1
                for k in koruma_list:
                    gorulen_korumalar.add(k["tur"])
                    self.assertIn(k["eklenen"], hedef)

            # Uzun paragraflarda dolgu + kendini düzeltme + terim duyulma birlikte görülmeli
            if p["id"] in ("t15-0001", "t16-0001"):
                if len(kd_list) >= 2:
                    uzun_cift_kd += 1
                turler = {isl["tur"] for isl in islemler}
                if "dolgu" in turler and kd_list and "terim_duyulma" in turler:
                    uzun_coklu_birlikte += 1

            # v1.2 silme sınırı ve vazgeçilen Y sızmama kontrolü
            for isl in islemler:
                if isl["tur"] == "obek_vazgecme":
                    self.assertIn(isl["isaret"], kirlet.VAZGECME_ISARETLERI_V12)
                if isl["tur"] == "yeniden_baslama":
                    self.assertLessEqual(len(isl["on_kisim"].split()), 6)
                if isl["tur"] in kirlet.KENDINI_DUZELTME_TURLERI:
                    kontrol = (
                        isl.get("yanlis_kelimeler", [])
                        if isl["tur"] == "yeniden_baslama"
                        else (isl.get("yanlislar") or [isl["yanlis"]])
                    )
                    for y_ham in kontrol:
                        yk = kirlet.tr_lower(y_ham)
                        self.assertIsNone(
                            re.search(rf"(?<!\w){re.escape(yk)}(?!\w)", hedef_k),
                            f"v1.3'te vazgeçilen Y ({yk!r}) hedefte sızdı: {hedef!r}",
                        )

        self.assertEqual(gorulen_korumalar, kirlet.KORUMA_TURLERI)
        self.assertAlmostEqual(kd_ornek / n, 0.46, delta=0.06)
        self.assertAlmostEqual(koruma_ornek / n, 0.15, delta=0.05)
        self.assertGreater(uzun_coklu_birlikte, 25)
        self.assertGreater(uzun_cift_kd, 5)

    def test_v1_v11_v12_uyumlulugu_ayni_tohum(self):
        """'v1', 'v1.1' ve 'v1.2' çıktıları aynı tohumla v1.3 eklemesinden sonra birebir aynı kalır."""
        import hashlib
        import json

        beklenen_v12_ozetler = [
            (0, "708a0c6ebf8e7e31"),
            (1, "bc1c5baa888ee609"),
            (2, "4400906a0a6e0c71"),
            (3, "12d11129aaf74276"),
            (4, "034c82a5c0b21f83"),
            (5, "18cd525127cb1223"),
            (6, "e21b000dbce989bf"),
            (7, "21e884912f9c29d8"),
            (8, "164bfc26d42c5141"),
            (9, "f8febfca08136c96"),
            (10, "3a449af226f3e855"),
            (11, "c76ed97e483b876c"),
        ]
        for seed, beklenen_h in beklenen_v12_ozetler:
            p = ORNEK_PARAGRAFLAR[seed % len(ORNEK_PARAGRAFLAR)]
            c_v12 = kirlet.ornek_uret(p, ORNEK_HAVUZ, random.Random(seed), ayar={"surum": "v1.2"})
            ozet = hashlib.sha256(
                json.dumps(c_v12, ensure_ascii=False, sort_keys=True).encode("utf-8")
            ).hexdigest()[:16]
            self.assertEqual(ozet, beklenen_h, f"v1.2 çıktısı seed={seed} için değişti!")

    def test_veri_olustur_v13_p15_p16_ve_metadata(self):
        """veri_olustur --surum v1.3: p01 + p15/p16 okur, paragraf kimliğiyle böler, metadata istatistikleri tamdır."""
        import json
        import tempfile
        from pathlib import Path

        from src import veri_olustur

        with tempfile.TemporaryDirectory() as tmp:
            kaynak_dir = Path(tmp) / "kaynak"
            cikti_dir = Path(tmp) / "cikti"
            kaynak_dir.mkdir(parents=True)

            with open(kaynak_dir / "terimler.jsonl", "w", encoding="utf-8") as f:
                for t in ORNEK_HAVUZ:
                    f.write(json.dumps(t, ensure_ascii=False) + "\n")

            with open(kaynak_dir / "temiz_p01.jsonl", "w", encoding="utf-8") as f:
                for p in ORNEK_PARAGRAFLAR:
                    f.write(json.dumps(p, ensure_ascii=False) + "\n")

            p15_satirlar = [
                UZUN_PARAGRAF_TEKRARLI_1,
                {
                    "id": "p15-0002",
                    "tur": "yapay_zekaya_mesaj",
                    "konu": "uzun not 2",
                    "metin": UZUN_PARAGRAF_TEKRARLI_1["metin"] + " Ayrıca yarın sabah erkenden tekrar gözden geçiririz.",
                },
            ]
            with open(kaynak_dir / "temiz_p15.jsonl", "w", encoding="utf-8") as f:
                for p in p15_satirlar:
                    f.write(json.dumps(p, ensure_ascii=False) + "\n")

            p16_satirlar = [
                UZUN_PARAGRAF_TEKRARLI_2,
                {
                    "id": "p16-0002",
                    "tur": "is_plani",
                    "konu": "uzun not 4",
                    "metin": UZUN_PARAGRAF_TEKRARLI_2["metin"] + " Son kontrolleri de akşam bitirmiş oluruz.",
                },
            ]
            with open(kaynak_dir / "temiz_p16.jsonl", "w", encoding="utf-8") as f:
                for p in p16_satirlar:
                    f.write(json.dumps(p, ensure_ascii=False) + "\n")

            meta = veri_olustur.olustur(
                surum="v1.3",
                tohum=42,
                kaynak_dir=kaynak_dir,
                cikti_dir=cikti_dir,
                n_val=2,
                n_test=2,
            )

            self.assertEqual(meta["surum"], "v1.3")
            self.assertEqual(meta["kaynak_dosyalar"], ["temiz_p01.jsonl", "temiz_p15.jsonl", "temiz_p16.jsonl"])
            self.assertIn("kelime_sayisi_dagilimi", meta)
            self.assertIn("tekrarli_terimli_ornek", meta)
            self.assertGreater(meta["tekrarli_terimli_ornek"], 0)
            self.assertGreater(meta["kelime_sayisi_dagilimi"]["uzun_100_plus"], 0)

            # Paragraf kimliği bölünme bütünlüğü + yuva kalmaması
            bolum_kaynaklari = {}
            toplam_tekrarli_kontrol = 0
            for ad in ("train", "val", "test"):
                b_meta = meta["bolumler"][ad]
                self.assertIn("kelime_sayisi_dagilimi", b_meta)
                self.assertIn("tekrarli_terimli_ornek", b_meta)
                toplam_tekrarli_kontrol += b_meta["tekrarli_terimli_ornek"]
                satirlar = veri_olustur.jsonl(cikti_dir / f"{ad}.jsonl")
                bolum_kaynaklari[ad] = {r["meta"]["kaynak_id"] for r in satirlar}
                for r in satirlar:
                    self.assertNotIn("{", r["messages"][-2]["content"])
                    self.assertNotIn("{", r["messages"][-1]["content"])

            self.assertEqual(toplam_tekrarli_kontrol, meta["tekrarli_terimli_ornek"])
            self.assertEqual(bolum_kaynaklari["train"] & bolum_kaynaklari["val"], set())
            self.assertEqual(bolum_kaynaklari["train"] & bolum_kaynaklari["test"], set())
            self.assertEqual(bolum_kaynaklari["val"] & bolum_kaynaklari["test"], set())

            # metadata.json dosyası diske de yazılmış olmalı
            disk_meta = json.loads((cikti_dir / "metadata.json").read_text(encoding="utf-8"))
            self.assertEqual(disk_meta["tekrarli_terimli_ornek"], meta["tekrarli_terimli_ornek"])
            self.assertEqual(disk_meta["kelime_sayisi_dagilimi"], meta["kelime_sayisi_dagilimi"])


V14_DONOR_PARAGRAFLAR = [
    {
        "id": "d14-0001",
        "tur": "is_epostasi",
        "konu": "muhasebe bildirimi",
        "metin": (
            "Raporu sabah müdüre gönderdim ve onayını bekliyorum. "
            "Haftalık bütçe tablosunu muhasebe ekibine ayrıca iletmek gerekiyor. "
            "Yarın öğleden sonra tüm faturaları tek tek arşivleyeceğiz."
        ),
    },
    {
        "id": "d14-0002",
        "tur": "is_epostasi",
        "konu": "tedarikçi toplantısı",
        "metin": (
            "Yeni dönem teklif dosyasını pazartesi günü paylaşmayı planlıyoruz. "
            "Müşteri tarafındaki ödeme takvimi tekrar güncellendiği için sözleşmeyi gözden geçirmemiz lazım. "
            "Gerekli belgeleri klasöre yükleyip ekibe haber verdim."
        ),
    },
    {
        "id": "d14-0003",
        "tur": "is_epostasi",
        "konu": "proje kontrolü",
        "metin": (
            "Eski kayıtları temizlemeden sisteme yeni veri aktarmak doğru olmaz. "
            "Teknik ekip hız testlerini tamamladı ve sonuçları özetledi. "
            "Sunum taslağını cuma sabahı son kez kontrol edeceğiz."
        ),
    },
    {
        "id": "d14-0004",
        "tur": "arkadas_mesaji",
        "konu": "hafta sonu",
        "metin": (
            "Yemekten sonra ıhlamur içelim. "
            "Sabah erkenden yürüyüşe çıkıp sahilde biraz hava almayı düşünüyorum. "
            "Akşamüstü marketten taze meyve ve ekmek alıp eve dönerim."
        ),
    },
    {
        "id": "d14-0005",
        "tur": "arkadas_mesaji",
        "konu": "buluşma",
        "metin": (
            "Hafta sonu yeni açılan kafede uzun uzun sohbet ederiz. "
            "Dün izlediğim film beklediğimden çok daha sürükleyici çıktı. "
            "Otobüs yerine metroyla gelirsen yolda vakit kaybetmezsin."
        ),
    },
    {
        "id": "d14-0006",
        "tur": "gezi_anisi",
        "konu": "sahil yürüyüşü",
        "metin": (
            "O gün sahilde uzun yürüdük ve günbatımını izledik. "
            "Durakta yarım saat bekledik ama otobüs bir türlü gelmedi. "
            "Hava çok güzel olduğu için hiç acele etmeden etrafı gezdik."
        ),
    },
]


class TestKirleticiV14(unittest.TestCase):
    def test_gercek_icerikli_obek_vazgecme_ve_plan_oncesi(self):
        """v1.4 obek_vazgecme: donor/değiştirilmiş gerçek içerik (5-15 kelime), hedef temiz referansa eşit, Y sızmaz."""
        cumle_havuzu = kirlet.cumle_havuzu_olustur(V14_DONOR_PARAGRAFLAR + ORNEK_PARAGRAFLAR)
        kaynak_sayac = {"donor": 0, "degistirilmis": 0, "hazir_kalip": 0}
        gorulen_ici_isaretler = set()

        for konum in ("cumle_ici", "plan_oncesi"):
            for idx, p in enumerate(V14_DONOR_PARAGRAFLAR):
                for s in range(10):
                    o = kirlet.ornek_uret(
                        p,
                        ORNEK_HAVUZ,
                        random.Random(14000 + idx * 50 + s + (0 if konum == "cumle_ici" else 500)),
                        ayar={
                            "surum": "v1.4",
                            "temiz_birak": False,
                            "koruma": False,
                            "duzeltme_turu": "obek_vazgecme",
                            "vazgecme_konum": konum,
                            "cumle_havuzu": cumle_havuzu,
                            "buyuk_harf": False,
                        },
                    )
                    hedef = o["messages"][-1]["content"]
                    ham = o["messages"][-2]["content"]
                    hedef_k = kirlet.tr_lower(hedef)
                    self.assertEqual(hedef, o["meta"]["temiz_referans"])
                    kayitlar = [i for i in o["meta"]["islemler"] if i["tur"] == "obek_vazgecme"]
                    self.assertEqual(len(kayitlar), 1)
                    k = kayitlar[0]
                    self.assertEqual(k["konum"], konum)
                    self.assertFalse(k["sonda_silme"])
                    kaynak_sayac[k["obek_kaynagi"]] += 1
                    if k["obek_kaynagi"] in ("donor", "degistirilmis"):
                        soz_say = len(k["yanlis"].split())
                        self.assertTrue(5 <= soz_say <= 15, f"Gerçek öbek 5–15 kelime değil ({soz_say}): {k['yanlis']!r}")
                    if konum == "cumle_ici":
                        gorulen_ici_isaretler.add(k["isaret"])
                    # Silinen öbek ve vazgeçme işareti hedefte hiç kalmaz
                    self.assertNotIn(kirlet.tr_lower(k["yanlis"]), hedef_k)
                    self.assertNotIn(kirlet.tr_lower(k["isaret"]), hedef_k)
                    for yk in k["yanlis_kelimeler"]:
                        self.assertIsNone(
                            re.search(rf"(?<!\w){re.escape(kirlet.tr_lower(yk))}(?!\w)", hedef_k),
                            f"Silinen öbek kelimesi ({yk!r}) hedefte kaldı: {hedef!r}",
                        )
                    self.assertIn(
                        _kelime_dizisi(k["yanlis"].translate(kirlet._SAPKA_MAP)),
                        _kelime_dizisi(ham.translate(kirlet._SAPKA_MAP)),
                    )

        toplam = sum(kaynak_sayac.values())
        self.assertGreater(kaynak_sayac["donor"], 0)
        self.assertGreater(kaynak_sayac["degistirilmis"], 0)
        self.assertLessEqual(
            kaynak_sayac["hazir_kalip"] / toplam,
            0.20,
            f"Hazır kalıp oranı çok yüksek: {kaynak_sayac}",
        )
        self.assertEqual(gorulen_ici_isaretler, set(kirlet.VAZGECME_ISARETLERI_V14_ICI))

    def test_sonda_silme_komutu(self):
        """v1.4 sonda silme komutu: son cümleden sonra öbek + silme komutu, ikisi de hedefte hiç kalmaz."""
        cumle_havuzu = kirlet.cumle_havuzu_olustur(V14_DONOR_PARAGRAFLAR)
        sonda_komutlari = ["onu sil", "bunu yazma", "bunu sil", "son cümleyi sil", "onu yazma"]
        gorulen_komutlar = set()

        for idx, p in enumerate(V14_DONOR_PARAGRAFLAR):
            for s in range(12):
                o = kirlet.ornek_uret(
                    p,
                    ORNEK_HAVUZ,
                    random.Random(14500 + idx * 40 + s),
                    ayar={
                        "surum": "v1.4",
                        "temiz_birak": False,
                        "koruma": False,
                        "duzeltme_turu": "sonda_silme",
                        "cumle_havuzu": cumle_havuzu,
                        "buyuk_harf": False,
                    },
                )
                ham = o["messages"][-2]["content"]
                hedef = o["messages"][-1]["content"]
                hedef_k = kirlet.tr_lower(hedef)
                self.assertEqual(hedef, o["meta"]["temiz_referans"])
                self.assertEqual(hedef, p["metin"])
                kayitlar = [i for i in o["meta"]["islemler"] if i.get("sonda_silme")]
                self.assertEqual(len(kayitlar), 1)
                k = kayitlar[0]
                self.assertEqual(k["konum"], "son")
                self.assertTrue(k["sonda_silme"])
                self.assertIn(
                    _kelime_dizisi(k["yanlis"].translate(kirlet._SAPKA_MAP)),
                    _kelime_dizisi(ham.translate(kirlet._SAPKA_MAP)),
                )
                self.assertNotIn(kirlet.tr_lower(k["yanlis"]), hedef_k)
                self.assertNotIn(kirlet.tr_lower(k["isaret"]), hedef_k)
                for komut in sonda_komutlari:
                    self.assertNotIn(komut, hedef_k)
                    if komut in kirlet.tr_lower(k["isaret"]):
                        gorulen_komutlar.add(komut)

        self.assertEqual(gorulen_komutlar, set(sonda_komutlari))

    def test_secenek_zinciri(self):
        """v1.4 secenek_zinciri: öbek ve tam cümle yineleme, tüm 7 bağlaç, hedef yalnız son seçeneği taşır."""
        cumleler = [
            "Yemekten sonra ıhlamur içelim.",
            "Perşembe gelirim.",
            "Beş tane al.",
            "Akşam Kadıköy'de buluşalım.",
            "Dün {urun:i} kurdum, gayet hızlı çalışıyor.",
        ]
        gorulen_kapsamlar = set()
        gorulen_baglaclar = set()

        for idx, metin in enumerate(cumleler):
            for s in range(25):
                o = kirlet.ornek_uret(
                    metin,
                    ORNEK_HAVUZ,
                    random.Random(15000 + idx * 60 + s),
                    ayar={
                        "surum": "v1.4",
                        "temiz_birak": False,
                        "koruma": False,
                        "duzeltme_turu": "secenek_zinciri",
                        "terim_duyulma_olasiligi": 0.0,
                        "buyuk_harf": False,
                    },
                )
                ham = o["messages"][-2]["content"]
                hedef = o["messages"][-1]["content"]
                hedef_k = kirlet.tr_lower(hedef)
                self.assertEqual(hedef, o["meta"]["temiz_referans"])
                kayitlar = [i for i in o["meta"]["islemler"] if i["tur"] == "secenek_zinciri"]
                self.assertEqual(len(kayitlar), 1)
                k = kayitlar[0]
                gorulen_kapsamlar.add(k["kapsam"])
                self.assertIn(k["adim_sayisi"], (1, 2))
                self.assertEqual(len(k["yanlislar"]), k["adim_sayisi"])
                self.assertEqual(len(k["baglaclar"]), k["adim_sayisi"])
                # Tek adımlı seçenek zinciri yalın "ya da" ile karışmamalı
                if k["adim_sayisi"] == 1:
                    self.assertNotEqual(k["baglaclar"][0], "ya da")
                for b in k["baglaclar"]:
                    self.assertIn(b, kirlet.SECENEK_ZINCIRI_BAGLACLARI)
                    gorulen_baglaclar.add(b)
                for y in k["yanlislar"]:
                    yk = kirlet.tr_lower(y)
                    self.assertIsNone(
                        re.search(rf"(?<!\w){re.escape(yk)}(?!\w)", hedef_k),
                        f"Seçenek zincirindeki vazgeçilen aday ({yk!r}) hedefte kaldı: {hedef!r}",
                    )
                    self.assertIn(_kelime_dizisi(y), _kelime_dizisi(ham))
                self.assertIn(_kelime_dizisi(k["dogru"]), _kelime_dizisi(hedef))

        self.assertEqual(gorulen_kapsamlar, {"obek", "tam_cumle"})
        self.assertEqual(gorulen_baglaclar, set(kirlet.SECENEK_ZINCIRI_BAGLACLARI))

    def test_vurgu_tekrari_koruma(self):
        """v1.4 vurgu_tekrari: fiil/zarf üçlü tekrar hamda ve virgüllü hedefte kalır; resmi türde çıkmaz; takılma birleşir."""
        anlati_ornekler = [
            {
                "id": "v14-a1",
                "tur": "gezi_anisi",
                "konu": "koşu",
                "metin": "Çocuk parkta koşuyor ve etrafa gülümsüyor.",
            },
            {
                "id": "v14-a2",
                "tur": "arkadas_mesaji",
                "konu": "bekleme",
                "metin": "Durakta yarım saat bekledik ama otobüs gelmedi.",
            },
            {
                "id": "v14-a3",
                "tur": "gunluk_not",
                "konu": "manzara",
                "metin": "Manzara çok güzel, uzun süre orada oturduk.",
            },
        ]
        gorulen_turler = set()
        ham_virgulsuz_goruldu = False
        ham_virgullu_goruldu = False

        for idx, p in enumerate(anlati_ornekler):
            for s in range(12):
                o = kirlet.ornek_uret(
                    p,
                    ORNEK_HAVUZ,
                    random.Random(16000 + idx * 30 + s),
                    ayar={
                        "surum": "v1.4",
                        "temiz_birak": False,
                        "koruma_turu": "vurgu_tekrari",
                        "kendini_duzeltme": False,
                        "buyuk_harf": False,
                    },
                )
                ham = o["messages"][-2]["content"]
                hedef = o["messages"][-1]["content"]
                self.assertEqual(hedef, o["meta"]["temiz_referans"])
                kayitlar = [i for i in o["meta"]["islemler"] if i["tur"] == "vurgu_tekrari"]
                self.assertEqual(len(kayitlar), 1)
                k = kayitlar[0]
                self.assertIn(k["sozcuk_turu"], ("fiil", "zarf"))
                gorulen_turler.add(k["sozcuk_turu"])
                eklenen = k["eklenen"]
                # Hedefte virgüllü üçlü tekrar kalır
                self.assertEqual(len(eklenen.split(", ")), 3)
                self.assertIn(eklenen, hedef)
                # Hamda üçlü tekrar korunur (virgüllü veya virgülsüz)
                self.assertIn(_kelime_dizisi(eklenen), _kelime_dizisi(ham))
                if eklenen.lower() in kirlet.tr_lower(ham):
                    ham_virgullu_goruldu = True
                if eklenen.replace(", ", " ").lower() in kirlet.tr_lower(ham):
                    ham_virgulsuz_goruldu = True

        self.assertEqual(gorulen_turler, {"fiil", "zarf"})
        self.assertTrue(ham_virgulsuz_goruldu)
        self.assertTrue(ham_virgullu_goruldu)

        # Resmi / teknik türlerde otomatik modda vurgu_tekrari hiç üretilmez
        resmi_p = {
            "id": "v14-r1",
            "tur": "is_epostasi",
            "konu": "rapor",
            "metin": "Durakta bekledik ama rapor çok güzel oldu ve zamanında teslim ettik.",
        }
        for s in range(120):
            o = kirlet.ornek_uret(resmi_p, ORNEK_HAVUZ, random.Random(16500 + s), ayar={"surum": "v1.4"})
            self.assertFalse(
                any(i["tur"] == "vurgu_tekrari" for i in o["meta"]["islemler"]),
                "Resmi türde vurgu_tekrari üretilmemeli",
            )

        # Düz takılma tekrarı ("ben ben gittim") eskisi gibi hedefte birleşir
        o_takilma = kirlet.ornek_uret(
            {"id": "v14-t1", "tur": "arkadas_mesaji", "konu": "test", "metin": "Ben eve gittim."},
            ORNEK_HAVUZ,
            random.Random(16900),
            ayar={
                "surum": "v1.4",
                "temiz_birak": False,
                "koruma": False,
                "kendini_duzeltme": False,
                "buyuk_harf": False,
            },
        )
        self.assertEqual(o_takilma["messages"][-1]["content"], "Ben eve gittim.")

    def test_yabanci_ad_ekleri_ve_terimler_jsonl(self):
        """data/kaynak/terimler.jsonl'daki yeni yabancı adlar (25+) ve okunuşa göre ek uyumu."""
        import json
        from pathlib import Path

        terim_yol = Path(PROJE_KOKU) / "data" / "kaynak" / "terimler.jsonl"
        terimler = [json.loads(s) for s in terim_yol.read_text(encoding="utf-8").splitlines() if s.strip()]
        terim_harita = {t["terim"]: t for t in terimler}
        # Tekrarlı terim adı yok ve en az 25 yeni terim eklendi (320 -> 345+)
        self.assertEqual(len(terim_harita), len(terimler))
        self.assertGreaterEqual(len(terimler), 345)

        beklenen_ekler = [
            ("Joey", {"i": "Joey'i", "e": "Joey'e", "de": "Joey'de", "den": "Joey'den", "in": "Joey'in", "le": "Joey'le"}),
            ("Chloe", {"i": "Chloe'yi", "e": "Chloe'ye", "de": "Chloe'de", "den": "Chloe'den", "in": "Chloe'nin", "le": "Chloe'yle"}),
            ("Renault", {"i": "Renault'yu", "e": "Renault'ya", "de": "Renault'da", "den": "Renault'dan", "in": "Renault'nun", "le": "Renault'yla"}),
            ("Bordeaux", {"i": "Bordeaux'yu", "e": "Bordeaux'ya", "de": "Bordeaux'da", "den": "Bordeaux'dan", "in": "Bordeaux'nun", "le": "Bordeaux'yla"}),
            ("Kanye", {"i": "Kanye'yi", "e": "Kanye'ye", "de": "Kanye'de", "den": "Kanye'den", "in": "Kanye'nin", "le": "Kanye'yle"}),
            ("Sony", {"i": "Sony'yi", "e": "Sony'ye", "de": "Sony'de", "den": "Sony'den", "in": "Sony'nin", "le": "Sony'yle"}),
            ("Peugeot", {"i": "Peugeot'yu", "e": "Peugeot'ya", "de": "Peugeot'da", "den": "Peugeot'dan", "in": "Peugeot'nun", "le": "Peugeot'yla"}),
            ("Chevrolet", {"i": "Chevrolet'yi", "e": "Chevrolet'ye", "de": "Chevrolet'de", "den": "Chevrolet'den", "in": "Chevrolet'nin", "le": "Chevrolet'yle"}),
            ("Albert Camus", {"i": "Albert Camus'yü", "e": "Albert Camus'ye", "de": "Albert Camus'de", "den": "Albert Camus'den", "in": "Albert Camus'nün", "le": "Albert Camus'yle"}),
            ("Michel Foucault", {"i": "Michel Foucault'yu", "e": "Michel Foucault'ya", "de": "Michel Foucault'da", "den": "Michel Foucault'dan", "in": "Michel Foucault'nun", "le": "Michel Foucault'yla"}),
        ]
        for ad, ek_tablo in beklenen_ekler:
            self.assertIn(ad, terim_harita, f"Terim eksik: {ad}")
            okunus = terim_harita[ad]["okunus"]
            for ek, beklenen in ek_tablo.items():
                with self.subTest(terim=ad, ek=ek):
                    self.assertEqual(kirlet.ek_ekle(ad, okunus, ek, kesme=True), beklenen)

        # doldur() ile yuvalarda da okunuşa uygun ek üretilir
        yabanci_mini = [terim_harita["Joey"], terim_harita["Renault"], terim_harita["Bordeaux"]]
        temiz, _ = kirlet.doldur(
            "Dün {kisi:e} mesaj attım, {marka:e} baktık ve {yer:de} buluştuk.",
            yabanci_mini,
            random.Random(1),
        )
        self.assertEqual(temiz, "Dün Joey'e mesaj attım, Renault'ya baktık ve Bordeaux'da buluştuk.")

    def test_v14_karisim_dengesi_ve_uzun_paragraf(self):
        """v1.4 karışımı: ~%48 KD (içinde ~%30 obek_vazgecme+sonda, ~%15 secenek_zinciri), ~%15 koruma (~%3 vurgu)."""
        havuz_p = list(ORNEK_PARAGRAFLAR) + list(V14_DONOR_PARAGRAFLAR) + [UZUN_PARAGRAF_TEKRARLI_1, UZUN_PARAGRAF_TEKRARLI_2]
        cumle_havuzu = kirlet.cumle_havuzu_olustur(havuz_p)
        n = 1000
        rng = random.Random(20261401)
        kd_ornek = 0
        koruma_ornek = 0
        vurgu_ornek = 0
        kd_toplam = 0
        obek_say = 0
        sonda_say = 0
        secenek_say = 0
        uzun_yeni_islem = 0
        gorulen_korumalar = set()

        for i in range(n):
            p = havuz_p[i % len(havuz_p)]
            o = kirlet.ornek_uret(p, ORNEK_HAVUZ, rng, ayar={"surum": "v1.4", "cumle_havuzu": cumle_havuzu})
            meta = o["meta"]
            islemler = meta["islemler"]
            hedef = o["messages"][-1]["content"]
            hedef_k = kirlet.tr_lower(hedef)

            # Hedef her zaman temiz_referans (+ not_yok_kurali) ile tutarlı
            beklenen = meta["temiz_referans"]
            for isl in islemler:
                if isl["tur"] == "not_yok_kurali":
                    beklenen = beklenen.replace(isl["temiz_bicim"], isl["hedef_bicim"], 1)
            self.assertEqual(hedef, beklenen)

            kd_list = [isl for isl in islemler if isl["tur"] in kirlet.KENDINI_DUZELTME_TURLERI]
            koruma_list = [isl for isl in islemler if isl["tur"] in kirlet.KORUMA_TURLERI_V14]
            if kd_list:
                kd_ornek += 1
            if koruma_list:
                koruma_ornek += 1
                for k in koruma_list:
                    gorulen_korumalar.add(k["tur"])
                    self.assertIn(k["eklenen"], hedef)
                if any(k["tur"] == "vurgu_tekrari" for k in koruma_list):
                    vurgu_ornek += 1
                    self.assertIn(p["tur"], kirlet.ANLATI_SAMIMI_TURLERI)

            for isl in kd_list:
                kd_toplam += 1
                if isl["tur"] == "obek_vazgecme":
                    obek_say += 1
                    if isl.get("sonda_silme"):
                        sonda_say += 1
                elif isl["tur"] == "secenek_zinciri":
                    secenek_say += 1
                if p["id"] in ("t15-0001", "t16-0001") and isl["tur"] in ("obek_vazgecme", "secenek_zinciri"):
                    uzun_yeni_islem += 1
                kontrol = (
                    isl.get("yanlis_kelimeler", [])
                    if isl["tur"] == "yeniden_baslama"
                    else (isl.get("yanlislar") or [isl["yanlis"]])
                )
                for y_ham in kontrol:
                    yk = kirlet.tr_lower(y_ham)
                    self.assertIsNone(
                        re.search(rf"(?<!\w){re.escape(yk)}(?!\w)", hedef_k),
                        f"v1.4'te vazgeçilen Y ({yk!r}) hedefte sızdı: {hedef!r}",
                    )

        self.assertEqual(gorulen_korumalar, kirlet.KORUMA_TURLERI_V14)
        self.assertAlmostEqual(kd_ornek / n, 0.48, delta=0.06)
        self.assertAlmostEqual(obek_say / max(1, kd_toplam), 0.30, delta=0.07)
        self.assertAlmostEqual(secenek_say / max(1, kd_toplam), 0.15, delta=0.06)
        self.assertAlmostEqual(sonda_say / max(1, obek_say), 0.40, delta=0.12)
        self.assertAlmostEqual(koruma_ornek / n, 0.15, delta=0.05)
        self.assertTrue(0.015 <= vurgu_ornek / n <= 0.06, f"vurgu_tekrari oranı beklenti dışı: {vurgu_ornek / n:.3f}")
        self.assertGreater(uzun_yeni_islem, 15)

    def test_v1_v11_v12_v13_uyumlulugu_ayni_tohum(self):
        """'v1', 'v1.1', 'v1.2' ve 'v1.3' çıktıları aynı tohumla v1.4 eklemesinden sonra birebir aynı kalır."""
        import hashlib
        import json

        beklenen_v13_ozetler = [
            (0, "37872c6e272c11f2"),
            (1, "90495830de205e8e"),
            (2, "2da189cd795fcf26"),
            (3, "12d11129aaf74276"),
            (4, "0f48797ce0791dea"),
            (5, "6ce78d56bc76ac0c"),
            (6, "e4d8c16ed9340bc1"),
            (7, "479db952e7c991b3"),
            (8, "e665736132d0c354"),
            (9, "f8febfca08136c96"),
            (10, "7a527f02ced408c5"),
            (11, "c76ed97e483b876c"),
        ]
        v14_yalniz_turler = {"secenek_zinciri", "vurgu_tekrari"}
        for seed, beklenen_h in beklenen_v13_ozetler:
            p = ORNEK_PARAGRAFLAR[seed % len(ORNEK_PARAGRAFLAR)]
            c_v13 = kirlet.ornek_uret(p, ORNEK_HAVUZ, random.Random(seed), ayar={"surum": "v1.3"})
            ozet = hashlib.sha256(
                json.dumps(c_v13, ensure_ascii=False, sort_keys=True).encode("utf-8")
            ).hexdigest()[:16]
            self.assertEqual(ozet, beklenen_h, f"v1.3 çıktısı seed={seed} için değişti!")
            for isl in c_v13["meta"]["islemler"]:
                self.assertNotIn(isl["tur"], v14_yalniz_turler)
                self.assertFalse(isl.get("sonda_silme", False))

    def test_veri_olustur_v14_p15_p16_ve_metadata(self):
        """veri_olustur --surum v1.4: p15/p16 2x çarpan, metadata'da tür sayımları + sonda_silme_komutu + secenek_zinciri."""
        import json
        import tempfile
        from pathlib import Path

        from src import veri_olustur

        with tempfile.TemporaryDirectory() as tmp:
            kaynak_dir = Path(tmp) / "kaynak"
            cikti_dir = Path(tmp) / "cikti"
            kaynak_dir.mkdir(parents=True)

            yabanci_terimler = [
                {"terim": "Joey", "tur": "kisi", "okunus": "coey", "duyulan": ["coyi", "coi"]},
                {"terim": "Chloe", "tur": "kisi", "okunus": "klo-i", "duyulan": ["kloi", "kloye"]},
                {"terim": "Renault", "tur": "marka", "okunus": "reno", "duyulan": ["reno", "renolt"]},
                {"terim": "Bordeaux", "tur": "yer", "okunus": "bordo", "duyulan": ["bordo", "bordoks"]},
                {"terim": "Kanye", "tur": "kisi", "okunus": "kanye", "duyulan": ["kanyı", "kan ye"]},
            ]
            with open(kaynak_dir / "terimler.jsonl", "w", encoding="utf-8") as f:
                for t in ORNEK_HAVUZ + yabanci_terimler:
                    f.write(json.dumps(t, ensure_ascii=False) + "\n")

            with open(kaynak_dir / "temiz_p01.jsonl", "w", encoding="utf-8") as f:
                for p in ORNEK_PARAGRAFLAR + V14_DONOR_PARAGRAFLAR:
                    f.write(json.dumps(p, ensure_ascii=False) + "\n")

            p15_satirlar = [
                {**UZUN_PARAGRAF_TEKRARLI_1, "id": "p15-0001"},
                {
                    "id": "p15-0002",
                    "tur": "yapay_zekaya_mesaj",
                    "konu": "uzun not 2",
                    "metin": UZUN_PARAGRAF_TEKRARLI_1["metin"] + " Ayrıca yarın sabah erkenden tekrar gözden geçiririz.",
                },
            ]
            with open(kaynak_dir / "temiz_p15.jsonl", "w", encoding="utf-8") as f:
                for p in p15_satirlar:
                    f.write(json.dumps(p, ensure_ascii=False) + "\n")

            p16_satirlar = [
                {**UZUN_PARAGRAF_TEKRARLI_2, "id": "p16-0001"},
                {
                    "id": "p16-0002",
                    "tur": "is_plani",
                    "konu": "uzun not 4",
                    "metin": UZUN_PARAGRAF_TEKRARLI_2["metin"] + " Son kontrolleri de akşam bitirmiş oluruz.",
                },
            ]
            with open(kaynak_dir / "temiz_p16.jsonl", "w", encoding="utf-8") as f:
                for p in p16_satirlar:
                    f.write(json.dumps(p, ensure_ascii=False) + "\n")

            meta = veri_olustur.olustur(
                surum="v1.4",
                tohum=42,
                kaynak_dir=kaynak_dir,
                cikti_dir=cikti_dir,
                n_val=3,
                n_test=3,
            )

            self.assertEqual(meta["surum"], "v1.4")
            self.assertEqual(meta["kaynak_dosyalar"], ["temiz_p01.jsonl", "temiz_p15.jsonl", "temiz_p16.jsonl"])
            self.assertIn("islem_turleri", meta)
            self.assertIn("sonda_silme_komutu", meta)
            self.assertIn("secenek_zinciri", meta)
            self.assertGreater(meta["sonda_silme_komutu"], 0)
            self.assertGreater(meta["secenek_zinciri"], 0)
            self.assertEqual(meta["secenek_zinciri"], meta["islem_turleri"].get("secenek_zinciri", 0))

            # p15/p16 eğitimde 2 kat (8 varyant) olmalı
            train_satirlar = veri_olustur.jsonl(cikti_dir / "train.jsonl")
            p15_p16_sayim: dict[str, int] = {}
            for r in train_satirlar:
                kid = r["meta"]["kaynak_id"]
                if kid.startswith(("p15", "p16")):
                    p15_p16_sayim[kid] = p15_p16_sayim.get(kid, 0) + 1
            self.assertTrue(p15_p16_sayim)
            for kid, adet in p15_p16_sayim.items():
                self.assertEqual(adet, 8, f"{kid} eğitimde 8 varyant değil ({adet})")

            # Bölümler arası toplam tutarlılığı + disk metadata kontrolü
            self.assertEqual(
                sum(meta["bolumler"][ad]["sonda_silme_komutu"] for ad in ("train", "val", "test")),
                meta["sonda_silme_komutu"],
            )
            self.assertEqual(
                sum(meta["bolumler"][ad]["secenek_zinciri"] for ad in ("train", "val", "test")),
                meta["secenek_zinciri"],
            )
            disk_meta = json.loads((cikti_dir / "metadata.json").read_text(encoding="utf-8"))
            self.assertEqual(disk_meta["sonda_silme_komutu"], meta["sonda_silme_komutu"])
            self.assertEqual(disk_meta["secenek_zinciri"], meta["secenek_zinciri"])
            self.assertEqual(disk_meta["islem_turleri"], meta["islem_turleri"])


if __name__ == "__main__":
    unittest.main()
