#!/usr/bin/env python3
"""Собрать Windows-zip: один ZoneUtility.exe + vendor/repak.exe."""

from __future__ import annotations

import shutil
import subprocess
import sys
import time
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
        raise SystemExit(f"No icon: {png}")
    if not pix.save(str(ico), "ICO"):
        raise SystemExit("Failed to save . ico")


def _find_repak() -> Path:
    cands = [
        ROOT / "vendor" / "repak.exe",
        ROOT.parent / "repak_cli-x86_64-pc-windows-msvc" / "repak.exe",
    ]
    for p in cands:
        if p.exists():
            return p
    raise SystemExit("repak.exe was not found - needed for release.")


def _smoke_test(exe: Path) -> None:
    proc = subprocess.Popen(
        [str(exe)],
        cwd=str(exe.parent),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    time.sleep(5)
    if proc.poll() is not None:
        raise SystemExit(f"ZoneUtility.exe closed immediately, code {proc.returncode}")
    proc.terminate()
    try:
        proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)


def main() -> int:
    dist = ROOT / "dist"
    pack_root = dist / "_pack"
    payload = pack_root / "ZoneUtility"
    zip_name = f"ZoneUtility-{__version__}-windows-x64.zip"
    zip_path = dist / zip_name

    png = ROOT / "assets" / "zone-utility-icon.png"
    ico = ROOT / "assets" / "zone-utility-icon.ico"
    _png_to_ico(png, ico)

    shutil.rmtree(pack_root, ignore_errors=True)
    built_exe = dist / "ZoneUtility.exe"
    if built_exe.exists():
        built_exe.unlink()

    subprocess.check_call(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            str(ROOT / "zone-utility.spec"),
        ],
        cwd=str(ROOT),
    )

    if not built_exe.exists():
        raise SystemExit(f"PyInstaller not created {built_exe}")

    # Never ship the incomplete build/ stub — that exe looks for _internal beside itself.
    stub = ROOT / "build" / "zone-utility" / "ZoneUtility.exe"
    if stub.exists():
        stub.unlink()

    payload.mkdir(parents=True, exist_ok=True)
    shutil.copy2(built_exe, payload / "ZoneUtility.exe")
    vendor = payload / "vendor"
    vendor.mkdir(parents=True, exist_ok=True)
    shutil.copy2(_find_repak(), vendor / "repak.exe")

    (payload / "read.txt").write_text(
        "Zone Utility\n"
        "============\n\n"
        "Run ZoneUtility.exe in this folder. Python does not need to set.\n"
        "repak.exe is already in vendor.\n\n"
        "Your mods will appear in output\\packedfiles next to the program.\n"
        "Copy *_P.pak to the ~mods directory at the game.\n\n"
        "Windows might warn about an unknown publisher - it’s normal\n"
        "Unsigned assembly. Click 'Read more' on 'Do it anyway'.\n",
        encoding="utf-8",
    )
    shutil.copy2(ROOT / "LICENSE", payload / "LICENSE.txt")

    print("smoke test…")
    _smoke_test(payload / "ZoneUtility.exe")
    print("smoke test ok")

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
