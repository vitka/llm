# Verification pitfalls

Read when project tooling is missing, when a commit is comments-only, or when choosing which checks to run after a rebase.

## Missing tooling

- Use the closest available fallback and report its narrower coverage and the checks it skips.

## Comments-only commits

Executable content stays byte-identical outside the identified display text or documentation.

- AST or parsed-configuration comparison helps, but compare only after excluding identified display text; inspect that text separately.
- Configuration names, shebangs, type directives, lint pragmas, and Jinja whitespace controls change behavior. Keep every field named `name`, every string literal, and every comment in the comparison until identified as display text.

## Selecting checks

- Select checks by content change and by integration with the destination base.
- Changed commit IDs alone warrant no deployment suite rerun.
- State which revisions were tested. A green final tip validates only the final tip.
