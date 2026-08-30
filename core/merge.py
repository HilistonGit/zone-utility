"""Unpack several paks, detect path conflicts, auto-merge when possible."""

from __future__ import annotations

import hashlib
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

from . import cfg, repak

HASH_CHUNK = 1024 * 256
TEXT_EXTS = {".cfg", ".ini", ".txt", ".json", ".xml", ".csv", ".uplugin", ".uproject"}


@dataclass
class FileVersion:
    mod: str
    path: Path
    digest: str


@dataclass
class Conflict:
    rel_path: str
    versions: list[FileVersion]
    resolution_mod: Optional[str] = None
    merged_text: Optional[str] = None


@dataclass
class MergePlan:
    staging: Path
    unique_copies: list[tuple[Path, Path]] = field(default_factory=list)
    conflicts: list[Conflict] = field(default_factory=list)
    unpacked: dict[str, Path] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)


def file_digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(HASH_CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_text(path: Path) -> bool:
    if path.suffix.lower() in TEXT_EXTS:
        return True
    if path.name.endswith(".cfg.bin"):
        return False
    try:
        data = path.read_bytes()[:800]
    except OSError:
        return False
    if b"\x00" in data:
        return False
    try:
        data.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


def _rel_key(root: Path, file: Path) -> str:
    return file.relative_to(root).as_posix()


def unpack_paks(
    paks: list[Path],
    dest_root: Path,
    *,
    aes_key: str = "",
    on_line: Optional[Callable[[str], None]] = None,
) -> dict[str, Path]:
    mapping: dict[str, Path] = {}
    dest_root.mkdir(parents=True, exist_ok=True)
    for pak in paks:
        name = pak.stem
        out = dest_root / name
        if out.exists():
            shutil.rmtree(out, ignore_errors=True)
        if on_line:
            on_line(f"Unpacking {pak.name} …")
        repak.unpack(pak, out, aes_key=aes_key, on_line=on_line)
        mapping[name] = out
    return mapping


def build_plan(unpacked: dict[str, Path], staging: Path) -> MergePlan:
    index: dict[str, list[FileVersion]] = {}
    for mod, root in unpacked.items():
        for file in root.rglob("*"):
            if not file.is_file():
                continue
            rel = _rel_key(root, file)
            index.setdefault(rel, []).append(
                FileVersion(mod=mod, path=file, digest=file_digest(file))
            )

    plan = MergePlan(staging=staging, unpacked=unpacked)
    for rel, versions in sorted(index.items()):
        unique_hashes = {v.digest for v in versions}
        dest = staging / Path(*rel.split("/"))
        if len(unique_hashes) == 1:
            plan.unique_copies.append((versions[0].path, dest))
            continue

        if all(_is_text(v.path) for v in versions):
            texts = [v.path.read_text(encoding="utf-8", errors="replace") for v in versions]
            if rel.lower().endswith(".cfg"):
                merged, conflicts = cfg.merge_cfg_texts(texts)
                if merged is not None and not conflicts:
                    plan.notes.append(f"Auto merge cfg: {rel}")
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_text(merged, encoding="utf-8")
                    continue
            if len(set(texts)) == 1:
                plan.unique_copies.append((versions[0].path, dest))
                continue

        plan.conflicts.append(Conflict(rel_path=rel, versions=versions))
    return plan


def apply_copies(plan: MergePlan) -> None:
    for src, dest in plan.unique_copies:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)


def apply_resolutions(plan: MergePlan) -> None:
    for conflict in plan.conflicts:
        dest = plan.staging / Path(*conflict.rel_path.split("/"))
        dest.parent.mkdir(parents=True, exist_ok=True)
        if conflict.merged_text is not None:
            dest.write_text(conflict.merged_text, encoding="utf-8")
            continue
        if not conflict.resolution_mod:
            raise RuntimeError(f"Conflict not resolved: {conflict.rel_path}")
        match = next(v for v in conflict.versions if v.mod == conflict.resolution_mod)
        shutil.copy2(match.path, dest)


def merge_paks(
    paks: list[Path],
    dest_pak: Path,
    *,
    aes_key: str = "",
    version: str = "V11",
    on_line: Optional[Callable[[str], None]] = None,
    resolve: Optional[Callable[[MergePlan], bool]] = None,
    work_dir: Optional[Path] = None,
) -> Path:
    if work_dir is None:
        work = Path(tempfile.mkdtemp(prefix="s2archive_merge_"))
        cleanup = True
    else:
        work = work_dir
        work.mkdir(parents=True, exist_ok=True)
        cleanup = False

    try:
        unpacked_root = work / "unpacked"
        staging = work / "staging"
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
        staging.mkdir(parents=True, exist_ok=True)

        unpacked = unpack_paks(paks, unpacked_root, aes_key=aes_key, on_line=on_line)
        plan = build_plan(unpacked, staging)
        apply_copies(plan)

        if plan.conflicts:
            if resolve is None:
                names = ", ".join(c.rel_path for c in plan.conflicts[:8])
                raise RuntimeError(f"There are conflicts, manual edit is needed: {names}")
            ok = resolve(plan)
            if not ok:
                raise RuntimeError("Merger canceled.")
            apply_resolutions(plan)

        if on_line:
            on_line("Packaging the combined archive …")
        dest_pak.parent.mkdir(parents=True, exist_ok=True)
        if dest_pak.exists():
            dest_pak.unlink()
        repak.pack(staging, dest_pak, version=version, on_line=on_line)
        return dest_pak
    finally:
        if cleanup:
            shutil.rmtree(work, ignore_errors=True)
