# Audit a crate or workspace

An audit reviews whole crates, not a diff. It uses the steps in
[SKILL.md](SKILL.md) with three additions: a lint inventory, a triage of API
changes, and, for large workspaces, a split of the work across agents.

## Lint inventory

Default Clippy covers few API guidelines. Turn the mapped lints on as warnings
for one inventory run:

```sh
cargo clippy --workspace --all-targets --message-format=short -- \
  -W missing_debug_implementations \
  -W clippy::missing_errors_doc -W clippy::missing_panics_doc \
  -W clippy::missing_safety_doc \
  -W clippy::iter_without_into_iter -W clippy::into_iter_without_iter \
  -W clippy::fn_params_excessive_bools -W clippy::needless_pass_by_value \
  -W clippy::cargo_common_metadata
```

Count the warnings by lint and by crate (`sort -u` first: a library and its
binary report the same item twice). `cargo_common_metadata` belongs to the
published-crate checklist only; ignore it for unpublished crates.

A count is an inventory, not a list of findings. For each lint with more than
about 20 warnings, read 10 of them spread across crates and classify each as a
defect, a project convention or a false positive. Report the count with that
split ("335 warnings; sample of 10: 3 defects, 7 convention"). Do not state a
proportion you did not sample.

`missing_errors_doc` and `missing_panics_doc` check for the section heading.
C-FAILURE asks for an `# Errors` section, so prose that describes the errors
still deviates from the rule as written. Classify it as convention when the
prose names the error conditions, and as a defect when nothing does.

To keep a fixed rule from coming back, put its lint in the workspace manifest
and opt each member in:

```toml
# Root Cargo.toml
[workspace.lints.rust]
missing_debug_implementations = "warn"

[workspace.lints.clippy]
missing_errors_doc = "warn"

# Each member Cargo.toml
[lints]
workspace = true
```

A member that is also a path dependency of another workspace still resolves
`workspace = true` against its own workspace; confirm with `cargo metadata` in
the other workspace.

## Triage of API changes

C-STRUCT-PRIVATE, C-NEWTYPE, C-CONV-SPECIFIC and C-COMMON-TRAITS need a judgment
per type. Grep every caller in the workspace (tests, benches, examples, sibling
workspaces) before you classify a finding:

- **Apply now**: correct, local to one crate, and every caller compiles
  without an edit in another crate. Typical: a derive, a conversion moved within
  the crate, a field that nothing outside the crate reads made private.
- **Decide first**: needs edits in other crates or changes a contract.
  Report the type, the field or signature, the caller count by file, the
  proposed accessor, constructor or newtype, and the risk. Apply it only after
  the user decides.
- **Keep**: state the reason in one line per group of types.

A field or layout stays as it is when it is:

- part of a `#[repr(C)]`, FFI or device-shared type;
- serialized or deserialized by serde (a rename or privatization changes the
  wire format);
- passive data with independent fields (a report, a record, a config).

A validating constructor that fires on existing code or test data has found an
inconsistency. Report it; do not weaken the check to make it pass.

## Work split for large workspaces

Split by crate, one agent per crate, with each file owned by one agent:

- Each agent edits only its own paths and formats only its own files
  (`rustfmt --edition <edition> <file> ...`). A workspace-wide `cargo fmt --all`
  rewrites files that another agent is editing.
- Generated files and their generators have one owner, so two regenerations do
  not race.
- An edit that crosses crates goes to the coordinator after the per-crate work
  finishes, or to an agent that owns every file it touches.
- Agents share one Cargo target directory and wait on its lock. A compile error
  in another crate during the run is that agent's work in progress; rerun the
  check after it finishes.
- The coordinator runs the full check set once at the end, on the merged tree.
