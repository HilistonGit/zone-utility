#!/usr/bin/env python3
"""Собрать Windows-zip: ZoneUtility.exe + repak.exe."""

from __future__ import annotations

import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import __version__  # noqa: E402


def _png_to_ico(png: Path, ico: Path) -> None:
    from PySide6.QtGui import QPixmap
    from PySide6.QtWidgets import QApplication

    if QApplication.instance() is None:
        QApplication(sys.argv)
    pix = QPixmap(str(png))
    if pix.isNull():
        raise SystemExit(f"Нет иконки: {png}")
    if not pix.save(str(ico), "ICO"):
        raise SystemExit("Не удалось сохранить .ico")


def _find_repak() -> Path:
    cands = [
        ROOT / "vendor" / "repak.exe",
        ROOT.parent / "repak_cli-x86_64-pc-windows-msvc" / "repak.exe",
    ]
    for p in cands:
        if p.exists():
            return p
    raise SystemExit("repak.exe не найден — нужен для релиза.")


def main() -> int:
    dist = ROOT / "dist"
    build = ROOT / "build"
    payload = dist / "ZoneUtility"
    zip_name = f"ZoneUtility-{__version__}-windows-x64.zip"
    zip_path = dist / zip_name

    png = ROOT / "assets" / "zone-utility-icon.png"
    ico = ROOT / "assets" / "zone-utility-icon.ico"
    _png_to_ico(png, ico)

    shutil.rmtree(payload, ignore_errors=True)
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        str(ROOT / "zone-utility.spec"),
    ]
    subprocess.check_call(cmd, cwd=str(ROOT))

    vendor = payload / "vendor"
    vendor.mkdir(parents=True, exist_ok=True)
    shutil.copy2(_find_repak(), vendor / "repak.exe")

    readme = payload / "ПРОЧТИ.txt"
    readme.write_text(
        "Zone Utility\n"
        "============\n\n"
        "Запустите ZoneUtility.exe — Python ставить не нужно.\n"
        "repak.exe уже лежит в папке vendor.\n\n"
        "Готовые моды появятся в output\\packedfiles рядом с программой.\n"
        "Скопируйте *_P.pak в каталог ~mods у игры.\n\n"
        "Windows может предупредить про неизвестного издателя — это обычная\n"
        "неподписанная сборка. Нажмите «Подробнее» → «Выполнить в любом случае».\n",
        encoding="utf-8",
    )
    shutil.copy2(ROOT / "LICENSE", payload / "LICENSE.txt")

    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for file in payload.rglob("*"):
            if file.is_file():
                zf.write(file, file.relative_to(payload.parent))

    print(zip_path)
    print("size_mb", round(zip_path.stat().st_size / 1024 / 1024, 1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
