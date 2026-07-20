"""Count word frequencies across text files, keeping ties in first-seen order."""

from __future__ import annotations

import argparse
import glob
import json
import re
import sys
from pathlib import Path

WORD_RE = re.compile(r"[A-Za-z0-9_']+")
DEFAULT_TOP = 20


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


def format_json(rows: list[tuple[str, int]], total: int, unique: int) -> str:
    """Render the same rows as a compact JSON document."""
    payload = {
        "total_words": total,
        "unique_words": unique,
        "results": [
            {
                "word": word,
                "count": count,
                "share": round(count / total, 4) if total else 0.0,
            }
            for word, count in rows
        ],
    }
    return json.dumps(payload) + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wordfreq",
        description="Count words across text files and print the most frequent ones.",
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        metavar="PATH",
        help="files, directories or glob patterns",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=DEFAULT_TOP,
        metavar="N",
        help="rows to print (default: %(default)s)",
    )
    parser.add_argument(
        "--min-length",
        type=int,
        default=1,
        metavar="N",
        help="drop tokens shorter than N characters (default: %(default)s)",
    )
    parser.add_argument(
        "--case-sensitive",
        action="store_true",
        help="keep original casing instead of folding to lowercase",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit JSON instead of a table",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.top < 1:
        parser.error("--top must be at least 1")
    if args.min_length < 1:
        parser.error("--min-length must be at least 1")
    try:
        files = expand_inputs(args.inputs)
    except FileNotFoundError as exc:
        print(f"wordfreq: {exc}", file=sys.stderr)
        return 2
    counts, first_seen, total = count_words(files, args.min_length, args.case_sensitive)
    rows = rank_words(counts, first_seen, args.top)
    if args.json:
        sys.stdout.write(format_json(rows, total, len(counts)))
    else:
        sys.stdout.write(format_table(rows, total))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
