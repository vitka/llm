#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///

"""Report Rust Style Guide rules that rustfmt does not apply.

Usage:
    style-scan.py [--root DIR] [--width N] [--summary] [PATH ...]

PATH arguments are git pathspecs under --root (default: the current
directory), e.g. `crates/` or `':!crates/vendored'`; with none, every tracked
`*.rs` file is scanned. Untracked `.rs` paths are scanned directly. Prints one `path:line: rule: text`
line per finding, then a summary. Generated files (a header within the first
40 lines that says generated / do not edit) are counted separately and their
findings are not printed: fix those through the generator.

Rules:
    eol-comment     a `//` comment after code on the same line; a bare
                    trailing `//` (the idiom that stops rustfmt reflowing a
                    matrix literal) is exempt
    comment-width   a comment line wider than --width characters (default: the
                    rustfmt `max_width` of the root, else 100); a line whose
                    word at the limit does not fit on a new comment line either
                    (a long URL), and a rustdoc link definition (`[x]: url`),
                    are only counted in the summary as comment-width-unbreakable
    doc-after-attr  a `///` doc comment directly below an outer attribute
    block-comment   a `/* */` comment (prefer `//`)
    block-doc       a `/** */` or `/*! */` doc comment (prefer `///` / `//!`)
    path-attr       a `#[path = ...]` attribute
    deferred-let    `let x;` assigned later (prefer the expression form)

Widths count characters, not bytes. The summary prints the 50th, 90th and
99th percentile of comment-line widths, so a repository convention narrower
than the configured maximum is visible before anyone flags it.

Exit status: 0 when no finding in a non-generated file, 1 otherwise, 2 on a
usage error.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

GENERATED: re.Pattern[str] = re.compile(
    r"(?i)\bgenerated\s+by\b|\bgenerated\b.*\b(do not edit|by hand)|@generated|do not edit"
)
ATTR: re.Pattern[str] = re.compile(r"^\s*#\[")
PATH_ATTR: re.Pattern[str] = re.compile(r"^\s*#\[path\s*=")
DEFERRED_LET: re.Pattern[str] = re.compile(
    r"^\s*let\s+(mut\s+)?[A-Za-z_]\w*\s*(:\s*[^=;]+)?;\s*$"
)
CHAR_LIT: re.Pattern[str] = re.compile(r"'(\\u\{[0-9a-fA-F]+\}|\\.|[^\\'\n])'")
RAW_START: re.Pattern[str] = re.compile(r'(?:b|c)?r(#*)"')
COMMENT_PREFIX: re.Pattern[str] = re.compile(r"\s*//[/!]?\s?")
LINK_DEF: re.Pattern[str] = re.compile(r"^\s*//[/!]?\s*\[[^\]]+\]:\s*\S+\s*$")
UNBREAKABLE = "comment-width-unbreakable"


def unbreakable(line: str, width: int) -> bool:
    """True for a link definition, or when the word that crosses `width` would
    not fit on a new comment line."""
    if LINK_DEF.match(line):
        return True
    start = line.rfind(" ", 0, width + 1) + 1
    end = line.find(" ", width)
    word = line[start : len(line) if end == -1 else end]
    prefix = COMMENT_PREFIX.match(line)
    return (prefix.end() if prefix else 0) + len(word) > width


def rustfmt_width(root: Path) -> int:
    for name in ("rustfmt.toml", ".rustfmt.toml"):
        path = root / name
        if path.is_file():
            m = re.search(
                r"^\s*max_width\s*=\s*(\d+)",
                path.read_text(encoding="utf-8"),
                re.MULTILINE,
            )
            if m:
                return int(m.group(1))
    return 100


class Lexer:
    """Tracks string and block-comment state across lines."""

    def __init__(self) -> None:
        self.block_depth: int = 0
        self.raw_hashes: int | None = None
        self.in_string: bool = False

    def line_comment_col(self, line: str) -> tuple[int | None, bool, int | None]:
        """Return (column of a `//` line comment or None, saw code before it,
        column of the first block-comment opener outside a string or None)."""
        i, n = 0, len(line)
        code = self.in_string or self.raw_hashes is not None
        block_open: int | None = None
        while i < n:
            if self.block_depth:
                if line.startswith("*/", i):
                    self.block_depth -= 1
                    i += 2
                elif line.startswith("/*", i):
                    self.block_depth += 1
                    i += 2
                else:
                    i += 1
                continue
            if self.raw_hashes is not None:
                end = '"' + "#" * self.raw_hashes
                j = line.find(end, i)
                if j < 0:
                    return None, code, block_open
                i = j + len(end)
                self.raw_hashes = None
                continue
            if self.in_string:
                c = line[i]
                if c == "\\":
                    i += 2
                elif c == '"':
                    self.in_string = False
                    i += 1
                else:
                    i += 1
                continue
            if line.startswith("//", i):
                return i, code, block_open
            if line.startswith("/*", i):
                self.block_depth += 1
                if block_open is None:
                    block_open = i
                i += 2
                continue
            m = RAW_START.match(line, i)
            if m and (i == 0 or not (line[i - 1].isalnum() or line[i - 1] == "_")):
                self.raw_hashes = len(m.group(1))
                code = True
                i = m.end()
                continue
            c = line[i]
            if c == '"':
                self.in_string = True
                code = True
                i += 1
                continue
            if c == "'":
                m = CHAR_LIT.match(line, i)
                code = True
                i = m.end() if m else i + 1
                continue
            if not c.isspace():
                code = True
            i += 1
        return None, code, block_open


def analyze(
    lines: list[str], width: int
) -> tuple[list[tuple[int, str, str]], list[int]]:
    findings: list[tuple[int, str, str]] = []
    widths: list[int] = []
    lexer = Lexer()
    prev = ""
    for no, line in enumerate(lines, 1):
        stripped = line.strip()
        starts_in_block = lexer.block_depth > 0
        starts_in_code = not (
            starts_in_block or lexer.in_string or lexer.raw_hashes is not None
        )
        col, code, block_open = lexer.line_comment_col(line)
        if col is not None and code and line[col:].strip() != "//":
            findings.append((no, "eol-comment", stripped))
        is_comment = col is not None and not line[:col].strip()
        if is_comment:
            widths.append(len(line))
            if len(line) > width:
                rule = UNBREAKABLE if unbreakable(line, width) else "comment-width"
                findings.append((no, rule, f"{len(line)} > {width}"))
        if block_open is not None and not starts_in_block:
            opener = line[block_open : block_open + 4]
            is_doc = opener.startswith("/*!") or (
                opener.startswith("/**") and opener != "/**/"
            )
            findings.append((no, "block-doc" if is_doc else "block-comment", stripped))
        if (
            is_comment
            and stripped.startswith("///")
            and ATTR.match(prev)
            and prev.rstrip().endswith("]")
        ):
            findings.append((no, "doc-after-attr", prev.strip()))
        if starts_in_code and PATH_ATTR.match(line):
            findings.append((no, "path-attr", stripped))
        if starts_in_code and DEFERRED_LET.match(line):
            findings.append((no, "deferred-let", stripped))
        if stripped:
            prev = line if starts_in_code else ""
    return findings, widths


def scan(path: Path, width: int) -> list[tuple[int, str, str]]:
    lines = path.read_text(encoding="utf-8").split("\n")
    return analyze(lines, width)[0]


def comment_widths(path: Path) -> list[int]:
    lines = path.read_text(encoding="utf-8").split("\n")
    return analyze(lines, 0)[1]


def positive_width(value: str) -> int:
    width = int(value)
    if width <= 0:
        raise argparse.ArgumentTypeError("width must be a positive integer")
    return width


def rust_files(root: Path, paths: list[str]) -> list[Path]:
    specs = paths or ["."]
    explicit = {
        Path(os.path.abspath(root / p))
        for p in paths
        if p.endswith(".rs") and (root / p).is_file()
    }
    tracked = subprocess.run(
        ["git", "ls-files", "-z", "--", *specs],
        cwd=root,
        capture_output=True,
        check=False,
    )
    if tracked.returncode != 0:
        return sorted(explicit)

    files = [
        root / os.fsdecode(f) for f in tracked.stdout.split(b"\0") if f.endswith(b".rs")
    ]
    if explicit.difference(files):
        # Ask Git to apply exclusions to explicit untracked paths as well.
        untracked = subprocess.run(
            ["git", "ls-files", "-z", "--others", "--", *specs],
            cwd=root,
            capture_output=True,
            check=False,
        )
        files.extend(
            root / os.fsdecode(f)
            for f in untracked.stdout.split(b"\0")
            if f and root / os.fsdecode(f) in explicit
        )
    return list(dict.fromkeys(f for f in files if f.is_file()))


def percentile(values: list[int], q: float) -> int:
    if not values:
        return 0
    values = sorted(values)
    return values[min(len(values) - 1, int(q * len(values)))]


class Arguments(argparse.Namespace):
    paths: list[str]
    root: Path
    width: int | None
    summary: bool


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("paths", nargs="*")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--width", type=positive_width)
    parser.add_argument("--summary", action="store_true", help="print only the summary")
    args = parser.parse_args(namespace=Arguments())

    root = args.root.resolve()
    width = args.width if args.width is not None else rustfmt_width(root)
    files = rust_files(root, args.paths)
    if not files:
        print(
            "no Rust files: pass .rs paths or git pathspecs under --root",
            file=sys.stderr,
        )
        return 2

    counts: Counter[str] = Counter()
    exempt: Counter[str] = Counter()
    generated: Counter[str] = Counter()
    widths: list[int] = []
    for f in files:
        lines = f.read_text(encoding="utf-8").split("\n")
        head = "\n".join(lines[:40])
        is_generated = bool(GENERATED.search(head))
        found, file_widths = analyze(lines, width)
        if is_generated:
            if found:
                generated[
                    str(f.relative_to(root) if f.is_relative_to(root) else f)
                ] += len(found)
            continue
        widths.extend(file_widths)
        for no, rule, text in found:
            if rule == UNBREAKABLE:
                exempt[rule] += 1
                continue
            counts[rule] += 1
            if not args.summary:
                rel = f.relative_to(root) if f.is_relative_to(root) else f
                print(f"{rel}:{no}: {rule}: {text[:100]}")

    print(f"\n== summary ({len(files)} files, comment width limit {width})")
    for rule, n in sorted(counts.items()):
        print(f"{rule}: {n}")
    for rule, n in exempt.items():
        print(f"{rule} (not a finding): {n}")
    print(
        "comment-line width p50/p90/p99: "
        f"{percentile(widths, 0.5)}/{percentile(widths, 0.9)}/{percentile(widths, 0.99)}"
    )
    if generated:
        print(
            f"generated files with findings (fix through the generator): {len(generated)}"
        )
        for name, n in generated.most_common(10):
            print(f"  {name}: {n}")
    return 1 if counts else 0


if __name__ == "__main__":
    sys.exit(main())
