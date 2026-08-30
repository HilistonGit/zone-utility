#!/usr/bin/env python3
"""Remove the screenshot of the Zone Utility window for README."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from app import APP_NAME
from app.main_window import MainWindow
from app.theme import QSS


def main() -> int:
    docs = ROOT / "docs"
    docs.mkdir(parents=True, exist_ok=True)

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    icon = ROOT / "assets" / "zone-utility-icon.png"
    if icon.exists():
        app.setWindowIcon(QIcon(str(icon)))
    app.setStyleSheet(QSS)

    win = MainWindow()
    win.resize(1180, 760)
    win.unpack_path.setText(r"D:\Mods\~mods")
    win.merge_list.add_pak(Path(r"D:\Mods\~mods\BetterStamina_P.pak"))
    win.merge_list.add_pak(Path(r"D:\Mods\~mods\ItemWeightMinus25_P.pak"))
    win.merge_list.add_pak(Path(r"D:\Mods\~mods\zMutantHP_50percent_P.pak"))
    win.merge_name.setText("~mods_merged_P")
    win.log.clear()
    win._log("repak: ready")
    win._log("Added Archives: 3 of D:\\Mods\\~mods")
    win._goto(2)
    win.show()
    win.raise_()
    win.activateWindow()

    def capture() -> None:
        pix = win.grab()
        dest = docs / "screenshot.png"
        pix.save(str(dest), "PNG")
        print(dest)
        app.quit()

    QTimer.singleShot(900, capture)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
