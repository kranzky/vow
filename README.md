# Vow

Vow is a programming language designed for a machine author. Its guiding rule: every
function should be checkable from its signature alone. Effects are declared, contracts
are proved by the Z3 SMT solver at compile time, and nothing depends on counting or on
context far away.

```
fn is_sorted(xs: List<Int>) -> Bool do
  return forall i in 0..len(xs): forall j in i..len(xs): xs[i] <= xs[j]
end fn is_sorted

fn search(xs: List<Int>, target: Int) -> Int
  requires is_sorted(xs)
  ensures (-1 <= result) and (result < len(xs))
  ensures (result >= 0) implies (xs[result] == target)
  ensures (result == -1) implies (forall i in 0..len(xs): xs[i] != target)
do
  var lo = 0
  var hi = len(xs)
  while lo < hi
    invariant (0 <= lo) and (lo <= hi) and (hi <= len(xs))
    invariant forall i in 0..lo: xs[i] < target
    invariant forall i in hi..len(xs): xs[i] > target
    decreases hi - lo
  do
    let mid = lo + ((hi - lo) / 2)
    let x = xs[mid]                    // proved in bounds: no runtime check
    if x == target then
      return mid
    elif x < target then
      set lo = mid + 1
    else
      set hi = mid
    end if
  end while
  return -1
end fn search
```

If this compiles, binary search is correct for every sorted input: a returned index
holds the target, `-1` means the target is absent, and the loop terminates.

## What makes it different

- **Contracts are proved, not tested.** Refinement types (`Int where it >= 0`),
  `requires`, `ensures`, loop invariants, quantified properties (`forall i in
  0..len(xs): ...`), termination measures, index bounds and division by zero are proof
  obligations. When a proof fails you get a counterexample:

  ```
  index.vow:3:10: error: cannot prove index in bounds: 0 <= 0 < len(xs)
      counterexample: len(xs) = 0
  ```

- **Effects are part of the signature.** A function is pure unless it says what it
  uses (`uses console`, `fs`, `proc`, `time`, `random` or `net`), and callers must
  declare a superset.
- **No precedence, no counting.** `a + b * c` is an error; write `a + (b * c)`. Every
  block has a labelled end (`end fn search`), so a missing delimiter fails locally.
- **C when you need it.** `extern fn` declares a C function with a contract; callers
  prove its preconditions, and its postconditions are checked each time it returns.
- **Named arguments, no shadowing, no null, no exceptions, no implicit conversions.**
- **Mutable value semantics.** Values are immutable; `var` and `inout` parameters give
  you mutation without aliasing.
- **Typed holes.** Write `?name` and the compiler reports the expected type, the
  variables in scope and every fact it knows at that point.
- **Content-addressed verification.** A function is proved again only when the queries
  its proof sends to Z3 change: not for an edit to a callee's body, or to a type it
  does not use.

## Standard library

Eleven verified modules are built into the compiler, each function with a contract the
verifier can use ([`docs/STDLIB.md`](docs/STDLIB.md) lists them all):

| Module | For |
|---|---|
| `std/text.vow` | `find`, `split`, `lines`, `trim`, `replace`, `starts_with`, ... |
| `std/list.vow` | `sort`, `sort_by`, `binary_search`, `reversed`, `index_of`, `min_of`, ... |
| `std/math.vow` | `min`, `max`, `abs`, `clamp`, `pow`, `gcd`, `isqrt` |
| `std/path.vow` | `join_path`, `base_name`, `dir_name`, `extension`, `normalize` |
| `std/json.vow`, `std/csv.vow` | reading and writing JSON and CSV |
| `std/flags.vow` | command-line options |
| `std/time.vow` | dates and times: `from_ms` and `to_ms` are proved to undo each other |
| `std/random.vow` | random numbers from a seed, the same on every machine |
| `std/sets.vow` | sets of `Int`s or `String`s |
| `std/lines.vow` | the lines of a long text, one at a time |
| `std/fs.vow` | files, as `Result`s that say why an operation failed |

Any file can be imported as a module (`import "geo.vow" as geo`, then `geo.dist(...)`)
or by name (`import "std/text.vow" (split, trim)`), and `private` declarations stay in
their file.
Packages are git repositories pinned to a commit in `vow.pkg` (`vowc add shapes
<git URL>`), imported as `import "@shapes/shapes.vow" as shapes`, and verified with
the program that uses them.

## Self-hosting

The compiler is written in Vow (`compiler/`, about 6,000 lines) and verified by itself:
every index, slice and refinement in it is proved, with no runtime-checked escape
hatches. `make bootstrap` rebuilds it with itself, starting from the C seed, and checks
the fixpoint: the compiler built by itself emits byte-identical C.

It was bootstrapped with a Rust compiler (`bootstrap/`), which is now frozen at the
v0.3 language. The test suite still runs it on every program written in that
language, and both compilers' verifiers must emit identical SMT for each of them.

## Getting started

With [Homebrew](https://brew.sh) (macOS or Linux), which also installs Z3:

```
brew install kranzky/vow/vow
```

Or with the install script, which downloads a prebuilt `vowc` for macOS or Linux and
checks its checksum:

```
curl -fsSL https://vow.kranzky.com/install.sh | sh
```

`vowc` also needs a C compiler (`cc`) and [Z3](https://github.com/Z3Prover/z3)
(`brew install z3`). Vow is tested with Z3 5.3.2: `tools/install-z3.sh` installs exactly
that release, and `vowc version` shows which Z3 it finds. Linux distribution packages are
often much older and may leave hard proofs undecided. Then:

```
vowc run hello.vow        # verify, compile and run
vowc check hello.vow      # verify only
vowc build hello.vow -o hello
```

Commands: `check`, `build -o <exe>`, `run`, `test`, `fmt`, `emit-c`, `hash`, `version`,
`help`.
Options, before or after the file: `--json` (machine-readable diagnostics),
`--no-verify`, `--no-cache`, `--totality` (with `check`), `--check` (with `fmt`).
Arguments after `--` go to the program that `run` runs.

To build from source instead, you need only a C compiler and Z3:

```
make                                  # builds build/vowc from seed/vowc.c
build/vowc run examples/bsearch.vow
make test                             # test suite (also needs Rust for the frozen bootstrap compiler)
```

## Editor support

`vow-lsp` is a language server, installed next to `vowc` by the release archives and
`install.sh` (from source: `make lsp` builds `build/vow-lsp`). As you edit it reports
type and effect errors; when you open or save a file, it also reports failed proofs
(with counterexamples) and holes (with the facts known there). A proof is made while
the server has nothing else to do, so a hover is answered during one, and a failed
proof stays on screen, following its function, until the file is next proved. Hover shows a function's
signature and contract, a type's declaration, or the type of a variable, binding or
field together with what the verifier knows about it at that line (branch conditions,
refinements, invariants, callers' contracts); go to definition finds functions, types, variants and local bindings. Any editor
with an LSP client can use it. Neovim (0.11 or later):

```lua
vim.filetype.add({ extension = { vow = "vow" } })
vim.lsp.config("vow", { cmd = { "vow-lsp" }, filetypes = { "vow" }, root_markers = { ".git" } })
vim.lsp.enable("vow")
```

Helix (`languages.toml`):

```toml
[language-server.vow-lsp]
command = "vow-lsp"

[[language]]
name = "vow"
scope = "source.vow"
file-types = ["vow"]
comment-token = "//"
indent = { tab-width = 2, unit = "  " }
language-servers = ["vow-lsp"]
```

Emacs (Eglot):

```elisp
(define-derived-mode vow-mode prog-mode "Vow")
(add-to-list 'auto-mode-alist '("\\.vow\\'" . vow-mode))
(with-eval-after-load 'eglot (add-to-list 'eglot-server-programs '(vow-mode "vow-lsp")))
```

## Documents

- [`docs/SPEC.md`](docs/SPEC.md): the language specification
- [`docs/STDLIB.md`](docs/STDLIB.md): the standard library
- [`docs/VOW_FOR_LLMS.md`](docs/VOW_FOR_LLMS.md): for language models writing Vow
- [`docs/VOW_FOR_HUMANS.md`](docs/VOW_FOR_HUMANS.md): what people gain when their LLM colleagues write Vow
- [`docs/COMPARISON.md`](docs/COMPARISON.md): how Vow compares with other languages, and where its ideas come from
- [`docs/SOUNDNESS.md`](docs/SOUNDNESS.md): why the verifier is sound, what it trusts, and how that is tested
- [`docs/PACKAGES.md`](docs/PACKAGES.md): using, publishing and listing packages
- [`ROADMAP.md`](ROADMAP.md): milestones and the V1 scope

## Status

The current release is **v0.9.12**, which adds a standard library (seven more verified
modules: lists and sorting, integer arithmetic, paths, command-line options, dates,
seeded random numbers and CSV), three effects (`time`, `random` and `net`, with TCP
connections), more built-ins for files and floating-point mathematics, a language
server that keeps each document's diagnostics and answers while it proves, and
smaller objects (binarytrees uses a third less memory).
v0.9.11 completed the fixes from five independent
reviews of v0.9.9: limits and plain errors where extreme programs crashed the compiler,
proofs run in several Z3 processes at once (the compiler checks itself in 0.6 s, from
1.9 s), counterexamples that show `old(x)` and point at a missing loop invariant,
faster generated code (a struct in a list is updated in place), a `std/json` that
reads exactly JSON, and a stricter command line.
v0.9.10 added lexicographic termination measures
(`decreases a, b`), a much faster verifier (the compiler checked itself in
1.9 s, from 33.5 s), one proof store shared by every program, and strings appended to
in place.
v0.9.9 added the bound `Ord` on type parameters (`<` on
`T`), order on strings, and bounds on generic structs and enums (`struct Range<T: Ord>`).
v0.9.8 added the bound `Eq` on type parameters
(required for `==` on `T`) and generic functions in specifications. v0.9.7 fixed the
findings of a review of the type checker. v0.9.6 added refined type arguments (`List<Nat>`,
`Option<Nat>`, `Result<Nat, String>`, refinements through generic functions) to v0.9.0,
which added modules
(`import "m.vow" as m`, `private`) and packages pinned to git commits
([listed here](https://vow.kranzky.com/packages.html); see the [changelog](CHANGELOG.md)). Vow is an experiment, not yet a V1. Notable gaps:
termination is proved only where measures are given; Unix only.
See the roadmap.

## License

Public domain ([Unlicense](UNLICENSE)).
