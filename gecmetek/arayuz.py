"""GeçmeTek arayüzü."""
import csv

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QAction, QColor, QFont, QPainter, QPen, QBrush
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout,
                               QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMainWindow, QMessageBox,
                               QPushButton, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget)

from . import __version__, iso286 as I

STIL = """
QWidget { font-size: 13px; }
QPushButton { padding: 6px 14px; }
QPushButton#birincil { background: #be123c; color: white; border-radius: 4px; }
QPushButton#birincil:hover { background: #d8164a; }
QHeaderView::section { background: #881337; color: white; padding: 5px; border: 0; font-weight: 600; }
QGroupBox { font-weight: 600; margin-top: 10px; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; }
"""
TUR_RENK = {"Boşluklu geçme": "#1b7f3b", "Geçişli geçme": "#b45309", "Sıkı geçme": "#b3261e"}


def uygulama_olustur():
    app = QApplication.instance()
    if app is None:
        app = QApplication([]); app.setStyle("Fusion"); app.setStyleSheet(STIL)
    return app


def tablo_yap(sutunlar):
    t = QTableWidget(0, len(sutunlar)); t.setHorizontalHeaderLabels(sutunlar)
    t.verticalHeader().setVisible(False); t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setAlternatingRowColors(True); t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents); t.horizontalHeader().setStretchLastSection(True)
    return t


def um(v):
    return f"{v:+.1f}".replace(".0", "") if v else "0"


def mm(v):
    return f"{v:.3f}"


class Diyagram(QWidget):
    """Sıfır çizgisine göre delik ve mil tolerans bölgelerini çizer."""
    def __init__(self):
        super().__init__(); self.gecme = None; self.setMinimumHeight(260)

    def ayarla(self, gecme):
        self.gecme = gecme; self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#ffffff"))
        if not self.gecme:
            p.setPen(QColor("#888")); p.drawText(self.rect(), Qt.AlignCenter, "Hesaplanınca tolerans bölgeleri burada görünür"); return
        g = self.gecme
        uc = [g.delik.ust, g.delik.alt, g.mil.ust, g.mil.alt, 0]
        ust, alt = max(uc), min(uc)
        aralik = max(ust - alt, 1.0); pay = aralik * 0.18
        ust += pay; alt -= pay
        W, Hh = self.width(), self.height()
        sol, sag, ust_k, alt_k = 70, W - 20, 20, Hh - 20
        y = lambda v: ust_k + (ust - v) / (ust - alt) * (alt_k - ust_k)
        p.setPen(QPen(QColor("#e5e7eb"), 1))
        adim = 10 ** int(len(str(int(aralik))) - 1)
        for k in range(int(alt // adim) - 1, int(ust // adim) + 2):
            v = k * adim
            if alt <= v <= ust:
                p.drawLine(sol, int(y(v)), sag, int(y(v)))
                p.setPen(QColor("#6b7280")); p.drawText(5, int(y(v)) + 4, f"{v:+g} µm" if v else "0"); p.setPen(QPen(QColor("#e5e7eb"), 1))
        p.setPen(QPen(QColor("#111827"), 2)); p.drawLine(sol, int(y(0)), sag, int(y(0)))
        p.setPen(QColor("#111827")); p.drawText(sol + 4, int(y(0)) - 5, f"Sıfır çizgisi (nominal Ø{g.delik.nominal:g})")
        genislik = (sag - sol) / 3
        for i, (b, renk, ad) in enumerate(((g.delik, "#2563eb", "Delik"), (g.mil, "#be123c", "Mil"))):
            x = sol + genislik * (0.4 + i * 1.2)
            r = QRectF(x, y(b.ust), genislik * 0.8, max(y(b.alt) - y(b.ust), 2))
            dolgu = QColor(renk); dolgu.setAlpha(60)
            p.setBrush(QBrush(dolgu)); p.setPen(QPen(QColor(renk), 2)); p.drawRect(r)
            p.setPen(QColor(renk)); f = QFont(p.font()); f.setBold(True); p.setFont(f)
            p.drawText(r, Qt.AlignCenter, f"{ad} {b.ad}\n{um(b.ust)} / {um(b.alt)}"); f.setBold(False); p.setFont(f)


class HesapSekmesi(QWidget):
    def __init__(self):
        super().__init__()
        self.e_nom = QLineEdit("25"); self.e_delik = QLineEdit("H7"); self.e_mil = QLineEdit("g6")
        for e in (self.e_nom, self.e_delik, self.e_mil):
            e.returnPressed.connect(self.hesapla); e.setMaximumWidth(140)
        form = QFormLayout()
        form.addRow("Nominal ölçü (mm):", self.e_nom); form.addRow("Delik sınıfı:", self.e_delik); form.addRow("Mil sınıfı:", self.e_mil)
        b = QPushButton("Hesapla"); b.setObjectName("birincil"); b.clicked.connect(self.hesapla)
        self.l_hata = QLabel(""); self.l_hata.setStyleSheet("color:#b3261e; font-weight:600"); self.l_hata.setWordWrap(True)
        self.l_tur = QLabel(""); self.l_tur.setStyleSheet("font-size:20px; font-weight:700")
        kutu = QGroupBox("Girdi"); kl = QVBoxLayout(kutu); kl.addLayout(form); kl.addWidget(b); kl.addWidget(self.l_hata)
        kl.addWidget(QLabel("Örnekler: H7/g6 · H8/f7 · K7/h6 · P7/h6")); kl.addStretch(); kutu.setFixedWidth(330)
        self.tablo = tablo_yap(["", "Delik", "Mil"]); self.tablo.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.l_ozet = QLabel(""); self.l_ozet.setWordWrap(True)
        self.diyagram = Diyagram()
        sag = QVBoxLayout(); sag.addWidget(self.l_tur); sag.addWidget(self.tablo); sag.addWidget(self.l_ozet); sag.addWidget(self.diyagram, 1)
        lay = QHBoxLayout(self); lay.addWidget(kutu); lay.addLayout(sag, 1)
        self.gecme = None
        self.hesapla()

    def hesapla(self):
        try:
            nom = float(self.e_nom.text().replace(",", "."))
            self.gecme = I.gecme_hesapla(nom, self.e_delik.text(), self.e_mil.text())
        except ValueError as e:
            self.l_hata.setText("Nominal ölçü geçerli bir sayı olmalı." if "could not convert" in str(e) else str(e))
            return False
        self.l_hata.setText("")
        g = self.gecme
        self.l_tur.setText(f"Ø{nom:g} {g.delik.ad}/{g.mil.ad} — {g.tur}")
        self.l_tur.setStyleSheet(f"font-size:20px; font-weight:700; color:{TUR_RENK[g.tur]}")
        satirlar = [("Üst sapma (µm)", um(g.delik.ust), um(g.mil.ust)), ("Alt sapma (µm)", um(g.delik.alt), um(g.mil.alt)),
                    ("Tolerans (µm)", f"{g.delik.tolerans:g}", f"{g.mil.tolerans:g}"),
                    ("En büyük ölçü (mm)", mm(g.delik.max_olcu), mm(g.mil.max_olcu)),
                    ("En küçük ölçü (mm)", mm(g.delik.min_olcu), mm(g.mil.min_olcu))]
        self.tablo.setRowCount(len(satirlar))
        for i, s in enumerate(satirlar):
            for j, v in enumerate(s):
                h = QTableWidgetItem(v)
                if j:
                    h.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.tablo.setItem(i, j, h)
        self.l_ozet.setText(f"En küçük boşluk: {g.min_boslik:+g} µm   ·   En büyük boşluk: {g.max_boslik:+g} µm   ·   "
                            f"Geçme toleransı: {g.gecme_toleransi:g} µm\n(negatif boşluk = sıkılık / girişim)")
        self.diyagram.ayarla(g)
        return True


class TercihSekmesi(QWidget):
    def __init__(self):
        super().__init__()
        self.e_nom = QLineEdit("25"); self.e_nom.setMaximumWidth(100); self.e_nom.returnPressed.connect(self.doldur)
        b = QPushButton("Listele"); b.setObjectName("birincil"); b.clicked.connect(self.doldur)
        b2 = QPushButton("CSV'ye kaydet…"); b2.clicked.connect(self.kaydet)
        ust = QHBoxLayout(); ust.addWidget(QLabel("Nominal ölçü (mm):")); ust.addWidget(self.e_nom); ust.addWidget(b); ust.addStretch(); ust.addWidget(b2)
        self.tablo = tablo_yap(["Geçme", "Tür", "Min boşluk (µm)", "Maks boşluk (µm)", "Delik (mm)", "Mil (mm)", "Kullanım"])
        self.l_hata = QLabel(""); self.l_hata.setStyleSheet("color:#b3261e")
        lay = QVBoxLayout(self); lay.addLayout(ust); lay.addWidget(self.l_hata); lay.addWidget(self.tablo, 1)
        self.satirlar = []
        self.doldur()

    def doldur(self):
        try:
            nom = float(self.e_nom.text().replace(",", "."))
            liste = I.tercih_edilenler(nom) if I.aralik_indeksi(nom) >= 0 else []
        except ValueError as e:
            self.l_hata.setText("Geçerli bir nominal ölçü girin (0–500 mm)." if "could not" in str(e) else str(e)); return
        self.l_hata.setText("")
        self.satirlar = []
        self.tablo.setRowCount(len(liste))
        for i, (ad, g, acik) in enumerate(liste):
            v = [ad, g.tur, f"{g.min_boslik:+g}", f"{g.max_boslik:+g}", f"{mm(g.delik.min_olcu)} … {mm(g.delik.max_olcu)}",
                 f"{mm(g.mil.min_olcu)} … {mm(g.mil.max_olcu)}", acik]
            self.satirlar.append(v)
            for j, x in enumerate(v):
                h = QTableWidgetItem(x)
                if j == 1:
                    h.setForeground(QColor(TUR_RENK[g.tur]))
                if j in (0, 1):
                    f = h.font(); f.setBold(True); h.setFont(f)
                self.tablo.setItem(i, j, h)

    def kaydet(self):
        if not self.satirlar:
            return
        yol, _ = QFileDialog.getSaveFileName(self, "Kaydet", "tercih_edilen_gecmeler.csv", "CSV (*.csv)")
        if yol:
            with open(yol, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f, delimiter=";"); w.writerow(["Geçme", "Tür", "Min boşluk µm", "Maks boşluk µm", "Delik mm", "Mil mm", "Kullanım"])
                w.writerows(self.satirlar)


class ItSekmesi(QWidget):
    def __init__(self):
        super().__init__()
        self.e_nom = QLineEdit("25"); self.e_nom.setMaximumWidth(100); self.e_nom.returnPressed.connect(self.doldur)
        b = QPushButton("Göster"); b.setObjectName("birincil"); b.clicked.connect(self.doldur)
        self.l_aralik = QLabel(""); self.l_hata = QLabel(""); self.l_hata.setStyleSheet("color:#b3261e")
        ust = QHBoxLayout(); ust.addWidget(QLabel("Nominal ölçü (mm):")); ust.addWidget(self.e_nom); ust.addWidget(b); ust.addWidget(self.l_aralik); ust.addStretch()
        self.tablo = tablo_yap(["Derece", "Tolerans (µm)", "Tolerans (mm)"])
        lay = QVBoxLayout(self); lay.addLayout(ust); lay.addWidget(self.l_hata); lay.addWidget(self.tablo, 1)
        self.doldur()

    def doldur(self):
        try:
            nom = float(self.e_nom.text().replace(",", "."))
            tablo = I.it_tablosu(nom); aralik = I.ARALIKLAR[I.aralik_indeksi(nom)]
        except ValueError as e:
            self.l_hata.setText("Geçerli bir nominal ölçü girin (0–500 mm)." if "could not" in str(e) else str(e)); return
        self.l_hata.setText(""); self.l_aralik.setText(f"Ölçü aralığı: {aralik} mm")
        self.tablo.setRowCount(len(tablo))
        for i, (d, v) in enumerate(tablo):
            for j, x in enumerate((d, f"{v}", f"{v / 1000:.3f}")):
                h = QTableWidgetItem(x)
                if j:
                    h.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.tablo.setItem(i, j, h)


class AramaSekmesi(QWidget):
    def __init__(self):
        super().__init__()
        self.e_nom = QLineEdit("25"); self.e_min = QLineEdit("10"); self.e_max = QLineEdit("60")
        for e in (self.e_nom, self.e_min, self.e_max):
            e.setMaximumWidth(100); e.returnPressed.connect(self.ara)
        b = QPushButton("Ara"); b.setObjectName("birincil"); b.clicked.connect(self.ara)
        ust = QHBoxLayout()
        for ad, w in (("Nominal (mm):", self.e_nom), ("En az boşluk (µm):", self.e_min), ("En çok boşluk (µm):", self.e_max)):
            ust.addWidget(QLabel(ad)); ust.addWidget(w)
        ust.addWidget(b); ust.addStretch()
        self.l_bilgi = QLabel("Boşluk aralığını verin; sıkı geçme için negatif değer yazın (örn. en az −40, en çok −5). Boş bırakılan sınır aranmaz.")
        self.l_bilgi.setStyleSheet("color:#555"); self.l_bilgi.setWordWrap(True)
        self.l_hata = QLabel(""); self.l_hata.setStyleSheet("color:#b3261e")
        self.tablo = tablo_yap(["Geçme", "Tür", "Min boşluk (µm)", "Maks boşluk (µm)", "Geçme toleransı (µm)"])
        lay = QVBoxLayout(self); lay.addLayout(ust); lay.addWidget(self.l_bilgi); lay.addWidget(self.l_hata); lay.addWidget(self.tablo, 1)
        self.ara()

    @staticmethod
    def _sayi(e):
        t = e.text().strip().replace(",", ".").replace("−", "-")
        return float(t) if t else None

    def ara(self):
        try:
            nom, en_az, en_cok = float(self.e_nom.text().replace(",", ".")), self._sayi(self.e_min), self._sayi(self.e_max)
            sonuc = I.boslukla_ara(nom, en_az, en_cok)
        except ValueError as e:
            self.l_hata.setText("Sayıları kontrol edin." if "could not" in str(e) else str(e)); return
        self.l_hata.setText("" if sonuc else "Bu aralığı sağlayan standart geçme bulunamadı.")
        sonuc = sonuc[:200]
        self.tablo.setRowCount(len(sonuc))
        for i, (ad, g) in enumerate(sonuc):
            for j, x in enumerate((ad, g.tur, f"{g.min_boslik:+g}", f"{g.max_boslik:+g}", f"{g.gecme_toleransi:g}")):
                h = QTableWidgetItem(x)
                if j == 1:
                    h.setForeground(QColor(TUR_RENK[g.tur]))
                self.tablo.setItem(i, j, h)


class AnaPencere(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"GeçmeTek — ISO 286 Tolerans ve Geçme Hesaplayıcı  v{__version__}")
        self.resize(1150, 720)
        self.hesap, self.tercih, self.it, self.arama = HesapSekmesi(), TercihSekmesi(), ItSekmesi(), AramaSekmesi()
        t = QTabWidget()
        for w, ad in ((self.hesap, "Geçme hesabı"), (self.tercih, "Tercih edilen geçmeler"), (self.arama, "Boşluğa göre ara"), (self.it, "IT tablosu")):
            t.addTab(w, ad)
        self.setCentralWidget(t)
        self.statusBar().showMessage("ISO 286-1 · 1–500 mm · IT5–IT16 · delik/mil konumları: " + " ".join(I.DELIK_KONUMLARI))
        m = self.menuBar().addMenu("&Dosya"); a = QAction("Çıkış", self); a.triggered.connect(self.close); m.addAction(a)
        y = self.menuBar().addMenu("&Yardım"); a = QAction("Kapsam", self); a.triggered.connect(self.kapsam); y.addAction(a)

    def kapsam(self):
        QMessageBox.information(self, "Kapsam", "• Nominal ölçü: 0–500 mm, ISO 286-1 temel ölçü aralıkları.\n"
                                "• Tolerans dereceleri: IT5–IT16.\n• Mil konumları: d e f g h js k m n p r s; delik konumları: D E F G H JS K M N P R S.\n"
                                "• r/s (R/S) yalnızca 120 mm'ye kadar; K/M/N/P–S deliklerinde en az IT6.\n"
                                "• Sapma tabloları standarttan alınmıştır; kritik parçalarda güncel standart ile karşılaştırın.")
