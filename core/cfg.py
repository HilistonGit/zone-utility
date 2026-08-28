"""Minimal STALKER 2 .cfg parser used for auto-merge of non-overlapping structs."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional


HEADER_RE = re.compile(
    r"^(?P<name>[^\s:]+)\s*:\s*struct\.begin(?P<attrs>.*)$",
    re.IGNORECASE,
)


@dataclass
class CfgNode:
    name: str
    attrs: str = ""
    fields: dict[str, str] = field(default_factory=dict)
    children: list["CfgNode"] = field(default_factory=list)
    raw_prefix: str = ""

    def to_text(self, indent: int = 0) -> str:
        pad = "   " * indent
        header = f"{pad}{self.name} : struct.begin"
        if self.attrs.strip():
            header += f" {self.attrs.strip()}"
        lines = [header]
        for key, value in self.fields.items():
            lines.append(f"{pad}   {key} = {value}")
        for child in self.children:
            lines.append(child.to_text(indent + 1).rstrip())
        lines.append(f"{pad}struct.end")
        return "\n".join(lines) + "\n"


def _split_attrs(attrs: str) -> dict[str, str]:
    body = attrs.strip()
    if body.startswith("{") and body.endswith("}"):
        body = body[1:-1]
    result: dict[str, str] = {}
    if not body:
        return result
    for part in body.split(";"):
        part = part.strip()
        if not part:
            continue
        if "=" in part:
            k, v = part.split("=", 1)
            result[k.strip()] = v.strip()
        else:
            result[part] = "true"
    return result


def parse_cfg(text: str) -> list[CfgNode]:
    roots: list[CfgNode] = []
    stack: list[CfgNode] = []
    pending_comments: list[str] = []

    for raw in text.splitlines():
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped or stripped.startswith("//"):
            pending_comments.append(line)
            continue
        header = HEADER_RE.match(stripped)
        if header:
            node = CfgNode(
                name=header.group("name"),
                attrs=header.group("attrs").strip(),
                raw_prefix="\n".join(pending_comments),
            )
            pending_comments = []
            if stack:
                stack[-1].children.append(node)
            else:
                roots.append(node)
            stack.append(node)
            continue
        if stripped.lower() == "struct.end":
            if stack:
                stack.pop()
            continue
        if "=" in stripped and stack:
            key, value = stripped.split("=", 1)
            stack[-1].fields[key.strip()] = value.strip()
    return roots


def _merge_nodes(a: CfgNode, b: CfgNode) -> tuple[CfgNode, list[str]]:
    conflicts: list[str] = []
    out = CfgNode(name=a.name, attrs=a.attrs or b.attrs)
    attrs_a = _split_attrs(a.attrs)
    attrs_b = _split_attrs(b.attrs)
    if attrs_a and attrs_b and attrs_a != attrs_b and "bpatch" not in attrs_a and "bpatch" not in attrs_b:
        conflicts.append(f"{a.name}: разные атрибуты struct")
        return a, conflicts

    keys = list(dict.fromkeys([*a.fields.keys(), *b.fields.keys()]))
    for key in keys:
        va, vb = a.fields.get(key), b.fields.get(key)
        if va is None:
            out.fields[key] = vb  # type: ignore[assignment]
        elif vb is None or va == vb:
            out.fields[key] = va
        else:
            conflicts.append(f"{a.name}.{key}")
            out.fields[key] = va

    by_name_a = {c.name: c for c in a.children}
    by_name_b = {c.name: c for c in b.children}
    names = list(dict.fromkeys([*by_name_a.keys(), *by_name_b.keys()]))
    for name in names:
        ca, cb = by_name_a.get(name), by_name_b.get(name)
        if ca is None:
            out.children.append(cb)  # type: ignore[arg-type]
        elif cb is None:
            out.children.append(ca)
        else:
            merged, child_conflicts = _merge_nodes(ca, cb)
            out.children.append(merged)
            conflicts.extend(child_conflicts)
    return out, conflicts


def merge_cfg_texts(texts: list[str]) -> tuple[Optional[str], list[str]]:
    """Return (merged_text, conflict_paths). merged_text is None if incompatible."""
    if not texts:
        return "", []
    trees = [parse_cfg(t) for t in texts]
    if any(not t for t in trees) and any(t for t in trees):
        return None, ["не удалось разобрать cfg"]

    merged: dict[str, CfgNode] = {}
    order: list[str] = []
    conflicts: list[str] = []
    for tree in trees:
        for node in tree:
            if node.name not in merged:
                merged[node.name] = node
                order.append(node.name)
            else:
                merged[node.name], extra = _merge_nodes(merged[node.name], node)
                conflicts.extend(extra)
    if conflicts:
        return None, conflicts
    return "".join(merged[name].to_text() for name in order), []
