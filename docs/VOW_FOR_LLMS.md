# Vow for LLMs

This guide is for language models writing Vow. Read it once before you start. It
covers what differs from the languages you know best, the rules that cause most
compile errors, how to make proofs go through, and the idioms that work. Every code
pattern here comes from a file under `examples/` or `compiler/` that the test suite
verifies.

The full grammar and semantics are in [`SPEC.md`](SPEC.md). When this guide and the
spec disagree, the spec wins.

## 1. The model

- Vow compiles to C. `vowc check` type-checks **and proves** your program with Z3.
  If a proof fails, the program does not compile.
- What is proved: list and string indices are in bounds, divisors are non-zero,
  `slice` ranges are valid, `char` codes are bytes, every refinement (`Int where
  it >= 0`) holds where a value enters a refined position, every `requires` holds at
  each call, every `ensures` holds at each `return`, every `assert`, and every loop
  `invariant` (on entry, after each iteration, and at `break` and `continue`).
- Termination is proved where you give a `decreases` measure (section 4); otherwise
  contracts are proved assuming the code returns. The absence of integer overflow is
  not proved (overflow traps at runtime instead).
- **A proof covers what you wrote, and no more.** Bounds are proved whether you ask or
  not. What your program computes is proved only where you state it. An author who
  writes contracts for bounds alone gets a program that cannot index out of range and
  may still compute the wrong answer: in one trial, a wrong total verified and passed
  every test until `assert (i == missing) implies ((total + amt) == 0)` was added. So
  for each function ask what it is for, and say it with `ensures` or `assert`.
- Every value is immutable. `var` + `set` reassign a local; `inout` parameters let a
  function hand a new value back to the caller's var. There is no aliasing.

Commands:

```
vowc check file.vow            # type-check and verify
vowc run file.vow -- args      # verify, compile, run
vowc build file.vow -o prog    # verify and compile
vowc check file.vow --json     # one JSON diagnostic per line (for tools)
vowc fmt file.vow              # rewrite in the canonical layout (whitespace only)
vowc test file_test.vow        # verify, then run each test_... function
```

The command comes first; options may come before or after the file. An option the
command has no use for is an error, not ignored.

A program started by `vowc run` reads `vowc`'s standard input and writes as it runs,
as the built executable would (`echo 3 | vowc run double.vow`), and `vowc` exits with
the program's status.

## 2. Rules that cause most errors

Check your code against this list before running the compiler.

1. **No operator precedence.** An expression may not mix different binary operators
   without parentheses: write `a + (b * c)`, `(i + 1) < n`, `(x > 0) and (y > 0)`.
   Only `+ * ++ and or` may chain with *themselves* (`a + b + c`). `a - b - c` and
   `a < b < c` are errors. A chain can have 1,000 terms (nothing can be more than
   1,000 levels deep); put parentheses around groups of terms in a longer one.
2. **Every block has a labelled end.** `end fn name`, `end struct Name`,
   `end enum Name`, `end if`, `end while`, `end for`, `end match`. `elif` (not
   `else if`).
3. **Arguments are named.** `f(x: 1, y: 2)`. Only a function with exactly one
   parameter may be called positionally: `len(xs)`, `print(s)`.
4. **Results cannot be ignored.** A call whose result is not `Unit` must be bound,
   or explicitly discarded: `let ok = write_file(path: p, contents: c)` or
   `let _ = advance(inout p)`.
5. **No shadowing.** A name may not be declared again while it is in scope, including
   in nested blocks and loop variables. Pick a new name. A name is free again once
   the block that declared it has ended: two `for i` loops one after the other are
   fine, and so is `let x` in each branch of an `if`.
6. **Keywords can be labels but not names.** A field, argument label, `.field` or
   pattern field may be a keyword (`d.type`, `f(in: x)`); a variable, parameter or
   binder may not. (The names of built-in functions are not keywords: a variable may
   be called `keys`, `exp` or `round`, though a function may not.) The keywords are:
   `fn end struct enum type let var set return if then elif else while for in do
   match case invariant requires ensures uses assert check break continue and or not
   implies true false with import it result where inout forall exists decreases try`.
7. **`==` and `!=` compare structurally**: strings by bytes, lists element by element,
   structs field by field, enums and options by variant and fields. Values that are or
   contain maps cannot be compared. To test only which variant a value is, use
   `match` (or `is_some`/`is_none`).
8. **Empty literals need a type.** `[]`, `{}`, `Option.None` and variants of generic
   enums that don't fix every type parameter (`Result.Err(error: e)`, `Tree.Leaf`)
   need an annotation or an expected type: `var xs: List<Int> = []`,
   `let none: Option<Ty> = Option.None`. A `return` or an argument supplies one.
9. **Construction is explicit.** Structs: `Point(x: 1, y: 2)`. Variants:
   `Shape.Rect(w: 1, h: 2)`, `Shape.Empty`, `Option.Some(value: 3)`. Patterns use
   the bare variant name: `case Rect(w: w, h: h) then`.
10. **`match` must be exhaustive.** On an enum, cover every variant *or* add `else`,
    but not both. On `Int` or `String`, `else` is required. An empty arm is fine:
    `case None then` followed by the next `case`.
11. **Imports.** `import "geo.vow" as geo` gives qualified access to geo's public
    declarations: `geo.dist(a: p, b: q)`, `geo.Point(x: 1, y: 2)`,
    `geo.Shape.Box(...)`, and types written `geo.Point`; patterns stay bare
    (`case Box(...)`). `import "std/text.vow" (split, trim)` brings in just those names.
    A plain `import "file.vow"` merges the whole file (and whatever it merges) into one
    namespace, where names must be unique. `private fn` (or `private struct`, `enum`,
    `type`) keeps a declaration visible only in its own file, and a public declaration
    cannot name a private type. A module's name cannot also name a variable or
    parameter. `examples/prices.vow` imports a module of its own. Packages (git
    repositories of Vow code) are imported as `import "@shapes/shapes.vow" as shapes`:
    `vowc add shapes <git URL>` pins one in `vow.pkg`, and `vowc fetch` fetches what
    `vow.pkg` lists.
12. **Generic type arguments are inferred, never written at calls.** Declare
    `fn last<T>(xs: List<T>) -> T` and call `last(xs)`; write types in full
    (`Pair<Int, String>`). Inside a generic function, a `T` can be stored, passed,
    returned and put in lists, but not indexed or given fields. To compare `T` values
    with `==` (or `List<T>`, `Box<T>`, ...), declare `T: Eq`
    (`fn index_of<T: Eq>(...)`); such a function cannot be called with `Float` or map
    types, so for those write a function for the concrete type. To order them with `<`
    (sort, min, binary search) or use them as map keys, declare `T: Ord`, which
    includes `Eq` and admits `Int` and `String`. A generic
    specification function (such as `contains<T: Eq>(xs: List<T>, x: T) -> Bool`, whose
    body is `return exists i in 0..len(xs): xs[i] == x`) can be called in
    specifications.
13. **`Int` and `Float` never mix.** Write `1.0`, not `1`, for a Float, and convert
    with `int_to_float`. `/` and `%` on `Int` are integer division with Euclidean
    semantics: the remainder is never negative (`-7 / 2 == -4`, `-7 % 2 == 1`).
    `Float` has `+ - * /` (no `%`), never traps, and follows IEEE: dividing by zero
    gives an infinity or NaN, and a NaN is not equal to itself. The verifier knows the
    order of floats but almost nothing about their arithmetic, so `ensures result > x`
    for `x + 1.0` is not provable (it is false for NaN and large `x`). Test what you need
    with `check` (`check total >= 0.0`), then rely on it.
14. **Statements start with a keyword or a call.** `x = 1` is not a statement; use
    `set x = 1`. A bare expression that is not a call is an error.
    **Two results or more are a record.** `fn parse(s: String) -> (ok: Bool, cents: Int)`
    returns `(ok: true, cents: n)`; the caller writes `let (ok, cents) = parse(s)`
    (the fields by name; `let (cents: c) = ...` to name the variable otherwise), or
    keeps it whole and reads `r.ok`; a contract says `result.cents >= 0`. A record is a
    struct that needs no declaration, and its type may be written anywhere
    (`List<(key: String, n: Int)>`). There are no tuples: `(1, 2)` is an error.
    **`set` assigns to a place in a variable too:** a field, an element, what a map
    holds at a key, or a place in one of those. `set s.total = s.total + n`,
    `set xs[i] = 0`, `set counts[w] = n`, `set s.items[i].qty = q`,
    `set grid[y][x] = v`. It is short for the `with`, `set_at` and `insert` that would
    make the new value (so an index must be proved in bounds, and a refined field's
    value fit), and it updates in place however deep the place is. A map's `[k]` is
    only the last step, and a map is read with `lookup`, never `m[k]`.
    **`if` and `match` are also expressions.** `let w = if t > 0 then t else 0` (with
    `elif` for more conditions) has no `end` and always an `else`; inside an operator
    it is in parentheses: `n + (if up then 1 else -1)`. `let code = match cmd case
    "check" then 0 case "balance" then 1 else 2 end match` ends with `end match` and
    binds names as the statement does (`case Some(value: v) then v + 1`). Only the
    value chosen is evaluated, and it is proved where it is chosen, so
    `if (0 <= i) and (i < len(xs)) then xs[i] else 0` is in bounds. Both may be used
    in contracts. A value may not pass a variable `inout`.
15. **`exit` and `panic` end a path.** Code after them in the same block is an
    "unreachable statement" error, and a function that returns a value may end a
    branch with either in place of a `return`.
16. **No inout in a `while` condition or a quantifier.** `while next(p: inout p) do`
    is an error: call it before the loop and at the end of the body, keeping the
    result in a `var` the condition tests. The same goes for `forall` and `exists`.
17. **Specifications must be defined.** `assert xs[i] > 0` needs `i` in range there,
    `ensures result == a / b` needs `b != 0` (say so in a `requires`), and a call in a
    specification needs its callee's `requires`: the verifier proves these too, and
    reports "cannot prove '...' is defined" when it can't. Guard with `and` or
    `implies`: `(i < len(xs)) implies (xs[i] > 0)`.
18. **Character literals are `Int`s.** `'a'`, `'\n'` and `'\''` are byte values, and
    `s[i]` on a `String` is the byte at `i`.

## 3. Syntax at a glance

```
import "util.vow"                      // merge every name
import "geo.vow" as geo                // geo.name
import "std/text.vow" (split, trim)    // just these names

type Nat = Int where it >= 0

struct Point
  x: Int,
  y: Int where it >= x,          // may mention sibling fields
end struct Point

enum Shape
  Square(side: Nat),
  Empty,
end enum Shape

fn area(s: Shape) -> Nat do
  match s
  case Square(side: n) then
    return n * n
  case Empty then
    return 0
  end match
end fn area

fn clamp(x: Int, lo: Int, hi: Int) -> Int
  requires lo <= hi
  ensures (lo <= result) and (result <= hi)
do
  if x < lo then
    return lo
  elif x > hi then
    return hi
  end if
  return x
end fn clamp

fn main() uses console do
  var total = 0
  for i in 0..10 invariant total >= 0 do
    set total = total + i
  end for
  print("total " ++ int_to_str(total) ++ "\n")
end fn main
```

Built-ins: `len push set_at slice join to_str int_to_str str_to_int char insert lookup
remove has keys hash panic value_or is_some is_none checked_add checked_sub checked_mul`; floats: `int_to_float float_to_int float_to_str
float_to_fixed str_to_float floor ceil round sqrt abs_float is_nan exp ln sin cos tan
asin acos atan atan2 pow_float`; and those with an effect:

| Effect | Built-ins |
|---|---|
| `console` | `print eprint read_line read_bytes input_ready` |
| `fs` | `read_file write_file append_file is_file is_dir file_size modified_ms list_dir make_dir remove_file remove_dir rename_path real_path last_error` |
| `proc` | `args getenv run run_attached exit` |
| `time` | `now_ms clock_ns sleep_ms local_offset_ms` |
| `random` | `random_below random_bytes` |
| `net` | `tcp_connect tcp_listen tcp_port tcp_accept tcp_read tcp_write tcp_ready tcp_close` |

Signatures are in the spec. `print` adds no newline.

### The standard library

Twelve verified modules are built into the compiler: `import "std/text.vow"` works from
any file. Use them rather than writing your own helpers: they are proved not to fail,
and many carry a contract your own proofs can use. The full reference, with each contract, is STDLIB.md (the "Library" page of
the site); what follows is what to reach for.

| Module | Import | Contents |
|---|---|---|
| `std/text.vow` | merged or by name | `find find_byte find_last_byte contains starts_with ends_with starts_at split lines trim trim_start trim_end replace repeat pad_start pad_end to_lower to_upper compare is_digit is_alpha is_alnum is_space`; by a set of bytes: `has_byte find_any skip_any skip_to_any trim_any trim_start_any trim_end_any split_any fields fields_any`; numbers as text: `pad_int decimal parse_decimal` |
| `std/lines.vow` | merged or by name | `next_line(s: text, from: at) -> (line: String, next: Int)`: the lines of a long text one at a time, with no list of them (`var at = 0`, `while at < len(text) invariant (0 <= at) and (at <= len(text)) do`, `let (line, next) = next_line(s: text, from: at)`, `set at = next`) |
| `std/list.vow` | merged or by name | `sort sort_by sort_order merge is_sorted binary_search reversed filled range includes index_of count_of min_of max_of sum` |
| `std/math.vow` | merged or by name | `min max abs sign clamp pow gcd isqrt` (on `Int`; all usable in contracts) |
| `std/path.vow` | merged or by name | `join_path base_name dir_name extension stem parts normalize is_absolute` |
| `std/json.vow` | `as json` | `json.parse json.text json.quote json.get json.get_string json.get_int json.string json.int json.float`, `json.Value` |
| `std/csv.vow` | `as csv` | `csv.parse csv.text csv.row_text csv.field_text`, `csv.Row` |
| `std/flags.vow` | `as flags` | `flags.parse flags.given flags.value flags.values flags.int_value`, `flags.Parsed` |
| `std/time.vow` | `as time` | `time.from_ms time.to_ms time.format time.parse time.parse_date time.weekday time.days_in_month time.is_date`, `time.DateTime` |
| `std/random.vow` | `as random` | `random.seeded random.below random.float random.shuffled` |
| `std/sets.vow` | `as sets` | `sets.empty sets.of sets.add sets.discard sets.contains sets.size sets.members sets.union sets.intersection sets.difference`, `sets.Set` |
| `std/fs.vow` | `as fs` | `fs.read fs.write fs.append fs.list fs.create_dir fs.delete fs.delete_dir fs.move fs.size`: each a `Result` whose error says why |

Import what you use, as in `import "std/text.vow" (split, trim)`, or the whole module
with `import "std/text.vow" as text` (then `text.split(...)`). A plain
`import "std/text.vow"` merges every name, so then don't define your own `trim`. The
first four modules share no name and can all be merged; import the others `as` a
module, since their names (`parse`, `text`, `value`) are too general to merge.

The contracts you will lean on most, from `std/text.vow`:

| Function | What its contract tells you |
|---|---|
| `is_digit(c)`, `is_alpha(c)`, `is_alnum(c)`, `is_space(c)` | transparent (expression functions) |
| `starts_at(s: s, at: i, p: p)`, `starts_with(s: s, p: p)`, `ends_with(s: s, p: p)` | transparent: when true, the bounds and every byte of the match are known |
| `find(s: s, p: p, from: i) -> Int` | `-1`, or an index `>= from` where `p` occurs; `-1` means no occurrence at or after `from` |
| `find_byte(s: s, c: c, from: i)`, `find_last_byte(s: s, c: c)` | `-1` or an in-bounds index holding `c`; `-1` means absent |
| `contains(s: s, p: p) -> Bool` | true implies an occurrence exists; false means `p` occurs at no index |
| `split(s: s, sep: c) -> List<String>` | at least one piece; no piece contains `sep` |
| `lines(s) -> List<String>` | handles `\n` and `\r\n`; no line contains `\n` |
| `trim(s)`, `trim_start(s)`, `trim_end(s)` | no longer than `s`; no surrounding space |
| `skip_any(s: s, of: " \t", from: i)`, `skip_to_any(s: s, of: " \t", from: i)` | the end of a run of the bytes of `of` (of a run of other bytes): an index between `i` and `len(s)`, with every byte passed over known to be (not to be) one of them |
| `find_any(s: s, of: "=:", from: i)`, `has_byte(s: set, c: c)` | `-1` or an in-bounds index holding a byte of `of`; `has_byte` is transparent |
| `trim_any(s: s, of: " \t")`, `trim_start_any`, `trim_end_any` | no longer than `s`; no byte of `of` at the ends |
| `split_any(s: s, of: ",;")`, `fields(s)`, `fields_any(s: s, of: " \t")` | `split_any` splits at each byte of `of`; `fields` gives the words between runs of white space, none empty |
| `pad_int(n: 7, width: 2)`, `decimal(n: 4250, places: 2)`, `parse_decimal(s: "42.5", places: 2)` | `07`; `42.50`; `Some(4250)`: exact amounts are `Int`s of the smallest unit |
| `replace(s: s, old: o, new: n)` | the same length when `o` and `n` have the same length; the same bytes when `o` does not occur |
| `repeat(s: s, n: k)` | length `k * len(s)` for `k >= 0`; empty for `k <= 0` |
| `pad_start(s: s, width: w, fill: ' ')`, `pad_end(s: s, width: w, fill: ' ')` | `s` with the byte `fill` before (after) it to make `w` bytes: length `w`, or `len(s)` if that is more |
| `to_lower(s)`, `to_upper(s)` | same length; no upper (lower) case letters |
| `compare(a: x, b: y) -> Int` | byte-wise order: -1, 0 or 1 (the same order as `<` on strings); 0 for equal strings, and 0 means the same length and bytes |

The verifier cannot conclude that two strings are equal from their bytes, so a contract
about "the same text" is stated as the same length and the same byte at each index.

And from the others:

- `sort(xs)` (for `Int` and `String` elements) gives the same length and
  `is_sorted(result)`, which is transparent: `forall i in 0..len(xs): forall j in
  i..len(xs): xs[i] <= xs[j]`. There are no function values, so records are sorted by
  a list of keys, one for each: `sort_by(xs: people, keys: ages)` needs
  `len(ages) == len(people)` (build `ages` in a `for i in 0..len(people) invariant
  len(ages) == i` loop) and is stable.
- `index_of`, `binary_search` and `find` return `-1` or an index proved in bounds.
- `min`, `max`, `abs` and `clamp` are specification functions: write
  `ensures result == max(a: x, b: 0)`.
- `csv.parse(s: text, sep: ',')` gives `Result<List<csv.Row>, String>`, and a
  `csv.Row` has at least one field, so `row[0]` needs no check.
- `time.from_ms(now_ms())` is a `time.DateTime` whose fields are refined (`month` is 1
  to 12), so `names[t.month - 1]` is in bounds for a list of twelve.
- `random.below(r: inout rng, n: len(xs))` and the built-in `random_below(len(xs))`
  are proved to be indexes of a non-empty `xs`. Use `std/random.vow` (a seed, pure,
  repeatable) for simulations and tests, and the built-ins (`uses random`) for numbers
  that must not be predictable.
- A command-line program reads its options with `flags.parse(argv: args(), valued:
  ["output"], switches: ["verbose"])`: see STDLIB.md for the pattern.

`import "std/json.vow" as json` parses and prints JSON. A value is a `json.Value`:
`Null`, `Bool(value)`, `Int(value)`, `Float(value)` (a number that is not an Int),
`String(value)`, `Array(items)` or `Object(keys, values)`; build one as
`json.Value.Int(value: 3)`. `json.parse(s) -> Result<json.Value, String>` (the error
gives the byte offset) accepts exactly JSON, nested at most 1000 deep; a number too
large for a `Float` is an error, and a `\u` surrogate without its pair becomes U+FFFD.
`json.text(j)` prints compact JSON, `json.quote(s)` makes a JSON
string literal, and `json.get(j: j, key: k)`, `json.get_string`, `json.get_int`,
`json.string(j)`, `json.int(j)` and `json.float(j)` read values (`None` when absent or
of another type).

## 4. Making proofs go through

The verifier reasons about each function **using only the signatures of the functions
it calls**. A callee's body is invisible to its callers, so anything a caller needs
must be in the callee's `ensures` or return refinement.

**Index safely.** The verifier must know `0 <= i` and `i < len(xs)` at the access.
These all work:

```
for i in 0..len(xs) do ... xs[i] ... end for          // bounds come from the range
if (i < len(s)) and (s[i] == ' ') then ...           // 'and' short-circuits: s[i] sees i < len(s)
while (i < n) and is_alnum(src[i]) invariant start <= i invariant i <= n do
```

`for x in xs` needs no index at all, so prefer it when you don't need the index.

**Loops forget.** At the loop head, every variable the body assigns (with `set`, or by
passing it `inout`) is replaced by an unknown value. Only the loop invariants and the
variables' declared refinements survive. If you need `i >= 0` inside the loop, say so:

```
var i = 0
while i < len(s) invariant i >= 0 do
  let c = s[i]          // needs 0 <= i (invariant) and i < len(s) (condition)
  set i = i + 1
end while
```

**After a loop**, you know the invariants, plus the negated condition *only if the
loop has no `break`*. A `break` exit keeps only the invariants. So if you need a fact
after the loop, make it an invariant. This is the mistake that cost me most often:

```
// Wrong: after the first loop nothing says a <= b, so slice(a, b) fails.
while (a < b) and is_space(s[a]) invariant 0 <= a invariant b <= len(s) do
// Right:
while (a < b) and is_space(s[a]) invariant 0 <= a invariant a <= b invariant b <= len(s) do
```

**Invariants must hold on entry, at the end of each iteration, and at every `break`
and `continue`.** If an invariant fails "on entry", it is false before the loop.

**Return what callers need.** A helper that returns an index should say so:

```
fn index_of_str(xs: List<String>, x: String) -> Int
  ensures result >= -1
  ensures result < len(xs)
do ...
```

Then a caller can write `let i = index_of_str(...)` and `if i >= 0 then xs[i]`.

**Refine struct fields to carry invariants.** A field refinement is checked at every
construction and `with` update, and assumed at every read, in code and in
specifications (`assert c.pos < len(c.toks)` holds for any `Cursor`). A cursor that is always
valid (from `examples/cursor.vow`):

```
struct Cursor
  toks: List<String> where len(it) > 0,
  pos: Int where (0 <= it) and (it < len(toks)),
end struct Cursor

fn peek(c: Cursor) -> String do
  return c.toks[c.pos]                      // proved from the field refinements
end fn peek

fn advance(c: inout Cursor) -> String do
  let t = c.toks[c.pos]
  if (c.pos + 1) < len(c.toks) then
    set c.pos = c.pos + 1                   // obligation: the new pos is in range
  end if
  return t
end fn advance
```

**Refined parameters move obligations to the caller.** `fn hex_digit(n: Int where
(0 <= it) and (it < 16))` makes every caller prove the range, and lets the body use
it freely.

**Refine what is inside a list or option.** `List<Nat>` (with `type Nat = Int where it
>= 0`) is a list of `Int`s each of which is a `Nat`: proved wherever such a list is
stored (`push`, `++`, `slice`, `set_at` and literals are all understood), known wherever
an element is read (`xs[i]`, `for x in xs`). The same works for `Option<Nat>`, nested
lists (`List<List<Nat>>`) and generic types (`Result<Nat, String>`, `Box<Nat>`):

```
fn total(xs: List<Nat>) -> Nat do
  var t = 0
  for x in xs invariant t >= 0 do
    set t = t + x                           // x >= 0 is known
  end for
  return t
end fn total
```

Inline, a refinement inside a type argument ends at `>`: write `Option<Int where it >= 0>`
or `List<Int where (it > 0)>`, with parentheses around a `>`. Map values cannot be
refined, nor can the arguments of a recursive generic type (`Tree<Nat>`).

A refinement passes through a generic function you write: with `fn last<T>(xs:
List<T>) -> T` and `xs: List<Nat>`, `let n: Nat = last(xs)` verifies, and so does `let ys:
List<Nat> = reversed(xs)` for a `fn reversed<T>(xs: List<T>) -> List<T>`, because a
generic function can only return a `T` it was given. It works from declared types:
annotate the variables you pass (or bind them from a call whose result type is
refined), and every argument of type `T` must have the refinement, so `first_or(xs: xs,
default: -1)` gives no `Nat`. It does not work when `T` appears inside a map in the
function's signature, nor for refinements that name other variables (`Int where it <
n`).

**Quantify over ranges.** `forall i in a..b: P` and `exists i in a..b: P` work in any
specification (and at runtime, as loops). The verifier knows how `push`, `++`, `slice`
and literals relate the elements or bytes of their results to their inputs, so
element-wise invariants go through. From `examples/escape.vow`:

```
fn tag_free(s: String) -> Bool do
  return forall i in 0..len(s): (s[i] != '<') and (s[i] != '>')
end fn tag_free

fn escape(s: String) -> String ensures tag_free(result) do
  var out = ""
  for i in 0..len(s) invariant tag_free(out) do
    ...
      set out = out ++ "&lt;"
    ...
  end for
  return out
end fn escape
```

**Name your predicates with expression functions.** A pure, non-recursive function
whose whole body is `return <spec expression>` can be used inside specifications
(`tag_free` and `is_sorted` above). It is inlined, and its calls are transparent to the
verifier at runtime too, so `if is_sorted(xs) then ...` teaches the verifier that
`xs` is sorted.

**Recursive functions in contracts.** A pure function whose body uses only `let`,
`if`, `match`, `assert` and `return` can be used in specifications, recursive ones too
when they have a `decreases` measure. This lets a contract say what a recursive
walk produces:

```
fn size(t: Tree) -> Int ensures result >= 0 decreases t do
  match t
  case Leaf then
    return 0
  case Node(left: l, value: v, right: r) then
    return (size(l) + 1) + size(r)
  end match
end fn size

fn in_order(t: Tree, out: inout List<Int>)
  ensures len(out) == (len(old(out)) + size(t))
  decreases t
do ...
```

The verifier unfolds such a function at most twice per use. To prove something about
a long chain (`sum(xs, 0)` for a long list), carry it in a loop invariant
(`invariant s == sum(xs: xs, from: i)`) rather than asking for it all at once.

**Give every helper the contract its callers need.** The verifier reasons about a
call from the callee's signature alone. A single-expression function is transparent;
anything else exposes only its `ensures`. Two cases catch people out:
- A predicate with a loop says nothing when it returns `true` unless you write
  `ensures result implies ...` (see `find` in `std/text.vow`). Prefer writing the
  predicate as one expression, so it is transparent.
- A helper that builds a struct is *not* an expression function (constructors are not
  specification expressions), so its callers learn nothing about the fields. Say what
  they need (from `examples/calc.vow`):

  ```
  fn fail(pos: Int) -> Parsed
    ensures (not result.ok) and (result.pos == pos)
  do
    return Parsed(ok: false, value: 0, pos: pos)
  end fn fail
  ```

**Sortedness: use the pairwise form.** `forall i in 0..n: forall j in i..n: xs[i] <=
xs[j]` is what proofs need; the adjacent form (`xs[i-1] <= xs[i]`) needs induction,
which the verifier cannot do.

**Range-loop invariants may mention the loop variable.** In `for i in 0..n`, an
invariant about `i` holds with `i = 0` on entry and `i + 1` after each iteration, and
after the loop `i = n`. So `invariant len(out) == i` gives `len(out) == n` afterwards.

**Prove termination with `decreases`.** For a `while` loop, give a measure that is
non-negative at the top of an iteration and smaller at its end:
`while lo < hi invariant ... decreases hi - lo do`. For a recursive function, put
`decreases n` in its contract. For recursion over a tree or list, the measure can be
the value itself: `decreases t` proves that recursing on the fields of a `match` arm
(or on `xs[i]`) terminates. Functions that call each other each need a measure, and
each call must make it smaller. If the measure needs help, add a progress invariant
(`let start = i` before the loop, `invariant i > start` inside). Without a measure, a
contract only says what holds *if* the code returns. `vowc check --totality` lists the
functions not proved to terminate, and why.

**When one number is not enough, measure lexicographically.** `decreases a, b`, with no
parentheses, as in Dafny, is smaller when `a` drops, or when `a` stays the same and `b`
drops; `b` may grow whenever `a` drops. Use it for Ackermann-style recursion
(`decreases m, n`), for nested counters in one loop (`decreases i, j`, resetting `j`
when `i` drops), and to walk a rose tree through a helper over its children. A struct's
field is no larger than the struct, so the step from a node into its child list keeps
the first part and drops the second (from `examples/rose.vow`):

```
fn total(r: Rose) -> Int decreases r, 1 do
  return r.label + kids_total(ks: r.kids, i: 0)
end fn total

fn kids_total(ks: List<Rose>, i: Int where (0 <= it) and (it <= len(ks))) -> Int
  decreases ks, 0, len(ks) - i
do
  if i == len(ks) then
    return 0
  end if
  return total(ks[i]) + kids_total(ks: ks, i: i + 1)
end fn kids_total
```

Measures in one recursive group are compared on the parts both have, so put the parts
every member shares first.

**Nested loops need progress invariants.** A loop's measure must drop on every path,
including paths through inner loops. After an inner loop the verifier only knows the
inner invariants, so record where it started:

```
let start = i                        // entered on a digit
while (i < len(s)) and is_digit(s[i]) invariant (start <= i) and (i <= len(s)) decreases len(s) - i do
  set i = i + 1
end while
// The verifier now knows i > start: had the loop stopped at once, s[start] would be a
// digit and the condition would still hold.
```

**Recursive descent with measures.** `examples/calc.vow` parses nested parentheses
with one directly recursive function. It is proved to terminate with
`decreases len(s) - pos` because every recursive call starts after a consumed `(`,
and its `ensures (pos <= result.pos) and (result.pos <= len(s))` lets the caller's loop
prove progress.

**Proofs about built strings.** The verifier tracks the bytes of strings built with
`++`, `slice` and `char`, so a property such as "no `<` anywhere" can be an invariant
of a `++` loop (`examples/escape.vow`). It knows nothing about the bytes of a `join`.
So when you need a proof about a string's contents, build that string with `++`. Both
are fast: `set s = s ++ x` extends `s` where it is (see below), and `join` builds its
result in one step.

**Specifications are restricted.** Inside `requires`, `ensures`, `where`, `invariant`,
`decreases`, `assert` and `check` you may use literals, variables, `it`, `result`,
arithmetic, comparisons, `and or not implies`, quantifiers, `len`, `value_or`,
`is_some`, `is_none`, field access, indexing and specification functions (above).
Other calls are rejected.

**Escape hatches, in order of preference:**
1. Add the missing fact as an invariant, `ensures`, or refinement.
2. Restructure with a guard (`if i < len(xs) then ...`) so the fact is local.
3. `assert P`: proved, then assumed afterwards. Useful as a stepping stone.
4. `check P`: tested at runtime (panics if false), then assumed. Use it only for
   facts that are true but beyond the verifier, and say why in a comment. The
   self-hosted compiler uses no `check` at all.

## 5. Reading the compiler's output

Proof failures name the obligation and, when Z3 finds one, a counterexample over the
`Int` and `Bool` variables in scope and the lengths of lists, strings and maps:

```
tests/fail/invariant.vow:5:25: error: cannot prove loop invariant is preserved: total <= i
    counterexample: i = 1, n = 1, total = 2
    in function 'sum_to'
```

The counterexample shows the values at the failing point. Here, after one iteration
`total` is 2 and `i` is 1. Ask whether the claim is false (fix the code or the
invariant) or merely unproved (add a fact).

For an `inout` parameter that has changed, the counterexample shows its value on entry
too (`a = 3, old(a) = 0`). When a variable it shows is assigned in a loop, a note says
so:

```
    counterexample: s = -1, len(xs) = 0
    s is assigned in a loop, of which the verifier knows only the invariants: if no run reaches these values, add the invariant that excludes them
```

After a loop (and inside it) the verifier knows of such a variable only what the
invariants say. So values that no run could produce (here a negative sum of no
elements) mean a missing invariant, not a bug in the code.

A *possible counterexample* comes with "not proved: it may be false, or need facts the
verifier does not have". This happens in a function that uses a recursive
specification function or one of `int_to_float`, `abs_float`, `floor`, `ceil`, `sqrt`
and Float negation. The values fit every fact the verifier used. Check them against
the code by hand: if they are a real failing case, fix the code or the claim; if not,
state the fact that rules them out.

No counterexample means Z3 found the claim unprovable from what it knows, but
couldn't present values for the variables involved:

```
tests/fail/pre.vow:6:11: error: cannot prove precondition of 'half': (n % 2) == 0
```

"Z3 gave up" means the proof needs more work than the verifier allows a query (a fixed
amount, the same on every machine, so trying again does not help) or arithmetic Z3
cannot decide, such as products of variables. Split the step, or add an intermediate
`assert`.

"Z3 stopped in the proof of 'f' ...: it needed more than 2000 MB of memory" (or "Z3
stopped answering ...; it was ended after 300 s") is different: the solver ran away,
which is a fault of the verifier and not of your program, and it is rare. Trying
again does not help. The function named is the one whose proof it was in: make what
that proof has to reason about smaller (a simpler postcondition on a specification
function it calls is the likeliest cure), and report the program.

**Holes** let you ask the compiler what a spot needs. Write `?name` where an
expression goes:

```
/tmp/hole.vow:8:12: hole: ?upper needs a value of type Int
    in scope: x: Int, lo: Int, hi: Int
    known facts: lo <= hi; not (x < lo); x > hi
```

Use holes to get unstuck, or to hand a decision back to a human: a program with holes
never compiles, so it can't be shipped by accident.

`--json` prints one object per diagnostic:

```
{"kind":"error","file":"tests/fail/index.vow","line":3,"col":10,"message":"cannot prove index in bounds: 0 <= 0 < len(xs)","notes":["counterexample: len(xs) = 0","in function 'first'"]}
```

`kind` is `"error"` or `"hole"`. Trouble with Z3 itself (not installed, stopped) is an
`"error"` too, at the function being proved, or at line 0 when no function is to blame.

**Runtime panics** name the source line: `vow: panic at calc.vow:12: integer overflow
in '*'` (exit status 101). In a verified program the only runtime failures are integer
overflow, `panic(msg)`, a failed `check`, running out of stack or memory (`vow:
panic: stack overflow (recursion too deep)`, `vow: panic: out of memory`) and standard
output that cannot be written (`vow: panic: cannot write to standard output`); bounds
and division are proved. A recursion more than tens of thousands of calls deep can
overflow the stack even when its measure is proved, so walk long data with a loop.
`vowc check file.vow --totality` lists the functions not proved to terminate, with the
reason.

**Checking contracts while the program runs.** `vowc run file.vow --no-verify
--check-contracts` runs code whose proofs do not go through yet, checking every
contract, refinement, invariant and measure (of loops and of recursive calls) as it
executes: the first one that a
real input breaks panics with its line (`postcondition failed: result > n`). Use it to
find out whether a failed proof is a wrong contract or a missing fact. Arithmetic
written in a specification is checked exactly (in 128 bits), so state contracts the
mathematical way, as in `ensures (result * 2) <= (lo + hi)`, even where the code must
avoid the overflow.

**Arithmetic on numbers you do not control.** `+`, `-` and `*` panic when the result
is past 64 bits, and nothing proves that they will not. Where the numbers come from a
file or a user and the program must not stop, use `checked_add(a: x, b: y)`,
`checked_sub` or `checked_mul`: each gives an `Option<Int>`, `None` for an overflow.
`set sum = try checked_add(a: sum, b: amount)` in a function that returns an `Option`,
or a `match` that reports the line. The verifier knows that the `Some` holds exactly
`x + y`, so what is proved of the sum is proved of it.

## 6. Idioms

**Mutable state through `inout`** (from `compiler/codegen.vow`):

```
fn line(g: inout Gen, s: String) do
  set g = g with (out: push(list: g.out, item: repeat(s: "    ", n: g.ind) ++ s))
end fn line

line(g: inout g, s: "return 0;")       // the caller writes 'inout' too
```

An `inout` argument must be a `var`. The same var cannot be passed `inout` twice in
one call.

To say how an `inout` parameter changes, use `old(x)` (its value on entry) in
`ensures` and loop invariants; otherwise callers learn only its refinement:

```
fn bump(c: inout Counter)
  ensures c.n == (old(c).n + 1)
  ensures c.name == old(c).name
do
  set c.n = c.n + 1
end fn bump
```

**Optional values.** `lookup`, `str_to_int`, `read_file` and `getenv` return
`Option<T>`. For a default, use `value_or`; to test, `is_some` / `is_none`:

```
let n = value_or(opt: lookup(map: counts, key: word), default: 0)
set counts = insert(map: counts, key: word, value: n + 1)
```

When both cases need different code, `match`:

```
match lookup(map: counts, key: word)
case Some(value: n) then
  return insert(map: counts, key: word, value: n + 1)
case None then
  return insert(map: counts, key: word, value: 1)
end match
```

**Errors: `Result` and `try`.** Every program has
`enum Result<T, E> Ok(value: T), Err(error: E) end enum Result`. In a function that
returns a `Result`, `let x = try f(...)` binds the `Ok` value, or returns the `Err`
from the enclosing function unchanged (so the error types must match). In a function
that returns an `Option`, `try` does the same with `Some` and `None`. `try` may only be
the whole value of `let`, `var` or `set`, or a call statement. From
`examples/results.vow`:

```
fn parse_line(text: String, line: Int) -> Result<Setting, String> do
  let eq = find_byte(s: text, c: '=', from: 0)
  if eq < 0 then
    return Result.Err(error: "line " ++ int_to_str(line) ++ ": expected 'name = value'")
  end if
  let name = trim(slice(of: text, from: 0, to: eq))
  let count = try parse_count(text: slice(of: text, from: eq + 1, to: len(text)), line: line)
  return Result.Ok(value: Setting(name: name, value: count.value))
end fn parse_line
```

A contract says what a `Result` or an `Option` holds with a match expression, and a
caller that matches on the result, or takes it with `try`, then knows it:

```
fn index_of(s: String, c: Int) -> Option<Int>
  ensures match result case Some(value: i) then (0 <= i) and (i < len(s)) and (s[i] == c) case None then true end match
do
  let at = find_byte(s: s, c: c, from: 0)
  return if at >= 0 then Option.Some(value: at) else Option.None
end fn index_of
```

(The type can say it too, when the fact is about the value alone: a function returning
`Result<Nat, String>` must return an `Ok` value that is a `Nat`.)

A function that can only succeed or fail returns `Result<Unit, E>`, writes
`return Result.Ok` (no value), and its callers write `try check(...)` as a statement.

**Generic helpers.** Write a helper once for every element type:

```
fn last_or<T>(xs: List<T>, default: T) -> T do
  if len(xs) == 0 then
    return default
  end if
  return xs[len(xs) - 1]
end fn last_or
```

A generic function is verified once, for all types, and compiled separately for each
type it is used with, so it costs nothing at runtime. Comparing `T` values needs
`T: Eq`, which rules out floats (a NaN is not equal to itself) and maps; in return `==`
on `T` is known to be reflexive, symmetric and transitive. `T: Ord` adds `<`, `<=`,
`>` and `>=`, a total order the verifier knows the laws of; strings are ordered byte
by byte. Generic structs and enums take the same bounds, so a field refinement can
compare (`struct Range<T: Ord>` with `hi: T where it >= lo`); a function that takes a
`Range<T>` declares `T: Ord` too:

```
fn contains<T: Eq>(xs: List<T>, x: T) -> Bool do
  return exists i in 0..len(xs): xs[i] == x
end fn contains

fn added<T: Eq>(xs: List<T>, x: T) -> List<T>
  ensures contains(xs: result, x: x)
do
  return push(list: xs, item: x)
end fn added

fn is_sorted<T: Ord>(xs: List<T>) -> Bool do
  return forall i in 1..len(xs): xs[i - 1] <= xs[i]
end fn is_sorted

fn least<T: Ord>(xs: List<T>) -> T
  requires len(xs) > 0
  ensures forall i in 0..len(xs): result <= xs[i]
  ensures is_sorted(xs) implies (result == xs[0])
do
  var m = xs[0]
  for i in 1..len(xs)
    invariant (forall j in 0..i: m <= xs[j]) and (is_sorted(xs) implies (m == xs[0]))
  do
    if xs[i] < m then
      set m = xs[i]
    end if
  end for
  return m
end fn least
```

**Building strings.** Append with `set s = s ++ x` (or `set s = s ++ a ++ b`): while
nothing else refers to `s` it is extended where it is, so a loop of appends costs time
in proportion to the result. A whole chain `a ++ b ++ c` is joined in one step. When
the parts are already in a list, `join` them.

**Performance: a place in a variable.** Assign to it: `set s.counts[k] =
value_or(opt: lookup(map: s.counts, key: k), default: 0) + 1`,
`set s.items[i].tags[j] = t`, `set grid[y][x] = v`. The place is changed where it is,
however many steps lead to it, whether the variable is a local `var` or an `inout`
parameter, and whatever the value reads. Nothing is copied unless something else
refers to a part on the way (`let row = grid[y]` before it), and then only that part.

**Performance: a map or list in a struct.** For an operation that is not an
assignment to a place (`push`, `remove`), write the `with`: `set s = s with (items:
push(list: s.items, item: x))` changes the list in place: the field is moved into the
`insert`, `push`, `set_at` or `remove` that is the new value of that same field,
whether `s` is a local `var` or an `inout` parameter, and whether or not the
operation's other arguments read the field too. Several fields may be updated in one `with`, as long as no field's new
value reads another field that is being moved. What copies: reading the field into a
`let` first and updating from that (the `let` shares it), and `s.counts` passed to a
function of your own.

The same updates stay in place in a branch of a conditional or match expression:
`set xs = if keep then push(list: xs, item: v) else xs` copies nothing.

**Performance: update in place with `set x = op(x, ...)`.** Values are immutable, but
when a value has only one reference, `push`, `set_at`, `with`, `insert` and `++` update
it in place, and `slice` from 0 shortens a list in place. Write updates as
`set xs = push(list: xs, item: v)` or `set s = s ++ t` (and assignments to a place as
`set xs[i] = v`, `set s.count = s.count + 1`, `set m[k] = v`): the old value is moved
into the operation, so nothing is copied. A second reference
(`let copy = xs`) makes the next update copy once, which is what keeps `copy`
unchanged. The same holds for a field: in `set s = s with (items: push(list: s.items, item: x))`
the list is moved out of `s` and updated in place, as long as the right-hand side reads
`s.items` only once. And for an element of a list: `set ps[i].x = ps[i].x + 1` updates
the struct where it is. So a list of structs costs no more to update than a struct of
lists.

A `match` on a variable, or a `for` over one, costs nothing extra when the function
never assigns that variable (a parameter, a `let`, a binder); prefer those to a `var`
for values that are only read. A variant without fields (`Tree.Leaf`) is one shared
object, and `value_or(opt: lookup(...), default: d)`, `is_some(lookup(...))` and
`is_none(lookup(...))` read the map directly, so neither needs a workaround.

**`Map` or `HashMap`.** Both have the same operations (`insert`, `lookup`, `has`,
`keys`, `len`, `{}`), and `keys` is sorted for both. Use `HashMap` for counting and
lookup tables that are built up and then read; it is several times faster. Use `Map`
when you keep old versions around (`let before = m` and then insert), because a shared
`HashMap` is copied whole on the next insert, while a shared `Map` copies only one path.

**Removing the last list element.** `set xs = slice(of: xs, from: 0, to: len(xs) - 1)`
after checking `len(xs) > 0`. Written like this, in one `set` of the list to a slice of
itself from 0, it takes constant time: the list is shortened where it is. A stack is a
list used with this and `push`. A helper function that returns such a slice
(`set xs = pop(xs)`) takes constant time too: the beginning of a list shares the
list's storage when it is at least half of it.

**A loop with a flag:**

```
var more = true
while more do
  set items = push(list: items, item: parse_item(inout p))
  set more = accept(p: inout p, text: ",")
end while
```

This loop has no `decreases` measure, so it gets no termination proof. That's fine
when termination isn't required. When it is, loop over a quantity that shrinks, such
as the remaining input (`while pos < len(toks) ... decreases len(toks) - pos`).

**Text processing.** Trim, skip blanks and comments, split on a separator, and let
the library's contracts prove the slices (from `examples/config.vow`):

```
import "std/text.vow"

fn parse_line(line: String) -> Option<Entry> do
  let t = trim(line)
  if (len(t) == 0) or starts_with(s: t, p: "#") then
    return Option.None
  end if
  let eq = find_byte(s: t, c: '=', from: 0)
  if eq < 0 then
    return Option.None
  end if
  // find_byte's contract says t[eq] is '=', so both slices are in bounds.
  let key = trim(slice(of: t, from: 0, to: eq))
  ...
```

`for line in lines(text)` handles both `\n` and `\r\n` line endings.

**Text of a value.** `to_str(x)` is the text of an `Int`, a `Float`, a `Bool` or a
`String`: `print(name ++ ": " ++ to_str(count) ++ " " ++ to_str(ratio) ++ "\n")`.
(`int_to_str` and `float_to_str` remain; `float_to_fixed(x: x, digits: 2)` gives a
fixed number of decimals.) From `std/text.vow`: `pad_int(n: day, width: 2)` is `07`;
`pad_start(s: to_str(n), width: 8, fill: ' ')` sets a column flush right; and
`decimal(n: cents, places: 2)` writes an `Int` of cents as `42.50` (keep money as an
`Int` of the smallest unit, read with `parse_decimal`: a `Float` cannot hold `0.10`).

**Words on a line.** `fields(line)` gives the words between runs of white space. To
walk a line without making a list, alternate `skip_any` and `skip_to_any` with the
separators as a string; their contracts keep every index in bounds:

```
let a = skip_any(s: line, of: " \t", from: 0)      // the start of the first word
let b = skip_to_any(s: line, of: " \t", from: a)   // its end: a <= b <= len(line)
let word = slice(of: line, from: a, to: b)
let rest = trim_any(s: slice(of: line, from: b, to: len(line)), of: " \t")
```

`trim` removes spaces, tabs and line ends; `trim_any(s: s, of: " \t")` removes only
the bytes you name. A date alone is read with `time.parse_date("2026-11-28")`.

**Printing.** `print` is buffered: printing line by line costs no more than building
one string and printing it once, and uses less memory. What was printed is written
out when the program ends, when it waits for input, and before `eprint`.

**Files that may be missing.** In a function that returns `Result<_, String>`, read
with `let text = try fs.read(path)` (`import "std/fs.vow" as fs`): the error is a
message to show, such as `cannot read 'notes.txt': No such file or directory`. The
built-in `read_file` gives only `None`; `last_error()` says why, straight after.

**Errors without exceptions.** Return an `Option`, a struct with an `error: String`
field (empty means success), or record diagnostics in an `inout` state. The
self-hosted parser records the first error and jumps its cursor to end of file, so
every loop stops naturally.

**Effects.** Declare the smallest set you need: `uses console` for
`print`/`eprint` and reading input, `uses fs` for files and directories (`read_file`,
`write_file`, `list_dir`, `is_file`, ...), `uses proc` for `args`, `getenv`, `run`,
`run_attached` and `exit`, `uses time` for the clock (`now_ms`, `clock_ns`,
`sleep_ms`), `uses random` for `random_below` and `random_bytes`, and `uses net` for
TCP connections (`tcp_connect`, `tcp_listen`, `tcp_read`, ...). A pure function
needs no `uses` clause, and that is checkable by anyone reading its signature. Keep
the clock and the dice at the edge: read `now_ms()` or make a seed in `main`, and pass
the number to pure functions (`time.from_ms`, `random.seeded`), which can then be
tested and reasoned about.

**Reading from a connection.** `tcp_read(conn: c, max: n)` gives `Some` of at most `n`
bytes (often fewer than were sent: read in a loop), `Some("")` when the other side has
closed, and `None` for an error. A loop that reads a known number of bytes (from
`tests/run/net_loopback.vow`):

```
fn read_all(c: Conn, count: Int) -> String uses net do
  var out = ""
  while len(out) < count decreases count - len(out) do
    match tcp_read(conn: c, max: count - len(out))
    case Some(value: part) then
      if len(part) == 0 then
        return out
      end if
      set out = out ++ part
    case None then
      return out
    end match
  end while
  return out
end fn read_all
```

**Calling C.** When the standard library and the built-ins do not have what you need,
declare the C function with `extern fn` (from `tests/run/extern_fn.vow`; the spec's
"Extern functions" has the rest):

```
extern fn byte_sum(data: String, size: Int) -> Int
  requires (0 <= size) and (size <= len(data))
  ensures (0 <= result) and (result <= (255 * size))
  symbol "shim_bytes"
  header "extern_fn.h"
  source "extern_fn.c"
end fn byte_sum
```

- There is no body and no `do`: the clauses end at `end fn name`. `symbol` is the C
  name, `header` the file that declares it, `source` a C file of yours to compile with
  the program, `link "z"` a library (`-lz`).
- Only `Int`, `Float`, `Bool` and `String` cross (as `int64_t`, `double`, `int` and
  `const char *`); the result may also be `Option<String>` (C's `NULL` is `None`) or
  nothing. For anything else, write a few lines of C in a `source` file that takes and
  returns these.
- Write the contract as for any function. `requires` is proved by callers, so put
  there what C needs and cannot check (a length within the string, a number that fits
  the C type). `ensures` is assumed by callers and checked when C returns: state what
  your proofs need of the result, and only what is true.
- Declare the effects the C function has (`uses fs`, `uses net`, ...). Nothing checks
  them, and a function with no `uses` is believed to be pure.
- It cannot be called in a specification, and a package cannot declare one.

**A command-line tool without `proc`.** Keep every function pure except `main`, and
end on errors with `panic`, which needs no effect. `exit` and `args` need `proc`, so
a tool limited to `fs` and `console` uses fixed paths or reads its inputs from a file.
`make_dir` creates missing parents like `mkdir -p`; `list_dir` returns sorted names;
`real_path` gives the absolute path of a file that exists (two paths name one file
exactly when their real paths are equal).
From `examples/mkindex.vow`:

```
fn main() uses fs, console do
  match list_dir("examples")
  case None then
    panic("cannot list examples (run from the repository root)")
  case Some(value: names) then
    if not make_dir("build/index") then
      panic("cannot create build/index")
    end if
    ...
```

## 7. A working session

1. Write signatures first, with the contracts callers will rely on.
2. Write bodies. Use `for x in xs` and `for i in 0..len(xs)` where you can.
3. Run `vowc check`. Fix parse and type errors (usually rules 1, 3, 4, 5, 6).
4. For each proof failure: read the obligation and the counterexample, then add the
   missing invariant, `ensures` or guard.
5. Re-run. Unchanged functions are cached and skipped, so iteration is fast.
6. Write tests where proofs stop: `fn test_name()` functions, with `check` for what
   holds at runtime (bind calls with `let` first: `check` takes a specification) and
   `assert` for what the verifier proves. `vowc test file.vow` verifies the file, then
   runs each test in its own process and shows the output of any that fail.
7. Run `vowc fmt` on the file before handing it over. It changes only whitespace (it
   checks that the tokens and comments are unchanged), so it is always safe.

## 8. Larger examples

- `examples/bsearch.vow`: full functional specification (sorted input, found index
  holds the target, -1 means absent) and termination
- `examples/isort.vow`: insertion sort proved sorted and length-preserving
- `examples/escape.vow`: an HTML escaper proved never to emit `<` or `>`
- `examples/config.vow`: text processing with `std/text.vow`
- `examples/calc.vow`: recursive descent proved to terminate
- `examples/mkindex.vow`: a command-line tool with only `fs` and `console`
- `examples/report.vow`: a command-line tool on the standard library: options, a CSV
  file, dates, and records sorted by a key
- `tools/vowsite/`: a 545-line static site generator, written by another model from
  this guide alone (see its `REPORT.md`)
- `std/text.vow`, `std/list.vow`, `std/time.vow`: verified standard library modules
  (the sort, and the calendar's round trip, are proofs worth reading)
- `examples/cursor.vow`: refined struct fields with `inout`
- `examples/wordfreq.vow`: string scanning, maps and options
- `examples/shapes.vow`: enums, refinement aliases, exhaustive `match`
- `examples/results.vow`: errors with `Result` and `try`, and a generic helper
- `compiler/`: the self-hosted compiler, about 21,000 lines of verified Vow
