# How Vow compares

Vow is a small language with one unusual goal: to be easy for a *language model* to
write correctly, and easy for a *person* to trust afterwards. This page compares it
with languages you probably know, credits the languages its ideas come from, and is
plain about what is actually new, what it costs, and when to use something else.

The short version: almost every ingredient of Vow exists somewhere else. What is
unusual is the combination, and the reason for it.

## At a glance

| | Vow | Python | TypeScript | Go | Rust | C | Dafny |
|---|---|---|---|---|---|---|---|
| Index out of bounds | **proved impossible** at compile time | runtime `IndexError` | returns `undefined` | runtime panic | runtime panic | undefined behaviour | proved impossible |
| Null | none; `Option` | `None` anywhere | tracked with `strictNullChecks` | `nil` | none; `Option` | `NULL` | only in nullable types |
| Contracts (`requires`/`ensures`) | **proved by Z3**, always on | runtime `assert` only | none | none | none built in | runtime `assert` only | proved |
| Loop invariants | proved | none | none | none | none | none | proved |
| Termination | proved where a measure is given | no | no | no | no | no | proved by default |
| Side effects in signatures | **`uses console, fs, net, ...`**, checked | no | no | no | no | no | heap frames; no I/O effects |
| Operator precedence | **none**: mixing needs parentheses | yes | yes | yes (5 levels) | yes | yes (15 levels) | yes |
| Argument passing | **named**, except one-parameter calls | positional or keyword | positional | positional | positional | positional | mostly positional |
| Mutation | values are immutable; `var` and `inout`, no aliasing | shared references | shared references | shared references | ownership and borrowing | raw pointers | heap with `modifies` clauses |
| Memory management | reference counting, in-place updates when unshared | reference counting and GC | GC | GC | ownership | manual | GC |
| Generics | yes; **verified once for all types**, compiled per type | duck typing | yes | yes | yes | no | yes |
| Compiles to | C | bytecode | JavaScript | native | native | native | C#, Java, JS, Go, Python, ... |
| Maturity | 1.0, frozen; development paused | very mature | very mature | mature | mature | very mature | mature, used in industry |

## What is unusual about Vow

### It is designed for machine authors

Languages are usually designed for people. Vow's rules were chosen for the
mistakes a language model makes:

- **No operator precedence.** `a + b * c` is an error; write `a + (b * c)`. Nothing has
  to be remembered or counted, and nothing can be silently misread.
- **Every block names what it closes:** `end fn search`, `end while`, `end match`. A
  missing delimiter is reported where it happens, not hundreds of lines later.
- **Arguments are named** (`transfer(from: a, to: b, amount: n)`), so they cannot be
  passed in the wrong order.
- **No shadowing, no implicit conversions, no null, no exceptions.** Each rules out a
  class of plausible-looking bug.
- **Errors are written for the next attempt:** every failed proof names the exact
  obligation and, when it can, the inputs that break it.

The documentation is part of the design. [Vow for LLMs](VOW_FOR_LLMS.md) is written for a
model to read once before writing Vow. As a test, another model (OpenAI Codex) wrote a
545-line static site generator, the tool that builds this website, from the
documentation alone. It reports no parse, type or verification errors along the way
([its report](../tools/vowsite/REPORT.md)). That is one data point, not a study.

### Proofs are on by default, without a proof language

In Vow, contracts, refinement types, loop invariants, index bounds and division by
zero are checked by the Z3 solver every time you compile. There is no separate proof
mode, and no lemmas, ghost code or tactics to learn. If it compiles, the contracts
hold.

Dafny does this too, and does more: it has lemmas, ghost code, termination by
default, and years of industrial use. Vow trades that power for a smaller language
that a model can use correctly on the first attempt. Some properties that Dafny can
prove, Vow cannot even state.

"If it compiles, the contracts hold" is a statement about the contracts that were
written. It says nothing of a function without one, and Vow does not prove that
integers stay within 64 bits (an overflow stops the program) or that a loop without a
measure ends. [What a proof covers](SPEC.md#what-a-proof-covers) has the list.

### Effects are a short list in the signature

A function is pure unless it declares an effect (`uses console`, `fs`, `proc`, `time`,
`random` or `net`), and
callers must declare everything their callees use. So "can this parser touch the
file system?" is answered by reading one line.

Koka, F* and Haskell track effects far more expressively, with effect types,
handlers or monads. Vow's version is deliberately blunt: six named capabilities, no
type-level machinery, nothing to learn beyond the word `uses`.

### Holes show what the verifier knows

Write `?name` where an expression should go, and the compiler reports the expected
type, the variables in scope and every fact known at that point:

```
hole: ?upper needs a value of type Int
    in scope: x: Int, lo: Int, hi: Int
    known facts: lo <= hi; not (x < lo); x > hi
```

Agda, Idris and Lean show goals and hypotheses at holes when you write proofs. Vow
brings the same idea to everyday imperative code, where the "hypotheses" are the
branch conditions and invariants on the path to the hole.

### Proofs are content-addressed

A function's proof is cached under a hash of exactly what the proof sends to Z3,
which includes the *contracts* (not the bodies) of everything it calls. Rewrite a
function's body without changing its signature, and none of its callers are
re-verified. Unison identifies *code* by content hash; Vow does the same for *proofs*.

### The compiler verifies itself

Vow's compiler is about 21,000 lines of Vow. It verifies itself: every index, slice
and refinement in it is proved, its text utilities have functional specifications,
and its lexer is proved to terminate on every input. It uses no runtime-checked escape
hatches. It also reaches a fixpoint: compiled by itself, it produces byte-identical C.

This proves memory safety and the stated contracts, not that the compiler is correct
end to end, and the stated contracts are few: of its 725 functions, 9 have an
`ensures` clause. What the compiler computes is established by its tests, by fuzzing
and by a second verifier that must agree with it, not by proof. CompCert, a C
compiler proved correct in Coq, is in a different league.

## Performance

We timed six programs from the
[Computer Language Benchmarks Game](https://benchmarksgame-team.pages.debian.net/benchmarksgame/),
written as the same straightforward, single-threaded algorithm in every language (the
Game's fastest entries use SIMD and multiple threads, which would measure tuning rather
than languages). Every output was checked against C's. Times are the best of three runs
on an Apple M1 Pro; memory is the peak footprint.

| Benchmark | Vow | C | Rust | Go | JavaScript | Python |
|---|---|---|---|---|---|---|
| binary-trees, depth 18 (allocation) | **0.80 s**, 33 MB | 0.97 s, 17 MB | 1.01 s, 17 MB | 1.55 s, 41 MB | 0.58 s, 428 MB | 5.46 s, 38 MB |
| fannkuch-redux, n = 10 (array updates) | 0.25 s, 1 MB | 0.17 s, 1 MB | 0.19 s, 1 MB | 0.17 s, 2 MB | 0.23 s, 13 MB | 4.42 s, 6 MB |
| k-nucleotide, 500k bases (hash maps) | 0.13 s, 27 MB | 0.06 s, 18 MB | 0.10 s, 15 MB | 0.11 s, 31 MB | 0.30 s, 69 MB | 0.49 s, 23 MB |
| n-body, 5M steps (floating point) | 0.44 s, 1 MB | 0.27 s, 1 MB | 0.15 s, 1 MB | 0.25 s, 3 MB | 0.37 s, 15 MB | 22.5 s, 6 MB |
| spectral-norm, n = 2000 (floating-point loops) | 0.25 s, 1 MB | 0.16 s, 1 MB | 0.16 s, 1 MB | 0.16 s, 3 MB | 0.38 s, 15 MB | 20.5 s, 6 MB |
| mandelbrot, 2000 x 2000 (floating point, binary output) | **0.24 s**, 2 MB | 0.24 s, 1 MB | 0.24 s, 2 MB | 0.24 s, 3 MB | 0.27 s, 15 MB | 26.6 s, 6 MB |

Full results, toolchain versions and the programs are in
[the benchmark results](../bench/RESULTS.md); `bench/run.py` reproduces them.

What the numbers say:

- **Memory use is in line with C, Rust and Go.** Vow counts references: an object is
  freed as soon as nothing refers to it.
- **Updates happen in place when nothing else can see them.** Vow values are
  immutable, but when a list or struct has only one reference, `set_at`, `push`,
  `with` and `insert` change it in place, and nobody can observe the difference.
  fannkuch-redux, which swaps elements millions of times, runs about 1.4 times as long
  as C.
- **Allocation is fast.** binary-trees, which allocates and frees millions of small
  objects, runs faster than C's `malloc`/`free`, thanks to a size-class allocator.
- **Hash maps are competitive.** k-nucleotide, which counts substrings in a
  `HashMap`, runs a little over twice as long as C, and faster than JavaScript and
  Python. The ordered `Map`, a persistent tree with cheap snapshots, took 1.04 s.
- **Proofs remove bounds checks**, so verified indexing costs nothing at runtime.
- **Floating-point code runs close to C.** A `Float` is an unboxed double, and its
  arithmetic compiles to plain C operations: mandelbrot matches C, and spectral-norm
  and n-body take about 1.6 times as long (n-body updates its lists through `set_at`,
  which checks it holds the only reference before writing). The verifier's view of
  floats costs nothing at runtime, and every Float operation is rounded as written
  (no fused multiply-add), so results are the same on every platform.

The in-place updates follow the approach of Koka's Perceus, Lean 4 and Swift's
copy-on-write. Before them (Vow 0.1, which never freed memory), fannkuch-redux took
4.34 s and 19.7 GB.

## What it costs to write

Speed of the program, size of the source and effort of the author are three
different things, and Vow does well on only the first.

**Source size.** Named arguments, parentheses in place of precedence, labelled block
ends and contracts are all tokens. Counted with one tokenizer (`o200k_base`, comments
included), the six benchmark programs above total 6,174 tokens in Vow, 3,767 in C,
3,184 in Rust, 3,047 in Go, 2,789 in JavaScript and 2,350 in Python. A 100-case
ledger program is 3,564 tokens in Python and 5,271 in Vow written with everything
the language now has: 48% more.

**Author's effort.** There has been one trial. A model that had never seen Vow wrote
the ledger program from the documents, in Vow and in Python. Both passed all 100
cases at the first run of the tests. The Vow session used 183,000 tokens and 16
minutes, the Python session 66,000 and 4 minutes (the Vow author also built a second
implementation to test against, so the sessions are not like for like). One run of
one task shows that it can be done, and no more: nothing here establishes that Vow
makes an agent more productive, and on this evidence it costs more.
[The results](../bench/agent/RESULTS.md) and
[the follow-up](../bench/agent/FOLLOWUP.md) have the details.

**What the cost buys.** The follow-up records a deliberate mistake that verified and
passed all 100 cases, and that one line of contract then refused, for every input.
That is the exchange Vow offers: more to write, and in return a stated property is
checked on every later edit without anyone thinking of the test. Where no property
is stated, only the cost remains. The same follow-up records a verified program that
stopped with an integer overflow where Python carried on.

## Where Vow's ideas come from

| Idea | Where it comes from |
|---|---|
| Contracts proved by an SMT solver | Dafny, SPARK Ada, Why3 |
| Refinement types (`Int where it >= 0`) | Liquid Haskell, F* |
| Effects in function signatures | Koka, F*, Haskell |
| No operator precedence, mixing needs parentheses | Pony |
| Labelled block ends (`end if`, `end name`) | Ada, Fortran |
| Mutable value semantics, `inout` | Swift, Hylo |
| Typed holes | Agda, Idris, Haskell, Lean |
| Content addressing | Unison |
| Compiling to C, bootstrapping from a C seed | Nim, Zig and many others |

## When to use Vow, and when not

Use Vow for small, self-contained programs or components where a property is known
and worth stating, where a model is the author, and where a person must be able to
trust the result without reading every line: parsers, encoders, escaping, arithmetic
on money, command-line tools.

Use something else when:

- nothing beyond "does not crash" would be stated: Vow then costs more to write and
  to read, for bounds safety alone;
- you need closures, concurrency, Unicode text, bitwise or fixed-width integers,
  or Windows: Vow 1.0 has none of them;
- you need libraries: there are twelve standard modules and packages pinned to git
  commits, and no ecosystem;
- you need someone to maintain what you depend on: development of Vow is paused
  indefinitely after 1.0 (the repository stays open, and the language is
  [frozen](SPEC.md#stability));
- termination or the absence of overflow must be guaranteed everywhere: Vow proves
  the first only where a measure is written, and traps on the second.

Use Python or TypeScript for breadth, Go or Rust for production systems, and Dafny or
SPARK when you need machine-checked proofs with industrial support.
