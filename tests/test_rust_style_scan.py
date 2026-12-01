from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Protocol, cast


class Scanner(Protocol):
    def scan(self, path: Path, width: int) -> list[tuple[int, str, str]]: ...

    def rust_files(self, root: Path, paths: list[str]) -> list[Path]: ...

    def comment_widths(self, path: Path) -> list[int]: ...


SCANNER: Path = (
    Path(__file__).resolve().parents[1]
    / "plugins/rust-guidelines/skills/rust-guidelines/style-scan.py"
)
SPEC = importlib.util.spec_from_file_location("style_scan", SCANNER)
if SPEC is None or SPEC.loader is None:
    raise ImportError(f"Cannot load scanner from {SCANNER}")
scanner_module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(scanner_module)
style_scan = cast(Scanner, scanner_module)


class StyleScanTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp: tempfile.TemporaryDirectory[str] = tempfile.TemporaryDirectory(
            prefix="rust-style-test-"
        )
        self.addCleanup(self.temp.cleanup)
        self.root: Path = Path(self.temp.name).resolve()

    def write(self, name: str, content: str) -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def git(self, *args: str) -> None:
        subprocess.run(
            ["git", "-C", str(self.root), *args], check=True, capture_output=True
        )

    def init_repo(self) -> None:
        self.git("init", "-q")
        self.write("tracked.rs", "fn main() {}\n")
        self.git("add", ".")

    def run_scan(self, *args: str) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            [sys.executable, str(SCANNER), "--root", str(self.root), *args],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.stderr, "")
        return result

    def test_mixed_tracked_and_explicit_untracked(self) -> None:
        self.init_repo()
        self.write("new.rs", "fn example() {} // A finding.\n")
        result = self.run_scan("tracked.rs", "new.rs")
        self.assertEqual(result.returncode, 1)
        self.assertIn("new.rs:1: eol-comment", result.stdout)
        self.assertIn("summary (2 files", result.stdout)

    def test_explicit_untracked_alone(self) -> None:
        self.init_repo()
        self.write("new.rs", "fn example() {} // A finding.\n")
        result = self.run_scan("new.rs")
        self.assertEqual(result.returncode, 1)
        self.assertIn("new.rs:1: eol-comment", result.stdout)

    def test_default_scope_remains_tracked_files(self) -> None:
        self.init_repo()
        self.write("new.rs", "fn example() {} // A finding.\n")
        result = self.run_scan()
        self.assertEqual(result.returncode, 0)
        self.assertIn("summary (1 files", result.stdout)

    def test_deleted_tracked_file_is_skipped(self) -> None:
        self.init_repo()
        deleted = self.write("removed.rs", "fn obsolete() {}\n")
        self.git("add", ".")
        deleted.unlink()
        result = self.run_scan()
        self.assertEqual(result.returncode, 0)
        self.assertIn("summary (1 files", result.stdout)

    def test_git_filenames_are_preserved(self) -> None:
        self.init_repo()
        names = ["test cases/example.rs", "café.rs", "tab\tname.rs", "line\nname.rs"]
        for name in names:
            self.write(name, "fn example() {}\n")
        self.git("add", ".")
        self.assertEqual(
            set(style_scan.rust_files(self.root, [])),
            {self.root / name for name in ["tracked.rs", *names]},
        )
        result = self.run_scan()
        self.assertEqual(result.returncode, 0)
        self.assertIn("summary (5 files", result.stdout)

    def test_exclusions_apply_to_explicit_paths(self) -> None:
        self.init_repo()
        self.write("excluded.rs", "fn example() {} // A finding.\n")
        self.git("add", ".")
        self.write("new.rs", "fn example() {} // A finding.\n")
        result = self.run_scan(
            "tracked.rs", "excluded.rs", "new.rs", ":!excluded.rs", ":!new.rs"
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("summary (1 files", result.stdout)

    def test_overlapping_pathspecs_do_not_duplicate_files(self) -> None:
        self.init_repo()
        result = self.run_scan(".", "tracked.rs")
        self.assertEqual(result.returncode, 0)
        self.assertIn("summary (1 files", result.stdout)

    def test_explicit_file_outside_git(self) -> None:
        path = self.write("example.rs", "fn example() {} // A finding.\n")
        result = self.run_scan(str(path))
        self.assertEqual(result.returncode, 1)
        self.assertIn("example.rs:1: eol-comment", result.stdout)

    def test_generated_headers(self) -> None:
        self.init_repo()
        for header in ["Generated by build.py", "@generated", "DO NOT EDIT"]:
            with self.subTest(header=header):
                self.write(
                    "generated.rs", f"// {header}\nfn example() {{}} // A finding.\n"
                )
                result = self.run_scan("generated.rs")
                self.assertEqual(result.returncode, 0)
                self.assertIn(
                    "generated files with findings (fix through the generator): 1",
                    result.stdout,
                )
                self.assertNotIn("eol-comment", result.stdout)

    def test_multiline_strings_do_not_produce_findings_or_widths(self) -> None:
        content = (
            "\n#[allow(dead_code)]\n/// String data.\n#[path = module]\nlet x;\n"
            + "//"
            + "x" * 110
            + "\n"
        )
        for opener, closer in [('r##"', '"##'), ('"', '"')]:
            with self.subTest(opener=opener):
                path = self.write(
                    "example.rs",
                    f"const SAMPLE: &str = {opener}{content}{closer};\n// Real.\n",
                )
                self.assertEqual(style_scan.scan(path, 100), [])
                self.assertEqual(style_scan.comment_widths(path), [len("// Real.")])

    def test_block_comment_contents_are_not_code(self) -> None:
        path = self.write(
            "example.rs",
            "/*\n#[allow(dead_code)]\n/// Text.\n#[path = module]\nlet x;\n"
            + "//"
            + "x" * 110
            + "\n*/\n",
        )
        self.assertEqual(
            [rule for _, rule, _ in style_scan.scan(path, 100)], ["block-comment"]
        )
        self.assertEqual(style_scan.comment_widths(path), [])

    def test_real_rules_are_still_reported(self) -> None:
        path = self.write(
            "example.rs",
            '#[allow(dead_code)]\n/// Documentation.\n#[path = "module.rs"]\n'
            "mod example;\n/* Comment. */\n/** Documentation. */\n"
            "fn example() {\n    let x;\n    x = 1; // Comment.\n}\n"
            + "//"
            + " word" * 22
            + "\n",
        )
        self.assertEqual(
            {rule for _, rule, _ in style_scan.scan(path, 100)},
            {
                "doc-after-attr",
                "path-attr",
                "block-comment",
                "block-doc",
                "deferred-let",
                "eol-comment",
                "comment-width",
            },
        )

    def test_comment_after_multiline_string_is_reported(self) -> None:
        path = self.write(
            "example.rs", 'const SAMPLE: &str = "text\n" // Comment.\n;\n'
        )
        self.assertEqual(
            [rule for _, rule, _ in style_scan.scan(path, 100)], ["eol-comment"]
        )

    def test_unbreakable_comment_width_is_exempt(self) -> None:
        url = "https://example.com/" + "a" * 90
        path = self.write(
            "example.rs",
            f"    /// [`Link`]: {url}\n"
            f"    // See {url}\n"
            f"    /// [`Link`]: https://example.com/{'c' * 70}\n"
            f"    // A wrappable line that ends with {'b' * 60} and more\n",
        )
        self.assertEqual(
            [rule for _, rule, _ in style_scan.scan(path, 100)],
            [
                "comment-width-unbreakable",
                "comment-width-unbreakable",
                "comment-width-unbreakable",
                "comment-width",
            ],
        )

    def test_bare_trailing_comment_stays_exempt(self) -> None:
        path = self.write("example.rs", "const MATRIX: [u8; 1] = [1, //\n];\n")
        self.assertEqual(style_scan.scan(path, 100), [])

    def test_script_metadata_matches_supported_runtime(self) -> None:
        self.assertIn(
            '# /// script\n# requires-python = ">=3.9"\n# dependencies = []\n# ///\n',
            SCANNER.read_text(encoding="utf-8"),
        )

    def test_width_must_be_positive(self) -> None:
        self.init_repo()
        for width in ("0", "-1"):
            with self.subTest(width=width):
                result = subprocess.run(
                    [
                        sys.executable,
                        str(SCANNER),
                        "--root",
                        str(self.root),
                        "--width",
                        width,
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn("width must be a positive integer", result.stderr)


if __name__ == "__main__":
    unittest.main()
