"""A tiny YAML-subset loader (provided; not a TODO) so the tests need neither PyYAML nor `nat`.

Supports what NeMo Agent Toolkit workflow files in this lab use:
  * nested block mappings by indentation (spaces only)       key: value / key:\n  child: ...
  * block sequences of scalars or of one-line mappings        - item / - key: value
  * flow sequences of scalars                                 [a, b, "c"]
  * scalars: "double" / 'single' quoted, int, float, true/false, null/~, plain strings
  * full-line and trailing comments (# outside quotes)
Not supported (raises ValueError): anchors/aliases, multi-line strings (| >), flow mappings {…},
multi-document streams. Use the real `yaml.safe_load` / `nat validate` for anything bigger.
"""
from __future__ import annotations

import re
from typing import Any

_INT = re.compile(r"^[-+]?\d+$")
_FLOAT = re.compile(r"^[-+]?(\d+\.\d*|\.\d+|\d+)([eE][-+]?\d+)?$")


def _strip_comment(line: str) -> str:
    out, quote = [], None
    for i, ch in enumerate(line):
        if quote:
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
            break
        out.append(ch)
    return "".join(out).rstrip()


def _split_flow(body: str) -> list[str]:
    items, cur, quote = [], [], None
    for ch in body:
        if quote:
            cur.append(ch)
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
            cur.append(ch)
        elif ch == ",":
            items.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    if "".join(cur).strip():
        items.append("".join(cur).strip())
    return items


def parse_scalar(text: str) -> Any:
    t = text.strip()
    if t == "" or t in ("~", "null", "Null", "NULL"):
        return None
    if t[0] in "\"'":
        if len(t) < 2 or t[-1] != t[0]:
            raise ValueError(f"unterminated quoted scalar: {t!r}")
        inner = t[1:-1]
        return inner.replace('\\"', '"').replace("\\\\", "\\") if t[0] == '"' else inner.replace("''", "'")
    if t.startswith("["):
        if not t.endswith("]"):
            raise ValueError(f"unterminated flow sequence: {t!r}")
        return [parse_scalar(x) for x in _split_flow(t[1:-1])]
    if t.startswith(("{", "&", "*", "|", ">")):
        raise ValueError(f"unsupported YAML construct in miniyaml: {t!r}")
    if t in ("true", "True", "TRUE"):
        return True
    if t in ("false", "False", "FALSE"):
        return False
    if _INT.match(t):
        return int(t)
    if _FLOAT.match(t):
        return float(t)
    return t


def _split_key(content: str) -> tuple[str, str] | None:
    """'key: value' -> (key, value); 'key:' -> (key, ''); None if not a mapping entry."""
    quote = None
    for i, ch in enumerate(content):
        if quote:
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == ":" and (i + 1 == len(content) or content[i + 1] == " "):
            key = content[:i].strip()
            if key and key[0] in "\"'":
                key = key[1:-1]
            return key, content[i + 1:].strip()
    return None


def loads(text: str) -> Any:
    lines: list[tuple[int, str]] = []
    for raw in text.splitlines():
        if "\t" in raw[: len(raw) - len(raw.lstrip())]:
            raise ValueError("tabs are not allowed for indentation")
        stripped = _strip_comment(raw)
        if stripped.strip() in ("", "---"):
            continue
        lines.append((len(stripped) - len(stripped.lstrip(" ")), stripped.strip()))
    if not lines:
        return {}
    value, pos = _parse_block(lines, 0, lines[0][0])
    if pos != len(lines):
        raise ValueError(f"unexpected content at line: {lines[pos][1]!r}")
    return value


def _parse_block(lines: list[tuple[int, str]], pos: int, indent: int) -> tuple[Any, int]:
    if lines[pos][1].startswith("- ") or lines[pos][1] == "-":
        return _parse_seq(lines, pos, indent)
    return _parse_map(lines, pos, indent)


def _parse_map(lines, pos, indent):
    out: dict[str, Any] = {}
    while pos < len(lines) and lines[pos][0] == indent:
        content = lines[pos][1]
        kv = _split_key(content)
        if kv is None or content.startswith("- "):
            break
        key, rest = kv
        if key in out:
            raise ValueError(f"duplicate key {key!r}")
        pos += 1
        if rest:
            out[key] = parse_scalar(rest)
        elif pos < len(lines) and (lines[pos][0] > indent or
                                   (lines[pos][0] == indent and lines[pos][1].startswith("- "))):
            out[key], pos = _parse_block(lines, pos, lines[pos][0])
        else:
            out[key] = None
    if pos < len(lines) and lines[pos][0] > indent:
        raise ValueError(f"bad indentation at: {lines[pos][1]!r}")
    return out, pos


def _parse_seq(lines, pos, indent):
    out: list[Any] = []
    while pos < len(lines) and lines[pos][0] == indent and (lines[pos][1].startswith("- ")
                                                           or lines[pos][1] == "-"):
        item = lines[pos][1][1:].strip()
        pos += 1
        kv = _split_key(item) if item and item[0] not in "\"'[" else None
        if kv is not None:
            key, rest = kv
            entry: dict[str, Any] = {key: parse_scalar(rest) if rest else None}
            # continuation keys of the same mapping item are indented past the dash
            while pos < len(lines) and lines[pos][0] > indent:
                sub, pos = _parse_map(lines, pos, lines[pos][0])
                entry.update(sub)
            out.append(entry)
        elif item:
            out.append(parse_scalar(item))
        else:
            sub, pos = _parse_block(lines, pos, lines[pos][0])
            out.append(sub)
    return out, pos


def load(path: str) -> Any:
    with open(path, encoding="utf-8") as f:
        return loads(f.read())
