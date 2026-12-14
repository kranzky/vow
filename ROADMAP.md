# Vow roadmap

## Vow 1.0

**Vow 1.0.0 was released on 14 December 2026, and development is paused
indefinitely.** No further release is scheduled. Vow remains available to install,
use and build from source: the repository, the issue tracker, the downloads, the
install script, the Homebrew tap and the website stay open, with no promise of
support or of a reply.

The launch followed [the launch brief](docs/tasks/v1-launch.md):

- [x] L01. Freeze the 1.0 specification and publish the 1.x compatibility policy.
- [x] L02. Report the agent experiment, its limits and the two follow-up ledger cases.
- [x] L03. Prepare the product pages, installation guide, examples and release notes.
- [x] L04. Build and review the 1.0.0 candidate. Verify the seed, tests and CI.
- [x] L05. Publish v1.0.0 with tested binaries, checksums and the Homebrew update.
- [x] L06. Verify the live site and public installs, record the release and begin the pause.

### The release

- **Tag** `v1.0.0` on commit `2141dea` ([pull request 1](https://github.com/kranzky/vow/pull/1)),
  [released](https://github.com/kranzky/vow/releases/tag/v1.0.0) on 14 December 2026.
- **Downloads:** `vowc` and `vow-lsp` for macOS (universal), Linux x86-64 and Linux
  arm64, each archive with its SHA-256 file. The Release workflow ran the test suite
  with the binaries of each platform before publishing, and the Intel half of the
  macOS binaries under Rosetta.
- **Homebrew:** `brew install kranzky/vow/vow` installs 1.0.0 from the tag's source
  (`kranzky/homebrew-vow` at `60fc26c`).
- **Website:** [vow.kranzky.com](https://vow.kranzky.com), deployed from `main` after
  its CI passed.

Checked on the day, on macOS (Apple silicon):

- the candidate: `make bootstrap` (fixpoint), `make test` (421 tests of the self-hosted
  compiler, 42 of the frozen bootstrap, 23 programs with identical SMT from both
  verifiers), 100 generated programs, and the same seed from a clean checkout; CI on
  macOS and Linux for the pull request and for the merge;
- the three archives against their checksums, and their contents;
- `install.sh` from the website into an empty directory: `vowc version` prints
  `1.0.0`, `examples/bsearch.vow` verifies and runs, and `vow-lsp` answers
  `initialize`;
- `brew upgrade` and `brew test` from the public tap (with Homebrew's Z3 5.5.0);
- every page of the website, its links and anchors, and the links to the release.

Not checked by hand: an installation on a Linux machine (the Linux binaries were
tested only by the Release workflow, on both architectures), and an Intel Mac.

### If development resumes

The review that preceded the launch gave a threshold for reopening it: a cost per
accepted change at least 20% lower than the alternatives at equal quality, or fewer
consequential defects at comparable cost, counting specification, retries and human
review as well as generation, and measured on changes to existing programs. See
[the follow-up to the agent trial](bench/agent/FOLLOWUP.md).

## Deferred ideas

These have no scheduled release. Revisit them only if development resumes.

- M9b. Port `run()` to Windows, replace Unix temporary file handling, support
  MSVC and `zig cc`, and package for Scoop or winget.
- M11. Bundle `zig cc`, add WebAssembly and a browser playground, or explore
  QBE and native code generation. The C backend already emits `#line` directives.
- Lexicographic `Ord` for lists, options and structs. List ordering would need
  quantified axioms relating a list's order to its elements.
- Publish a first standalone package and test it through `vow.pkg`.
- Build a JSON toolkit tested against JSONTestSuite.
- Repeat the agent trials across Vow, Python, Ruby, JavaScript, TypeScript, Go,
  Rust, C and Dafny. The [existing results](bench/agent/RESULTS.md) inform the launch.
- Closures, concurrency, Unicode strings and bitwise or fixed-width integers.

## Completed milestones

- [x] M0: Language spec (`docs/SPEC.md`)
- [x] M1: Bootstrap compiler in Rust: lexer, parser, type and effect checker
- [x] M2: C code generation and runtime; example programs run
- [x] M3: Z3 verifier: refinements, contracts, invariants, holes, counterexamples
- [x] M4: Content-addressed hashing and verification cache
- [x] M5: Self-hosted compiler written in Vow, verified by the bootstrap compiler
- [x] M6: Fixpoint: the self-hosted compiler compiles itself to identical C
- [x] M7: `docs/VOW_FOR_LLMS.md`: a guide for other LLMs using Vow in their projects
      (syntax, gotchas, proof workflow, reading verifier output, idioms); every example
      in it is a compiled, verified file under `examples/`
- [x] M7b: `docs/VOW_FOR_HUMANS.md`: how people benefit when their LLM colleagues write
      Vow (reviewing contracts instead of bodies, effects as an audit surface,
      counterexamples, holes as handoff points) and, honestly, what is not guaranteed
- [x] M8: Public GitHub repo (Unlicense), CI on macOS and Linux
- [x] M9a: Distribution for macOS and Linux: prebuilt binaries (macOS universal, Linux
      x86-64 and arm64, static musl) attached to each release by the Release workflow,
      `install.sh` (served at vow.kranzky.com/install.sh) and a Homebrew tap
      (`kranzky/homebrew-vow`, builds from the C seed and depends on Z3)
- [x] M10: vow.kranzky.com: static site with the spec, the LLM guide, `llms.txt` and
      examples (GitHub Pages + CNAME)
- [x] M12 (built by OpenAI Codex from the docs alone, without the compiler source; brief
      in `docs/tasks/M12-vowsite.md`, report in `tools/vowsite/REPORT.md`): `vowsite`, a static site generator written in Vow that
      builds vow.kranzky.com from a defined Markdown subset. Bounds, termination and
      the absence of literal angle brackets in escaped text were proved. Fixtures
      and an HTML audit checked rendering and tag balance.

## Implemented for 1.0

### Language and proofs

- [x] Soundness hardening: a written soundness argument (`docs/SOUNDNESS.md`, covering
      the verifier and what it relies on the type checker for), a must-fail suite,
      runtime-checked contracts as the oracle (`--check-contracts`, recursive calls'
      measures included), mutation fuzzing (`tests/fuzz.py`), an independent review of
      the verifier against `SOUNDNESS.md` (after v0.9.2: six bugs found and fixed), and
      a random program generator (`tests/genfuzz.py`: one more bug found and fixed)
- [x] Soundness follow-ups from the review after v0.9.2 (none was unsound): field
      functions in the SMT get unambiguous names (the shared name made Z3 reject some
      correct programs); a measure may not call a function of its own recursive group;
      the cache key covers structural measures
- [x] A second independent review: the type checker against "What the checker
      guarantees" in `docs/SOUNDNESS.md` (after v0.9.6: two unsound bugs, a code
      generation bug in checked builds and five crashes or wrong errors, all fixed)
- [x] Quantified specs (`forall`/`exists` over ranges) and expression functions in specs
- [x] `old(x)` for inout postconditions and loop invariants
- [x] Specification functions with `let`/`if`/`match` bodies, recursive ones with
      measures (defined by axioms, unfolded twice per use)
- [x] Termination measures (`decreases`) for while loops and direct recursion (opt-in)
- [x] Termination for mutual recursion and structural measures (`decreases t` on trees
      and lists); `vowc check --totality` reports which functions are proved to terminate
- [x] Generics: functions, structs and enums; type arguments inferred; each generic
      function verified once for all types and compiled per type
- [x] Float (IEEE doubles), with documented verification semantics: order and NaN-ness
      are known, arithmetic only through what the program states
- [x] Keywords as labels (fields, argument labels, field access, pattern fields)
- [x] `let _ =` discards; `value_or`, `is_some`, `is_none`
- [x] `Result<T, E>` and `try` (also for `Option`)
- [x] Structural `==` for structs, enums, lists and options, and on type parameters
- [x] Modules: `import "m.vow" as m` (qualified names), `import "m.vow" (a, b)`, and
      `private` declarations
- [x] Packages: dependencies pinned to git commits in `vow.pkg`, fetched by `vowc fetch`
- [x] Field refinements assumed inside specifications: a goal assumes the field
      refinements of the struct values it names
- [x] Generic functions usable in specifications: `contains(xs: xs, x: x)` in a
      contract, at concrete types or another generic function's type parameters; each
      instance is translated from its own copy of the body
- [x] Refined type arguments (`List<Cents>`, `Option<Int where it >= 0>`,
      `Result<Cents, String>`, `Box<Nat>`): checked wherever a value is stored, assumed
      wherever it is read; only refinements that mention no variables
- [x] Refined type arguments through generic functions: `last(xs)` on a `List<Nat>`
      is a `Nat`, because a generic function can only return a `T` it was given; not
      where `T` appears in a map or a recursive type
- [x] Lexicographic measures (`decreases a, b`), for recursion that one Int or
      structural measure cannot order: Ackermann's function, nested counters in one
      loop, a rose tree walked through a helper over its children (`examples/rose.vow`)
- [x] An `Eq` bound on type parameters (`fn index_of<T: Eq>(...)`) for types that hold
      no float and no map, required for `==` on `T`: checked at each call, and `==` on
      `T` is an equivalence for the verifier (reflexive, symmetric, transitive)
- [x] An `Ord` bound (`fn sort<T: Ord>(...)`) for `Int`, `String` and type parameters
      declared `Ord`: `<` on `T` is a strict total order for the verifier, and a
      function's type parameter used as a map key needs it; `<` on strings
- [x] Bounds on generic structs and enums (`struct Range<T: Ord>`): field refinements
      may compare bounded parameters, map keys are checked in the declaration, and every
      use of the type is checked against the bounds
- [x] A proof that did not end: a recursive specification function whose postcondition
      calls the function (`tests/fail/spec_post_loop.vow`, cut down from two generated
      programs) held Z3 for minutes, in one case 17, until it was ended or crashed. Each
      use of the postcondition made the terms for more uses, and Z3 does not count
      that work against its limits where it meets it in a `push`. What a layer's
      axioms say of calls within the group is now said of the layer below
- [x] Z3's limits do not hold in a `push`: the work limit and the time limit of a query
      are suspended while a scope is opened, so any facts that instantiate without end
      (none are known now) would hold the proof until the script's own limit, which
      grew with the number of queries (`-T:10170` for 283, `-T:64170` for the
      compiler). Such a stall takes memory, 450 MB a second, so each Z3 process now
      has 2,000 MB (`-memory`), which ends it in about 4 s, and the script's limit is
      300 s at most. Queries by `check-sat-assuming` and no scopes would put the work
      under the query's own limit, at the cost of a new layout for every proof: not
      needed while a stall is ended this soon
- [x] Diagnostics name a module's declarations by the alias the importing file chose
      (`cash.Amount` for money.vow imported `as cash`), or unqualified where the file
      merges or selects them
- [x] Field refinements of list elements in specifications (`xs[i].count` inside a
      `forall`)
- [x] The verifier version (part of every cache key) changes whenever the SMT it
      emits does; `tests/fingerprint.sh` enforces it

### Runtime and portability

- [x] Memory reclamation: reference counting, with in-place updates of uniquely
      referenced values (as in Koka's Perceus, Lean 4 and Swift's copy-on-write), and
      `set_at`; fannkuch-redux went from 4.34 s and 19.7 GB to 0.39 s and 1 MB
- [x] `HashMap` alongside the persistent ordered `Map`, tree inserts in place, and
      fields moved out of structs on update; k-nucleotide went from 1.11 s to 0.21 s
- [x] `#line` mapping; panics name the `.vow` file and line
- [x] `std/text.vow` (verified text library), `make_dir`, `list_dir`
- [x] More standard modules (`std/list`, `math`, `path`, `flags`, `time`, `random`,
      `csv`; `docs/STDLIB.md`), the `time`, `random` and `net` effects (TCP, without
      TLS), and built-ins for appending to, testing, removing and renaming files and
      for the C mathematics library
- [x] A C FFI: `extern fn`, with `Int`, `Float`, `Bool` and `String` crossing to C,
      its contract checked each time the C function returns, and none in packages

### Tooling

- [x] `vowc fmt` (whitespace only; every file in the repository is formatted, and CI checks it)
- [x] `vowc test`: verifies, then runs each `test_...` function in its own process
- [x] Language server (`vow-lsp`): diagnostics as you edit, proofs on save, hover with
      types and contracts, go to definition
- [x] Language server: hover with the facts the verifier knows at that point
- [x] Pinned Z3 version (5.3.2, installed by `tools/install-z3.sh`; CI uses it)
- [x] Verifier performance: functions with nothing to prove are not sent (V1), proofs
      run in several Z3 processes (V2), a proof is kept by what it sends to Z3 (V5),
      and a fact is sent once for the obligations that share it (V6)

Review after v0.9.9 (five independent reviews of the runtime, code generation, the
verifier pipeline, the front end and the tooling; each task's evidence, a way to
reproduce it and a fix are under the same identifier in
`docs/tasks/review-v0.9.9.md`). No wrong proof was found in normal use.

Wrong behaviour in programs the compiler accepts (first):
- [x] A1: `read_file` on a pipe or other unseekable file overflowed the heap, and on a
      directory returned an empty string; it reads to the end of the stream, and a
      directory gives `None`
- [x] A2: `set xs = xs ++ xs` on a list never terminated
- [x] A3: a struct or variant with 64 or more fields segfaulted, or panicked the
      compiler; the limit is gone (65,534 fields, reported beyond that)
- [x] A4: `==` on a deep value (a million-link chain) overflowed the C stack; the
      generated equality and rank functions no longer recurse
- [x] A5: stack overflow from deep recursion was a segfault; it is a panic ("stack
      overflow (recursion too deep)"), documented as a way a verified program can fail
- [x] A6: `run()` reported success when `fork` failed; allocations in the I/O
      built-ins were unchecked
- [x] A7: write errors on standard output were ignored and the program exited 0; they
      are a panic
- [x] A8: a proof cached under `VOW_SMT_V03=1` was reused by a normal run, which then
      accepted a program it must reject; such a run no longer uses the cache
- [x] A9: `fn main<T>()` passed `check` and failed in the C compiler
- [x] A10: `vowc build prog` overwrote a source file that has no extension

Compiler robustness:
- [x] B1: 25,000 nested parentheses or terms of one `++` chain segfault the compiler;
      limit depth in the parser and iterate over operator chains
- [x] B2: lexer: a newline inside a character literal (wrong line numbers, and `fmt`
      fails), a byte order mark, non-ASCII bytes that make `--json` output invalid,
      `0x1F` and `1e5` split into two tokens, float literals out of range, the minimum
      integer literal
- [x] B3: a directory is read as an empty source file; one file reached by two names
      (case, symlink, absolute path) is loaded twice
- [x] B4: `compute_inline` is cubic: 2,000 one-line functions take 5 s to check, 10,000
      over a minute
- [x] B5: other costs that grow faster than the input: local lookup, type equality by
      rendering, alias resolution, cache keys and lookup; `check` generates C it discards
- [x] B6: generated C: an `if` with over 2,000 `elif` arms does not compile; many `try`
      statements in one function are quadratic; a panic in an `elif` condition names
      the wrong line
- [x] B7: misleading diagnostics: a field named `end`, a local named like a module
      alias, internal module tags, "needs Result, but this is Result", a duplicate
- [x] B8: command line: an unknown command is reported only after the whole build;
      options before the file are rejected

Verifier time and stability (the compiler checks itself in 34 s; with V1, under 1 s):
- [x] V1: functions with nothing to prove are not sent to Z3: 90% of the time was
      three sanity checks that timed out (the compiler checks itself in 1.9 s, from
      33.5 s). Sanity checks still use model-based instantiation: without it every one
      answers `unknown`, for 0.4 s more
- [x] V2: run chunks of functions in parallel Z3 processes (measured at 0.82 s to
      0.24 s for Z3 alone), and ask for the model in the same run
- [x] V3: an overall time limit: a hung or overrunning Z3 hangs `vowc`, and a function
      with k hard obligations costs k times 10 s
- [x] V4: bound queries by Z3's resource count, not wall-clock time, so that an answer
      does not depend on machine load or on what ran before
- [x] V5: cache keys cover only the types and specification functions a function can
      reach: today, editing any one-line function re-verifies the whole program
- [x] V6: assert each fact once per path (script size is quadratic in a path's facts)
- [x] V7: a function that mentions a Float never gets a counterexample, and blames the
      Z3 version
- [x] V8: counterexamples show `old(x)`, and say when a state is a loop's summary
- [x] V9: with `--json`, report solver trouble as a JSON diagnostic naming the function

Checked builds (`--check-contracts`, the fuzzers' oracle):
- [x] K1: a contract that holds can panic with an overflow, because it was proved over
      all integers and is evaluated in 64 bits
- [x] K2: an in-place update through an `inout` parameter copied every time in a checked
      build (80,000 inserts: 21 s against 0.006 s); entry values are captured only
      where `old` is used
- [x] K3: whole values are re-checked at every step (each element's refinement after
      every push; a structural measure's height at every call)

Speed of the runtime and generated code:
- [x] P1: string `++` in place for `set s = s ++ x` (proved string builders, and
      `std/text`'s `to_lower` and `to_upper`, were quadratic), and one allocation for a
      chain of `++`
- [x] P2: the documented "remove the last element" idiom copies the list; share the
      buffer and truncate in place
- [x] P3: updating one element of a list of structs allocates a struct
- [x] P4: borrow the subject of a `match` or `for x in xs` that cannot be reassigned
      (binarytrees: 0.97 s to 0.78 s)
- [x] P5: `value_or(opt: lookup(...), default: d)` without allocating an Option
- [x] P6a: shared constants for variants without fields
- [x] P6b: an 8-byte object header (a struct or variant of up to 16 words keeps its
      layout in the header itself; a larger one, and a string given room to grow, has
      one more word before it), and blocks sized in steps of 8 bytes: a three-word node
      goes from 48 to 32 bytes, binarytrees from 49 to 33 MB
- [x] P7: `float_to_str` without 17 print-and-parse round trips

Language server:
- [x] L1: checking one file clears the diagnostics of every other open file
- [x] L2: an ordinary function named `test_...` is reported as an error, and hides
      every proof failure in the file
- [x] L3: positions in UTF-16 code units, not bytes; never negative
- [x] L4: keep proof failures on screen after the first keystroke that follows a save
- [x] L5: hover and go-to-definition resolve local names before global ones
- [x] L6: drop stale edits and prove in steps between messages, so a hover does not
      wait for a proof (it waited 23 s behind a cold proof; now 0.25 s). A proof is
      abandoned between steps, not within one

Standard library:
- [x] S1: `std/json`: surrogates, leading zeros, control bytes in strings, the minimum
      integer, error offsets
- [x] S2: `std/json`: a depth limit (100,000 nested brackets segfault, and one such
      message kills the language server)
- [x] S3: `std/text`: contracts for `contains`, `compare`, `replace` and `repeat`

Packages and running programs:
- [x] G1: `vowc add lib <url> main` can pin the branch `feature/main`
- [x] G2: packages: a pin to a missing commit is written before it fails; relative
      URLs; `--` before URLs passed to git; `@lib/../` escapes the package
- [x] G3: `vowc run` passes stdin through and streams output (the program got empty
      input, and its output appeared when it exited), with the new built-in
      `run_attached`

Tests, CI and releases:
- [x] T1: `tests/rc.sh` counts a build that fails as a failure
- [x] T2: harnesses that can pass without checking: the SMT fingerprint after any
      edit to `std/`, the differential test when both compilers fail, the generator
      fuzzer when nothing verifies, the formatting check on a crash; a verified program
      killed by a signal is a finding; timeouts on every CI job
- [x] T3: the Release workflow runs the tests with the binaries before it uploads them,
      and publishes a draft release last; permissions, timeouts and pinned actions in
      CI; the site deploys after CI passes
- [x] T4: `install.sh` runs the new binary before it replaces the old one, and
      replaces it atomically
- [x] T5: the Makefile deletes a half-written generated file, and `make test` notices
      stale embedded copies of `std/` and the runtime

Process:
- [x] The Rust bootstrap compiler is frozen at the v0.3 language. It still runs every
      v0.3 program in the test suite, and its verifier must emit the same SMT as the
      self-hosted one for each; new features are built only in Vow
