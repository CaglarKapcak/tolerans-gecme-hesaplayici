"""ISO 286-1 sınır ölçüleri ve geçmeler (1–500 mm; IT5–IT16).

Desteklenen mil konumları : d e f g h js k m n p r s   (r, s yalnızca ≤120 mm)
Desteklenen delik konumları: D E F G H JS K M N P R S  (R, S yalnızca ≤120 mm)
Tüm sapmalar µm cinsindendir. Sıfır çizgisi = nominal ölçü.
"""
import math
from bisect import bisect_left
from dataclasses import dataclass


class GecmeHatasi(ValueError):
    pass


# Nominal ölçü aralıkları (üst sınır dahil): 1–3, 3–6, 6–10, 10–18, 18–30, 30–50, 50–80, 80–120, 120–180, 180–250, 250–315, 315–400, 400–500
ARALIK_UST = [3, 6, 10, 18, 30, 50, 80, 120, 180, 250, 315, 400, 500]
ARALIKLAR = ["1–3", "3–6", "6–10", "10–18", "18–30", "30–50", "50–80", "80–120", "120–180", "180–250", "250–315", "315–400", "400–500"]

# Standart tolerans dereceleri (µm), ISO 286-1 Tablo 1
IT_DERECELER = [5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16]
IT_TABLO = [
    [4, 6, 10, 14, 25, 40, 60, 100, 140, 250, 400, 600],
    [5, 8, 12, 18, 30, 48, 75, 120, 180, 300, 480, 750],
    [6, 9, 15, 22, 36, 58, 90, 150, 220, 360, 580, 900],
    [8, 11, 18, 27, 43, 70, 110, 180, 270, 430, 700, 1100],
    [9, 13, 21, 33, 52, 84, 130, 210, 330, 520, 840, 1300],
    [11, 16, 25, 39, 62, 100, 160, 250, 390, 620, 1000, 1600],
    [13, 19, 30, 46, 74, 120, 190, 300, 460, 740, 1200, 1900],
    [15, 22, 35, 54, 87, 140, 220, 350, 540, 870, 1400, 2200],
    [18, 25, 40, 63, 100, 160, 250, 400, 630, 1000, 1600, 2500],
    [20, 29, 46, 72, 115, 185, 290, 460, 720, 1150, 1850, 2900],
    [23, 32, 52, 81, 130, 210, 320, 520, 810, 1300, 2100, 3200],
    [25, 36, 57, 89, 140, 230, 360, 570, 890, 1400, 2300, 3600],
    [27, 40, 63, 97, 155, 250, 400, 630, 970, 1550, 2500, 4000],
]

# Temel sapmalar (µm), ISO 286-1 Tablo 2/3 — her satır ARALIK_UST sırasıyla.
# d,e,f,g: üst sapma es (negatif).  k,m,n,p: alt sapma ei (pozitif).
TEMEL_SAPMA = {
    "d": [-20, -30, -40, -50, -65, -80, -100, -120, -145, -170, -190, -210, -230],
    "e": [-14, -20, -25, -32, -40, -50, -60, -72, -85, -100, -110, -125, -135],
    "f": [-6, -10, -13, -16, -20, -25, -30, -36, -43, -50, -56, -62, -68],
    "g": [-2, -4, -5, -6, -7, -9, -10, -12, -14, -15, -17, -18, -20],
    "k": [0, 1, 1, 1, 2, 2, 2, 3, 3, 4, 4, 4, 5],
    "m": [2, 4, 6, 7, 8, 9, 11, 13, 15, 17, 20, 21, 23],
    "n": [4, 8, 10, 12, 15, 17, 20, 23, 27, 31, 34, 37, 40],
    "p": [6, 12, 15, 18, 22, 26, 32, 37, 43, 50, 56, 62, 68],
}
# r ve s için daha ince aralıklar: (üst sınır, ei) — yalnızca ≤120 mm
R_ALT = [(3, 10), (6, 15), (10, 19), (18, 23), (30, 28), (50, 34), (65, 41), (80, 43), (100, 51), (120, 54)]
S_ALT = [(3, 14), (6, 19), (10, 23), (18, 28), (30, 35), (50, 43), (65, 53), (80, 59), (100, 71), (120, 79)]
INCE = {"r": R_ALT, "s": S_ALT}

MIL_KONUMLARI = ["d", "e", "f", "g", "h", "js", "k", "m", "n", "p", "r", "s"]
DELIK_KONUMLARI = [k.upper() for k in MIL_KONUMLARI]


def aralik_indeksi(nominal):
    if not 0 < nominal <= 500:
        raise GecmeHatasi("Nominal ölçü 0 ile 500 mm arasında olmalı (0 hariç, 500 dahil).")
    return bisect_left(ARALIK_UST, nominal)


def it_degeri(nominal, derece):
    """Standart tolerans IT<derece> (µm)."""
    if derece not in IT_DERECELER:
        raise GecmeHatasi(f"IT{derece} desteklenmiyor (IT5–IT16).")
    return IT_TABLO[aralik_indeksi(nominal)][IT_DERECELER.index(derece)]


@dataclass(frozen=True)
class Bolge:
    """Bir tolerans bölgesi (µm cinsinden sapmalar)."""
    ad: str
    nominal: float
    ust: float     # üst sapma (ES / es)
    alt: float     # alt sapma (EI / ei)

    @property
    def tolerans(self):
        return self.ust - self.alt

    @property
    def max_olcu(self):
        return self.nominal + self.ust / 1000

    @property
    def min_olcu(self):
        return self.nominal + self.alt / 1000


def sinif_ayristir(metin):
    """'H7' → ('H', 7); 'js6' → ('js', 6); 'k6' → ('k', 6)."""
    m = metin.strip()
    i = 0
    while i < len(m) and not m[i].isdigit():
        i += 1
    harf, sayi = m[:i], m[i:]
    if not harf or not sayi.isdigit():
        raise GecmeHatasi(f"'{metin}' geçersiz sınıf. Örnek: H7, g6, JS9.")
    return (harf.upper() if harf.upper() == "JS" and harf.isupper() else harf), int(sayi)


def _temel_mil(harf, nominal, derece):
    """Mil temel sapması: (değer, 'es'|'ei')."""
    h = harf.lower()
    i = aralik_indeksi(nominal)
    if h == "h":
        return 0.0, "es"
    if h in ("d", "e", "f", "g"):
        return float(TEMEL_SAPMA[h][i]), "es"
    if h == "k":
        return (float(TEMEL_SAPMA["k"][i]) if 4 <= derece <= 7 else 0.0), "ei"
    if h in ("m", "n", "p"):
        return float(TEMEL_SAPMA[h][i]), "ei"
    if h in ("r", "s"):
        if nominal > 120:
            raise GecmeHatasi(f"'{h}' konumu bu uygulamada yalnızca 120 mm'ye kadar desteklenir.")
        tablo = INCE[h]
        return float(tablo[bisect_left([u for u, _ in tablo], nominal)][1]), "ei"
    raise GecmeHatasi(f"Desteklenmeyen mil konumu: '{harf}'. Desteklenenler: {', '.join(MIL_KONUMLARI)}.")


def mil_bolgesi(nominal, sinif):
    harf, derece = sinif_ayristir(sinif)
    h = harf.lower()
    it = it_degeri(nominal, derece)
    if h == "js":
        return Bolge(f"{'js'}{derece}", nominal, it / 2, -it / 2)
    deger, tur = _temel_mil(h, nominal, derece)
    ust, alt = (deger, deger - it) if tur == "es" else (deger + it, deger)
    return Bolge(f"{h}{derece}", nominal, ust, alt)


def delik_bolgesi(nominal, sinif):
    harf, derece = sinif_ayristir(sinif)
    H = harf.upper()
    it = it_degeri(nominal, derece)
    if H == "JS":
        return Bolge(f"JS{derece}", nominal, it / 2, -it / 2)
    if H == "H":
        return Bolge(f"H{derece}", nominal, float(it), 0.0)
    h = H.lower()
    if h in ("d", "e", "f", "g"):                                   # A–G: EI = −es(mil)
        ei = -_temel_mil(h, nominal, derece)[0]
        return Bolge(f"{H}{derece}", nominal, ei + it, ei)
    # J–ZC grubu: ES = −ei(mil) (+Δ)
    if H in ("K", "M", "N"):
        delta_gerekli = derece <= 8
    elif H in ("P", "R", "S"):
        delta_gerekli = derece <= 7
    else:
        raise GecmeHatasi(f"Desteklenmeyen delik konumu: '{harf}'. Desteklenenler: {', '.join(DELIK_KONUMLARI)}.")
    if H == "K":
        kolon = float(TEMEL_SAPMA["k"][aralik_indeksi(nominal)])
        es = (-kolon + _delta(nominal, derece)) if derece <= 8 else 0.0
    else:
        kolon, _ = _temel_mil(h, nominal, 7)
        if delta_gerekli:
            es = -kolon + _delta(nominal, derece)
        else:
            es = -kolon
    return Bolge(f"{H}{derece}", nominal, es, es - it)


def _delta(nominal, derece):
    """Δ = IT(n) − IT(n−1): K,M,N ≤IT8 ve P–ZC ≤IT7 için düzeltme."""
    if derece <= 5:
        raise GecmeHatasi("Bu delik konumunda IT6'dan küçük sınıflar için IT4 değeri gerekir; desteklenmiyor (en az 6).")
    return float(it_degeri(nominal, derece) - it_degeri(nominal, derece - 1))


@dataclass(frozen=True)
class Gecme:
    delik: Bolge
    mil: Bolge

    @property
    def min_boslik(self):          # en küçük boşluk (negatifse en büyük sıkılık)
        return self.delik.alt - self.mil.ust

    @property
    def max_boslik(self):
        return self.delik.ust - self.mil.alt

    @property
    def tur(self):
        if self.min_boslik >= 0:
            return "Boşluklu geçme"
        if self.max_boslik <= 0:
            return "Sıkı geçme"
        return "Geçişli geçme"

    @property
    def gecme_toleransi(self):
        return self.delik.tolerans + self.mil.tolerans


def gecme_hesapla(nominal, delik_sinifi, mil_sinifi):
    return Gecme(delik_bolgesi(nominal, delik_sinifi), mil_bolgesi(nominal, mil_sinifi))


# Delik esaslı tercih edilen geçmeler (ISO 286 / TS 1758): (delik, mil, açıklama)
TERCIH_EDILEN = [
    ("H11", "d9", "Çok bol boşluklu geçme: gevşek, geniş toleranslı yataklar"),
    ("H9", "d9", "Bol boşluklu geçme: genel serbest dönme, kaplin yuvaları"),
    ("H8", "e8", "Boşluklu geçme: yüksek devirli yataklar"),
    ("H8", "f7", "Boşluklu geçme: normal yağlamalı kayma yatakları"),
    ("H7", "f6", "Yakın boşluklu geçme: hassas kayma yatakları, kızaklar"),
    ("H7", "g6", "Hassas boşluklu geçme: kılavuzlama, kayar ama oynamayan parçalar"),
    ("H7", "h6", "Kayar geçme: konumlandırma, elle sökülüp takılan parçalar"),
    ("H7", "js6", "Geçişli geçme (hafif): elle ya da hafif vurarak sökülür/takılır"),
    ("H7", "k6", "Geçişli geçme: ahşap çekiçle montaj, rulman yuvası, dişli-mil"),
    ("H7", "m6", "Geçişli geçme (sıkıya yakın): hafif pres, nadiren sökülür"),
    ("H7", "n6", "Sıkıya yakın geçişli geçme: pres ile monte, sökülmesi zor"),
    ("H7", "p6", "Hafif sıkı geçme: pres geçme, hafif tork aktarımı"),
    ("H7", "r6", "Sıkı geçme: yarı kalıcı pres geçme"),
    ("H7", "s6", "Sıkı geçme: kalıcı birleştirme, ısıtma/soğutma ile montaj"),
]


def tercih_edilenler(nominal):
    """Verilen nominal için tercih edilen geçmelerin listesini hesaplar. Desteklenmeyenler atlanır."""
    sonuc = []
    for d, m, aciklama in TERCIH_EDILEN:
        try:
            sonuc.append((d + "/" + m, gecme_hesapla(nominal, d, m), aciklama))
        except GecmeHatasi:
            continue
    return sonuc


def it_tablosu(nominal):
    """[(derece, µm)] — verilen nominal için IT5–IT16."""
    i = aralik_indeksi(nominal)
    return [(f"IT{d}", IT_TABLO[i][k]) for k, d in enumerate(IT_DERECELER)]


def boslukla_ara(nominal, en_az=None, en_cok=None):
    """İstenen boşluk aralığını (µm) sağlayan delik esaslı geçmeleri tarar (H5–H11 × d..s, IT5–IT9 mil).
    en_az/en_cok: istenen minimum ve maksimum boşluk; sıkılık için negatif girilir."""
    uygun = []
    for hd in (6, 7, 8, 9, 11):
        for harf in MIL_KONUMLARI:
            for md in (5, 6, 7, 8, 9):
                try:
                    g = gecme_hesapla(nominal, f"H{hd}", f"{harf}{md}")
                except GecmeHatasi:
                    continue
                if (en_az is None or g.min_boslik >= en_az) and (en_cok is None or g.max_boslik <= en_cok):
                    uygun.append((f"H{hd}/{harf}{md}", g))
    uygun.sort(key=lambda x: x[1].gecme_toleransi, reverse=True)           # en geniş (ucuz) tolerans önce
    return uygun
