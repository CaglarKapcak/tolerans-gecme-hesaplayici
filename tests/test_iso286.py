import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
from gecmetek import iso286 as I


def sinirlar(b):
    return b.ust, b.alt


@pytest.mark.parametrize("nom,delik,mil,min_b,max_b,tur", [
    (25, "H7", "g6", 7, 41, "Boşluklu geçme"),          # Ø25 H7/g6
    (50, "H7", "h6", 0, 41, "Boşluklu geçme"),
    (30, "H7", "k6", -15, 19, "Geçişli geçme"),
    (20, "H7", "n6", -28, 6, "Geçişli geçme"),
    (30, "H7", "p6", -35, -1, "Sıkı geçme"),
    (50, "H7", "s6", -59, -18, "Sıkı geçme"),
    (10, "H7", "f7", 13, 43, "Boşluklu geçme"),
    (40, "H8", "f7", 25, 89, "Boşluklu geçme"),
    (20, "H9", "d9", 65, 169, "Boşluklu geçme"),
])
def test_bilinen_gecmeler(nom, delik, mil, min_b, max_b, tur):
    g = I.gecme_hesapla(nom, delik, mil)
    assert g.min_boslik == pytest.approx(min_b) and g.max_boslik == pytest.approx(max_b) and g.tur == tur


def test_sinir_olculeri():
    d, m = I.delik_bolgesi(25, "H7"), I.mil_bolgesi(25, "g6")
    assert (d.min_olcu, d.max_olcu) == (25.0, pytest.approx(25.021))
    assert (m.min_olcu, m.max_olcu) == (pytest.approx(24.980), pytest.approx(24.993))


@pytest.mark.parametrize("nom,sinif,es,ei", [
    (30, "K7", 6, -15), (30, "N7", -7, -28), (30, "P7", -14, -35), (50, "S7", -43 + 0, -68),
    (25, "G7", 28, 7), (25, "F8", 53, 20), (10, "JS7", 7.5, -7.5), (80, "M7", 0, -30),
])
def test_delik_konumlari(nom, sinif, es, ei):
    b = I.delik_bolgesi(nom, sinif)
    # S7 (50 mm): ES = −43 + Δ(IT7−IT6=9) = −34, EI = −59 → kontrol ayrıca aşağıda
    if sinif == "S7":
        assert (b.ust, b.alt) == (-34, -59)
    else:
        assert (b.ust, b.alt) == pytest.approx((es, ei))


def test_h_deliklerde_sifir_ve_h_millerde_sifir():
    for nom in (3, 12, 75, 300):
        assert I.delik_bolgesi(nom, "H8").alt == 0
        assert I.mil_bolgesi(nom, "h6").ust == 0


def test_aralik_sinirlari():
    assert I.it_degeri(30, 7) == 21 and I.it_degeri(30.01, 7) == 25          # 30 mm → 18–30 aralığı
    assert I.it_degeri(3, 7) == 10 and I.it_degeri(3.01, 7) == 12
    assert I.it_degeri(500, 7) == 63 and I.it_degeri(0.5, 7) == 10


def test_it_tablosu_formulle_tutarli():
    """IT7 = 16i, IT9 = 40i, IT11 = 100i (i = 0.45·∛D + 0.001·D) ile %4 içinde uyuşur."""
    alt = [1, 3, 6, 10, 18, 30, 50, 80, 120, 180, 250, 315, 400]
    for k, ust in enumerate(I.ARALIK_UST):
        if k == 0:
            continue                                                           # ≤3 mm aralığında standart değerler özel yuvarlanır
        D = math.sqrt(alt[k] * ust)
        i = 0.45 * D ** (1 / 3) + 0.001 * D
        for it, kat in ((7, 16), (9, 40), (11, 100), (13, 250)):
            assert I.IT_TABLO[k][I.IT_DERECELER.index(it)] == pytest.approx(kat * i, rel=0.045), (k, it)
    for satir in I.IT_TABLO:
        assert satir == sorted(satir)                                          # dereceler arttıkça tolerans artar


def test_it_oranlari():
    for satir in I.IT_TABLO[3:]:                                               # IT10 → IT11 ≈ ×1.6, IT7 → IT8 ≈ 1.6
        assert satir[6] / satir[5] == pytest.approx(1.6, rel=0.1)


def test_toleranslar_ve_gecme_toleransi():
    g = I.gecme_hesapla(25, "H7", "g6")
    assert g.gecme_toleransi == 21 + 13 == g.max_boslik - g.min_boslik


def test_js_ve_k_siniflari():
    assert (I.mil_bolgesi(40, "js6").ust, I.mil_bolgesi(40, "js6").alt) == (8.0, -8.0)
    assert I.mil_bolgesi(40, "k6").alt == 2                                    # 30–50: ei=+2
    assert I.mil_bolgesi(40, "k9").alt == 0                                    # k yalnızca IT4–7'de sapmalı


def test_hatalar():
    for nom, d, m in ((0, "H7", "g6"), (600, "H7", "g6"), (30, "X7", "g6"), (30, "H7", "z6"), (30, "H7", "g"),
                      (200, "H7", "s6"), (30, "H4", "g6"), (30, "K5", "h4")):
        with pytest.raises(I.GecmeHatasi):
            I.gecme_hesapla(nom, d, m)


def test_tercih_edilenler_ve_arama():
    t = I.tercih_edilenler(40)
    assert len(t) == len(I.TERCIH_EDILEN) and all(g.delik.nominal == 40 for _, g in [(a, b) for a, b, _ in t])
    assert len(I.tercih_edilenler(200)) == len(I.TERCIH_EDILEN) - 2            # r6, s6 >120 mm desteklenmez
    sonuc = I.boslukla_ara(40, en_az=10, en_cok=80)
    assert sonuc and all(10 <= g.min_boslik and g.max_boslik <= 80 for _, g in sonuc)
    assert I.boslukla_ara(40, en_cok=-5)                                       # sıkı geçme de bulunur
    assert all(g.tur == "Sıkı geçme" for _, g in I.boslukla_ara(40, en_cok=-1))
