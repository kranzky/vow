Vow is a programming language for code that a language model writes and a person has to trust: contracts are proved by Z3 every time a program is compiled, side effects are declared in signatures, and programs compile to C. This is version 1.0. The language, the C backend and the library are frozen, and **development is paused indefinitely after this release**. The repository, the issue tracker, these downloads, the install script and the Homebrew tap stay available.

## Install

macOS 11 or later (Apple silicon and Intel) and Linux (x86-64 and arm64). `vowc` needs a C compiler (`cc`) and [Z3](https://github.com/Z3Prover/z3); it is tested with Z3 5.3.2.

```
brew install kranzky/vow/vow
```

or

```
curl -fsSL https://vow.kranzky.com/install.sh | sh
```

or download an archive below (each has `vowc` and the language server `vow-lsp`, and a `.sha256` file beside it). The [README](https://github.com/kranzky/vow#getting-started) has a first program.

## What 1.0 promises

- **Compatibility.** A program that `vowc` 1.0.0 accepts is accepted by any 1.x release and means the same. There are three exceptions, set out in [the specification](https://vow.kranzky.com/spec.html#stability): a soundness fix can reject a program that should never have been accepted; a hard proof can depend on the Z3 version; a library module may gain functions. Diagnostics, generated C and proof cache keys may change. No further release is scheduled.
- **What a proof covers.** Every contract that is written holds on every run that reaches it. Not proved: that the contracts say what the program is for, that integers stay within 64 bits (an overflow stops the program), that a loop without a `decreases` measure ends, and anything about C called through `extern fn`. [SOUNDNESS.md](https://vow.kranzky.com/soundness.html) gives the argument, what is trusted, and every soundness bug found so far.

## New since v0.9.12

- **Language:** `if` and `match` as expressions, also in contracts; records, so a function returns two named results without a struct (`-> (ok: Bool, cents: Int)`, `let (ok, cents) = ...`); `set` of a place (`set s.items[i].qty = e`), updated where it is; `extern fn`, a C function with a contract that is checked each time it returns.
- **Built-ins:** `checked_add`, `checked_sub` and `checked_mul` give `None` where the operator would overflow; `remove`, `to_str`, `last_error`.
- **Library:** `std/lines` (a text's lines one at a time), `std/sets`, `std/fs` (file operations as `Result`s that say why they failed), and in `std/text` sets of bytes, `fields`, `pad_int`, `decimal` and `parse_decimal`; `time.parse_date`.
- **Verifier safeguards:** a recursive specification function whose postcondition calls itself could hold Z3 for many minutes; such a proof now answers in seconds. Each Z3 process runs under a memory limit of 2,000 MB and a time limit of at most 300 s, so a proof that runs away is ended in seconds and `vowc` names the function it was in. The time limit used to grow with the program, to hours.
- **Speed:** loops over lists reach their elements directly, strings are built in place byte by byte, standard output is no longer flushed at every read, and a map in a struct's field is updated in place. n-body went from 0.45 s to 0.32 s (C: 0.27 s) and fannkuch from 0.25 s to 0.19 s (C: 0.18 s). `read_file` holds a file once, not twice.

The [changelog](https://github.com/kranzky/vow/blob/main/CHANGELOG.md) has every change.

## What we learned, and where Vow falls short

Vow set out to be a language designed for machine authors, and what was built works: a compiler of 21,000 lines that is written in Vow and verifies itself, twelve library modules, a language server, a written soundness argument backed by fuzzing and a second verifier, and programs that run at close to the speed of C.

What was not shown is that writing Vow costs an agent less.

- In the one trial, a model that had never seen Vow wrote a 751-line program from the documents and it verified and passed all 100 tests at the first attempt. The same model wrote it in Python with a third of the tokens and a quarter of the time.
- Vow source is longer: 48% more tokens than Python for that program, after every feature added since, and about twice Go or Rust on the small benchmarks. Named arguments, explicit parentheses, labelled block ends and contracts are the design, and they are paid for on every program.
- Left to itself, the author wrote contracts only for bounds, so the proofs said nothing of what the program computes. A deliberate mistake in a total verified and passed every test; one added line of contract then refused it for every input. The same verified program stopped with an integer overflow on an extreme input where Python printed the right answer.

So Vow's advantage is real and conditional: a property that someone states is then checked on every later edit, for all inputs. Where nobody states one, Vow costs more and proves little beyond bounds. [The follow-up to the trial](https://github.com/kranzky/vow/blob/main/bench/agent/FOLLOWUP.md) has the measurements and their limits.

Not in 1.0: Windows, closures, concurrency, Unicode strings, bitwise and fixed-width integers, and any ecosystem of packages. Termination is proved only where a measure is written.

## Reporting bugs

[Issues](https://github.com/kranzky/vow/issues) are open, with no promise of a reply or a fix. A program that verifies and then breaks its contract is the report most worth making.
