import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import pytest
pytest.importorskip("PySide6")
from PySide6.QtWidgets import QFileDialog
from gecmetek.arayuz import AnaPencere, uygulama_olustur


@pytest.fixture
def pencere():
    app = uygulama_olustur(); p = AnaPencere(); p.show()
    yield p
    p.close(); app.processEvents()


def test_hesap_ve_hata(pencere):
    h = pencere.hesap
    assert "Boşluklu" in h.l_tur.text() and h.tablo.rowCount() == 5
    h.e_nom.setText("30"); h.e_delik.setText("H7"); h.e_mil.setText("p6"); h.hesapla()
    assert "Sıkı" in h.l_tur.text() and "-35" in h.l_ozet.text().replace("−", "-")
    h.e_mil.setText("zz9"); assert h.hesapla() is False and h.l_hata.text()
    h.e_nom.setText("abc"); h.e_mil.setText("g6"); assert h.hesapla() is False and "sayı" in h.l_hata.text()
    h.e_nom.setText("25,5"); assert h.hesapla() is True                       # virgüllü ondalık


def test_diger_sekmeler(pencere, tmp_path, monkeypatch):
    assert pencere.tercih.tablo.rowCount() == 14 and pencere.it.tablo.rowCount() == 12
    pencere.tercih.e_nom.setText("200"); pencere.tercih.doldur(); assert pencere.tercih.tablo.rowCount() == 12
    pencere.tercih.e_nom.setText("700"); pencere.tercih.doldur(); assert pencere.tercih.l_hata.text()
    y = str(tmp_path / "t.csv"); pencere.tercih.e_nom.setText("40"); pencere.tercih.doldur()
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (y, "")); pencere.tercih.kaydet()
    assert os.path.getsize(y) > 100
    pencere.arama.e_min.setText("-40"); pencere.arama.e_max.setText("-5"); pencere.arama.ara()
    assert pencere.arama.tablo.rowCount() > 0 and pencere.arama.tablo.item(0, 1).text() == "Sıkı geçme"
    pencere.arama.e_min.setText("5000"); pencere.arama.e_max.setText("6000"); pencere.arama.ara()
    assert "bulunamadı" in pencere.arama.l_hata.text()
