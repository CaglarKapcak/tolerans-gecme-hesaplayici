"""Başlatma:  python -m gecmetek"""
import sys
from pathlib import Path

from PySide6.QtGui import QIcon

from .arayuz import AnaPencere, uygulama_olustur


def main():
    app = uygulama_olustur()
    ikon = Path(__file__).resolve().parent.parent / "assets" / "icon.png"
    if ikon.exists():
        app.setWindowIcon(QIcon(str(ikon)))
    p = AnaPencere(); p.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
