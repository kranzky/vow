# The Vow standard library

The standard library is twelve modules of verified Vow code, built into the compiler:
`import "std/text.vow"` works from any file, with nothing to install. Every function
is proved against its contract when your program is checked (once: the proofs are kept
in the proof store), and its contract is what your own proofs may rely on. The
tables below say what each contract tells you, which is often less than what the
function does: `sort_by` is proved to return a list of the same length, and that the
list is sorted is tested, not proved. Where a table gives only a meaning, rely on it
as you would on any tested library, and not in a proof.

| Module | What it is for | Import it |
|---|---|---|
| `std/text.vow` | searching, splitting, trimming and building strings | merged, or by name |
| `std/lines.vow` | the lines of a text, one at a time | merged, or by name |
| `std/list.vow` | sorting, searching and building lists | merged, or by name |
| `std/math.vow` | `min`, `max`, `abs`, `clamp`, `pow`, `gcd`, `isqrt` on `Int` | merged, or by name |
| `std/path.vow` | the parts of a file path | merged, or by name |
| `std/json.vow` | reading and writing JSON | `as json` |
| `std/csv.vow` | reading and writing comma-separated values | `as csv` |
| `std/flags.vow` | command-line options | `as flags` |
| `std/time.vow` | dates and times on the calendar | `as time` |
| `std/random.vow` | random numbers from a seed | `as random` |
| `std/sets.vow` | sets of `Int`s or `String`s | `as sets` |
| `std/fs.vow` | the file built-ins as `Result`s that say why they failed | `as fs` |

There are three ways to import a module (see the specification): `import "std/text.vow"`
merges every name into the file, `import "std/text.vow" (split, trim)` brings in just
those names, and `import "std/json.vow" as json` makes them `json.parse`, `json.Value`
and so on. No name is declared by two of the five modules meant for merging (text,
lines, list, math and path), so any of them can be merged together. The other seven use short,
general names (`parse`, `text`, `value`, `format`) and are meant to be imported `as`
a module.

What the system does (the clock, the file system, the network, random numbers no one
can predict) is not in these modules but in built-in functions that declare an effect:
`now_ms()` `uses time`, `random_below(n)` `uses random`, `tcp_connect(...)` `uses net`. The modules are pure: `std/time.vow`
turns the number `now_ms()` gives into a date, and `std/random.vow` makes numbers from
a seed. The built-ins are listed in the specification.

A contract below is written as it is in the source, or summarised; the source of each
module is in [`std/`](https://github.com/kranzky/vow/tree/main/std).

## std/text.vow

Strings are byte strings. The one-line functions (`is_digit`, `starts_at`,
`starts_with`, `ends_with`) are expression functions: the verifier sees through them,
so a caller that tests `starts_with(s: line, p: "# ")` learns the bounds and the bytes.

| Function | What its contract tells you |
|---|---|
| `is_digit(c)`, `is_alpha(c)`, `is_alnum(c)`, `is_space(c)` | transparent; `is_alpha` and `is_alnum` include `_` |
| `starts_at(s: s, at: i, p: p)`, `starts_with(s: s, p: p)`, `ends_with(s: s, p: p)` | transparent: when true, the bounds and every byte of the match are known |
| `find(s: s, p: p, from: i) -> Int` | `-1`, or an index `>= from` where `p` occurs; `-1` means no occurrence at or after `from` |
| `find_byte(s: s, c: c, from: i)`, `find_last_byte(s: s, c: c)` | `-1` or an in-bounds index holding `c`; `-1` means absent |
| `contains(s: s, p: p) -> Bool` | true implies an occurrence exists; false means `p` occurs at no index |
| `split(s: s, sep: c) -> List<String>` | at least one piece; no piece contains `sep` |
| `lines(s) -> List<String>` | handles `\n` and `\r\n`; no line contains `\n`. For a long text, `next_line` of `std/lines.vow` gives the same lines without the list |
| `trim(s)`, `trim_start(s)`, `trim_end(s)` | no longer than `s`; no surrounding space |
| `has_byte(s: set, c: c) -> Bool` | transparent: whether the byte `c` occurs in `set` |
| `find_any(s: s, of: set, from: i) -> Int` | `-1`, or an index `>= from` whose byte is one of `set`; `-1` means none at or after `from` |
| `skip_any(s: s, of: set, from: i) -> Int` | the end of the run of bytes of `set` that starts at `i`: between `i` and `len(s)`, every byte before it is one of `set`, and the byte at it (if there is one) is not |
| `skip_to_any(s: s, of: set, from: i) -> Int` | the first index at or after `i` whose byte is one of `set`, or `len(s)`: no byte before it is one of `set` |
| `trim_any(s: s, of: set)`, `trim_start_any(s: s, of: set)`, `trim_end_any(s: s, of: set)` | no longer than `s`; no byte of `set` at the ends |
| `split_any(s: s, of: set) -> List<String>` | the pieces between bytes of `set` (`"a,b;;c"` with `",;"` gives four); at least one piece; no piece contains a byte of `set` |
| `fields(s) -> List<String>` | the words between runs of spaces, tabs and line ends; no word is empty or contains one |
| `fields_any(s: s, of: set) -> List<String>` | the words between runs of bytes of `set`; no word is empty or contains one |
| `replace(s: s, old: o, new: n)` | the same length when `o` and `n` have the same length; the same bytes when `o` does not occur |
| `repeat(s: s, n: k)` | length `k * len(s)` for `k >= 0`; empty for `k <= 0` |
| `pad_start(s: s, width: w, fill: ' ')`, `pad_end(s: s, width: w, fill: ' ')` | `s` with the byte `fill` before (after) it to make `w` bytes: length `w`, or `len(s)` if that is more |
| `to_lower(s)`, `to_upper(s)` | same length; no upper (lower) case letters |
| `compare(a: x, b: y) -> Int` | byte-wise order: -1, 0 or 1 (the same order as `<` on strings); 0 for equal strings, and 0 means the same length and bytes |
| `pad_int(n: n, width: w) -> String` | `n` with zeros before its digits to make at least `w` of them: `07`, `-007`, `1234` |
| `decimal(n: n, places: p) -> String` | a whole number of small units written in the large one: `decimal(n: 4250, places: 2)` is `42.50`, and `-7` gives `-0.07`. At least `p + 1` bytes. Exact for every `Int` |
| `parse_decimal(s: s, places: p) -> Option<Int>` | reads what `decimal` writes (an optional `-`, digits, and optionally a point and one to `p` digits) into the small unit: `"42.5"` at two places is `Some(4250)`. `None` for anything else, and for more than 18 digits in all |

The verifier cannot conclude that two strings are equal from their bytes, so a contract
about "the same text" is stated as the same length and the same byte at each index.

A set of bytes is written as a string: `" \t"` is "a space or a tab". Because
`has_byte` is transparent and the set is a literal, what the `_any` functions promise
is known byte by byte:

```
let from = skip_any(s: line, of: " \t", from: 0)       // past the indentation
let to = skip_to_any(s: line, of: " \t", from: from)   // the end of the first word
if from < len(line) then
  assert (line[from] != ' ') and (line[from] != '\t')  // proved
end if
let word = slice(of: line, from: from, to: to)         // in bounds: from <= to <= len(line)
```

Money and other exact amounts are `Int`s of the smallest unit (cents), read with
`parse_decimal` and written with `decimal`; a `Float` cannot hold `0.10` exactly.

## std/lines.vow

`import "std/lines.vow"`. `lines` of `std/text.vow` makes a list of every line, which
for a long text is as much memory again as the text. `next_line` gives one line, and
where the line after it starts:

```
var at = 0
while at < len(text) invariant (0 <= at) and (at <= len(text)) do
  let (line, next) = next_line(s: text, from: at)
  set at = next
  ...                       // `continue` is safe here: `at` has moved on
end while
```

| Function | What its contract tells you |
|---|---|
| `next_line(s: s, from: i) -> (line: String, next: Int)` | requires `0 <= i <= len(s)`. `line` is the line that starts at `i`, without its `\n` or `\r\n`, and has no `\n` in it; `i <= next <= len(s)`, and `i < next` while `i < len(s)`, so the loop above ends and its invariant holds; `len(line) <= next - i` |

The lines are those of `lines(s)`: a final line ending does not start another line, so
the loop runs once for `"a\n"` and not at all for `""`. With `decreases len(text) - at`
the loop is proved to end.

## std/list.vow

The functions are generic. One that compares elements asks for the bound it needs:
`Eq` (a type with no `Float` in it) to test equality, `Ord` (`Int`, `String`) to
order. A refinement of the element type passes through them, as through any generic
function: `sort` of a `List<Nat>` is a `List<Nat>`.

| Function | What its contract tells you |
|---|---|
| `reversed(xs) -> List<T>` | the same length |
| `filled(item: x, count: n) -> List<T>` | length `n` for `n >= 0`; empty for `n <= 0` |
| `range(from: a, to: b) -> List<Int>` | `a, a + 1, ..., b - 1`: length `b - a` (empty when `b <= a`), and `result[i] == a + i` |
| `includes(xs: xs, x: x) -> Bool` (`T: Eq`) | transparent: `exists i in 0..len(xs): xs[i] == x` |
| `index_of(xs: xs, x: x) -> Int` (`T: Eq`) | the first index holding `x`, with no `x` before it; `-1` means absent |
| `count_of(xs: xs, x: x) -> Int` (`T: Eq`) | from 0 to `len(xs)`; 0 means absent |
| `min_of(xs)`, `max_of(xs)` (`T: Ord`) | requires a non-empty list; an element of it that none is below (above) |
| `sum(xs: List<Int>) -> Int` | |
| `is_sorted(xs) -> Bool` (`T: Ord`) | transparent: no element is above a later one |
| `sort(xs) -> List<T>` (`T: Ord`) | the same length, and `is_sorted(result)` |
| `merge(a: a, b: b) -> List<T>` (`T: Ord`) | requires both sorted; the sum of the lengths, and sorted |
| `sort_order(keys) -> List<Int>` (`K: Ord`) | the indexes of `keys` in the order that sorts them: the same length, every one an index of `keys`, and the keys they name ascending (`is_order_of(order: result, keys: keys)`) |
| `sort_by(xs: xs, keys: ks) -> List<T>` (`K: Ord`) | requires `len(ks) == len(xs)`; the same length |
| `binary_search(xs: xs, x: x) -> Int` (`T: Ord`) | requires `is_sorted(xs)`; an index holding `x`, or `-1`, which means absent |

`sort` is a merge sort, and so are `sort_order` and `sort_by`, which are stable:
elements with equal keys keep their order. There are no function values in Vow, so a
list of records is sorted by a list of keys, one for each record:

```
var ages: List<Int> = []
for i in 0..len(people) invariant len(ages) == i do
  set ages = push(list: ages, item: people[i].age)
end for
let by_age = sort_by(xs: people, keys: ages)
```

Sort by two keys with two calls, the less important key first. For descending order,
reverse the result.

## std/math.vow

Every function here is a specification function, so it may be used in a contract or an
invariant as well as in code. `Int` arithmetic traps on overflow at runtime, as
everywhere; the contracts speak of the integers of mathematics.

| Function | What its contract tells you |
|---|---|
| `min(a: a, b: b)`, `max(a: a, b: b)` | one of the two, and no larger (smaller) than either |
| `abs(n)` | `>= 0`, and `n` or `-n` |
| `sign(n)` | -1, 0 or 1, as `n` is below, at or above zero |
| `clamp(x: x, lo: lo, hi: hi)` | requires `lo <= hi`; between them, and `x` itself when `x` is |
| `pow(base: b, exp: e)` | requires `e >= 0`; 1 when `e == 0`, `>= 0` for `b >= 0`, `>= 1` for `b >= 1` |
| `gcd(a: a, b: b)` | `>= 0`, and 0 only when both are 0 |
| `isqrt(n)` | requires `n >= 0`; the `r >= 0` with `r * r <= n < (r + 1) * (r + 1)` |

For floats there are built-ins: `sqrt`, `floor`, `ceil`, `round`, `abs_float`, `exp`,
`ln`, `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `atan2` and `pow_float`.

## std/path.vow

A path is text with its parts separated by `/`. Nothing here reads the file system;
the built-ins that do (`is_file`, `is_dir`, `list_dir`, `real_path`, ...) declare
`uses fs`.

| Function | Meaning, and what its contract tells you |
|---|---|
| `is_absolute(path) -> Bool` | transparent: starts with `/` |
| `join_path(dir: d, name: n)` | `"a"` and `"b.txt"` give `"a/b.txt"`; an absolute `n` is the result by itself |
| `base_name(path)` | the last part: `"a/b/c.txt"` gives `"c.txt"`, `"a/b/"` gives `"b"`, `"/"` gives `"/"`. No longer than the path, and unless it is one byte long it has no `/` in it |
| `dir_name(path)` | the rest: `"a/b/c.txt"` gives `"a/b"`, `"/a"` gives `"/"`, `"c.txt"` gives `"."`. Never empty |
| `extension(path)` | of the last part, with its dot: `"a/b.tar.gz"` gives `".gz"`, `".profile"` and `"b"` give `""`. Empty or starting with the only `.` in it |
| `stem(path)` | the last part without its extension: `"a/b.tar.gz"` gives `"b.tar"` |
| `parts(path) -> List<String>` | `"/a//b/./c"` gives `["a", "b", ".", "c"]`: no part is empty or has a `/` in it |
| `normalize(path)` | without `.` parts, repeated or final slashes, and with each `..` taking away the part before it: `"a/./b/../c"` gives `"a/c"`. Never empty (`""` gives `"."`) |

`normalize` goes by the text alone. Where a part is a symbolic link, the file system
may take `a/b/..` somewhere other than `a`: the built-in `real_path` gives the path
the system would follow.

## std/json.vow

`import "std/json.vow" as json`. A value is a `json.Value`: `Null`, `Bool(value)`,
`Int(value)`, `Float(value)` (a number that is not an `Int`), `String(value)`,
`Array(items)` or `Object(keys, values)`; build one as `json.Value.Int(value: 3)`.

| Function | Meaning |
|---|---|
| `json.parse(s) -> Result<json.Value, String>` | accepts exactly JSON, nested at most 1000 deep (`json.max_depth()`); the error gives the byte offset. A number too large for a `Float` is an error, and a `\u` surrogate without its pair becomes U+FFFD |
| `json.text(j) -> String` | compact JSON |
| `json.quote(s) -> String` | a JSON string literal |
| `json.get(j: j, key: k) -> Option<json.Value>` | a member of an object |
| `json.get_string(j: j, key: k)`, `json.get_int(j: j, key: k)` | a member that is a string (an integer), or `None` |
| `json.string(j)`, `json.int(j)`, `json.float(j)` | the value if it is of that type (`json.float` also takes an `Int`), or `None` |

## std/csv.vow

`import "std/csv.vow" as csv`. Fields are separated by a byte you name (`','`, or
`'\t'` for tab-separated values) and records by `\n` or `\r\n`, as RFC 4180 has it: a
field in double quotes may hold separators, line endings and, written twice, quotes.

| Declaration | Meaning |
|---|---|
| `type csv.Row = List<String> where len(it) > 0` | a record: one field or more, so `row[0]` is always in bounds |
| `type csv.Separator` | a byte that is not a quote or a line ending |
| `csv.parse(s: s, sep: ',') -> Result<List<csv.Row>, String>` | the records. A line ending at the very end does not start another record, an empty line is a record of one empty field, and `""` has none. The error (a quoted field that is not closed, or text straight after one) gives the byte offset |
| `csv.text(rows: rows, sep: ',') -> String` | the records as lines, each ending in `\n`; `parse` reads back the same records |
| `csv.row_text(row: fields, sep: ',')` | one record, without a line ending |
| `csv.field_text(field: f, sep: ',')` | one field: in quotes if it holds the separator, a quote or a line ending |

## std/flags.vow

`import "std/flags.vow" as flags`. An option is written `--name` or `-name` (the two
mean the same). One that takes a value is followed by it, as the next argument
(`--output out.txt`) or after an `=` (`--output=out.txt`). Options and other arguments
may come in any order; `--` ends the options, and a lone `-` is an argument.

```
fn main() uses console, proc do
  match flags.parse(argv: args(), valued: ["output", "o"], switches: ["verbose", "v"])
  case Ok(value: p) then
    let out = value_or(opt: flags.value(p: p, name: "output"), default: "out.txt")
    if flags.given(p: p, name: "verbose") then
      print("writing " ++ out ++ "\n")
    end if
    for file in p.rest do
      print(file ++ "\n")
    end for
  case Err(error: e) then
    eprint(e ++ "\n")
    exit(2)
  end match
end fn main
```

| Declaration | Meaning |
|---|---|
| `flags.parse(argv: a, valued: v, switches: s) -> Result<flags.Parsed, String>` | `v` names the options that take a value and `s` those that do not. The error is `unknown option --x`, `option --output needs a value` or `option --verbose takes no value` |
| `struct flags.Parsed` | `names` (the options given, in order, without dashes), `values` (the value of each, `""` for a switch; `len(values) == len(names)`) and `rest` (the other arguments, in order) |
| `flags.given(p: p, name: n) -> Bool` | whether the option was given |
| `flags.value(p: p, name: n) -> Option<String>` | its value, the last if it was given several times |
| `flags.values(p: p, name: n) -> List<String>` | every value it was given, in order |
| `flags.int_value(p: p, name: n, default: d) -> Result<Int, String>` | its value as a number, `d` if it was not given, and an error if the value is not an integer |

A short and a long form of one option are two names: list both, and ask for both
(`flags.given(p: p, name: "v") or flags.given(p: p, name: "verbose")`).

## std/time.vow

`import "std/time.vow" as time`. An instant is an `Int`: milliseconds since 1970-01-01
00:00:00 UTC, which is what the built-in `now_ms()` gives. A `time.DateTime` is an
instant on the (proleptic Gregorian) calendar.

```
let now = now_ms()                                      // uses time
print(time.format(now) ++ "\n")                         // 2026-11-28T09:30:05Z
let here = time.from_ms(now + local_offset_ms(now))     // the local date and time
let due = time.parse("2026-12-24T18:00:00+08:00")       // Option<Int>
let tomorrow = now + 86400000
```

| Declaration | Meaning, and what its contract tells you |
|---|---|
| `struct time.DateTime` | `year`, `month` (1 to 12), `day` (1 to 31), `hour` (0 to 23), `minute` and `second` (0 to 59), `ms` (0 to 999): the ranges are field refinements, so `names[t.month - 1]` on a list of twelve is in bounds |
| `time.from_ms(ms) -> time.DateTime` | the date and time of an instant, in UTC; `time.to_ms(result) == ms` |
| `time.to_ms(t) -> Int` | the instant a `DateTime` names, as UTC. A specification function |
| `time.weekday(ms) -> Int` | 1 for Monday to 7 for Sunday, in UTC |
| `time.is_leap_year(year) -> Bool` | transparent |
| `time.days_in_month(year: y, month: m) -> Int` | 28 to 31 |
| `time.is_date(year: y, month: m, day: d) -> Bool` | whether the calendar has that date; true implies `1 <= m <= 12` and `1 <= d <= 31` |
| `time.days_from_date(year: y, month: m, day: d) -> Int` | days from 1970-01-01 (negative before it); a day past the end of the month counts into the next |
| `time.format(ms) -> String` | ISO 8601 and RFC 3339, in UTC: `2026-11-28T09:30:05Z`, with `.250` before the `Z` when the instant is not a whole second |
| `time.date_text(t)`, `time.clock_text(t)` | `2026-11-28` and `09:30:05` |
| `time.parse(s) -> Option<Int>` | reads what `format` writes and its common variations: a date alone, a space for the `T`, no seconds, a fraction of a second, a zone (`Z`, `+08:00`, `-05:30`; none means UTC). `None` for anything else, a date the calendar does not have, or a time the clock does not show |
| `time.parse_date(s) -> Option<Int>` | a date alone, exactly the ten bytes of `2026-11-28`: the first instant of that day in UTC. `None` for anything longer or shorter, and for a date the calendar does not have |

That `from_ms` and `to_ms` undo each other is proved, for every instant an `Int` can
hold, and not only tested. For local time, add the zone's offset before `from_ms`: the
built-in `local_offset_ms(at)` gives it for the instant `at`, daylight saving included.

## std/random.vow

`import "std/random.vow" as random`. The numbers follow from the seed: the same seed
gives the same numbers in every run and on every machine, which is what a test, a
simulation or a game that can be replayed needs. The functions are pure; the generator
is a value, passed `inout`.

```
var rng = random.seeded(42)
let die = random.below(r: inout rng, n: 6) + 1
let deck = random.shuffled(r: inout rng, xs: cards)
```

| Declaration | Meaning, and what its contract tells you |
|---|---|
| `random.seeded(seed) -> random.Rng` | a generator for the seed; any `Int` is one |
| `random.below(r: inout rng, n: n) -> Int` | requires `n > 0`; `0 <= result < n`, each as likely as the others, so `xs[random.below(r: inout rng, n: len(xs))]` is in bounds for a non-empty list |
| `random.next(inout rng) -> Int` | from 0 to 2147483561 |
| `random.float(inout rng) -> Float` | from 0.0 up to but not including 1.0 |
| `random.shuffled(r: inout rng, xs: xs) -> List<T>` | the elements in a random order; the same length |

For numbers that no one can predict (a key, a token, a draw that must be fair to
someone who has read the program) use the built-ins `random_below(n)` and
`random_bytes(n)`, which declare `uses random` and ask the operating system.
`random.seeded(random_below(1000000000))` starts a generator that differs from run to
run.

## std/sets.vow

`import "std/sets.vow" as sets`. A `sets.Set<K>` holds `Int`s or `String`s, each once.
It is a value, like a list or a map: assigning it or passing it shares it, and changing
one variable's set never changes another's.

```
var seen: sets.Set<String> = sets.empty()
sets.add(s: inout seen, item: word)
if sets.contains(s: seen, item: "the") then ... end if
for w in sets.members(seen) do ... end for
```

| Declaration | Meaning, and what its contract tells you |
|---|---|
| `sets.empty() -> sets.Set<K>` | the set with no members (its type comes from where it is used: annotate the variable); `sets.size(result) == 0` |
| `sets.of(xs) -> sets.Set<K>` | the set of a list's elements |
| `sets.add(s: inout s, item: x)`, `sets.discard(s: inout s, item: x)` | puts `x` in, takes it out; in place when nothing else shares the set |
| `sets.contains(s: s, item: x) -> Bool` | |
| `sets.size(s) -> Int` | how many members |
| `sets.members(s) -> List<K>` | in ascending order; `len(result) == sets.size(s)` |
| `sets.union(a: a, b: b)`, `sets.intersection(a: a, b: b)`, `sets.difference(a: a, b: b)` | the members of either, of both, and of `a` but not `b` |

As with maps, the verifier knows a set's size but not its members: that `x` is a member
after `sets.add` is true and not provable. Where a proof needs membership, keep a list
(`includes` in `std/list.vow` is transparent) or state the fact with `check`.

## std/fs.vow

`import "std/fs.vow" as fs`. The file built-ins say only that they failed (`read_file`
gives `None`). These give a `Result` whose error is a message fit to show to a person,
made with the built-in `last_error()`: `cannot read 'notes.txt': No such file or
directory`. In a function that returns a `Result<_, String>`, `try` passes it on:

```
fn copy(from: String, to: String) -> Result<Unit, String> uses fs do
  let text = try fs.read(from)
  try fs.write(path: to, contents: text)
  return Result.Ok
end fn copy
```

| Function | Meaning |
|---|---|
| `fs.read(path) -> Result<String, String>` | the whole file |
| `fs.write(path: p, contents: c)`, `fs.append(path: p, contents: c)` | `Result<Unit, String>`; make or replace the file, or add to its end |
| `fs.list(path) -> Result<List<String>, String>` | the names in a directory, sorted |
| `fs.create_dir(path)` | makes the directory and those above it that are missing |
| `fs.delete(path)`, `fs.delete_dir(path)` | removes a file, or a directory that has nothing in it |
| `fs.move(from: a, to: b)` | renames or moves a file or directory |
| `fs.size(path) -> Result<Int, String>` | a file's size in bytes |

Every function here declares `uses fs`.
