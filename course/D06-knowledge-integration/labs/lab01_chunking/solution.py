"""Lab 1 (solution) - Chunking strategies and a retrieval hit-rate comparison.

Three chunkers over the same Markdown document:

* fixed_chunks       - fixed-size character windows with overlap (the baseline)
* recursive_chunks   - split on the "largest" natural boundary that works
                       (paragraph -> line -> sentence -> word -> char), then
                       greedily re-pack pieces up to `size` with overlap
* structure_chunks   - Markdown-aware: never crosses a heading, keeps tables
                       atomic (or splits by rows and repeats the header row),
                       and prefixes every chunk with its heading breadcrumb

`evaluate_hit_rate` then measures, for a small set of question -> required
facts cases, how often the top-k retrieved chunks contain every required fact.
That is the metric chunking actually moves: can the retriever surface ONE chunk
that holds the whole answer?

Run the demo:  python solution.py      (offline HashEmbedder; NIM embedder when live)
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Protocol, Sequence

import numpy as np


class Embedder(Protocol):
    def embed(self, texts: Sequence[str], input_type: str = "passage") -> list[list[float]]: ...


@dataclass
class Chunk:
    text: str                                   # what gets embedded and shown to the LLM
    doc_id: str
    index: int                                  # position of the chunk inside its document
    heading_path: tuple[str, ...] = field(default_factory=tuple)   # e.g. ("Handbook", "Rate limits")
    kind: str = "text"                          # "text" | "table"
    start: int = -1                             # char offset in the source (fixed chunker only)


DEFAULT_SEPARATORS: tuple[str, ...] = ("\n\n", "\n", ". ", " ", "")


# --------------------------------------------------------------------------- TODO 1
def fixed_chunks(text: str, size: int, overlap: int = 0, doc_id: str = "doc") -> list[Chunk]:
    """Fixed-size character windows. Window i starts at i * (size - overlap).

    Overlap makes a fact that straddles a boundary appear whole in at least one
    window (if the fact is shorter than the overlap). It costs extra chunks:
    roughly len(text) / (size - overlap) instead of len(text) / size.
    """
    if size <= 0:
        raise ValueError("size must be positive")
    if not 0 <= overlap < size:
        raise ValueError("overlap must be in [0, size)")
    step = size - overlap
    chunks: list[Chunk] = []
    start = 0
    while start < len(text):
        chunks.append(Chunk(text=text[start:start + size], doc_id=doc_id,
                            index=len(chunks), start=start))
        if start + size >= len(text):
            break
        start += step
    return chunks


# --------------------------------------------------------------------------- TODO 2
def _split_recursive(text: str, size: int, separators: Sequence[str]) -> list[str]:
    """Split `text` into pieces no longer than `size`, preferring coarse separators.

    Pick the first separator that occurs in the text ("" always 'occurs' and means
    a hard character cut). Split on it, KEEP the separator attached to the left
    piece (so re-joining pieces reproduces the text), and recurse with the finer
    separators only on pieces that are still too long.
    """
    if len(text) <= size:
        return [text]
    for i, sep in enumerate(separators):
        if sep == "":
            return [text[j:j + size] for j in range(0, len(text), size)]
        if sep in text:
            finer = separators[i + 1:]
            raw = text.split(sep)
            parts = [p + sep for p in raw[:-1]] + [raw[-1]]
            out: list[str] = []
            for p in parts:
                if not p:
                    continue
                out.extend([p] if len(p) <= size else _split_recursive(p, size, finer))
            return out
    return [text[j:j + size] for j in range(0, len(text), size)]


# --------------------------------------------------------------------------- TODO 3
def _merge_with_overlap(pieces: Sequence[str], size: int, overlap: int) -> list[str]:
    """Greedily pack consecutive pieces into chunks of at most `size` chars.

    When a chunk is emitted, drop pieces from its front until at most `overlap`
    chars remain; those trailing pieces start the next chunk. Overlap is thus made
    of whole pieces (whole sentences / words), never a word cut in half.
    """
    chunks: list[str] = []
    cur: list[str] = []
    total = 0
    for p in pieces:
        if cur and total + len(p) > size:
            chunks.append("".join(cur))
            while cur and (total > overlap or total + len(p) > size):
                total -= len(cur.pop(0))
        cur.append(p)
        total += len(p)
    if cur:
        chunks.append("".join(cur))
    return [c.strip() for c in chunks if c.strip()]


def recursive_chunks(text: str, size: int, overlap: int = 0, doc_id: str = "doc",
                     separators: Sequence[str] = DEFAULT_SEPARATORS) -> list[Chunk]:
    if not 0 <= overlap < size:
        raise ValueError("overlap must be in [0, size)")
    pieces = _split_recursive(text, size, separators)
    return [Chunk(text=t, doc_id=doc_id, index=i)
            for i, t in enumerate(_merge_with_overlap(pieces, size, overlap))]


# --------------------------------------------------------------------------- TODO 4
_HEADING = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")


def _is_table_line(line: str) -> bool:
    return line.lstrip().startswith("|")


def _parse_sections(markdown: str) -> list[tuple[tuple[str, ...], list[tuple[str, str]]]]:
    """Return [(heading_path, [(kind, block_text), ...]), ...] in document order."""
    sections: list[tuple[tuple[str, ...], list[tuple[str, str]]]] = []
    stack: list[tuple[int, str]] = []            # (level, title)
    blocks: list[tuple[str, str]] = []
    para: list[str] = []
    table: list[str] = []

    def flush_para() -> None:
        if para:
            blocks.append(("text", "\n".join(para)))
            para.clear()

    def flush_table() -> None:
        if table:
            blocks.append(("table", "\n".join(table)))
            table.clear()

    def close_section() -> None:
        flush_para()
        flush_table()
        if blocks:
            sections.append((tuple(t for _, t in stack), list(blocks)))
            blocks.clear()

    for line in markdown.splitlines():
        m = _HEADING.match(line)
        if m:
            close_section()
            level = len(m.group(1))
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, m.group(2)))
        elif _is_table_line(line):
            flush_para()
            table.append(line.strip())
        elif not line.strip():
            flush_para()
            flush_table()
        else:
            flush_table()
            para.append(line.strip())
    close_section()
    return sections


def _split_table(table: str, budget: int) -> list[str]:
    """Split an oversized table by rows, repeating header + separator row in every part."""
    lines = table.splitlines()
    header = lines[:2] if len(lines) >= 2 and set(lines[1].replace("|", "").strip()) <= set("-: ") else lines[:1]
    rows = lines[len(header):]
    parts: list[str] = []
    cur: list[str] = []
    for row in rows:
        candidate = "\n".join(header + cur + [row])
        if cur and len(candidate) > budget:
            parts.append("\n".join(header + cur))
            cur = []
        cur.append(row)
    if cur or not parts:
        parts.append("\n".join(header + cur))
    return parts


def structure_chunks(markdown: str, size: int, doc_id: str = "doc") -> list[Chunk]:
    """Heading-scoped chunks, atomic tables, breadcrumb prefix on every chunk.

    * A chunk never spans two sections (a heading always starts a new chunk).
    * A table is one chunk if it fits in `size`; otherwise it is split by rows and
      every part repeats the header row, so each part is still self-describing.
    * Text is packed with the recursive splitter (no overlap needed: sections
      are the natural unit and the breadcrumb restores the lost context).
    * Every chunk starts with "H1 > H2 > H3" so a passage like "The refund window
      is 60 days" still says WHICH plan it is about.
    """
    chunks: list[Chunk] = []
    for path, blocks in _parse_sections(markdown):
        crumb = " > ".join(path)
        budget = max(size - len(crumb) - 1, 40)
        text_buf: list[str] = []

        def emit_text() -> None:
            if text_buf:
                body = "\n\n".join(text_buf)
                for piece in _merge_with_overlap(_split_recursive(body, budget, DEFAULT_SEPARATORS), budget, 0):
                    chunks.append(Chunk(text=f"{crumb}\n{piece}" if crumb else piece, doc_id=doc_id,
                                        index=len(chunks), heading_path=path, kind="text"))
                text_buf.clear()

        for kind, block in blocks:
            if kind == "text":
                text_buf.append(block)
                continue
            emit_text()
            for part in ([block] if len(block) <= budget else _split_table(block, budget)):
                chunks.append(Chunk(text=f"{crumb}\n{part}" if crumb else part, doc_id=doc_id,
                                    index=len(chunks), heading_path=path, kind="table"))
        emit_text()
    return chunks


# --------------------------------------------------------------------------- TODO 5
def evaluate_hit_rate(chunks: Sequence[Chunk], cases: Sequence[tuple[str, Sequence[str]]],
                      embedder: Embedder, k: int = 2) -> float:
    """Fraction of cases where at least one of the top-k chunks contains ALL required facts.

    Passages are embedded with input_type="passage", questions with "query"
    (asymmetric embedders such as NeMo Retriever embedding NIMs require this;
    the offline HashEmbedder ignores it). Ranking is exact cosine (flat search).
    """
    if not cases:
        return 0.0
    P = np.asarray(embedder.embed([c.text for c in chunks], input_type="passage"), dtype=float)
    P /= np.linalg.norm(P, axis=1, keepdims=True) + 1e-12
    hits = 0
    for question, facts in cases:
        q = np.asarray(embedder.embed([question], input_type="query")[0], dtype=float)
        q /= np.linalg.norm(q) + 1e-12
        top = np.argsort(-(P @ q), kind="stable")[:k]
        if any(all(f in chunks[i].text for f in facts) for i in top):
            hits += 1
    return hits / len(cases)


# --------------------------------------------------------------------------- demo data
HANDBOOK = """# Acme Cloud Support Handbook

## Starter plan
Starter customers get email support only. The refund window is 14 days from purchase.
Response target is two business days for every severity.

## Enterprise plan
Enterprise customers get a named technical account manager and phone support.
The refund window is 60 days from purchase. Response target is one hour for severity one incidents.

## Rate limits
Limits apply per API key and reset every minute.

| Plan | Requests per minute | Burst |
|---|---|---|
| Starter | 60 | 100 |
| Pro | 600 | 1000 |
| Enterprise | 6000 | 10000 |

## Data retention
Audit logs are kept for 30 days on Starter and 400 days on Enterprise.
Deleted projects are purged after 7 days and cannot be restored after that.

## Security contacts
Report vulnerabilities to the security team through the disclosure portal.
The on-call security engineer acknowledges reports within 24 hours.
"""

CASES: list[tuple[str, list[str]]] = [
    ("What is the refund window on the Enterprise plan?", ["Enterprise", "60 days"]),
    ("What is the refund window for Starter customers?", ["Starter", "14 days"]),
    ("Enterprise rate limit: how many requests per minute?", ["Requests per minute", "| Enterprise | 6000"]),
    ("What burst is allowed on the Pro plan rate limit?", ["Burst", "| Pro | 600 | 1000"]),
    ("How long are audit logs retained on Enterprise?", ["400 days"]),
    ("How quickly are security vulnerability reports acknowledged?", ["24 hours"]),
]


def compare(embedder: Embedder, size: int = 120, overlap: int = 20, k: int = 2) -> dict[str, float]:
    strategies = {
        "fixed": fixed_chunks(HANDBOOK, size, overlap),
        "recursive": recursive_chunks(HANDBOOK, size, overlap),
        "structure": structure_chunks(HANDBOOK, size),
    }
    return {name: evaluate_hit_rate(ch, CASES, embedder, k) for name, ch in strategies.items()}


if __name__ == "__main__":
    from labs_common.llm import HashEmbedder, get_embedder, live_mode

    embedder = get_embedder() if live_mode() else HashEmbedder()
    print(f"embedder: {type(embedder).__name__}")
    for name, chunks in [("fixed", fixed_chunks(HANDBOOK, 120, 20)),
                         ("recursive", recursive_chunks(HANDBOOK, 120, 20)),
                         ("structure", structure_chunks(HANDBOOK, 120))]:
        print(f"\n--- {name}: {len(chunks)} chunks; first two:")
        for c in chunks[:2]:
            print("   ", repr(c.text[:90]))
    for k in (1, 2, 3):
        rates = compare(embedder, k=k)
        print(f"\nhit@{k}: " + "  ".join(f"{n}={r:.2f}" for n, r in rates.items()))
