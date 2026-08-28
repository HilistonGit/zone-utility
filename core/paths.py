"""Application paths, bundled tools and STALKER 2 install discovery."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Optional


def app_dir() -> Path:
    """Writable install dir: next to the exe when frozen, else the project root."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


def resource_dir() -> Path:
    """Bundled assets (PyInstaller extract dir, or the project root)."""
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            return Path(meipass)
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


def icon_path() -> Path:
    return resource_dir() / "assets" / "zone-utility-icon.png"


def config_path() -> Path:
    return app_dir() / "config.json"


def load_config() -> dict:
    path = config_path()
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}
    return {}


def save_config(data: dict) -> None:
    path = config_path()
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def default_output_dir() -> Path:
    cfg = load_config()
    stored = cfg.get("output_dir")
    if stored:
        p = Path(stored)
        if p.exists():
            return p
    if getattr(sys, "frozen", False):
        out = app_dir() / "output"
    else:
        out = app_dir().parent / "output"
    out.mkdir(parents=True, exist_ok=True)
    return out


def _candidate_repak() -> list[Path]:
    root = app_dir()
    names = ["repak.exe", "repak"]
    folders = [
        root,
        root / "vendor",
        resource_dir(),
        resource_dir() / "vendor",
        root.parent / "repak_cli-x86_64-pc-windows-msvc",
        root.parent,
    ]
    found: list[Path] = []
    for folder in folders:
        for name in names:
            p = folder / name
            if p.exists():
                found.append(p)
    which = os.environ.get("PATH", "")
    for item in which.split(os.pathsep):
        for name in names:
            p = Path(item) / name
            if p.exists():
                found.append(p)
    return found


def find_repak() -> Optional[Path]:
    cfg = load_config()
    override = cfg.get("repak_path")
    if override:
        p = Path(override)
        if p.exists():
            return p
    cands = _candidate_repak()
    return cands[0] if cands else None


def _oodle_names() -> list[str]:
    return [
        "oo2core_9_win64.dll",
        "oo2core_8_win64.dll",
        "oo2core_7_win64.dll",
        "oodle.dll",
    ]


def find_oodle(game_dir: Optional[Path] = None) -> Optional[Path]:
    roots = [app_dir(), app_dir() / "vendor", app_dir().parent]
    if game_dir:
        roots.extend(
            [
                game_dir / "Stalker2" / "Binaries" / "Win64",
                game_dir / "Stalker2" / "Content" / "Paks",
                game_dir / "Engine" / "Binaries" / "Win64",
            ]
        )
    for root in roots:
        if not root or not root.exists():
            continue
        for name in _oodle_names():
            p = root / name
            if p.exists():
                return p
    return None


def find_game_dir() -> Optional[Path]:
    cfg = load_config()
    stored = cfg.get("game_dir")
    if stored:
        p = Path(stored)
        if (p / "Stalker2" / "Content" / "Paks").exists():
            return p

    guesses = []
    for drive in "CDEFGL":
        guesses.extend(
            [
                Path(f"{drive}:/Games"),
                Path(f"{drive}:/SteamLibrary/steamapps/common"),
                Path(f"{drive}:/Program Files (x86)/Steam/steamapps/common"),
                Path(f"{drive}:/Program Files/Epic Games"),
            ]
        )
    extra = [
        Path.home() / "Games",
        Path("D:/Games"),
    ]
    for base in guesses + extra:
        if not base.exists():
            continue
        try:
            for child in base.iterdir():
                if not child.is_dir():
                    continue
                name = child.name.lower().replace(".", "").replace(" ", "").replace("-", "")
                if "stalker" in name and (
                    child / "Stalker2" / "Content" / "Paks"
                ).exists():
                    return child
        except OSError:
            continue
    return None


def collect_paks(source: Path, *, recursive: bool = False) -> list[Path]:
    """Return .pak files from a single archive or from a folder."""
    source = Path(source)
    if not source.exists():
        return []
    if source.is_file():
        return [source] if source.suffix.lower() == ".pak" else []
    iterator = source.rglob("*.pak") if recursive else source.glob("*.pak")
    return sorted(p for p in iterator if p.is_file())


def unpack_dest(dest_root: Path, source: Path, pak: Path) -> Path:
    """Place each archive under dest_root, preserving subfolders when unpacking a tree."""
    dest_root = Path(dest_root)
    if source.is_file():
        return dest_root / pak.stem
    try:
        rel = pak.parent.relative_to(source)
    except ValueError:
        rel = Path()
    if rel == Path("."):
        return dest_root / pak.stem
    return dest_root / rel / pak.stem


def paks_dir(game_dir: Optional[Path] = None) -> Optional[Path]:
    game = game_dir or find_game_dir()
    if not game:
        return None
    p = game / "Stalker2" / "Content" / "Paks"
    return p if p.exists() else None
