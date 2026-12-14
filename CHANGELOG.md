# Changelog

## v1.0.0

14 December 2026. The language, the C backend and the library are frozen at this
release, and development is paused indefinitely after it: no further release is
scheduled. Everything below is new since v0.9.12.

- The specification is that of Vow 1.0. Its new section "Stability" says what any 1.x
  release keeps (a program that 1.0.0 accepts is accepted, and means the same), the
  three exceptions (a soundness fix, a hard proof under another Z3, a function added
  to a library module that a program merges whole) and what may change in any release
  (diagnostics, generated C, proof keys). The frozen v0.3 compiler stays in the tests.
- "What a proof covers", in the specification and the README: every written contract
  holds on every run that reaches it, and what that does not say (that the contracts
  are the right ones, that integers do not overflow, that a loop without a measure
  ends, anything of C behind an `extern fn`).
- `bench/agent/FOLLOWUP.md`: how the one trial with an agent should be read, the size
  of Vow source beside Python's, and two cases found afterwards in the program that
  verified and passed every test, one where verification did not help and one where a
  line of contract did.
- The README has a first program with a failed proof and its fix, the supported
  platforms and prerequisites, and when to choose Vow and when not to.
- Fixed: a proof that did not end. Where a recursive function's postcondition calls
  the function itself (`ensures result <= f(n + 1)`), every use of it in another
  function's proof made the terms for more uses, without limit: Z3 ran for minutes
  (17, in one program) until the compiler stopped it or it crashed. Such a proof now
  answers in seconds.
- A proof that hangs is ended in seconds, where it could run for hours. Z3 counts
  neither a query's work nor its time while it opens a scope, so facts that
  instantiate without end there were ended only by the limit for the whole run, which
  grew with the program (120 s and 30 s for each query: nearly 18 hours for the
  compiler's own 2,135 queries, whose proofs take a second), and meanwhile took
  memory at 450 MB a second. Now each Z3 process has 2,000 MB (no proof measured
  takes 90 MB), which such a hang reaches in about 4 s, and 300 s at most whatever
  the program's size. `vowc` names the function whose proof Z3 stopped in.
- `read_file` holds a file's bytes once while it reads them, where it held them twice
  (a 39 MB file: 42 MB at most, where it was 81 MB).
- `checked_add(a: x, b: y)`, `checked_sub` and `checked_mul`: built-ins that give an
  `Option<Int>`, `None` where `+`, `-` or `*` would panic with an overflow, for a
  program that must not stop on numbers it does not control
  (`set sum = try checked_add(a: sum, b: amount)`). The verifier knows that the `Some`
  holds the exact result, and that `None` means the exact result is past 64 bits.
- `std/lines.vow`: `next_line(s: text, from: at) -> (line: String, next: Int)` gives
  one line of a text and where the next starts, so a long text is gone through
  without a list of its lines (a million lines of 39 MB: 78 MB less memory than
  `for line in lines(text)`, in the same time). Its contract proves that the loop
  stays in bounds and ends.
- Records, for a function that gives two results or more:
  ```
  fn parse_amount(s: String) -> (ok: Bool, cents: Int)
    ensures result.ok implies (result.cents >= 0)
  do
    ...
    return (ok: true, cents: n)
  end fn parse_amount

  let (ok, cents) = parse_amount(text)
  ```
  - A record type, `(ok: Bool, cents: Int)`, is a struct that needs no declaration:
    fields are read with `.`, a contract says `result.cents`, and the type may be
    written wherever a type is. Two record types with the same fields are the same
    type, in every file.
  - A field may be refined (`cents: Nat`), and may be of the function's type parameter
    (`-> (left: List<T>, right: List<T>)`).
  - `let (a, b) = e` binds fields by name, of a record or of any struct;
    `let (cents: c) = e` binds one to another name. Also with `var` and with `try`.
  - There are no tuples: `(1, 2)` and `-> (Int, Int)` are errors that say so.
- `set` assigns to a place in a variable: a field, an element of a list, what a map
  holds at a key, or a place in one of those.
  ```
  set s.total = s.total + n
  set xs[i] = 0
  set counts[word] = value_or(opt: lookup(map: counts, key: word), default: 0) + 1
  set s.items[i].qty = s.items[i].qty - 1
  set grid[y][x + 1] = v
  ```
  - It is short for the `with`, `set_at` and `insert` that make the variable's new
    value, so the proofs are theirs: each index in bounds (said once, as
    `index in bounds: 0 <= i < len(s.items)`), and the value fit for a refined field.
    A value that shared the old one still has it.
  - The place is updated where it is, however many steps lead to it: 300,000
    assignments to `w.grid[a][b]`, a list of lists of 20,000, took 1.4 s written as
    nested `set_at` before and take 13 ms now, written either way.
  - Indexes are evaluated once each, then the value. `set s.f = try e` assigns nothing
    when `e` fails. A map's key is the last step of a place.
  - The error for `m[k]` on a map says to use `lookup`.
- `if` and `match` are expressions as well as statements:
  ```
  let w = if t > 0 then t else 0
  let sign = if n < 0 then -1 elif n == 0 then 0 else 1
  let code = match cmd case "check" then 0 case "balance" then 1 else 2 end match
  ```
  - A conditional expression has no `end` and always an `else`; as the operand of an
    operator it is in parentheses. A match expression ends with `end match`, binds
    names as the statement does, and must cover every case as the statement must.
  - Only the value chosen is evaluated, and it is proved where it is chosen:
    `if (0 <= i) and (i < len(xs)) then xs[i] else 0` is in bounds.
  - Both are allowed in contracts, so a contract can say what an `Option` or a
    `Result` holds, which it could not: `ensures match result case Some(value: i) then
    s[i] == c case None then true end match`. A caller that matches on the result, or
    takes it with `try`, knows it.
  - `set xs = if keep then push(list: xs, item: v) else xs` updates in place.
  - A value may not pass a variable `inout`; a `return` takes an `if` or `match` on
    its own line as its value.
  - `vowc fmt` lays them out, and the language server finds the names a case binds.
- Extern functions: a C function is declared in Vow and called like any other.
  ```
  extern fn checksum(seed: Int, data: String, size: Int) -> Int
    requires (0 <= size) and (size <= len(data))
    ensures result >= 0
    symbol "crc32"
    header "zlib.h"
    link "z"
  end fn checksum
  ```
  - `Int`, `Float`, `Bool` and `String` cross to C (`int64_t`, `double`, `int`,
    `const char *`), and a result may also be `Option<String>` (`NULL` is `None`) or
    nothing. A string is passed without a copy and a returned one is copied.
  - Its `requires` are proved where it is called. Its `ensures` are assumed there, and
    checked each time the C function returns, in every build: a C function that breaks
    its contract stops the program before anything that relied on it runs. Its effects
    are trusted, so declare them.
  - `header` has the C compiler check the call against the C declaration; `source`
    compiles a C file of the program's own with it; `link` names a library. The headers
    are included in a second generated C file, not in the program's, so they cannot
    clash with the runtime.
  - A package cannot declare one: fetching a package still brings in nothing but
    verified Vow.
  - `extern`, `symbol`, `header`, `link` and `source` are not keywords: they remain
    ordinary names everywhere else.
- `bench/agent/`: the project, tests and judge for the agent benchmark, and the
  results of a first dry run (`bench/agent/RESULTS.md`). What it found is in the
  guide: a name may be used again once its block has ended, a variable may have a
  built-in's name, `print` is buffered, and which updates of a field stay in place.
- `remove(map: m, key: k)`: a `Map` or `HashMap` without a key, which there was no
  way to make.
- `to_str(x)`: the text of an `Int`, a `Float`, a `Bool` or a `String`. (A `Bool` had
  no conversion at all.)
- `last_error()` (in a function that uses `fs` or `net`): why the last file or network
  built-in that failed did so, as the system says it (`No such file or directory`,
  `Connection refused`, `timed out`).
- `std/fs.vow`: the file built-ins as `Result`s whose error is a message to show
  (`cannot read 'notes.txt': No such file or directory`), so that `let text = try
  fs.read(path)` both reads the file and reports why it could not.
- `std/sets.vow`: `Set<K>` of `Int`s or `String`s, with `add`, `discard`, `contains`,
  `members`, `union`, `intersection` and `difference`.
- `std/text.vow`, from what the dry run's author wrote by hand:
  - sets of bytes, written as a string: `trim_any(s: line, of: " \t")` (and
    `trim_start_any`, `trim_end_any`) trims only the bytes named; `skip_any` and
    `skip_to_any` find the end of a run of them (or of anything else), which walks a
    line word by word with no list made; `find_any`, `split_any`, and `has_byte`,
    which is transparent, so a caller knows which bytes a result can hold;
  - `fields(s)`, the words between runs of white space, and `fields_any` for other
    separators: no word is empty;
  - `pad_int(n: 7, width: 2)` is `07`; `decimal(n: 4250, places: 2)` is `42.50` and
    `parse_decimal(s: "42.5", places: 2)` is `Some(4250)`, for money and other exact
    amounts kept as an `Int` of the smallest unit.
- `time.parse_date(s)`: a date alone, exactly `2026-11-28`, which `time.parse` was too
  generous to validate.
- Faster programs:
  - a loop that reads a list's elements, or changes them with `set xs = set_at(list:
    xs, ...)`, reaches the elements directly: where the buffer is, and whether the list
    may be changed in place, is found once before the loop and not at every element
    (n-body: 0.45 s to 0.33 s, where C takes 0.27 s; fannkuch: 0.25 s to 0.19 s). For
    `set_at` this covers lists of `Int`, `Float` and `Bool`;
  - `char(c)` gives one shared string for each byte, and `s ++ char(c)` stores the byte
    at the end of `s`: building a text byte by byte allocates nothing for the bytes;
  - a slice of a whole string is the string, so `trim` of a text with nothing to trim
    copies nothing;
  - `std/text`: `to_lower` and `to_upper` return a text that needs no change as it is,
    and `find` compares the first byte before anything else.

  - a program that reads lines and prints lines no longer writes its output out at
    every read: standard output is flushed when a read has to wait for input, which is
    when a prompt must be seen. Half a million lines read and printed: 0.57 s to
    0.09 s;
  - `insert` into a `HashMap` under a key that `lookup` has just found (the way to
    count: `insert(map: m, key: k, value: value_or(opt: lookup(map: m, key: k),
    default: 0) + 1)`) changes the value where the key was found, without hashing or
    searching again (k-nucleotide: 0.14 s to 0.11 s).

  - `json.text` and `json.quote` build one string, in place, and copy the stretches of
    a string that need no escape whole (8.7 MB of JSON printed: 200 ms to 110 ms).

  - a map or list in a struct's field is updated in place also when the update reads
    the field again, as in `set s = s with (counts: insert(map: s.counts, key: k,
    value: value_or(opt: lookup(map: s.counts, key: k), default: 0) + 1))`: this form
    copied the whole map at every update (200,000 updates: 2.3 s to 11 ms).

  A word count over a 12 MB text went from 0.33 s to 0.15 s, which is what Go takes.

## v0.9.12

- The language server (`vow-lsp`):
  - each open document has its own diagnostics. Opening a second file cleared those
    of the first, and closing a file left its diagnostics behind. A file that open
    documents import, and is not open itself, shows what they find in it; and the
    documents that import a file are checked again when it is saved or closed;
  - a function named `test_...` in a program or a library is an ordinary function. It
    was reported as a test of the wrong shape, and since that was an error, nothing in
    the file was proved (opening `compiler/vowc.vow` showed it). The rule applies to a
    file of tests: one without `main` that has a test;
  - columns are UTF-16 code units, as the protocol counts them, in diagnostics, hover
    and go to definition: after `é` or an emoji on a line they were off. A file that
    cannot be opened is reported at the start of the file, not at line -1;
  - a failed proof stays after an edit, where its function now is, until the document
    is next proved (it vanished at the first keystroke after a save). It goes at once
    if its function does;
  - a name is looked up as the language does: a parameter, binding, loop variable,
    pattern binder or quantifier variable of the function around it first, and only
    then a declaration. Hovering a parameter called `text` in a file that imports
    `std/json` showed `fn json.text`, and go to definition on a pattern binder could
    jump to a `let` of the same name in another function. A name after a dot is a
    field or a qualified name and never a local; the label of an argument or field is
    not a name; and a definition is found at the declared name, not at `fn`;
  - a proof is made in steps, while no message is waiting, so a request is answered
    between two steps (a hover sent after opening the server's own source with no
    proofs kept waited for the whole proof; it is now answered in 0.25 s and the
    proof finishes at 0.85 s). Of several edits that are waiting only the last is
    checked, `$/cancelRequest` is honoured for a request not yet begun, and the proofs
    a step makes are kept even if the rest are abandoned. The request `vow/proofs` is
    answered when the proofs that are waiting are made, for a client that sends a
    whole session at once.
- `input_ready(ms) -> Bool` (`uses console`): whether a read of standard input would
  not wait, waiting up to `ms` milliseconds for that. A program can now do other work
  while no input is waiting; the language server needed it. Standard input is read
  through the runtime's own buffer, so that input already read from the descriptor
  counts.
- `begin_proof`, `prove_step` and `proof_result` in `compiler/pipeline.vow`:
  verification in steps, for a tool that has other work to do
  between them. `vowc` makes one step of everything, as before.
- Seven more standard modules, verified like the rest and built into the compiler
  (`docs/STDLIB.md` describes all nine):
  - `std/list.vow`: `sort` (a merge sort, proved to return a sorted list of the same
    length), `sort_by` and `sort_order` (stable sorts by a list of keys, which is how
    records are sorted in a language without function values), `merge`,
    `binary_search`, `is_sorted`, `reversed`, `filled`, `range`, `includes`,
    `index_of`, `count_of`, `min_of`, `max_of`, `sum`;
  - `std/math.vow`: `min`, `max`, `abs`, `sign`, `clamp`, `pow`, `gcd`, `isqrt`, all
    of them usable in contracts;
  - `std/path.vow`: `join_path`, `base_name`, `dir_name`, `extension`, `stem`,
    `parts`, `normalize`, `is_absolute`;
  - `std/flags.vow`: command-line options (`--name value`, `--name=value`, switches,
    `--`), with errors for an unknown option or a missing value;
  - `std/time.vow`: dates and times on the calendar from an instant in milliseconds.
    That `to_ms(from_ms(t)) == t` for every instant is proved; `format` and `parse`
    write and read ISO 8601;
  - `std/random.vow`: a generator that starts from a seed and gives the same numbers
    on every machine (`below`, `float`, `shuffled`);
  - `std/csv.vow`: reading and writing RFC 4180 records; a record is a
    `List<String> where len(it) > 0`, so `row[0]` needs no check.
- `std/text.vow`: `pad_start` and `pad_end`, which fill a string out to a width (a
  column of numbers flush right, a number with leading zeros).
- New effects `time` and `random`, with their built-ins: `now_ms()`,
  `clock_ns()`, `sleep_ms(ms)` and `local_offset_ms(at)`; `random_below(n)` (the
  verifier knows `0 <= result < n`) and `random_bytes(n)`, both from the operating
  system's generator. Reading the clock or drawing a number is now something a
  signature has to admit to.
- A third new effect, `net`, with TCP connections: `tcp_connect`, `tcp_listen`,
  `tcp_port`, `tcp_accept`, `tcp_read` (the verifier knows the result is no longer
  than was asked for), `tcp_write`, `tcp_ready` and `tcp_close`, and the built-in types
  `Conn` and `Listener`. A `Conn` holds a number the runtime gave out, not a file
  descriptor, so one made by hand names nothing and a closed one fails. No TLS.
- More of the file system (`uses fs`): `append_file`, `is_file`, `is_dir`,
  `file_size`, `modified_ms`, `remove_file`, `remove_dir`, `rename_path`. A path with a
  zero byte in it now names no file, for these and for the older built-ins
  (`read_file("a\0b")` read the file `a`).
- Mathematical functions on floats: `exp`, `ln`, `sin`, `cos`, `tan`, `asin`, `acos`,
  `atan`, `atan2(y: y, x: x)` and `pow_float(base: b, exp: e)`. A program may no longer
  declare a function with one of these names, or with the name of another new
  built-in.
- Objects are smaller: the header of every heap object is 8 bytes, not 16, and blocks
  are sized in steps of 8 bytes. A struct, variant or option is 8 or 16 bytes smaller
  (a node of three words: 48 bytes to 32). binarytrees uses 33 MB where it used 49,
  and the compiler compiling itself 38 MB where it used 45.
- `make bootstrap` with `-j` could run the seed compiler while another job was still
  writing it.

## v0.9.11

- `std/json` reads exactly JSON:
  - a `\u` surrogate without its pair becomes U+FFFD and what follows it is kept
    (`"\ud83dA"` lost nothing but became invalid UTF-8, and `"\ud83d\u0041"` lost the
    `A`);
  - a number that begins with `0` and another digit, and a control character written
    raw in a string, are errors (`01` was 1);
  - `-9223372036854775808` is an `Int` (it became a `Float`), and a number too large
    for a `Float` is an error (`1e400` was read as infinity and printed as `null`);
  - an error gives the offset of the byte that is wrong; some gave the one after;
  - arrays and objects may be nested 1000 deep, and deeper text is an error:
    100,000 brackets overflowed the stack, and such a message killed the language
    server.
- `std/text` promises more: `contains` says that no index has the text when it is
  false, `compare` returns 0 for equal strings and only for strings of the same
  length and bytes, `repeat` gives its result's length, and `replace` keeps the length
  when the two texts have the same length and keeps the bytes when there is nothing
  to replace (it now returns the string itself then).
- `install.sh` runs the new `vowc` before it installs anything, and puts it in place
  in one step: a release that does not run on the machine left a broken `vowc` where a
  working one had been, and reported success.
- `make test` first checks that the copies of `std/` and the runtime built into the
  compiler, and the C seed, are what the sources give, and asks for `make bootstrap`
  if not; it ran the tests with the old ones. A generation step that fails no longer
  leaves an empty file behind.
- Faster programs, with no change to what any program computes:
  - a struct in a list is updated where it is: `set ps = set_at(list: ps, at: i, value:
    ps[i] with (x: ...))` no longer copies the struct (20 million updates take 0.06 s,
    from 0.38 s), so a list of structs costs no more than a struct of lists;
  - a `match` on a variable, and a `for` over one, no longer take and release a
    reference when the function never assigns that variable (`bench/binarytrees` at
    depth 18: 0.84 s, from 1.04 s);
  - `value_or(opt: lookup(...), default: d)`, `is_some(lookup(...))` and
    `is_none(lookup(...))` read the map directly; they made an `Option` each time (a
    counting loop of 25 million: 0.32 s, from 0.61 s; `bench/knucleotide` 0.16 s, from
    0.20 s);
  - a variant without fields (`Tree.Leaf`) is one shared object; each use allocated
    one (a tree benchmark written the natural way: 26 MB, from 43 MB);
  - `float_to_str` finds the shortest text in at most three tries, where it made up
    to seventeen (a million calls: 1.4 s, from 3.8 s). The text is the same: compared
    on 12 million values;
  - a function that returns its list parameter without the last element
    (`slice(of: xs, from: 0, to: len(xs) - 1)`) no longer copies the list: the
    beginning of a list shares the list's buffer when it is at least half of it. A
    stack popped through such a helper: 200,000 pushes and pops in 0.3 s, from 41 s.
- Proofs run in several Z3 processes at once when there is enough to prove: 8, or
  `$VOW_JOBS`, and never more than the machine has processors. The compiler checks
  itself from nothing in 0.6 s, from 1.7 s; a small program is proved by one process,
  as before. Each function was already proved by a solver of its own, so the answers
  are the same however the functions are divided. The values for several
  counterexamples are fetched at once too.
- A fact is sent to Z3 once for the obligations that share it. Each obligation used to
  repeat every fact of its path, so a function's script grew with the square of its
  length: 2,000 asserts in a row made 57 MB and took 8.4 s to check, and now make
  220 KB and take 0.17 s. Every one of the 6,531 queries of the compiler, the tools,
  the examples and the tests gets the answer it got, for 11% less work in all.
- A false claim in a function that mentions a `Float` gets a counterexample again. The
  facts about Float operations were sent for every such function, and with them Z3
  cannot show a claim false; they are now sent only for the operations a function
  uses (`int_to_float`, `abs_float`, `floor`, `ceil`, `sqrt`, negation).
- Where Z3 cannot decide a claim for that reason (also with a recursive specification
  function), the values it had in mind are shown as a `possible counterexample`, and
  the note that another Z3 version might decide the proof is no longer printed: none
  would. A proof that ran out of work in such a function is now reported as that.
- A counterexample shows `old(x)` beside an `inout` parameter that has changed, and
  says which of its variables are assigned in a loop: the verifier knows of those only
  what the loop's invariants say, so the state may be one no run reaches, and the
  remedy is an invariant.
- Trouble with the solver names the function being proved (`Z3 stopped in the proof of
  'f', after answering 3 of 7 queries`), a missing Z3 is reported as that, and with
  `--json` both are diagnostics like any other; they were plain text.
- The verifier version is `vow-verifier-16`, so every proof is made again once.
- The command line is stricter and more forgiving:
  - options may come before the file: `vowc check --no-verify f.vow` was `unknown
    option 'f.vow'`;
  - an unknown command is reported at once (it was reported after the file had been
    checked, verified and compiled), and an option given first says that the command
    comes first;
  - an option the command has no use for is an error where it was ignored: `build does
    not take the option '--totality': only check does`. So are arguments after `--`
    for a command other than `run`, a second file, a missing file and `-o` with
    nothing after it.
- Clearer diagnostics:
  - a struct field can be named `end`, as the specification says any keyword can (the
    fields stopped at it), and `vowc fmt` lays out `s.end - 1` as written (it wrote
    `s.end -1`);
  - a local with the name of an imported module is reported where it is declared; it
    was reported at the first line of its function;
  - a type the file cannot name is shown with the file that declares it, `Point (from
    lib/geo.vow)`; it was shown under an internal name that looked like a module the
    file had imported (`geo.Point`), or as `prelude.Result` for the built-in `Result`
    in a program that declares its own;
  - `try` on a program's own `Result` that lacks the variants `Ok(value: ...)` and
    `Err(error: ...)` says so; the message was "needs Result, but this is Result", or
    named variables the compiler had made up;
  - unnamed arguments are reported once for a call, with a note of the names to use:
    `name each one: (a: ..., b: ...)`.
- Taking the last element off a list is constant time: `set xs = slice(of: xs, from: 0,
  to: len(xs) - 1)` shortens the list where it is when nothing else refers to it (it
  copied the list). A list used as a stack, with `push` and this, costs time in
  proportion to the pushes and pops, where it cost the square: 200,000 of each take
  under 0.01 s, from 3.3 s.
- Large programs of ordinary shapes compile, and quickly:
  - an `if` with thousands of `elif` arms and a `match` with thousands of cases: the C
    for them is a sequence, where each arm was nested in the one before and a C
    compiler refused 2,048 levels (or crashed at 5,000 cases);
  - a function with hundreds of `try` statements: the C continues at the same depth
    after each, and the value tried is released at once. 990 of them build in 0.8 s;
    200 took 11 s, and 990 made C too large to compile;
  - many small functions that call each other: 10,000 in a chain check in 0.5 s, from
    over a minute (and 500 whose last is not a specification function, from 10 s);
  - a function with 40,000 locals checks in 0.1 s, from 2.7 s, and a chain of 2,000
    type aliases in 0.03 s, from 2 s.
- `vowc check` no longer generates C that it does not use: checking the compiler
  itself takes 0.20 s, from 0.26 s.
- A panic in an `elif` condition names the condition's line; it named the line of the
  arm before.
- Nothing can be more than 1,000 levels deep, and the compiler says so instead of
  overflowing its stack: `this expression is nested more than 1000 levels deep` for
  parentheses, calls, lists and unary operators, `this expression is more than 1000
  levels deep` for an operator chain (each term is a level, and so is each step of
  `a.b.c` or `f(x)[i]`), `these statements are more than 1000 levels deep` for blocks
  (each `try` puts the statements after it a level deeper) and `this type is more than
  1000 levels deep`. A longer chain is written with parentheses around groups of
  terms, which `tools/embed.vow` now does (in groups of 200 lines), so it can embed a
  file of 160,000 lines; it could embed about 6,000.
- The smallest `Int` can be written: `-9223372036854775808` was "integer literal does
  not fit in 64 bits". Its digits are a literal only straight after a unary `-`, in an
  expression or a pattern.
- A `Float` literal must be a value a `Float` can hold. `1.5e400` was infinity when the
  program ran, and `1.5e-400` was `0.0` while the verifier took it to be above zero;
  both are now errors (`the Float literal 1.5e400 is too large`).
- A number that runs on into letters is one error, `malformed number '0x1F'` (also
  `1e5`, `12abc`, `1.5e`), with a note on how literals are written. It was read as two
  tokens, and the error was about a statement.
- More lexer errors in place of surprises. A character literal with a raw control
  character in it (a line end, most often) is an error; it was accepted, and the lines
  after it were numbered one too low. A UTF-8 byte order mark at the start of a file is
  skipped (`vowc fmt` keeps it). A character outside ASCII where none can be is shown
  whole (`unexpected character 'é'`) and a byte that is not text as a number
  (`unexpected byte 0x0c`). A carriage return with no line feed after it is an error:
  a file with such line ends was one line, and a comment hid the rest of it.
- `--json` output is always JSON: a byte in a message that is not UTF-8 is written as
  U+FFFD, where it was copied and a JSON parser rejected the line.
- A source file is loaded once however it is reached. Imported through a symbolic link,
  or by an absolute path and a relative one, it was loaded once for each, and every
  function in it was "already declared". An import spelled in another case than the
  file (`import "LIB.vow"` for `lib.vow`) is an error on every system, where it worked
  on a Mac and failed on Linux: `cannot open 'LIB.vow': the name on disk is 'lib.vow'`.
  An import that names a directory says `it is a directory`.
- New built-in `real_path(path) -> Option<String>` (`uses fs`): the absolute path of a
  file or directory that exists, with symbolic links followed and `.` and `..` gone.
  A function of your own named `real_path` needs another name.
- Programs with many string literals build much faster. The literals are made from a
  table when the program starts, where there was a statement for each, on which a C
  compiler spends time that grows with the square of their number: 5,000 literals
  build in 1.7 s, from 15 s. String literals joined with `++` are joined by the
  compiler, so a text written as one literal per line is one string in the program:
  a 30,000-line text builds and runs in 0.7 s, where it did not finish in ten minutes.
- A build with `--check-contracts` no longer panics on a contract that holds because
  its arithmetic overflowed 64 bits. A specification is proved over the mathematical
  integers, and the checks now evaluate the arithmetic written in one in 128 bits:
  `ensures (result * 2) <= (lo + hi)` on a midpoint near the top of the range passes,
  where it panicked with `integer overflow in '*'` at the `return`. If even 128 bits
  are not enough, or a value passed on to a function or an index does not fit in 64,
  the panic names the specification and says it could not be checked (`cannot check
  postcondition: ... (its arithmetic needs more than 128 bits)`), not that it failed.
- Builds with `--check-contracts` are much faster on two common shapes of code. A
  recursive function with a structural measure (`decreases t`) no longer measures the
  whole value at every call: a call on a part of the argument is known to be smaller.
  Walking a chain of 40,000 links takes under 0.01 s, from 7.5 s. And `set xs =
  push(list: xs, item: x)` on a list with refined elements checks the new element, not
  every element again: 80,000 pushes take under 0.01 s, from 1.4 s.
- Whether a proof goes through no longer depends on the machine, on its load, or on
  what else is being proved. A query is limited by the work Z3 does (2,000,000 of its
  resource units, sixteen times what the largest proof in the tests, examples,
  standard library and compiler needs), where it had 10 seconds; and each function is
  proved by a solver of its own, where all shared one, so a query's answer could
  change with the functions sent before it (which changes as proofs are cached). A
  hopeless obligation now fails in half a second to a few seconds: a generated program
  with eight of them checks in 21 s, from over 60 s. "Z3 gave up" says the work limit
  was reached. Verifier version `vow-verifier-15`.
- A Z3 that hangs no longer hangs `vowc`: Z3 is given a limit for the whole run, and
  `vowc` reports that it stopped answering.

## v0.9.10

- Lexicographic termination measures: `decreases a, b` (no parentheses, as in Dafny)
  is smaller when some part is smaller and was non-negative and every part before it
  is unchanged. It proves Ackermann's function (`decreases m, n`), a loop with nested
  counters (`decreases i, j`, resetting `j` when `i` drops), and a rose tree walked
  through a helper over its children (`decreases r, 1` and `decreases ks, 0, len(ks) -
  i`; see `examples/rose.vow`), none of which one measure could order. Measures of
  different lengths in one recursive group are compared on the parts both have.
  Checked builds compare the same way. `decreases (a, b)` is an error that says how to
  write it. A measure of one part is proved exactly as before.
- Verification is much faster on large programs: a function with nothing to prove is no
  longer sent to Z3. Its check that the definitions are consistent protects nothing
  there, and on long functions that build text it ran to the 10-second limit. The
  compiler checks itself in 1.9 s, from 33.5 s. Verifier version `vow-verifier-14`.
- A struct or a variant can have more than 63 fields (up to 65,534). A wider one
  compiled and then crashed, or panicked the compiler.
- `==` on a deep value, such as a list of a million links built from an enum, no longer
  overflows the C stack: the generated comparison keeps its own stack. So does the
  height a checked build computes for a structural measure.
- `read_file` reads a pipe, a FIFO or a device to its end, where it wrote past its
  buffer, and gives `None` for a directory, where it gave `""`.
- `set xs = xs ++ xs` on a list doubles it, where it never finished.
- A recursion too deep for the stack ends with `vow: panic: stack overflow (recursion
  too deep)` and exit status 101, as other panics do, where the program crashed with a
  segmentation fault. The spec and the guide now list running out of stack or memory
  among the ways a verified program can fail.
- A run with `VOW_SMT_V03` set (a testing switch) no longer reads or writes the
  verification cache: a proof it cached could make a normal run accept a program it
  must reject.
- `run()` gives code -1 when the command could not be started (it gave 0 when `fork`
  failed) or was ended by a signal. Its temporary input file goes in `$TMPDIR`, and
  none is made for empty input.
- A program that cannot write its standard output panics (`vow: panic: cannot write to
  standard output`, status 101), where it exited 0.
- `fn main<T>()` is an error ("'main' must not have type parameters"); it passed
  `check` and failed in the C compiler.
- `vowc build prog`, for a source file with no extension, refuses to write the
  executable over the source; name one with `-o`.
- Appending to a string is fast: `set s = s ++ x` extends `s` where it is when nothing
  else refers to it, as `push` does for a list, and a chain `a ++ b ++ c` is joined in
  one step. A loop of appends was quadratic (400,000 appends took 3 s; `to_upper` of
  3.2 MB took over two minutes); it now costs time in proportion to the result. Build
  strings with `++` when you need proofs about their bytes, without the cost.
- Checked builds (`--check-contracts`) no longer copy a list or map on every update
  through an `inout` parameter: the entry value is kept only for parameters that
  `old(x)` names. 40,000 inserts went from 5.2 s to under 0.01 s.
- `run_attached(argv) -> Int` (`uses proc`): runs a command with the program's own
  standard input, output and error, waits, and gives its exit status. For an editor, a
  pager, or a build whose output should appear as it is written; `run` still captures
  output and supplies input.
- `vowc run` gives the program `vowc`'s standard input and shows its output as it is
  written, so `echo 3 | vowc run double.vow` works as the built executable does. The
  program got empty input before, and its output appeared when it ended.
- Release binaries are tested before they are attached: the whole test suite runs with
  the packaged `vowc` and `vow-lsp` on each platform.
- A function is proved again only when the queries its proof sends to Z3 change. Its
  verification key is now a hash of exactly those queries; it was a hash of the
  function's text, the contracts it calls, and every type and specification function in
  the program, so an edit to any type or one-line function proved the whole program
  again. In the compiler (585 functions), editing a one-line function now proves one
  function again, and adding a struct none. The key cannot miss something a proof
  depends on, as hand-listed keys did twice. `vowc hash` prints the new key. With every
  proof cached, Z3 is not started.
- Proofs are kept in one store for all of a user's programs, `~/.cache/vow` (or
  `$XDG_CACHE_HOME/vow`, or the directory `$VOW_CACHE`), where each program had a
  `<file>.vowcache` beside it. A function is proved once however many programs import
  it: the language server no longer proves the compiler's functions again, and the
  standard library is proved once per machine. Keys are 128 bits. The `.vowcache`
  files are no longer read or written and can be deleted; a repository can no longer
  carry keys that a clone would trust.
- `vowc add lib <url> main` pins the branch `main`. It could pin `feature/main`: git
  matches a short name against the end of every ref. A short name is now the branch or
  the tag of exactly that name, an annotated tag pins its commit (it could not be
  pinned at all: the fetch failed), and a name that is both a branch and a tag is
  refused until it is written as `refs/heads/<name>` or `refs/tags/<name>`.
- Packages, hardened:
  - `vowc add` fetches the package before it writes `vow.pkg`, so a pin that cannot be
    fetched (a commit the repository does not have) no longer replaces a good one.
    The lines it prints are in that order: fetched, then pinned.
  - A URL that starts with `-` is refused, in `vowc add` and in `vow.pkg`. git read
    it as an option, and `vowc add x "--upload-pack=<command>"` ran the command.
  - A relative path in `vow.pkg` is relative to `vow.pkg`'s directory, where it was
    relative to wherever `vowc` ran. `vowc add` with a relative path writes the
    absolute path when `vow.pkg` is in another directory. A fetched package's own
    `vow.pkg` must give URLs.
  - `import "@lib/../../file.vow"` is an error, where it read a file outside the
    package; so is a relative import in a package's file that ends outside the
    package.

## v0.9.9

- The bound `Ord` on a function's type parameters: `fn sort<T: Ord>(xs: List<T>) ->
  List<T>`. It allows `<`, `<=`, `>` and `>=` on `T` and includes `Eq`; its type
  arguments are `Int`, `String` or type parameters declared `Ord` ("'sort' needs T: Ord,
  but Float can hold a NaN, which is not ordered"). The verifier knows `<` on `T` is a
  strict total order consistent with `==`, so a generic insertion sort, binary search or
  minimum proves its contract with no further help.
- `<`, `<=`, `>` and `>=` on `String`: byte-wise lexicographic order, the order of
  `Map` keys and of `compare` in `std/text.vow`. The verifier knows it is a total order
  and orders literals.
- A function's type parameter used as a map key must be declared `Ord` ("a map keyed by
  K needs the bound Ord"), so a bad key type is reported at the call instead of in an
  instance. Breaking: add `: Ord` to such parameters.
- `<` on a type that is not ordered says which types are: "'<' compares Int, Float,
  String and type parameters declared Ord, not S".
- Bounds on generic structs and enums: `struct Range<T: Ord>` with `hi: T where it >=
  lo`, `enum Tree<T: Ord>`, `struct Tally<K: Ord>` with a `Map<K, Int>` field. A field
  refinement may compare values of a bounded parameter, and the verifier knows the order
  or equality, as in a function. Every use of the type, written or made by a
  constructor, is checked against the bounds ("'Range' needs T: Ord, but Float can hold
  a NaN, which is not ordered"), so a generic function that takes a `Range<T>` declares
  `T: Ord`. Breaking: a generic struct's or enum's type parameter used as a map key must
  now be declared `Ord` ("a map keyed by K needs the bound Ord: declare 'K: Ord' in the
  struct's type parameters"), where it was checked per instance.
- Diagnostics (and the language server's hovers) name a module's declarations as the
  file they are in names them: "argument 'a' must be g.Point" in a file that imports
  geo.vow `as g`, where it said "geo.Point".

## v0.9.8

- The bound `Eq` on a function's type parameters: `fn index_of<T: Eq>(xs: List<T>,
  x: T) -> Int`. `==` on `T` (or `List<T>`, `Box<T>`, ...) now needs it: "'==' on T
  needs the bound Eq: declare 'T: Eq' in the function's type parameters". Each call
  checks that the type argument holds no `Float` and no map ("'index_of' needs T: Eq,
  but Float can hold a NaN, which is not equal to itself"), and the verifier knows `==`
  on `T` is reflexive, symmetric and transitive. Generic code can now prove, for
  example, that `push(list: xs, item: x)` contains `x`, and a generic function that
  compares values can no longer fail at a map type argument after it was accepted.
  Breaking: add `: Eq` to type parameters compared with `==`.
- Generic functions can be called in specifications, when they are specification
  functions or expression functions by the same rules as other functions: for example
  `ensures (result == -1) implies not contains(xs: xs, x: x)` with
  `fn contains<T: Eq>(xs: List<T>, x: T) -> Bool`. Each instance is translated from its
  own copy of the body with the instance's types. Calls to them in code are transparent, as for other specification
  functions.
- Verifier version `vow-verifier-13`.

## v0.9.7

- The soundness follow-ups from the review after v0.9.2 (none was unsound):
  - Fields have SMT functions of their own: struct `A_b`'s field `c` and struct `A`'s
    field `b_c` shared one, so when their types differed Z3 rejected the query and a
    correct program could not be verified.
  - A function's `decreases` measure may not call a function of its own recursive
    group: "the measure of 'down' calls 'height', which is recursive with 'down'".
    Such a measure could never be proved, and would rest on the termination it proves.
  - The verification cache key includes whether the program has structural measures,
    which add facts to every function's queries.
- An independent review of the type checker against `docs/SOUNDNESS.md` found, and
  this release fixes:
  - Generic enums and structs accepted duplicate variants and fields, and inout fields.
    Duplicate variants could prove `assert 1 == 2`.
  - A function could share a generic struct's name, which made a constructor look like
    a specification function call and proved two different values equal. Functions and
    types may no longer share a name.
  - In checked builds, a quantifier's variable captured a variable, field or parameter
    of the same name: spurious failures, a segfault, C that did not compile.
  - A refined recursive type in a generic declaration's field, or inferred through
    generic calls, crashed the verifier.
  - An enum with no variants is an error ("enum 'Never' has no variants").
  - A program may declare its own `Result` and still import `std/json`; a function
    named `Result` is an error rather than removing the prelude's.
  - `try` works only on `Result` and `Option`, as the spec says, not on any enum with
    the same variant names.
- The verifier stops with an internal error if an SMT function would be declared with
  two signatures, rather than letting Z3 choose between them.
- Verifier version `vow-verifier-12`.

## v0.9.6

- Refined type arguments: `List<Nat>`, `Option<Int where it >= 0>`, `List<List<Nat>>`,
  and refined arguments of generic types (`Result<Nat, String>`, `Box<Nat>`, whose
  fields of type `T` are then `Nat`s). Such a refinement is proved wherever a value is
  stored where it is declared, as one quantified obligation per element refinement
  ("cannot prove every element of 'xs' satisfies it >= 0"), and known wherever a value
  is read: `xs[i]`, `for x in xs`, `case Some(value: v)`, `try`, a field. Checked builds
  check it too. Map values cannot be refined, nor the arguments of a recursive generic
  type (`Tree<Nat>`, an error that says so). Before, any refinement inside a type
  argument was an error, and the workaround was a struct with a refined field.
- Refinements pass through generic functions: with `xs: List<Nat>`, `let n: Nat =
  last(xs)` and `let ys: List<Nat> = reversed(xs)` verify for generic `last` and
  `reversed`. A generic function can only
  return a `T` it was given, so at each call the verifier assumes that if every `T` in
  the arguments satisfies a refinement their declared types give `T`, every `T` in the
  result and in inout arguments does too. It adds facts and no obligations, so no
  program that verified before is rejected. Not where `T` is inside a map in the
  signature, or for refinements that name other variables.
- Inside type arguments, an inline refinement ends at `>`: a comparison with `>` needs
  parentheses (`List<Int where (it > 0)>`), and the error says so.
- `vowc fmt` keeps a `>` inside parentheses in type arguments a comparison.
- `tests/genfuzz.py` generates refined list and option types; with the check of inner
  refinements removed from the verifier, 400 programs give 11 findings. It also
  generates calls to generic functions whose results are bound to refined types; with
  the map exclusion removed, or the implication made unconditional, 300 programs give a
  finding each.
- Verifier version `vow-verifier-11`: calls to generic functions with refined arguments
  give new facts.

- `--check-contracts` checks the measures of recursive functions: at every call within a
  group of recursive functions, the caller's measure on entry is non-negative and the
  callee's, on the arguments, smaller ("recursive call to 'f' did not decrease its
  measure: n"). Structural measures, of loops too, are compared by the value's height.
- A function's `decreases` measure must be defined on entry (its indexes in range and so
  on, given the preconditions), since a checked build evaluates it there. The verifier
  version is now 10.
- `tests/genfuzz.py` writes recursive calls whose argument may not decrease the measure,
  and finds a verifier that skips the measure obligation within a few hundred programs.
- `docs/SOUNDNESS.md` now sets out what the verifier and the code generator rely on the
  type checker for (types, refinements only where checked, names, mutation, effects,
  control flow, literals). Each guarantee was probed with programs that break it; the
  new must-fail tests pin the ones the verifier depends on most.

## v0.9.4

- Fixed (unsound): the axioms of a recursive specification function with a struct
  parameter held of every value, though its body was proved only for values satisfying
  the struct's field refinements. For a struct that no value can satisfy, the
  postconditions were proved vacuously and the axioms were contradictory, so a
  specification naming the function proved anything. The axioms now hold only of real
  arguments. The verifier version is now 9.
- `tests/genfuzz.py` (`make fuzz-gen`): soundness fuzzing with randomly generated
  programs. It found the bug above, and finds four of the six bug classes of v0.9.2.

## v0.9.3

Soundness: an independent review of the verifier against `docs/SOUNDNESS.md` found six
bugs, all fixed. The verifier version is now 8, so results cached by earlier versions
are proved again.

- Fixed (unsound): a `Float` literal whose exponent has leading zeros was misread:
  `1.0e-0000001` (0.1) was taken for 10^-1000000, which let false assertions, and an
  out-of-bounds index, verify. The exponent's value is now used.
- Fixed (unsound): a variable passed inout in a `while` condition was not seen to change
  at the loop head, so assertions after the loop and termination proofs could be wrong.
  An inout argument in a `while` condition is now an error, as in `forall`; the compiler
  had one such loop, now rewritten.
- Fixed (unsound): a struct or variant built on one path was described everywhere, so a
  recursive specification function's axioms (true only of real values) could prove
  anything about a value built in a branch that did not run. Constructions are now
  facts of their path.
- Fixed (unsound): a call in the refinement of a type alias, or in a field refinement of
  a type a function handles, did not link the two functions in the call graph, so two
  functions could prove their postconditions from each other's.
- Fixed (checked builds): specifications are now proved defined (indexes in range,
  `Int` divisors not zero, callees' preconditions met) wherever they are checked; before,
  `assert xs[5] == xs[5]` verified and then failed under `--check-contracts`. The error
  is "cannot prove '...' is defined".
- Fixed (checked builds): a postcondition calling its own function recursed forever
  under `--check-contracts`. Functions called while a specification is checked no longer
  check their own contracts.
- `docs/SOUNDNESS.md` now also covers what the review found undocumented: path facts for
  constructions, the quantified facts and why they are consistent, distinct match
  patterns, effect-free loop conditions and well-defined specifications.
- `tests/fuzz.py` kills a mutant's whole process group on a timeout, so a looping mutant
  run by `vowc run` no longer outlives it.

## v0.9.2

Soundness: two more verifier bugs fixed, runtime-checked contracts, fuzzing, and a
written soundness argument.

- `docs/SOUNDNESS.md`: the argument that the verifier is sound, rule by rule, with what
  it trusts, how it is tested and the soundness bugs found so far.
- Fixed (unsound cache): a function's cached proof was reused after another function
  started calling it back, forming a recursive group with it. Calls within a group must
  decrease the measure, so the proof no longer applied: `vowc check --totality` could
  report as terminating two functions that call each other forever. A function's cache
  key now includes its recursive group. `tests/cache/` checks such edits.
- Fixed (unsound): a variable passed inout on the right of `and`, `or` or `implies`, as
  in `ok = (x > 0) and bump(y: inout y)`, kept its old value as far as the verifier knew,
  so a function could be proved to return 0 and return 100. The verifier now knows the
  variable changes exactly when that side is evaluated. An inout argument inside a
  `forall` or `exists`, whose body runs any number of times, is now an error. The
  verifier version is now 7, so results cached by earlier versions are proved again.
- Fixed: a program could not declare a type named `T` or `E` ("type parameter 'E' has
  the same name as a type", reported in `<std>/prelude.vow`). The prelude now names
  `Result`'s type parameters so that they avoid the program's own type names.
- `--check-contracts` (with `build`, `run` and `test`) checks at runtime everything the
  verifier proves: preconditions, postconditions (with `old`), refinements of
  parameters, results, variables and fields, loop invariants, `Int` loop measures,
  `assert`, and bounds and division. On a verified program a failed check is a bug in
  the verifier; with `--no-verify` it finds the contract that does not hold. The test
  suite runs every test program, example, benchmark and the compiler itself this way,
  under the debug runtime.
- `tests/fuzz.py` (`make fuzz`): soundness fuzzing. It mutates the verified test programs
  and examples (one literal, comparison or operator each) and runs every mutant that
  still verifies with `--check-contracts`; a check that fails is a verifier bug. 6,000
  mutants found none; with the check that loop invariants are preserved disabled, 400
  mutants found it 7 times. `--target compiler` (`make fuzz-compiler`) mutates the compiler's
  own source and has each mutant that verifies, built with checks, verify and compile
  test programs; 400 mutants found nothing.

## v0.9.1

Soundness fixes.

- Fixed (unsound): the refinement of a `var` or an `inout` parameter could name another
  variable that changes, such as `var y: Int where it > x`. The refinement was checked
  only when its own variable was assigned, but assumed again at loop heads and after
  calls, so a program could prove a false postcondition. Such refinements are now
  rejected: they may name only `let`s and parameters that are not `inout`.

## v0.9.0

Modules and packages.

- `import "geo.vow" as geo` imports a file as a module: its public declarations are
  named `geo.dist(...)`, `geo.Point`, `geo.Shape.Box(...)`, and nothing else it imports
  comes along. `import "std/text.vow" (split, trim)` brings in just those names.
  A plain `import "file.vow"` still merges the file, as before.
- `private fn` (and `private struct`, `enum`, `type`) keeps a declaration visible only
  in its own file, however the file is imported. A public declaration cannot name a
  private type in its signature, fields or variants.
- `std/json.vow` is meant to be imported as a module, and its functions lose their
  prefix: `json.parse`, `json.text`, `json.quote`, `json.get`, `json.get_string`,
  `json.get_int`, `json.string`, `json.int`, `json.float` and `json.hex_digit` (they
  were `json_parse` and so on). The type `Json` is now `json.Value`, and its variants
  lose their `J`: `Null`, `Bool`, `Int` (was `JNum`), `Float`, `String`, `Array` and
  `Object`. Its reader internals are private, and it imports only the three text
  functions it uses.
- Using a name the file cannot see says why: it is private, it is in a module (write
  `geo.origin`), or it is declared in a file that is not imported (with the import
  line that would fix it).
- Packages: a project's `vow.pkg` pins each package to a git commit, and files import
  them as `"@name/file.vow"`. `vowc add <name> <git URL> [ref]` pins one and fetches
  it; `vowc fetch` fetches everything listed, and the packages' own packages, into
  `.vow/pkg/`. Package code is verified with the program that uses it.
- The language server's hover and go-to-definition follow qualified names into
  modules; `vowc fmt` lays out the new forms.
- `examples/prices.vow` uses a module of its own, `examples/money/money.vow`.
- The site has a [Packages](https://vow.kranzky.com/packages.html) page: how to use
  and publish a package, and a list of published ones.
- Programs without modules are unchanged: their declarations keep their names, and
  the verifier emits the same SMT.

## v0.8.0

Floats.

- `Float`: 64-bit IEEE doubles, with literals (`1.5`, `2.5e-3`), `+ - * /`, negation,
  comparisons, and `int_to_float`, `float_to_int`, `float_to_str`, `str_to_float`,
  `floor`, `ceil`, `round`, `sqrt`, `abs_float` and `is_nan`. Floats are unboxed; their
  arithmetic never traps. `Int` and `Float` never mix.
- Verification: a float is known by its order and whether it is a NaN, so comparisons
  reason soundly without axioms; literals, negation, `abs_float`, `floor`, `ceil`,
  `sqrt` and `int_to_float` have their exact or monotone facts; nothing else about
  arithmetic is assumed. Must-fail tests check that `(0.1 + 0.2) == 0.3`, `r == r` for a
  struct that may hold a NaN, and `x + 1.0 > x` are not proved.
- `==` on a type that can hold a float (including a type parameter) no longer assumes
  that a value equals itself, since a NaN does not; generated code drops its
  same-object shortcut for such types (verifier version 6).
- `float_to_str` prints the shortest text that reads back as the same double, as Python
  does (`0.1`, `300.0`, `1e+16`).
- `std/json.vow` reads and writes fractional numbers (`JFloat`), and integers too large
  for an `Int`.
- `float_to_fixed(x, digits)` writes a Float with a fixed number of decimals, as C's
  `printf("%.*f")` does.
- Every Float operation is rounded as written: generated C may not fuse a multiply and
  an add, so results do not depend on the C compiler or the processor.
- `set_at` on a list with a single owner is now an inline store; fannkuch-redux went
  from 0.39 s to 0.24 s.
- Benchmarks: n-body, spectral-norm and mandelbrot in Vow, C, Rust, Go, JavaScript and
  Python (`bench/`); Vow matches C on mandelbrot and takes about 1.6 times as long on
  the other two.
- Fixed: `vowc fmt` did not know Float literals with exponents (it refused to format
  such files rather than change them).

## v0.7.0

Tooling: a formatter, a test runner and a language server; JSON; a pinned Z3.

- `vow-lsp`, a language server (built from `tools/lsp/vowlsp.vow`, shipped in the release
  archives): type and effect errors as you edit, failed proofs and holes when a file is
  opened or saved, hover with a function's contract or an expression's type (and what
  the verifier knows about it at that line), and go to definition. Its test drives a session from a Vow program (`make test-lsp`). The
  README shows how to set it up in Neovim, Helix and Emacs.
- The checking and verification pipeline is now one module (`compiler/pipeline.vow`)
  shared by `vowc` and the language server, and `load_with` checks unsaved buffers.

- `std/json.vow`: a verified JSON parser and printer (integer numbers only, until Vow
  has floats). Its reader's termination is proved with `old(x)` contracts.
- `read_line()` and `read_bytes(n)` read standard input (`uses console`).

- `vowc test file.vow` verifies the program, then runs each function named `test_...`
  in the file, each in its own process: a failed `check` or a panic fails only that
  test, and its output (with the panic's source line) is shown. A file of tests needs
  no `main`; `--json` prints one object per test.

- `vowc fmt file.vow` rewrites a file in the canonical layout. It changes only
  whitespace and writes nothing unless the result has the same tokens and comments;
  `--check` only reports. Every Vow file in the repository is formatted, and the tests
  check that it stays so.
- Faster verification of programs that use structural `==`: each type's equality axiom
  is now stated only in the proofs of functions that compare such values, after the
  check that their definitions are consistent. In the global preamble it made Z3 spend
  its whole timeout on every function's consistency check (verifier version 5).

- Z3 is pinned: Vow is tested with Z3 5.3.2, which `tools/install-z3.sh` installs
  (checking its SHA-256) and CI uses. `vowc version` shows the Z3 it finds, and when a
  proof is left undecided by a different Z3, `vowc` says which version it is tested with.
- Specifications also assume the field refinements of list elements in range:
  `forall k in 0..len(xs): xs[k].count == len(xs[k].values)` is proved for any list
  of structs whose `count` field is refined that way.
- The verifier version, part of every verification cache key, is now `vow-verifier-4`,
  and must change whenever the SMT the verifier emits does: `tests/fingerprint.sh`
  compares a hash of the SMT for every test program and example with the one recorded
  for the current version. Cached results are reused only by the verifier that proved
  them, so a fix to the encoding never trusts results from before it.

## v0.6.0

Termination, recursive specification functions and readable panics.

- Mutual recursion is measured: functions that call each other form a recursive group;
  when one has `decreases`, all must, and every call within the group must decrease
  the measure.
- Structural measures: `decreases t` where `t` is a list, struct, enum or option value
  proves recursion on its parts terminates (tree and rose-tree walks).
- `vowc check --totality` reports which functions are proved to terminate, and for
  the others, why not (an unmeasured loop or recursion, or a call to such a function).
- Specification functions: any pure function whose body uses only `let`, `if`,
  `match`, `assert` and `return` can be used in contracts, and recursive ones too when
  they have a measure: `ensures len(out) == (len(old(out)) + size(t))`. Recursive ones
  are defined by axioms unfolded at most twice per use; their definitions are kept out
  of the proofs of their own recursive group, whose termination they rely on.
- `vowc`, `vowc help` and `vowc --help` point to the guide for LLMs.
- Generated C carries `#line` directives, so C compiler errors and debuggers point at
  `.vow` lines (`--no-line-directives` turns them off; the committed seed uses it).
- Runtime panics name the source line: `vow: panic at calc.vow:12: integer overflow in
  '*'`. This covers overflow, `panic(msg)`, and bounds checks in unverified builds, at
  no cost when nothing fails (the benchmarks are unchanged).
- Fixed: a variant without fields (`Tree.Leaf`) in a specification made Z3 reject the
  query; it now denotes a value with that variant's tag.
- Specifications assume the field refinements of the struct values they name:
  `assert l.count == len(l.values)` is proved for a parameter `l` whose `count` field is
  refined that way. Before, only code that read a field assumed them.

## v0.5.0

Structural equality and `old(x)`.

- `==` and `!=` work on every type without maps: lists element by element, structs
  field by field, enums and options by variant and fields. The verifier can prove two
  values equal however they were built, recursive types included.
- `==` on a type parameter: a generic function such as `index_of<T>` or `dedupe<T>` is
  verified once, knowing nothing about equality on `T`, and each use with a map type
  is rejected, naming the instance.
- A variant whose fields are all `Unit` is written without them: a function returning
  `Result<Unit, E>` ends with `return Result.Ok`.
- `old(x)` in `ensures` and loop invariants names an `inout` parameter's value on
  entry, so a contract can say how the parameter changed:
  `ensures len(out) == (len(old(out)) + 1)`. Callers get the facts about their own var.
- `old` is reserved as a function name.

## v0.4.0

Generics and errors as values.

- Generic functions, structs and enums: `fn last<T>(xs: List<T>) -> T`,
  `struct Pair<A, B>`, `enum Tree<T>`. Type arguments are inferred from arguments and
  from the expected type; they are never written at calls.
- Each generic function is type-checked and verified once, with its type parameters as
  unknown types, so its contracts hold for every type it is used with. Each use with
  concrete types is compiled to its own copy of the code.
- `Result<T, E>` (`Ok(value: T)`, `Err(error: E)`) is declared in every program.
- `try`: `let x = try f(...)` returns an `Err` (or `None`) from the enclosing function,
  or binds the value. It is shorthand for a `match`, which is what the verifier sees.
- `try` is a keyword.
- The Rust bootstrap compiler is frozen at the v0.3 language. `make bootstrap` now
  starts from the C seed; the Rust compiler still runs every v0.3 program in the test
  suite, and both verifiers must still emit identical SMT for each of them.
- New example: `examples/results.vow`.

## v0.3.0

Faster maps.

- `HashMap<K, V>`: the same operations, values and verification as `Map`, stored in an
  open-addressing hash table. `keys` is sorted for both. k-nucleotide went from
  1.11 s to 0.21 s, faster than JavaScript and Python.
- `Map` inserts into an unshared tree now rebalance in place instead of rebuilding the
  path to the key.
- In `set s = s with (f: op(s.f, ...))`, the field is moved out of `s`, so lists and
  maps held in structs are updated in place instead of copied on every update.
- New tests for large maps, hash maps, and shared values held in struct fields.

## v0.2.0

Memory management: Vow now frees memory and updates values in place.

### Runtime and code generation

- Reference counting. Every heap object carries a count and a layout record; objects
  are freed as soon as nothing refers to them, iteratively, so long chains cannot
  overflow the stack. A size-class allocator reuses freed memory.
- In-place updates. When a value has a single reference, `with`, `push`, `set_at` and
  `insert` change it in place instead of copying, which preserves value semantics. In
  `set x = op(x, ...)` the old value is moved into `op`, so the common update pattern
  allocates nothing.
- Benchmarks: fannkuch-redux from 4.34 s and 19.7 GB to 0.39 s and 1 MB;
  binary-trees from 2.1 GB to 49 MB (still faster than C); k-nucleotide from 1.6 GB to
  21 MB. Compiling the compiler peaks at 17 MB instead of 92 MB.
- The self-hosted compiler emits the new code. The Rust bootstrap keeps the v0 runtime
  (`bootstrap/vow_rt0.h`) and serves as the first bootstrap stage and as an independent
  front end and verifier: both still emit identical SMT for every program
  (`make differential`).

### Language

- `set_at(list: xs, at: i, value: v)`: a list with one element replaced, with bounds
  and element-level facts for the verifier.
- A call that passes a var `inout` may no longer modify it in another argument
  (`f(x: inout n, by: g(inout n))`); the verifier's model and the runtime disagreed
  there.

### Testing

- `make test-rc` builds every test, example and benchmark, and the compiler itself,
  with a debug runtime that poisons freed memory and panics on any use after free, and
  requires zero objects live at exit.
- A new aliasing test shares values and then updates them through every operation and
  control path; its output must match copying semantics.
- `VOW_CFLAGS` passes extra flags to the C compiler.

## v0.1.0

The first release of Vow: an experimental programming language designed for language
models to write, with contracts proved by the Z3 SMT solver at compile time.

### The language

- Refinement types (`Int where it >= 0`), `requires`, `ensures`, `assert` and loop
  invariants, all proved by Z3. Index bounds, division by zero and slice ranges are
  proof obligations. Failed proofs report counterexamples.
- Bounded quantifiers (`forall` and `exists` over integer ranges), in specifications
  and at runtime.
- Expression functions: pure single-expression functions can be used in
  specifications and are transparent to the verifier.
- Termination measures (`decreases`) for `while` loops and direct recursion.
- Effects in signatures: `uses console`, `uses fs`, `uses proc`, checked transitively.
- No operator precedence, labelled block ends, named arguments, no shadowing, no null,
  no exceptions, no implicit conversions.
- Immutable values with mutable value semantics: `var`, `set` and `inout` parameters.
- Typed holes (`?name`) that report the expected type, the variables in scope and the
  facts the verifier knows.
- Content-addressed verification cache: a function is re-verified only when its body or
  the contracts of what it calls change.
- `std/text.vow`, a verified standard text library, built into the compiler.

### The compiler

- `vowc`, written in Vow (about 6,000 lines), verifies itself with no runtime-checked
  escape hatches, and compiles itself to byte-identical C (the bootstrap fixpoint).
- `seed/vowc.c` builds the compiler with only a C compiler: `make`.
- The original Rust bootstrap compiler (`bootstrap/`) is kept as an independent second
  implementation; both emit identical C and identical SMT for every test program.
- Commands: `check`, `build`, `run`, `emit-c`, `hash`, `version`; `--json`
  diagnostics.

### Documentation and examples

- [Specification](docs/SPEC.md), [Vow for LLMs](docs/VOW_FOR_LLMS.md),
  [Vow for humans](docs/VOW_FOR_HUMANS.md), [How Vow compares](docs/COMPARISON.md),
  and the website, https://vow.kranzky.com.
- Verified examples: a fully specified binary search, insertion sort proved sorted, an
  HTML escaper proved never to emit `<` or `>`, a recursive-descent calculator proved
  to terminate, and more.
- `tools/vowsite`, the static site generator that builds the website, was written by
  another model (OpenAI Codex) from the documentation alone; see its report.
- `bench/`: three Benchmarks Game programs in Vow, C, Rust, Go, JavaScript and Python.

### Known limitations

- No floating point, generics, modules, closures or concurrency.
- Memory is never freed, and immutable updates copy: programs that update data in place
  or use large maps are slow and memory-hungry (see `bench/RESULTS.md`). Fixed in
  v0.2.0.
- Termination is proved only where a measure is given; integer overflow traps at
  runtime rather than being proved absent.
- macOS and Linux only. Verification requires Z3.
