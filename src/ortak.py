"""Megazeka-Dikte ortak tanımlar: sabit yönerge ve mesaj kurma (eğitim, ölçüm ve çıkarım aynı yerden okur)."""

SABIT_YONERGE = (
    "Sen Megazeka-Dikte'sin. Kullanıcının mikrofonla söyleyip yazıya dökülen metnini temize çek: "
    "dolguları ve tekrarları at, kendini düzelttiği yerde son söylediğini tut, noktalama ve yazımı düzelt. "
    "Anlamı, tonu ve bilgiyi değiştirme, yeni bilgi ekleme. Yalnız düzeltilmiş metni yaz."
)
NOT_BASLIGI = "Kullanıcının notları:"


def sistem_metni(notlar=None, yonerge=True):
    """yonerge=False ve not yoksa None (çıplak girdi)."""
    if not yonerge and not notlar:
        return None
    parcalar = [SABIT_YONERGE] if yonerge else []
    if notlar:
        parcalar.append(f"{NOT_BASLIGI}\n{notlar.strip()}")
    return "\n\n".join(parcalar)


def mesajlar(ham, notlar=None, yonerge=True, cevap=None):
    m = []
    s = sistem_metni(notlar, yonerge)
    if s:
        m.append({"role": "system", "content": s})
    m.append({"role": "user", "content": ham})
    if cevap is not None:
        m.append({"role": "assistant", "content": cevap})
    return m
