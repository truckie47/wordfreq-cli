"""Count word frequencies across text files, keeping ties in first-seen order."""

from __future__ import annotations

import glob
import re
from pathlib import Path

WORD_RE = re.compile(r"[A-Za-z0-9_']+")


def expand_inputs(patterns: list[str]) -> list[Path]:
    """Resolve plain paths, directories and glob patterns into file paths."""
    files: list[Path] = []
    for pattern in patterns:
        if glob.has_magic(pattern):
            matches = [Path(item) for item in sorted(glob.glob(pattern, recursive=True))]
        else:
            candidate = Path(pattern)
            if candidate.is_dir():
                matches = sorted(p for p in candidate.rglob("*.txt") if p.is_file())
            else:
                matches = [candidate]
        for match in matches:
            if match.is_file() and match not in files:
                files.append(match)
    if not files:
        raise FileNotFoundError("no readable input files matched")
    return files


def count_words(
    files: list[Path],
    min_length: int = 1,
    case_sensitive: bool = False,
) -> tuple[dict[str, int], dict[str, int], int]:
    """Count tokens, recording the first-seen index used to break ties."""
    counts: dict[str, int] = {}
    first_seen: dict[str, int] = {}
    total = 0
    for path in files:
        text = path.read_text(encoding="utf-8", errors="replace")
        for token in WORD_RE.findall(text):
            word = token if case_sensitive else token.lower()
            if len(word) < min_length:
                continue
            total += 1
            if word not in counts:
                counts[word] = 0
                first_seen[word] = len(first_seen)
            counts[word] += 1
    return counts, first_seen, total


def rank_words(
    counts: dict[str, int],
    first_seen: dict[str, int],
    top: int,
) -> list[tuple[str, int]]:
    """Sort by descending count, then by first appearance in the input."""
    ordered = sorted(counts.items(), key=lambda item: (-item[1], first_seen[item[0]]))
    return ordered[:top]


def format_table(rows: list[tuple[str, int]], total: int) -> str:
    """Render aligned columns for a terminal."""
    if not rows:
        return "no words counted\n"
    width = max([len("word")] + [len(word) for word, _ in rows])
    lines = [f"{'word'.ljust(width)}  count  share"]
    for word, count in rows:
        share = 100.0 * count / total if total else 0.0
        lines.append(f"{word.ljust(width)}  {count:5d}  {share:5.1f}%")
    return "\n".join(lines) + "\n"
