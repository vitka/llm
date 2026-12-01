---
name: rust-guidelines
description: Hold Rust code to the Rust Style Guide and the Rust API Guidelines. Use when you write or review Rust code, when you name a Rust item, when you add or change a public item (type, trait, function, method, macro, error, module, crate manifest), when you audit a crate or workspace, or before you report Rust work as done.
compatibility: A Rust toolchain with `cargo fmt` and `cargo clippy`. Python 3.9+ for the bundled `style-scan.py`; without it, check STYLE.md by reading.
---

# rust-guidelines

## Sources

- The Rust Style Guide: <https://doc.rust-lang.org/style-guide/index.html>. `rustfmt`
  is its reference implementation.
- The Rust API Guidelines: <https://rust-lang.github.io/api-guidelines/about.html>.
  Each rule has an ID such as `C-CASE`.

[STYLE.md](STYLE.md) and [API-CHECKLIST.md](API-CHECKLIST.md) hold the rules in
short form. The full text of both books is in `upstream/`, pinned in
`upstream/PIN.md`. Read the matching `upstream/` chapter when a short rule does
not decide a case, or when you must quote the source. Do not edit `upstream/`.
If a source example conflicts with the Rust language, follow the language and
note the correction in the report.

## Project rules win

Before the steps, read:

- applicable `AGENTS.md` and `CLAUDE.md` instructions. Search them for rules on
  comments, doc comments and error or panic messages: a project rule is often
  stricter than the guide (for example, no end-of-line comments at all) and
  then decides the finding;
- formatter and Clippy configuration (`rustfmt.toml` or `.rustfmt.toml`,
  `clippy.toml` or `.clippy.toml`) and Cargo `[lints]` tables;
- `rust-toolchain.toml` or `rust-toolchain`, and the manifests (including
  `rust-version`);
- CI or documented verification commands, including freshness checks for
  generated files.

Use the project's toolchain. CI often pins it outside `rust-toolchain.toml`:
search the workflow files for `toolchain:` and version variables (for example
`rust_clippy: '1.95'`). If the local `cargo clippy --version` or `rustfmt
--version` differs from the pin, run the local one and report a verification
gap: "toolchain mismatch: clippy <local> vs pinned <pin>". A lint that the pinned
version may not have is not a CI failure; list its warnings in a separate group.
Select packages, targets and feature combinations that cover the change; do not
assume every target or feature can be built together locally. When a project rule and a guideline disagree, follow the
project rule and say so in the report.

A recommendation in the guide (comment width, Cargo.toml blank lines) yields to a
consistent repository convention. Measure the convention before you flag it:
`style-scan.py --summary` prints the comment-width percentiles. Flag clear
outliers and lines past the configured maximum, not the convention itself.

## Scope and mode

A review of a diff covers changed code and its affected contracts. Expand to a
crate-wide audit only when requested. A naming question or isolated snippet does
not require workspace commands when no runnable project is available.

The task is a review, an implementation or an audit. An audit is a review of
whole crates rather than a diff: follow [AUDIT.md](AUDIT.md) for its lint
inventory, its triage of API changes and its work split. The mode decides what
each step does:

| | Review | Implementation |
| --- | --- | --- |
| Source and configuration | Do not edit. | Correct within the requested change. |
| 1. Format | Check mode only. | Run the formatter, then the check. |
| 2. Lint | Report warnings. | Fix warnings introduced by the change and applicable warnings in touched code. |
| 3-4. Rule findings | Report each with its location and rule ID. | Resolve each, or report it as an exception with a rule ID and a reason. |
| Pre-existing failures | Report separately. | Report separately; do not fix unrelated code. |
| Done when | Findings and verification gaps are reported. The reviewed code does not have to pass every rule. | Applicable checks pass and findings in scope are resolved or reported. |

## 0. Baseline

Before any edit, run the checks you will report (format, lint, docs, tests,
generator freshness) on the unmodified tree and record each result. A failure
in the baseline is pre-existing by measurement. Without a baseline, label any
attribution of a failure to the original tree as unmeasured.

## 1. Format

Use the project's formatting check, scoped to the affected packages where
possible, for example `cargo fmt -p <package> --check`. Use
`cargo fmt --all --check` when the project requires a workspace-wide check.

After a formatter run, inspect the diff for unrelated changes. If package
formatting would rewrite unrelated files, use a narrower invocation that
preserves the project's edition and formatter settings.

Do not format by hand what `rustfmt` formats. When `rustfmt` cannot format a
construct (a long string, a macro body), apply the Style Guide rules by hand.

## 2. Lint

Use the project's Clippy command and applicable package, target and feature
selection. With no project command, `cargo clippy -p <package> --all-targets` is a
starting point if those targets are supported locally. Clippy lints that map to
API guidelines are in [API-CHECKLIST.md](API-CHECKLIST.md); [AUDIT.md](AUDIT.md)
has the command that turns them on.

## 3. Style rules that rustfmt does not apply

Run the bundled scanner from the project root. Resolve `style-scan.py` relative
to this `SKILL.md`; pass git pathspecs to narrow the scope:

```sh
python3 "/absolute/path/to/rust-guidelines/style-scan.py" [pathspec ...]
```

It reports end-of-line comments, comment width, doc comments below attributes,
block comments, `#[path]` and deferred `let`, and lists generated files
separately. Then check the rules it cannot judge in [STYLE.md](STYLE.md) for each
item in scope: names, comment sentences, attribute placement, `Cargo.toml` order.

The comment rules are preferences, so measure a pattern before you report its
lines. End-of-line comments after attributes (`#[cfg_attr(miri, ignore)] //
reason`) are a common deliberate convention:

```sh
SCAN="/absolute/path/to/rust-guidelines/style-scan.py"
python3 "$SCAN" | grep -c ': eol-comment: #!\?\['                    # after attributes
python3 "$SCAN" | grep ': eol-comment:' | cut -d: -f1 | sort -u | wc -l  # files
```

When a pattern recurs across many files, report it once as the repository
convention, with its count, and list only the lines that break that convention.

## 4. API rules

Do this step when the change adds or changes an externally reachable API or its
contract, or when the user asks for an API review.

Decide what is external:

- Follow public paths and re-exports. A `pub` item inside a private module may
  still be exposed through a `pub use`.
- Public trait members and associated items count even when they have no
  explicit `pub` keyword.
- Items restricted to `pub(crate)`, `pub(super)` or `pub(in ...)`, and unexposed
  items in private modules, are internal.

Check each applicable rule in [API-CHECKLIST.md](API-CHECKLIST.md) against changed
APIs and affected contracts. Apply crate-level rules once per affected crate, not
once per item. A rule that does not apply is skipped, not failed.

| API | Rules |
| --- | --- |
| External, published crate | The full checklist. |
| External, crate not published (`publish = false`, a binary, a workspace-internal library) | The checklist without the **Necessities** group, C-METADATA and C-RELNOTES. |
| Internal | Relevant naming, correctness and documentation guidance only. The full checklist within the requested scope if the user asks for an internal API audit. |

The qualifications in each chapter still apply.

## Generated files

A file whose header says it is generated (`@generated`, "do not edit", "generated
by <script>") is fixed through its generator, never by hand alone:

1. Change the generator.
2. Regenerate, then run the project's formatter on the output if the project
   documents that step.
3. Diff the regenerated file against the committed one. Every hunk must be the
   change you made. Another hunk means the generator had drifted from the
   committed output: make the generator emit the committed text, then
   regenerate again.
4. Run the generator's freshness check (`--check` or the CI equivalent).

If the generator cannot run here (it needs a network, a licensed program or a
long computation), apply the identical text change to the generated file by
hand and report that the file was edited without a regeneration.

## Report

- For each check, distinguish **passed**, **failed** and **not run**, with the
  command and relevant package, target or feature selection.
- If tools, dependencies or the environment prevent a check, give the reason; do
  not claim it passed. A verification gap does not count as successful
  verification.
- Separate pre-existing failures (present in the baseline) from failures caused
  by the change.
- Name each project rule that overrode a guideline.
- Name each generated file edited without a regeneration.
