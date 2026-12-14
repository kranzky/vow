# Vow

Vow is a programming language for code that a language model writes and a person has
to trust. Contracts are written in a function's signature and proved by the Z3 solver
every time the program is compiled; side effects are declared; and nothing in the
syntax depends on counting or on precedence. Programs compile to C and run at close
to the speed of C. Vow 1.0 runs on macOS and Linux.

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

If this compiles, binary search does what its contract says for every sorted list: a
returned index holds the target, `-1` means the target is absent, no index is out of
bounds, and the loop terminates. Nothing is checked when the program runs: the proof
was made when it was compiled.

## Getting started

Vow runs on **macOS 11 or later** (Apple silicon and Intel) and on **Linux** (x86-64
and arm64). Windows is not supported. `vowc` needs two other programs:

- a C compiler, as `cc` (on macOS `xcode-select --install`; on Linux `gcc` or `clang`);
- [Z3](https://github.com/Z3Prover/z3), to make the proofs. Vow is tested with Z3
  5.3.2. A Linux distribution's package is often much older and may leave hard proofs
  undecided; `vowc version` shows the Z3 it finds and the one it is tested with.

With [Homebrew](https://brew.sh), on macOS or Linux, which installs Z3 as well:

```
brew install kranzky/vow/vow
```

Or with the install script, which downloads `vowc` and the language server `vow-lsp`
for your machine, checks their checksum and puts them in `~/.local/bin`:

```
curl -fsSL https://vow.kranzky.com/install.sh | sh
```

Or from source, which needs only the C compiler and Z3:

```
git clone https://github.com/kranzky/vow && cd vow
make                                  # builds build/vowc from seed/vowc.c
tools/install-z3.sh build/z3          # optional: the tested Z3, into build/z3
export VOW_Z3=$PWD/build/z3/z3        # (without it, vowc runs the z3 on your PATH)
build/vowc run examples/bsearch.vow
make test                             # the test suite (also needs Rust and Python 3)
```

### A first program

Save this as `mean.vow`:

```
fn mean(xs: List<Int>) -> Int do
  var total = 0
  for x in xs do
    set total = total + x
  end for
  return total / len(xs)
end fn mean

fn main() uses console do
  print("mean: " ++ int_to_str(mean([3, 4, 8])) ++ "\n")
end fn main
```

`vowc check mean.vow` refuses it, and shows the input nobody thought of:

```
mean.vow:6:10: error: cannot prove divisor is not zero: len(xs)
    counterexample: total = -1, len(xs) = 0
    total is assigned in a loop, of which the verifier knows only the invariants: if no run reaches these values, add the invariant that excludes them
    in function 'mean'
```

The mean of an empty list is the caller's problem, so say so in the signature:

```
fn mean(xs: List<Int>) -> Int
  requires len(xs) > 0
do
```

Now the program verifies, and every caller has to prove that its list is not empty
(`mean([])` is an error at compile time: `cannot prove precondition of 'mean': len(xs)
> 0`):

```
$ vowc check mean.vow
ok
$ vowc run mean.vow
mean: 5
```

The commands:

```
vowc check mean.vow           # type-check and verify
vowc run mean.vow -- args     # verify, compile and run
vowc build mean.vow -o mean   # verify and compile to an executable
vowc test mean_test.vow       # verify, then run each test_... function
vowc fmt mean.vow             # the canonical layout
```

`vowc help` lists the rest (`emit-c`, `hash`, `add`, `fetch`, `version`) and the
options (`--json` for machine-readable diagnostics, `--no-cache`, `--totality`,
`--check-contracts`, `--no-verify`). A model that is about to write Vow should first
read [Vow for LLMs](docs/VOW_FOR_LLMS.md).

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

## What "verified" means

Every contract that is written holds on every run that reaches it. That sentence has
small print, and it matters:

- **The verifier proves what is written, and nothing else.** A function with no
  `ensures` promises nothing about its result but the type. Whether the contracts say
  what the program is for is still a person's judgement, and it is the review that
  remains.
- **Integer overflow is not proved absent.** It stops the program. `checked_add`,
  `checked_sub` and `checked_mul` are for numbers the program does not control.
- **Termination is proved only where a measure is written** (`decreases`).
- **C called through `extern fn` is trusted**, apart from its contract, which is
  checked each time it returns.

[The specification](docs/SPEC.md#what-a-proof-covers) says this in full, and
[SOUNDNESS.md](docs/SOUNDNESS.md) gives the argument that the verifier is sound, what
it trusts, how that is tested, and every soundness bug found so far.

## When to choose Vow

Choose it for a small program, or one part of a larger system, where a property is
known and worth stating, and where the author is a model: a parser, an encoder, an
escaper, arithmetic on money, a state machine, a command-line tool. There a contract
written once is checked against every later edit, for every input, and the result is
a native program that runs at close to the speed of C.

Do not choose it:

- for a program whose only contract would be "does not crash". Vow's source is longer
  than the same program in Python, by half as much again or more, and in the one
  [trial with an agent](bench/agent/FOLLOWUP.md) it cost about three times the tokens
  to write. What pays for that is contracts, and they have to be written;
- where you need libraries (HTTP, databases, a GUI), closures, concurrency, Unicode
  text (a `String` is bytes) or Windows;
- where you need a maintained product: development is paused (see
  [Status](#status));
- where the proofs are the point and they are deep. Dafny, SPARK and Lean can state
  and prove far more.

[How Vow compares](docs/COMPARISON.md) sets it beside the languages you know, with
measurements.

## Standard library

Twelve modules are built into the compiler, written in Vow and verified like any other
Vow code. About half of their functions have a postcondition that a caller's proof can
use; [`docs/STDLIB.md`](docs/STDLIB.md) says what each one proves and what it only does:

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

The compiler is written in Vow (`compiler/`, about 21,000 lines) and verified by itself:
every index, slice and refinement in it is proved, with no runtime-checked escape
hatches. `make bootstrap` rebuilds it with itself, starting from the C seed, and checks
the fixpoint: the compiler built by itself emits byte-identical C.

It was bootstrapped with a Rust compiler (`bootstrap/`), which is now frozen at the
v0.3 language. The test suite still runs it on every program written in that
language, and both compilers' verifiers must emit identical SMT for each of them.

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
- [`bench/agent/RESULTS.md`](bench/agent/RESULTS.md) and
  [`FOLLOWUP.md`](bench/agent/FOLLOWUP.md): an agent writes the same program in Vow and
  in Python, and what that did and did not show
- [`CHANGELOG.md`](CHANGELOG.md): every release
- [`ROADMAP.md`](ROADMAP.md): what was built, and what was left out

## Status

**Vow 1.0.0**, [released](https://github.com/kranzky/vow/releases/tag/v1.0.0) on 14
December 2026, is the current release. The language, the C backend and the library
are frozen: [the specification](docs/SPEC.md#stability) says what any 1.x
release would keep.

**Development is paused indefinitely** after 1.0. Vow was an experiment in designing a
language for machine authors, and it reached what it set out to build: a compiler
that verifies itself, a library, a language server and a written soundness argument.
What it did not show is that writing Vow costs an agent less than writing Python;
[the follow-up to the agent trial](bench/agent/FOLLOWUP.md) says what was measured.
No further release is scheduled.

Vow stays available: the repository and its issue tracker are open, the releases,
the install script and the Homebrew tap stay where they are, and everything builds
from source with a C compiler. Bugs can be reported at
[github.com/kranzky/vow/issues](https://github.com/kranzky/vow/issues), with no
promise of a reply or a fix. A soundness bug (a program that verifies and breaks its
contract) is the report most worth making.

## License

Public domain ([Unlicense](UNLICENSE)).
