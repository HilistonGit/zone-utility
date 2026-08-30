"""Thin wrapper around trumank/repak with correct CLI argument order."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable, Optional

from . import paths

IS_WINDOWS = sys.platform.startswith("win")


class RepakError(RuntimeError):
    pass


def _creationflags() -> int:
    if IS_WINDOWS:
        return subprocess.CREATE_NO_WINDOW
    return 0


def ensure_oodle_beside_repak(repak: Path, game_dir: Optional[Path] = None) -> Optional[Path]:
    """repak loads oo2core_*.dll from its own directory."""
    existing = list(repak.parent.glob("oo2core*.dll"))
    if existing:
        return existing[0]
    src = paths.find_oodle(game_dir)
    if not src:
        return None
    dest = repak.parent / src.name
    try:
        if src.resolve() != dest.resolve():
            shutil.copy2(src, dest)
        return dest
    except OSError:
        return src


def run(
    args: list[str],
    *,
    aes_key: str = "",
    cwd: Optional[Path] = None,
    on_line: Optional[Callable[[str], None]] = None,
    timeout: int = 3600,
) -> str:
    repak = paths.find_repak()
    if not repak:
        raise RepakError(
            "repak.exe not found. Put it in the vendor/ folder or next to the program."
        )

    game = paths.find_game_dir()
    ensure_oodle_beside_repak(repak, game)

    cmd: list[str] = [str(repak)]
    key = (aes_key or "").strip()
    if key:
        if key.lower().startswith("0x"):
            key = key[2:]
        cmd.extend(["--aes-key", key])
    cmd.extend(args)

    env = os.environ.copy()
    env["PATH"] = str(repak.parent) + os.pathsep + env.get("PATH", "")

    process = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
        cwd=str(cwd or repak.parent),
        env=env,
        creationflags=_creationflags(),
    )
    chunks: list[str] = []
    assert process.stdout is not None
    for line in process.stdout:
        text = line.rstrip()
        chunks.append(text)
        if on_line:
            on_line(text)
    process.wait(timeout=timeout)
    output = "\n".join(chunks)
    if process.returncode != 0:
        raise RepakError(output or f"repak completed with code {process.returncode}")
    return output


def info(pak: Path, aes_key: str = "", on_line=None) -> str:
    return run(["info", str(pak)], aes_key=aes_key, on_line=on_line)


def list_files(pak: Path, aes_key: str = "", on_line=None) -> list[str]:
    out = run(["list", str(pak)], aes_key=aes_key, on_line=on_line)
    return [ln.strip() for ln in out.splitlines() if ln.strip()]


def unpack(pak: Path, dest: Path, aes_key: str = "", on_line=None) -> str:
    dest.mkdir(parents=True, exist_ok=True)
    return run(
        ["unpack", str(pak), "--output", str(dest)],
        aes_key=aes_key,
        on_line=on_line,
    )


def pack(
    source: Path,
    dest_pak: Path,
    *,
    version: str = "V11",
    mount_point: str = "../../../",
    on_line=None,
) -> str:
    dest_pak.parent.mkdir(parents=True, exist_ok=True)
    if dest_pak.exists():
        dest_pak.unlink()
    return run(
        [
            "pack",
            str(source),
            str(dest_pak),
            "--version",
            version,
            "--mount-point",
            mount_point,
        ],
        on_line=on_line,
    )
