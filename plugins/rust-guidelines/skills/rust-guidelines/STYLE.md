# Style Guide rules that rustfmt does not apply

Source: `upstream/style-guide/` (`README.md`, `advice.md`, `cargo.md`). `rustfmt`
handles layout according to project configuration. The guide's defaults include
4-space indentation and a 100-column width. The rules below need judgment;
preferences remain preferences, not unconditional failures.

## Names

From `advice.md`, with the finer rules of API guideline C-CASE
(`upstream/api-guidelines/naming.md`):

| item | case |
| --- | --- |
| types, traits, enum variants | `UpperCamelCase` |
| struct fields, functions, methods, locals, modules, macros | `snake_case` |
| constants, immutable statics | `SCREAMING_SNAKE_CASE` |
| generic type parameters | concise `UpperCamelCase`, often one letter: `T` |
| lifetimes | short lowercase: `'a`, `'de`, `'src` |
| crates | `snake_case` in code; no `-rs` or `-rust` suffix |

- An acronym is one word: `Uuid`, `Stdin`, `is_xid_start`. Do not write `UUID` in a type name.
- In `snake_case`, a word is never one letter, except the last word: `btree_map`, not `b_tree_map`; `PI_2` is correct.
- For a keyword, use a raw identifier where allowed (`r#type`), or a trailing underscore (`crate_`). `crate`, `self`, `Self` and `super` cannot be raw identifiers. Do not misspell the word (`krate`). This corrects the invalid `r#crate` example in pinned `advice.md`; see the [Rust Reference](https://doc.rust-lang.org/reference/identifiers.html#raw-identifiers).

## Expressions and modules

- Prefer the expression form where possible: `let x = if y { 1 } else { 0 };`, rather than a `let x;` that each branch assigns.
- Avoid `#[path]` attributes where possible.

## Comments

- Prefer line comments `//` to block comments `/* */`.
- Put one space after `//`.
- Prefer a comment on its own line. A comment after code has one space before it. Inline block comments use surrounding whitespace as if they were identifiers; single-line block comments have a space inside each delimiter.
- Comments should usually be full sentences: a capital letter at the start and a period at the end. An inline block comment may be a note with no punctuation.
- A line that is only a comment should be at most 80 characters wide without its indent, and at most the configured line width with its indent. These comment rules are recommendations in the source.
  - Measure the repository's own width before you flag one (`style-scan.py --summary` prints the percentiles in characters, not bytes). A consistent convention between 80 and the configured maximum is the project's choice. A line past the configured maximum fails either way.
  - A bare trailing `//` that stops `rustfmt` from reflowing a matrix literal is an idiom, not a comment.

## Doc comments

- Prefer `///` to `/** */`.
- Use inner doc comments (`//!` or `/*! */`) only for crate or module docs.
- Put doc comments above attributes.

## Attributes

- Put each attribute on its own line, at the indent of the item.
- Prefer an outer attribute where possible.
- Put one space before and after `=`: `#[foo = 42]`.

## Cargo.toml

- Put `[package]` at the top. In it, put `name` then `version` first, then the other keys, then `description` last.
- Version-sort the keys in each other section.
- Put a blank line before each section header. Do not put blank lines inside a section. Where a long section groups keys under comment blocks (a `[features]` table), removing the blank lines between groups is a judgment call; report it rather than apply it silently.
- Use bare standard keys. Quote non-standard keys only when their names require it.
- Put an array on one line if it fits. If not, put one item per line, each with a trailing comma.
- Put a dependency table on one line in braces if it fits. If not, give it its own `[dependencies.name]` section. "Fits" means within the configured line width (100 by default), so a 101-column inline table moves to its own section.
- `cargo.md` sets no comment rule. Applying the Rust comment preference here, a comment goes on its own line above the key it describes; treat this as a preference, not a source rule.
- `license` is a valid SPDX expression. `homepage` is one full URL with its scheme.
- `description` does not start with the crate name. Wrap it at 80 columns. A multi-sentence description puts the summary sentence on its own first line.
