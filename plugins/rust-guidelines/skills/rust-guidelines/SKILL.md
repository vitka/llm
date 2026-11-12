---
name: rust-guidelines
description: Hold Rust code to the Rust Style Guide and the Rust API Guidelines. Use when you write or review Rust code, when you name a Rust item, when you add or change a public item (type, trait, function, method, macro, error, module, crate manifest), or before you report Rust work as done.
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

- applicable `AGENTS.md` and `CLAUDE.md` instructions;
- formatter and Clippy configuration (`rustfmt.toml` or `.rustfmt.toml`,
  `clippy.toml` or `.clippy.toml`) and Cargo `[lints]` tables;
- `rust-toolchain.toml` or `rust-toolchain`, and the manifests (including
  `rust-version`);
- CI or documented verification commands.

Use the project's toolchain. Select packages, targets and feature combinations
that cover the change; do not assume every target or feature can be built
together locally. When a project rule and a guideline disagree, follow the
project rule and say so in the report.

## Scope and mode

A review of a diff covers changed code and its affected contracts. Expand to a
crate-wide audit only when requested. A naming question or isolated snippet does
not require workspace commands when no runnable project is available.

The task is a review or an implementation. The mode decides what each step does:

| | Review | Implementation |
| --- | --- | --- |
| Source and configuration | Do not edit. | Correct within the requested change. |
| 1. Format | Check mode only. | Run the formatter, then the check. |
| 2. Lint | Report warnings. | Fix warnings introduced by the change and applicable warnings in touched code. |
| 3-4. Rule findings | Report each with its location and rule ID. | Resolve each, or report it as an exception with a rule ID and a reason. |
| Pre-existing failures | Report separately. | Report separately; do not fix unrelated code. |
| Done when | Findings and verification gaps are reported. The reviewed code does not have to pass every rule. | Applicable checks pass and findings in scope are resolved or reported. |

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
API guidelines are in [API-CHECKLIST.md](API-CHECKLIST.md).

## 3. Style rules that rustfmt does not apply

Check applicable rules in [STYLE.md](STYLE.md) for each item in scope:
names, comments, doc comments, attributes, `Cargo.toml` order.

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

## Report

- For each check, distinguish **passed**, **failed** and **not run**, with the
  command and relevant package, target or feature selection.
- If tools, dependencies or the environment prevent a check, give the reason; do
  not claim it passed. A verification gap does not count as successful
  verification.
- Separate pre-existing failures from failures caused by the change.
- Name each project rule that overrode a guideline.
