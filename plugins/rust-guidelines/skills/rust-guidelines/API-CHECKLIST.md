# Rust API Guidelines checklist

Source: `upstream/api-guidelines/checklist.md`. The full text of each rule is in
`upstream/api-guidelines/<chapter>.md` under a heading that ends with `(C-ID)`.
A Clippy lint in brackets catches part of the rule.
These are summaries, not stronger replacements for the chapters. Check the
chapter's qualifications before recording a failure or making an API change.

## Naming

- **C-CASE**: casing follows RFC 430. See `STYLE.md` § Names.
- **C-CONV**: `as_` is free and borrowed to borrowed. `to_` does work on borrowed data or converts a `Copy` value without consuming it. `into_` consumes a non-`Copy` value; its cost varies. See the chapter's ownership/cost table. [`wrong_self_convention`]
- **C-GETTER**: a getter is `field()`, not `get_field()`. Use `get` only when there is one obvious thing to get.
- **C-ITER**: iterator-producing methods on conceptually homogeneous collections follow `iter`, `iter_mut`, `into_iter` for shared, mutable and owned iteration where supported. This does not require every collection to support all three forms. [`iter_without_into_iter`, `into_iter_without_iter`]
- **C-ITER-TY**: the iterator type name matches the method: `into_iter()` returns `IntoIter`.
- **C-FEATURE**: a Cargo feature name has no `use-` or `with-` prefix.
- **C-WORD-ORDER**: words go in one order across the crate: `ParseIntError`, `ParseFloatError`.

## Interoperability

- **C-COMMON-TRAITS**: eagerly implement applicable common traits: `Copy`, `Clone`, `Eq`, `PartialEq`, `Ord`, `PartialOrd`, `Hash`, `Debug`, `Display`, `Default`. Derive where appropriate; `Display` needs an implementation. Applicability depends on the type's semantics, not just whether an impl compiles.
  - Write a label `Display` with `f.pad(text)`. `f.write_str` drops width and alignment, so `{:<8}` stops padding.
  - A new trait impl can fail lints elsewhere: `Debug` enables `clippy::err_expect` on `.err().expect(..)`, and `Copy` enables `clippy::clone_on_copy` at every `.clone()` of the type, in every crate. Grep the callers before you add `Copy`.
  - Deriving on a public type needs the trait on the types of its private fields too.
- **C-CONV-TRAITS**: conversions use `From`, `TryFrom`, `AsRef`, `AsMut`. Do not implement `Into` or `TryInto`. [`from_over_into`]
- **C-COLLECT**: a collection implements `FromIterator` and `Extend`.
- **C-SERDE**: a data structure implements `Serialize` and `Deserialize`, often behind a `serde` feature.
- **C-SEND-SYNC**: types are `Send` and `Sync` where appropriate; the compiler normally implements these automatically. Assertion tests can catch regressions, especially for types manipulating raw pointers. Do not add unsafe impls merely to satisfy this checklist.
- **C-GOOD-ERR**: an error type implements `std::error::Error`, `Send`, `Sync` and a lowercase `Display` with no trailing period. Never `()` as an error. [`result_unit_err`]
- **C-NUM-FMT**: a binary number type implements `Binary`, `Octal`, `LowerHex`, `UpperHex`.
- **C-RW-VALUE**: a generic reader or writer takes `R: Read` or `W: Write` by value.

## Macros

- **C-EVOCATIVE**: the input syntax looks like the output.
- **C-MACRO-ATTR**: an item macro accepts attributes.
- **C-ANYWHERE**: an item macro works at module scope and in a function.
- **C-MACRO-VIS**: an item macro accepts a visibility specifier.
- **C-MACRO-TY**: a type fragment accepts any type, not one token.

## Documentation

- **C-CRATE-DOC**: the crate doc is complete and has examples.
- **C-EXAMPLE**: public items have useful rustdoc examples, applied within reason. Linking to an applicable example on a related item may suffice. `missing_docs` checks for documentation, not examples.
- **C-QUESTION-MARK**: examples use `?`, not `try!` and not `unwrap`.
- **C-FAILURE**: the doc has `# Errors`, `# Panics` and `# Safety` sections where they apply. [`missing_errors_doc`, `missing_panics_doc`, `missing_safety_doc`]
  - `# Errors` names each error variant (an intra-doc link) and the condition that returns it, read from the body and its callees.
  - `missing_panics_doc` also flags an `expect` on an invariant that always holds. Write the invariant in `# Panics` ("cannot panic: X always holds because Y"). Keep `#[allow]` for a case where the section would mislead, and report it.
- **C-LINK**: prose links to the items it names, with intra-doc links.
- **C-METADATA**: `Cargo.toml` should have `authors`, `description`, `license`, `repository`, `keywords`, `categories`. `documentation` is optional for docs hosted elsewhere than docs.rs; `homepage` is optional for a distinct website, not a duplicate repository or documentation URL. [`cargo_common_metadata`]
- **C-RELNOTES**: release notes record each significant change.
- **C-HIDDEN**: rustdoc does not show implementation details. Use `#[doc(hidden)]` or private items.

## Predictability

- **C-SMART-PTR**: a smart pointer has no inherent methods. Use associated functions: `Box::into_raw(b)`.
- **C-CONV-SPECIFIC**: a conversion lives on the more specific of the two types.
- **C-METHOD**: a function with a clear receiver is a method.
- **C-NO-OUT**: return computed results rather than using out-parameters. Modifying caller-owned data, for example reusing a buffer, is an exception.
- **C-OVERLOAD**: an operator overload does what the operator means.
- **C-DEREF**: only smart pointers implement `Deref` and `DerefMut`.
- **C-CTOR**: constructors are static inherent methods, usually `new`, with alternatives named for their purpose. Resource constructors may use domain names such as `open`, `connect` or `bind`. A no-argument `new()` and `Default` should agree when both exist. [`new_without_default`]

## Flexibility

- **C-INTERMEDIATE**: a function returns the intermediate results it computes, if a caller can use them.
- **C-CALLER-CONTROL**: take ownership when the implementation needs ownership, rather than borrowing and cloning. Otherwise prefer borrowing over taking and dropping the argument. [`needless_pass_by_value`]
- **C-GENERIC**: consider generics to express only the assumptions the function needs, such as iteration or path access. Weigh reuse against code size and signature complexity.
- **C-OBJECT**: a trait intended to be useful as a trait object is object safe; decide its intended use rather than requiring this of every trait.

## Type safety

- **C-NEWTYPE**: a newtype gives a static distinction between values with one representation: `Miles(f64)`, `Kilometers(f64)`.
- **C-CUSTOM-TYPE**: use meaningful argument types when `bool`, `Option` or primitive values obscure intent; consider an enum or newtype. This is not a blanket ban on these types. [`fn_params_excessive_bools`]
- **C-BITFLAG**: a set of flags is a `bitflags` type, not an enum.
- **C-BUILDER**: consider a builder when many inputs, optional settings or construction variants make constructors cumbersome.

## Dependability

- **C-VALIDATE**: enforce input validity whenever practical. Prefer static enforcement through types, then runtime checks; `debug_assert!` is an option for expensive checks that may be disabled in production. Runtime failure may use `Result`, `Option` or panic as appropriate to the contract.
- **C-DTOR-FAIL**: a destructor never fails.
- **C-DTOR-BLOCK**: a destructor that can block has a non-blocking alternative, such as `close()`.

## Debuggability

- **C-DEBUG**: each public type implements `Debug`. [`missing_debug_implementations` rustc lint]
  - Derive it where every field is `Debug` and small. For a large table, a scratch buffer, a handle, a closure or a trait object, write a manual impl that prints the identifying fields and sizes and ends with `finish_non_exhaustive()`.
  - In a `#![no_std]` crate, use `core::fmt`.
- **C-DEBUG-NONEMPTY**: a `Debug` output is never empty.

## Future proofing

- **C-SEALED**: a trait that downstream crates must not implement is sealed.
- **C-STRUCT-PRIVATE**: prefer private fields to preserve representation freedom and invariants. Public fields can be appropriate for passive data structures; they are an API commitment.
  - A candidate is a type whose fields must agree: lengths that match, a value cached from other fields, a validated range. Replace its literals with a constructor that checks the invariant, and give it accessors. [AUDIT.md](AUDIT.md) lists the types to keep and how to triage callers in other crates.
- **C-NEWTYPE-HIDE**: hide implementation details with a newtype, or consider `impl Trait` where its trade-offs fit the API. Do not expose adapter chains unnecessarily.
- **C-STRUCT-BOUNDS**: avoid redundant derived trait bounds on the type; put bounds on impls that need them. Bounds may be required for associated types, `?Sized`, or a bounded `Drop` impl; semantically useful bounds need judgment.

## Necessities

- **C-STABLE**: the public dependencies of a stable crate are stable.
- **C-PERMISSIVE**: for maximum ecosystem compatibility, upstream recommends permissive licensing, commonly `MIT OR Apache-2.0`; a permissive crate should generally use permissive dependencies. This is a recommendation, not authority to change project licensing.
