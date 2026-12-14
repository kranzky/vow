# Vow Language Specification (1.0)

Vow is designed for a machine author. Its guiding rule is that what a function may be
relied on for is in its signature: effects are declared, contracts are proved by an
SMT solver, and nothing depends on counting or on context far away.

This is the language of Vow 1.0, which is frozen: [Stability](#stability), at the end,
says what every 1.x release keeps and what may change. What a proof does and does not
tell you is in [What a proof covers](#what-a-proof-covers).

## Design rules

1. **No counting.** No significant whitespace, no operator precedence, every block has a
   labelled end (`end fn parse`, `end if`), so a missing delimiter fails locally.
2. **Names over positions.** Calls use named arguments (`f(x: 1, y: 2)`). A function with
   exactly one parameter may be called positionally: `len(xs)`.
3. **One way to say it.** No overloading, no implicit conversions, no shadowing, no
   global mutable state, no exceptions, no null.
4. **Contracts are proved, not hoped.** Refinement types, `requires`, `ensures`, `assert`
   and loop `invariant`s are discharged by Z3 at compile time. Index bounds, division by
   zero and refinement subtyping are proof obligations. `check` is the one explicit
   runtime-checked escape hatch.
5. **Effects are part of the signature.** A function is pure unless it declares an
   effect: `uses console`, `fs`, `proc`, `time`, `random` or `net`. Callers must
   declare a superset.
6. **Content-addressed verification.** Each function's verification result is cached
   under a hash of the queries its proof sends to Z3.

## Lexical structure

- Comments: `//` to end of line.
- Identifiers: `[A-Za-z_][A-Za-z0-9_]*`. Types, structs, enums and variants are
  capitalised by convention; this is not enforced.
- Integers: decimal digits, `_` allowed as separator. No negative literals (use unary
  `-`); the digits `9223372036854775808`, one more than the largest `Int`, are a
  literal only straight after a unary `-`, which makes the smallest `Int`. Other bases
  are not literals: `0x1F` is `malformed number '0x1F'`.
- Floats: digits, `.`, digits, then optionally `e`, a sign and digits: `1.5`, `0.0`,
  `2.5e-3`. Both sides of the `.` need a digit (`1.` and `.5` are not literals), so
  `0..n` is still a range; `1e5` is a malformed number (`1.0e5`). The value must be one
  a `Float` can hold: at most 1.7976931348623157e308, and not so small that it would
  be `0.0` without being zero (below about 2.47e-324).
- Strings: `"..."` with escapes `\n \t \r \\ \" \0`.
- Characters: `'a'`, `'\n'`, `'\''` are `Int` literals holding one byte. A control
  character is written as an escape or as its number, not as it is.
- A source file is bytes: outside strings, character literals and comments it is
  ASCII. A UTF-8 byte order mark at its start is skipped. A line ends with a line
  feed, or with a carriage return and a line feed.
- Holes: `?name`.
- Newlines are insignificant everywhere.

Keywords:
`fn end struct enum type let var set return if then elif else while for in do match case
invariant requires ensures uses assert check break continue and or not implies true false
with import it result where inout forall exists decreases try`

`as`, `private` and `extern` are not keywords: they have their meaning only in an import
and before a declaration, and remain ordinary names elsewhere. So do `symbol`, `header`,
`link` and `source`, which begin the clauses of an extern function.

A keyword may be used as a **label**: a struct or variant field name, a named-argument
label, a field access (`d.type`), a `with` field or a pattern field. Keywords may not
name variables, parameters or binders.

## Program structure

A program is a sequence of declarations, which may appear in any order. Import paths
are resolved relative to the importing file, and each file is loaded once, however it
is reached: two paths to one file (through a symbolic link, or one absolute and one
relative) are the same file. An import names a file as it is named on disk: one that
differs in case is an error, also where file names ignore case. Paths
beginning with `std/` name standard library modules built into the compiler, such as
`std/text.vow` (they are described in STDLIB.md). There are three forms of import:

- `import "util.vow"` merges util.vow into the importing file's namespace. The main
  file and every file reached from it by merging imports share one global namespace,
  in which every public name must be unique.
- `import "geo.vow" as geo` makes geo.vow a module: its public declarations are named
  `geo.name`. Functions are called as `geo.dist(...)`, structs constructed as
  `geo.Point(x: 1, y: 2)`, variants as `geo.Shape.Box(...)` and `geo.Shape.Empty`, and
  types written `geo.Point` and `List<geo.Point>`. Patterns use the bare variant name,
  as always. Only geo.vow's own declarations are reachable this way, not those of the
  files it imports. A module name may not also name a variable, parameter or field,
  and two imports in a file may not use the same one.
- `import "std/text.vow" (split, trim)` brings just those public declarations of the
  file into the importing file's namespace, unqualified. A file's own declaration of
  the same name is an error.

A declaration marked `private` (`private fn`, `private struct`, `private enum`,
`private type`) is visible only in its own file, however the file is imported; two
files may each have a private declaration of the same name. Every other declaration
is public, and a public declaration may not name a private type in its signature,
fields or variants, since a file that imports it could not name that type.
Diagnostics name a module's declarations as the file they are reported in names them:
`j.Value` in a file that imports std/json.vow `as j`, `Value` in one that merges or
selects it (and in json.vow itself). A declaration the file cannot name keeps the name
of its own file (`json.Value`).

```
import "util.vow"
import "std/json.vow" as json

type Nat = Int where it >= 0

struct Point
  x: Int,
  y: Int where it >= x,      // field refinements may mention sibling fields
end struct Point

enum Shape
  Circle(radius: Nat),
  Rect(w: Nat, h: Nat),
  Empty,
end enum Shape

fn area(s: Shape) -> Nat do
  match s
  case Circle(radius: r) then
    return 3 * (r * r)
  case Rect(w: w, h: h) then
    return w * h
  case Empty then
    return 0
  end match
end fn area
```

Every program has `fn main()` that takes no parameters and returns `Unit`. An enum has
at least one variant, and no two variants of an enum, nor two fields of a struct or
variant, share a name. A struct or a variant has at most 65,534 fields. Functions and
types are named apart: a function may not have the name of a struct, enum or alias,
since a call such as `Point(x: 1, y: 2)` must mean one thing.

### Packages

A package is a git repository of Vow files. A project lists the packages it uses in a
file named `vow.pkg`, one per line: a name, a git URL, and the commit to use, in full
(40 hex digits). Blank lines and lines starting with `#` are ignored.

```
# name  git URL                               commit
shapes  https://github.com/someone/vow-shapes  0123456789abcdef0123456789abcdef01234567
```

The URL is anything `git clone` accepts that does not start with `-`. A relative path
(`../shapes`) names a repository relative to the directory of the `vow.pkg` it is
written in, and is allowed only in a project's own `vow.pkg`: a package that others
fetch must give a URL.

A file imports a package's files as `"@name/path.vow"`, usually as a module:
`import "@shapes/shapes.vow" as shapes`. The `vow.pkg` that applies to a file is the
nearest one in the file's directory or a directory above it. The path names a file
inside the package: it has no `..` part. A file in a fetched package likewise imports
only that package's files, the standard library and other packages; a relative import
that ends outside the package is an error.

- `vowc add <name> <git URL> [ref]` pins the package to the commit that `ref` (a
  branch, a tag, a commit, or `HEAD` when omitted) names now, in the nearest `vow.pkg`
  (creating `./vow.pkg` if there is none), and fetches it. A short name is the branch
  or the tag of exactly that name: `main` is never `feature/main`. A name that is both
  a branch and a tag with different commits is refused; write `refs/heads/<name>` or
  `refs/tags/<name>`. The package is fetched before `vow.pkg` is written, so a pin
  that cannot be fetched changes nothing. A relative path is relative to the working
  directory; if `vow.pkg` is in another directory, the absolute path is written.
- `vowc fetch` fetches every package listed in the nearest `vow.pkg`, and the packages
  those list in their own `vow.pkg`, into `.vow/pkg/` beside it. Each package is
  stored by URL and commit, so two versions of a package can be used side by side.
  A file in a package resolves `"@name"` through its package's own `vow.pkg`.

Fetching runs nothing but `git`. A package's code is checked and verified with the
program that uses it, like any other file: nothing is trusted because it was
published. Commit `vow.pkg`; `.vow/` can be fetched again.
A package is Vow code only: a file of a package that declares an extern function is an
error, so no C comes with a package, and what its functions may do is what their
`uses` clauses say.

## Types

| Type | Meaning |
|---|---|
| `Int` | 64-bit signed integer; overflow traps at runtime (`checked_add`, `checked_sub` and `checked_mul` give `None` instead) |
| `Float` | 64-bit IEEE double; arithmetic never traps (dividing by zero gives an infinity or NaN) |
| `Bool` | `true` / `false` |
| `String` | immutable byte string |
| `Unit` | the empty value; the return type of functions without `->` |
| `List<T>` | immutable list |
| `Map<K, V>` | immutable ordered map (a balanced tree); `K` is `Int` or `String` |
| `HashMap<K, V>` | the same values as `Map`, stored in a hash table; `K` is `Int` or `String` |
| `Option<T>` | built-in enum: `Some(value: T)` and `None` |
| `(a: T, b: U)` | a record: a struct that needs no declaration (see Records) |
| `Result<T, E>` | predeclared generic enum: `Ok(value: T)` and `Err(error: E)` (see Generics) |
| `Output` | built-in struct: `code: Int, out: String` (result of `run`) |
| `Conn`, `Listener` | built-in structs, each `id: Int`: a network connection and a listening socket (results of `tcp_connect`, `tcp_accept` and `tcp_listen`) |
| `T where P` | refinement: values of `T` satisfying predicate `P` over `it` |
| user `struct` / `enum` | nominal; enums may be recursive; may be generic |

All values are immutable. Local `var` bindings may be reassigned with `set`, and a
function may take `inout` parameters, which gives mutable-value semantics without
aliasing:

```
fn emit(g: inout Gen, line: String) do
  set g = g with (lines: push(list: g.lines, item: line))
end fn emit

emit(g: inout gen, line: "x")      // 'inout' is written at the call site too
```

An `inout` argument must be a `var` (or an `inout` parameter of the caller). The same
var may not be passed `inout` twice in one call, and no other argument of that call may
modify it (for example by passing it `inout` to a nested call). Semantically the callee receives the
value and the caller's var receives the callee's final value when the call returns.
In `ensures`, an `inout` parameter names its final value; in `requires`, its initial
value. In `ensures` and in loop invariants, `old(x)` names the value the `inout`
parameter `x` had when the function was entered:

```
fn push_all(out: inout List<Int>, xs: List<Int>)
  ensures len(out) == (len(old(out)) + len(xs))
  ensures forall i in 0..len(old(out)): out[i] == old(out)[i]
do
  ...
end fn push_all
```

`old` takes only the name of an `inout` parameter, and is reserved: no function may be
called `old`. The parameter's refinement must hold whenever it is assigned and is assumed by
the caller afterwards.

Refinements may appear on parameter types, return types, `let`/`var` annotations, struct
and variant fields, and type aliases. A parameter refinement may refer to earlier
parameters. A field refinement may refer to sibling fields. The refinement of a `var` or
an `inout` parameter may name only variables that cannot change (`let`s and parameters
that are not `inout`): it is checked when its own variable is assigned, and assumed
again where that variable may have changed, so a change to another variable must not be
able to falsify it. State such a fact as a loop invariant, a `check` or a
postcondition.

A type argument of `List`, `Option` or a generic struct or enum may be refined, through
an alias or inline: `List<Nat>`, `Option<Int where it >= 0>`, `Result<Cents, String>`,
`List<List<Nat>>`. It refines the values inside: every element of the list, the value
in the option when there is one, and each field of the struct or variant whose declared
type is that type parameter (a field `items: List<T>` of a `Stack<Nat>` is a
`List<Nat>`). Such a type is the same type as its unrefined form for type checking, and
like any refinement it is checked wherever a value is stored in a position that
declares it (a `let`, `var` or `set`, an argument, a return, a field) and assumed where
the value is read: an index, a `for` loop's variable, a `case` binding, a field. A
refinement inside a type argument may name only `it`, and ends at a `>`, which closes
the type arguments: a comparison with `>` in it needs parentheses
(`List<Int where (it > 0)>`). `Map` and `HashMap` arguments may not be refined, since no
specification can say something of every value in a map, and neither may those of a
generic type that contains itself (`Tree<Nat>`, for an `enum Tree<T>` whose nodes hold
`Tree<T>`s), since that would say something of every node.

## Declarations

```
fn name(p1: T1, p2: T2) -> R
  uses console, fs             // optional effect list
  requires <bool expr>         // zero or more
  ensures <bool expr>          // zero or more; may mention `result`
  decreases <expr>, ...        // optional termination measure for recursion
do
  <statements>
end fn name
```

The return type may be refined: `-> Int where it >= 0`. Inside `ensures`, `result`
names the return value.

A function that is pure (no `uses`), returns a value, has no `inout` parameters, is not
recursive, and whose whole body is `return e` where `e` is a specification expression is
an **expression function**. Expression functions may be called in specifications, where
they are inlined, and their calls are transparent to the verifier everywhere:

```
fn is_sorted(xs: List<Int>) -> Bool do
  return forall i in 0..len(xs): forall j in i..len(xs): xs[i] <= xs[j]
end fn is_sorted

fn search(xs: List<Int>, target: Int) -> Int requires is_sorted(xs) ...
```

More generally, a pure function returning a value, with no `inout` parameters, whose
body uses only `let`, `if`/`elif`/`else`, `match`, `assert` and
`return` over specification expressions (and calls only such functions) is a
**specification function**, and may be called in specifications. A recursive one
(alone or with others) needs a `decreases` measure:

```
fn size(t: Tree) -> Int
  ensures result >= 0
  decreases t
do
  match t
  case Leaf then
    return 0
  case Node(left: l, value: v, right: r) then
    return (size(l) + 1) + size(r)
  end match
end fn size

fn in_order(t: Tree, out: inout List<Int>)
  ensures len(out) == (len(old(out)) + size(t))
```

A non-recursive specification function's body is translated into a term. A recursive
one is a function of the logic defined by its body, under its preconditions, along with
its postconditions; each use is unfolded at most twice, so a claim that needs deeper
unfolding needs intermediate `assert`s. A postcondition that calls the function itself
(`ensures result <= fib(n + 1)`) is likewise known of a use and of the calls it names,
two deep and no further. These definitions are left out of the proofs of
the function's own recursive group: they are consistent only because the function
terminates, which those proofs establish. A specification function is transparent to the
verifier only when a specification uses it; elsewhere its calls are known by their
contracts alone, like any other function's.

`struct` and `enum` are shown above. Fields and variants are comma-separated, with an
optional trailing comma. `type Name = T` declares an alias.

## Generics

Functions, structs and enums may have type parameters:

```
struct Pair<A, B>
  first: A,
  second: B,
end struct Pair

enum Tree<T>
  Leaf,
  Node(left: Tree<T>, value: T, right: Tree<T>),
end enum Tree

fn reversed<T>(xs: List<T>) -> List<T>
  ensures len(result) == len(xs)
do
  ...
end fn reversed
```

- A generic type is written with its arguments: `Pair<Int, String>`, `Tree<T>`.
- Type arguments of calls and constructors are never written; they are inferred from
  the expected type (an annotation, the parameter being filled, the function's return
  type) and from the arguments. `reversed([1, 2])` is `reversed` at `Int`;
  `Pair(first: 1, second: "a")` is a `Pair<Int, String>`; `Tree.Leaf` and
  `Result.Err(error: e)` need an expected type. When a parameter cannot be inferred,
  the error asks for an annotation.
- Inside the declaration, a type parameter is a type about which nothing is known:
  values of type `T` can be stored, passed, returned and put in lists, options, maps and
  other generic types, but not compared (unless `T: Eq` or `T: Ord`, below), indexed or
  given fields.
- A function's type parameter may have the bound `Eq`: `fn index_of<T: Eq>(xs:
  List<T>, x: T) -> Int`. `==` and `!=` on a type that holds a type parameter (`T`,
  `List<T>`, `Box<T>`) need it to be declared `Eq` ("'==' on T needs the bound Eq:
  declare 'T: Eq' in the function's type parameters"). The type arguments of an `Eq`
  parameter must hold no `Float` and no map (through lists, options and the fields of
  structs and enums), and a type parameter given as one must itself be declared `Eq`;
  each call is checked ("'index_of' needs T: Eq, but Float can hold a NaN, which is not
  equal to itself"). In return, `==` on `T` is an equivalence for the verifier: `x == x`,
  and it is symmetric and transitive. So a generic function that compares values says so
  in its signature, works for every type it accepts, and proves what holds of every
  equality.
- The bound `Ord` (`fn sort<T: Ord>(xs: List<T>) -> List<T>`) allows `<`, `<=`, `>` and
  `>=` on `T` ("'<' on T needs the bound Ord: ..."), and includes `Eq`. Its type
  arguments must be `Int`, `String` or a type parameter declared `Ord` ("'sort' needs
  T: Ord, but Float can hold a NaN, which is not ordered"). For the verifier `<` on `T`
  is a strict total order consistent with `==`: `not (a < a)`, `a < b` or `a == b` or
  `b < a`, `a <= b` is `not (b < a)`, and it is transitive. A function's type parameter
  used as a map key must be declared `Ord` (`fn counts<K: Ord>(ks: List<K>) ->
  Map<K, Int>`).
- A generic struct's or enum's type parameters may have the same bounds, with the same
  meaning inside the declaration: a field refinement may compare values of a bounded
  parameter, and a parameter used as a map key must be declared `Ord` ("a map keyed by
  K needs the bound Ord: declare 'K: Ord' in the struct's type parameters"). Every use
  of the type, written (`Range<Float>`) or made by a constructor, is checked against
  them ("'Range' needs T: Ord, but Float can hold a NaN, which is not ordered"); a
  generic function that uses `Range<T>` declares `T: Ord` itself. For example,
  `struct Range<T: Ord>` with the fields `lo: T` and `hi: T where it >= lo`.
- `Eq` and `Ord` are the only bounds.
- Type parameters may not have the name of a type. The type arguments of a generic
  type may be refined (`Box<Nat>`, see Refinements); those of a generic function call
  are inferred without refinements, for type checking. For the verifier, a refinement
  passes through a generic function: a generic function has no way to make a value of
  type `T` except to take it from its arguments, so if every `T` in the arguments
  satisfies a refinement, so does every `T` in its result and in its inout arguments
  afterwards. At each call, every refinement that an argument's declared type gives a
  type parameter (`last(xs)` with `xs: List<Nat>` gives `T` the refinement `Nat`) is
  assumed of the result in that form: `let n: Nat = last(xs)` is proved. The declared
  type of a `let` without one is its value's (`let r = parse(s)` with
  `parse(s: String) -> Result<Nat, String>`), and that of a `for` loop's variable is the
  list's element type. The refinement must name only `it`, and it is not assumed when
  the type parameter appears in a parameter or the result inside a `Map` or `HashMap`,
  or inside a generic type that contains itself, whose values no formula covers.
- A generic function may be a specification function or an expression function, under
  the same rules as any other, and then be called in specifications:
  `ensures (result == -1) implies not contains(xs: xs, x: x)`. Each instance is
  translated from its own copy of the body, with the instance's types, so
  `contains(xs: fs, x: y)` on a `List<Float>` compares with the floats' `==`, as at
  runtime. Within a generic declaration, an instance at its own type parameters is
  translated with those parameters as unknown types.
- Each generic declaration is type-checked and verified once, with its type
  parameters as unknown types (in the logic, values of the uninterpreted sort `Val`).
  A proof that holds for every interpretation of `Val` holds for every type argument,
  so the contracts of a generic function hold for every use. Each use with concrete
  types is compiled to its own copy of the code (monomorphisation).
- A generic function that calls itself must do so with the same type arguments.

`Result<T, E>` is declared in every program. A program may declare its own type named
`Result` instead; the modules it imports keep the predeclared one:

```
enum Result<T, E>
  Ok(value: T),
  Err(error: E),
end enum Result
```

A variant whose fields all have type `Unit` may be written without them, so a
function that can only succeed or fail returns `Result<Unit, E>` and writes
`return Result.Ok`.

## Statements

```
let x = e                  // immutable binding
let _ = e                  // evaluate and discard
let x: T = e               // annotated (annotation may be refined)
let (a, b) = e             // bind fields a and b of e's value, each to a variable of its name
let (a: x, b: y) = e       // or to variables of other names (var for both forms too)
var x = e                  // reassignable binding
set x = e                  // reassign a var
set x.f = e                // assign a field of it: set x = x with (f: e)
set x[i] = e               // an element of a list (set_at), or what a map holds at a key (insert)
set x.items[i].qty = e     // or a place in one of those
return e                   // or bare `return` in a Unit function
if c then ... elif c then ... else ... end if
while c invariant P decreases M do ... end while   // decreases M or M1, M2, ... is optional
for i in a..b invariant P do ... end for     // a <= i < b; a and b evaluated once;
                                             // invariants may mention i
for x in xs invariant P do ... end for       // elements of a list
match e
case Variant(field: binder, ...) then ...
case 42 then ...           // literal patterns for Int and String
else ...                   // required unless enum cases are exhaustive
end match
assert P                   // proved statically, no runtime cost
check P                    // runtime check; the verifier assumes P afterwards
let x = try e              // also var x = try e, set x = try e, and try f(...)
break
continue
f(...)                     // a call as a statement
```

A name may not be re-declared while it is in scope (no shadowing). A function whose
return type is not `Unit` must return on every path. A `while` condition, which is
evaluated before every iteration, and the body of a `forall` or `exists` may not pass a
variable inout: call the function in a statement of its own and test its result.

**Records.** A record type names its fields and their types, `(ok: Bool, cents: Int)`,
and a record gives each a value, `(ok: true, cents: n)`. It is how a function gives two
results or more:

```
fn parse_amount(s: String) -> (ok: Bool, cents: Int)
  ensures result.ok implies (result.cents >= 0)
do
  ...
  return (ok: true, cents: n)
end fn parse_amount

let (ok, cents) = parse_amount(text)      // or: let r = parse_amount(text), then r.ok
```

- A record is a struct without a declaration: its fields are read with `.`, changed
  with `with` and `set r.f = e`, and compared with `==`, and a record type may be
  written wherever a type is (a parameter, a field, `List<(key: String, n: Int)>`).
- Two record types are the same type when they have the same fields, of the same
  types, in the same order; in every file. A record written with the fields in another
  order is of the type that is wanted there.
- A field's type may be refined (`cents: Int where it >= 0`, or an alias that is): the
  refinement is proved where a record of that type is made and known where the field
  is read, as for the `T` of `Option<T>`. A field may be of a type parameter of the
  function (`fn halves<T>(xs: List<T>) -> (left: List<T>, right: List<T>)`).
- There are no tuples: every field has a name.
- `let (a, b) = e` binds the fields named, of a record or of any struct; fields not
  named are left. A name that is taken, or a field named by a keyword, is bound to
  another: `let (cents: c) = e`. With `try`, `let (a, b) = try e`.

**`set` of a place.** After the variable's name, `set` takes any number of fields
(`.f`) and indexes (`[i]`): the place they lead to is given the value, and the variable
is otherwise as it was.

```
set s.total = s.total + n
set xs[i] = 0
set counts[word] = value_or(opt: lookup(map: counts, key: word), default: 0) + 1
set s.items[i].qty = s.items[i].qty - 1
set grid[y][x + 1] = v
```

- It is short for the `with`, `set_at` and `insert` that make the variable's new value:
  `set s.items[i].qty = e` is `set s = s with (items: set_at(list: s.items, at: i,
  value: s.items[i] with (qty: e)))`. So what must be proved is what those need: each
  index in the bounds of its list, and the value fit for the field or element (its
  type, and its refinement if it has one). A value that shared the variable's old value
  still has it.
- The variable is a `var` or an `inout` parameter. A field is of a struct; an index is
  of a `List`, or the key of a `Map` or `HashMap`. A key is the last step of its place,
  since what a map holds at a key is not read as a place (the key may be missing):
  look it up, change it, and assign it back.
- The indexes are evaluated once each, in the order written, then the value, and then
  the assignment is made.
- `set s.f = try e` assigns nothing when `e` fails.
- The place is updated where it is when nothing else refers to what it is in, however
  many steps lead to it (see the runtime model).

**`try`** propagates failure. It may only be used in a function that returns a
`Result` or an `Option`, and only as the whole value of `let`, `var` or `set`, or as a
call statement. In a function returning `Result<U, E>`, `let x = try e` requires `e`
to be a `Result<T, E>` with the same error type: if `e` is `Err(error: x)` the function
returns `Result.Err(error: x)`; otherwise `x` is bound to the `Ok` value. In a function
returning `Option<U>`, `e` must be an `Option<T>`, and `None` is returned. `try` is
shorthand for the `match` it expands to, and the verifier sees that `match`.

## Expressions

- Literals: `42`, `"text"`, `true`, `false`, `[a, b, c]`, `[]`, `{}` (empty map).
  `[]`, `{}` and `Option.None` need an expected type from context.
- Variables, `result` (in `ensures`), `it` (in refinements).
- Calls: `f(a: 1, b: 2)` or `f(x)` for single-parameter functions.
- Construction: `Point(x: 1, y: 2)`, `Shape.Rect(w: 1, h: 2)`, `Shape.Empty`,
  `Option.Some(value: 3)`, `Option.None`; a record, `(ok: true, cents: 3)`.
- Field access `p.x`, index `xs[i]` (lists give elements, strings give the byte as `Int`;
  a map is read with `lookup`, not indexed), functional update `p with (x: 3, y: 4)`.
- Unary: `-e`, `not e`.
- Bounded quantifiers: `forall i in a..b: P` and `exists i in a..b: P` over `a <= i < b`.
  They are proved symbolically in specifications and run as loops at runtime.
- A conditional expression: `if c then a else b`, and with more conditions
  `if c then a elif d then b else e`. See below.
- A match expression: `match e case P then a case Q then b else c end match`. See below.
- Binary: `+ - * / %` (Int), `+ - * /` (Float), `++` (String or List concatenation),
  `== !=` (any two values of the same type without maps; see Equality), `< <= > >=`
  (Int, Float, String, or a type parameter declared `Ord`; strings are ordered byte by
  byte, so `"B" < "a"` and `"a" < "aa"`). `Int` and `Float` never mix: convert with
  `int_to_float`.
  `and or implies` (Bool, short-circuit).

**Conditional and match expressions.** `if` and `match` are statements, and are also
expressions, which give a value:

```
let w = if t > 0 then t else 0
let sign = if n < 0 then -1 elif n == 0 then 0 else 1
let code = match cmd case "check" then 0 case "balance" then 1 else 2 end match
let area = match s
case Circle(r: r) then (r * r) * 3
case Rect(w: w, h: h) then w * h
end match
```

- A conditional expression has no `end`: its `else`, which it always has, takes the
  whole expression after it. So as the operand of an operator it is in parentheses,
  `10 + (if up then 1 else -1)`, and `if c then a else b + 1` adds 1 in the `else`
  branch only. A match expression ends with `end match`, and its cases follow the
  rules of the statement's: every variant or an `else`, and an `else` always for an
  `Int` or a `String`.
- The values have one type. If the context gives none (`let x = ...` with no
  annotation), the first value that has a type of its own decides, so
  `if c then [] else xs` is a list of what `xs` holds.
- Only the value chosen is evaluated, and each is proved where it is chosen:
  `if i < len(xs) then xs[i] else 0` needs no more than `0 <= i` to be in bounds.
- A name that a case binds is in scope in that case's value only.
- A value may not pass a variable `inout`: use the statement for a branch that
  changes a variable.
- Both are allowed in specifications, where a match expression is how a contract says
  something of what an `Option`, a `Result` or another enum holds:
  `ensures match result case Some(value: i) then s[i] == c case None then true end match`.
  A caller that then matches on the result, or takes it with `try`, knows it.
- `return` followed on its line by `if` or `match` returns that expression's value; on
  the next line they are statements.
- `set x = if c then push(list: x, item: v) else x` updates `x` in place, as the
  statement `set x = push(list: x, item: v)` in an `if` would.

**Equality.** `==` is structural: strings are equal when their bytes are; lists when
they have the same length and equal elements; structs when every field is equal;
enums and options when the variants are the same and their fields are equal. All
`Unit` values are equal. Values whose type is or contains a `Map` or `HashMap` cannot
be compared; compare lookups instead. Floats compare as IEEE doubles: a NaN is not equal
to anything, itself included, so a struct, list or option holding a NaN is not equal to
itself either.
- Holes: `?name`. A program with holes does not compile. The compiler reports each
  hole's expected type, the variables in scope and the facts known at that point.

**No precedence.** A binary expression may not contain a different binary operator
without parentheses. `a + b + c` is fine because `+`, `*`, `++`, `and` and `or` may
chain with themselves. `a + b * c`, `a - b - c` and `a < b < c` are errors. Unary
operators and postfix forms bind tighter than any binary operator.

**Depth.** An expression, the statements of a function and a type can each be at most
1,000 levels deep; more is an error. Parentheses, brackets, calls and unary operators
nest, and so do blocks. A chain is as deep as it is long: each term of `a ++ b ++ c`
is a level, and each step of `a.b.c` or `f(x)[i]`; a `try` puts the statements after
it one level deeper. A chain of more than 1,000 terms is written with parentheses
around groups of them: `(a ++ b ++ ...) ++ (...)`.

`/` and `%` use Euclidean semantics (the remainder is always non-negative), matching
SMT-LIB. The divisor must be provably non-zero.

## Built-in functions

| Function | Notes |
|---|---|
| `len(x) -> Int where it >= 0` | List, String, Map or HashMap |
| `push(list: xs, item: x) -> List<T>` | amortised O(1) |
| `set_at(list: xs, at: i, value: v) -> List<T>` | `xs` with element `i` replaced; requires `0 <= i < len(xs)`; in place when `xs` is unshared |
| `slice(of: x, from: a, to: b)` | List or String; requires `0 <= a <= b <= len(x)`; of a list from 0, in place when the list is unshared, and sharing its buffer when it is at least half of it |
| `join(parts: List<String>, sep: String) -> String` | |
| `int_to_str(n) -> String` | |
| `to_str(x) -> String` | the text of an `Int` (as `int_to_str`), a `Float` (as `float_to_str`), a `Bool` (`true` or `false`) or a `String` (itself) |
| `str_to_int(s) -> Option<Int>` | |
| `checked_add(a: x, b: y)`, `checked_sub(a: x, b: y)`, `checked_mul(a: x, b: y) -> Option<Int>` | `Some` of `x + y`, `x - y` or `x * y` where that is an `Int`, and `None` where `+`, `-` or `*` would panic with an overflow. The verifier knows both: of `Some(value: n)` that `n` is the exact result, and of `None` that the exact result is outside 64 bits. Not for a specification, where arithmetic is exact |
| `char(code) -> String` | requires `0 <= code < 256` |
| `insert(map: m, key: k, value: v) -> M` | `M` is `Map<K, V>` or `HashMap<K, V>`, as `m` |
| `lookup(map: m, key: k) -> Option<V>` | |
| `remove(map: m, key: k) -> M` | `m` without the key `k` (`m` itself if it has no such key); in place when `m` is unshared |
| `has(map: m, key: k) -> Bool` | |
| `keys(m) -> List<K>` | ascending order, for both map types |
| `hash(s) -> String` | FNV-1a 64-bit, 16 hex digits |
| `panic(msg)` | prints `vow: panic at <file>:<line>: msg` to stderr, exits with status 101; never returns |
| `print(s)`, `eprint(s)` | `uses console`; no newline is added |
| `int_to_float(n) -> Float` | exact for magnitudes up to 2^53 |
| `float_to_int(x) -> Option<Int>` | rounded toward zero; `None` for NaN or outside the `Int` range |
| `float_to_fixed(x: x, digits: d) -> String` | `x` with exactly `d` decimals (0 to 40), as C's `printf("%.*f")` writes it |
| `float_to_str(x) -> String` | the shortest text that reads back as `x`, as Python prints it (`0.1`, `300.0`, `1e+16`, `nan`, `inf`) |
| `str_to_float(s) -> Option<Float>` | the whole string must be a number |
| `floor(x)`, `ceil(x)`, `round(x)`, `sqrt(x)`, `abs_float(x)` | `Float -> Float`; `round` rounds halves away from zero |
| `exp(x)`, `ln(x)`, `sin(x)`, `cos(x)`, `tan(x)`, `asin(x)`, `acos(x)`, `atan(x)` | `Float -> Float`, as the C library computes them (angles in radians; `ln` is the natural logarithm); outside a function's domain the result is a NaN |
| `atan2(y: y, x: x) -> Float` | the angle of the point (x, y), from -pi to pi |
| `pow_float(base: b, exp: e) -> Float` | `b` to the power `e` (for `Int`s, `pow` in `std/math.vow`) |
| `is_nan(x) -> Bool` | |
| `read_line() -> Option<String>` | `uses console`; the next line of standard input without its `\n`, or `None` at the end. What was printed is written out before a read waits for input, so a prompt is seen before its answer is read |
| `read_bytes(n) -> String` | `uses console`; up to `n` bytes of standard input (fewer at the end) |
| `input_ready(ms) -> Bool` | `uses console`; whether a read of standard input would not wait: something is there to read, or the input has ended. Waits up to `ms` milliseconds for that (`input_ready(0)` does not wait) |
| `read_file(path) -> Option<String>` | `uses fs`; the whole file, or of a pipe or device everything up to its end; `None` if it cannot be opened or read, or is a directory |
| `write_file(path: p, contents: c) -> Bool` | `uses fs` |
| `make_dir(path) -> Bool` | `uses fs`; creates missing parents; true if the directory exists afterwards |
| `list_dir(path) -> Option<List<String>>` | `uses fs`; sorted names, without `.` and `..` |
| `real_path(path) -> Option<String>` | `uses fs`; the absolute path of a file or directory that exists, with symbolic links followed and `.` and `..` gone (where file names ignore case, spelled as on disk); `None` if there is none. Two paths name the same file exactly when their real paths are equal |
| `append_file(path: p, contents: c) -> Bool` | `uses fs`; adds to the end of the file, creating it if there is none |
| `is_file(path) -> Bool`, `is_dir(path) -> Bool` | `uses fs`; whether the path names a file (a directory), through symbolic links |
| `file_size(path) -> Option<Int>` | `uses fs`; the size of a file in bytes (never negative); `None` if the path does not name a file |
| `modified_ms(path) -> Option<Int>` | `uses fs`; when the file or directory was last changed, in milliseconds since 1970-01-01 UTC, as `now_ms()` counts them |
| `remove_file(path) -> Bool` | `uses fs`; removes a file (or a symbolic link, not what it points to); false for a directory, or if nothing was removed |
| `remove_dir(path) -> Bool` | `uses fs`; removes a directory that has nothing in it |
| `rename_path(from: a, to: b) -> Bool` | `uses fs`; renames or moves a file or directory, replacing a file already at `b` |
| `last_error() -> String` | in a function that uses `fs` or `net`: why the last file or network built-in that failed did so, in the system's words (`No such file or directory`, `Connection refused`, `timed out`); `""` if none has failed. Ask straight after the failure: a later one replaces it, and a success does not clear it |
| `args() -> List<String>` | `uses proc`; excludes the program name |
| `getenv(name) -> Option<String>` | `uses proc` |
| `run(argv: List<String>, input: String) -> Output` | `uses proc`; runs the program `argv[0]` (found on `PATH`) with `input` as its standard input, and waits for it; `out` is what it wrote to standard output, `code` its exit status, 127 if the program was not found, and -1 if it could not be started or was ended by a signal |
| `run_attached(argv: List<String>) -> Int` | `uses proc`; runs the program `argv[0]` with this program's own standard input, output and error (an editor, a pager, a build whose output should be seen as it comes), waits for it, and gives its exit status, with 127 and -1 as for `run`. While it waits, this program ignores the interrupt and quit signals, so Ctrl-C ends the command and not the program that is waiting to clean up after it |
| `exit(code)` | `uses proc`; never returns |
| `now_ms() -> Int` | `uses time`; the time now, in milliseconds since 1970-01-01 00:00:00 UTC (`std/time.vow` turns it into a date) |
| `clock_ns() -> Int where it >= 0` | `uses time`; nanoseconds on a clock that only goes forward and is never set, counted from the first call: for measuring how long something takes |
| `sleep_ms(ms)` | `uses time`; waits that many milliseconds (not at all if `ms` is below 1), after writing out what was printed |
| `local_offset_ms(at) -> Int` | `uses time`; what the clocks of the local time zone show at the instant `at` (as `now_ms()` counts) less what UTC's show, in milliseconds: 28800000 where it is eight hours later than UTC |
| `random_below(n) -> Int` | `uses random`; requires `n > 0`; a number from 0 to `n - 1`, each as likely as the others and none predictable (from the operating system's generator). The verifier knows `0 <= result < n` |
| `random_bytes(n) -> String` | `uses random`; requires `n >= 0`; `n` bytes from the same generator, for a key or a token; `len(result) == n` |
| `tcp_connect(host: h, port: p, timeout_ms: t) -> Option<Conn>` | `uses net`; a TCP connection to the host (a name or an address); `None` if none of its addresses answers. `t` is how long to wait for each; zero or less leaves it to the system |
| `tcp_listen(host: h, port: p) -> Option<Listener>` | `uses net`; listens for connections at an address of this machine (`"127.0.0.1"` for programs on it only, `""` for every address); port 0 is any free port |
| `tcp_port(listener) -> Int` | `uses net`; the port it listens on (0 if it is closed) |
| `tcp_accept(listener) -> Option<Conn>` | `uses net`; waits for the next connection |
| `tcp_read(conn: c, max: n) -> Option<String>` | `uses net`; requires `n > 0`; waits for bytes and gives up to `n` of them (the verifier knows `len(result) <= n`), or `""` once the other side has closed; `None` for an error or a closed `Conn` |
| `tcp_write(conn: c, data: s) -> Bool` | `uses net`; sends all of `s`; false if it could not |
| `tcp_ready(on: x, ms: n) -> Bool` | `uses net`; whether `tcp_read` on a `Conn` (or `tcp_accept` on a `Listener`) would not wait, waiting up to `n` milliseconds for that; false if `x` is closed |
| `tcp_close(x) -> Bool` | `uses net`; closes a `Conn` or a `Listener`; false if it was closed already |
| `value_or(opt: o, default: d) -> T` | the `Some` value, or `d` |
| `is_some(o) -> Bool`, `is_none(o) -> Bool` | |

## Verification

### What a proof covers

For a program that `vowc check` accepts, every run that reaches a point in the code
satisfies everything proved there: no index, slice or `set_at` is out of range, no
divisor is zero, each `requires` holds at its call, each `ensures`, refinement,
invariant and `assert` holds where it stands, and each measure decreases.
[SOUNDNESS.md](SOUNDNESS.md) states this claim exactly, argues for it, and lists what
is trusted (Z3, the C compiler, the runtime and the compiler's front end). Five things
it does not say:

- **That the contracts are the right ones.** The verifier proves what is written, and
  nothing else. A sort whose only postcondition is `len(result) == len(xs)` is proved
  of a function that returns its argument unsorted. Whether the contracts say what the
  program is for is a judgement for whoever reviews them, and what a signature does
  not state is not proved: a function without an `ensures` or a refined result
  promises its callers nothing of its result but the type.
- **That a run gets there.** A proof speaks of the runs that reach its point. Integer
  overflow is not proved absent: it stops the program (`vow: panic ... integer
  overflow`, status 101), as do a failed `check`, `panic`, `exit`, and running out of
  stack or memory. A verified program can therefore stop where an unverified one in a
  language with unbounded integers would carry on. Where the numbers are not yours,
  use `checked_add`, `checked_sub` and `checked_mul`, or a refinement that bounds
  them.
- **That it ends.** Termination is proved only where a measure is written
  (`decreases`). A `while` loop or a recursion without one may run for ever, and the
  contracts then hold of the runs that return. `vowc check --totality` reports which
  functions are proved to terminate.
- **Anything of the C behind an `extern fn`.** Its contract is evaluated each time it
  returns, so no run continues past a false one, but that it has only the effects it
  declares and keeps to its own memory is trusted.
- **Anything with `--no-verify`**, which skips the proofs, or of a `check`, which is a
  test made when the program runs.

### How it is done

The verifier performs symbolic execution of each function body and sends proof
obligations to Z3 in SMT-LIB 2.

- `Int` maps to mathematical integers. This is sound because overflow traps at runtime:
  any execution that continues has the mathematical value.
- Every other type maps to an uninterpreted sort `Val`, with uninterpreted functions
  for `len`, string bytes, list elements, struct fields and enum tags. Facts from
  construction are asserted: field values, lengths, and contents (`push` keeps earlier
  elements and appends one; `++` and `slice` relate every element or byte of the result
  to their inputs; literals give each element).
- **Obligations:** index bounds; non-zero divisors; `requires` of callees; built-in
  preconditions; refinements of values flowing into refined positions; `ensures` and
  return refinements at each `return`; `assert`; loop invariants on entry and
  preservation.
- **Assumptions:** branch conditions; `match` tags; refinements of parameters, fields
  read and call results; callee `ensures`; `check`; invariants at loop heads. A
  specification being proved (an `assert`, `ensures`, loop invariant, callee
  `requires` or refinement) also assumes the field refinements of the struct values it
  names (variables, parameters, `it`, `result`, `old(x)`, their struct fields, and the
  elements of lists among them): on any path that runs, those are real values of their
  types. These are hypotheses of the goal, not facts, since a value built on a path
  that cannot happen need not be real. For a list, the hypothesis covers the elements
  in range, so `forall k in 0..len(xs): xs[k].count == len(xs[k].values)` is proved.
- Loops: variables assigned in the body (by `set` or as `inout` arguments) are
  havocked at the loop head, then the invariants and loop condition are assumed.
  Invariants must hold on entry, after each iteration and at every `break` and
  `continue`. After a loop without `break`, the invariants and the negated condition
  hold. A range loop `for i in a..b` is verified as the counted loop it is: invariants
  may mention `i`, which is `a` on entry and `i + 1` after an iteration, and `i = b`
  holds after the loop.
- **Termination** is proved where a measure is given. For `while ... decreases M`, `M`
  must be non-negative when an iteration starts and strictly smaller at its end and at
  every `continue`. Functions that call each other, directly or through others, form a
  recursive group (calls in contracts count). When one member of a group has
  `decreases M`, every member must have a measure, and every call within the group
  must make the callee's measure, on the arguments as passed, smaller than the
  caller's `M`, which must be non-negative. A measure may not call a function of its
  own recursive group (it would rest on the termination it proves). `for` loops always terminate. Functions
  without measures get partial-correctness proofs: their contracts hold if they return.
- A **lexicographic measure** `decreases M1, M2, ...` (no parentheses: Vow has no
  tuples) orders by its first part, then by the next: it is smaller when some part is
  smaller and was non-negative and every part before it is unchanged. For a loop this
  replaces both conditions above (`while i > 0 decreases i, j` may reset `j` whenever
  `i` drops). `ack(m: m - 1, n: ack(m: m, n: n - 1))` terminates with `decreases m, n`.
  Measures of different lengths, in one recursive group, are compared on the parts both
  have, so a part that only some members use goes last: a rose tree walked through a
  helper over its children takes `decreases r, 1` in `total(r: Rose)` and `decreases
  ks, 0, len(ks) - i` in `kids_total(ks: List<Rose>, i: Int)`, since `r.kids` is no larger
  than `r`.
- A measure is an `Int`, or a value of a list, struct, enum or option type, which must
  get structurally smaller: a variant's fields and a list's elements are smaller than
  the value, and a struct's fields are no larger than the struct (so recursion through
  a struct must also pass through a variant or a list). These facts are stated where
  the code reads the part: in a `match` arm, at `xs[i]` and `for x in xs`, and at a
  struct field. `decreases t` on a tree proves `size(l) + size(r)` terminates.
- `vowc check --totality` reports which functions are proved to terminate: those
  whose `while` loops and recursion are measured and which call only such functions.
  Built-in functions are taken to terminate; extern functions are not.
- A query that Z3 answers `unknown`, or does not finish within its limit, counts as a
  failure. Failed obligations are reported with a counterexample when Z3 provides one:
  the `Int` and `Bool` variables in scope and the lengths of strings and collections,
  with `old(x)` beside an `inout` parameter that has changed. When a variable shown is
  assigned in a loop, a note says so: of such a variable the verifier knows only what
  the loop's invariants say, so the state shown may be one that no run reaches.
- A function whose queries have axioms (the definition of a recursive specification
  function, or what is known of `int_to_float`, `abs_float`, `floor`, `ceil`, `sqrt`
  or a Float's negation) is proved without Z3's model-based instantiation, which
  would spend the whole limit on a false claim. A claim that is not proved there is
  not decided either: it is reported as not proved, with the values Z3 had in mind as
  a *possible counterexample*. They fit every fact the verifier used, but may break
  one it knows only in part.
- The limit on a query is an amount of work (2,000,000 of Z3's resource units), not a
  time, and each function is proved by a solver of its own. So whether a proof goes
  through does not depend on the machine, on its load, or on which other functions
  are being proved; with one Z3 version, the same program gets the same answers
  everywhere. No proof in the tests, the examples, the standard library or the
  compiler needs more than a twelfth of the limit. A query at the limit takes from
  half a second to a few seconds. Two clocks stand behind it, for a solver that stops
  counting its work: 30 s for a query, and for one Z3 process 120 s plus 30 s for each
  query but never more than 300 s, after which Z3 ends itself and `vowc` reports that
  it stopped answering, and in which function's proof.
- A Z3 process may have 2,000 MB of memory, after which it ends itself and `vowc`
  reports that it stopped, and in which function's proof. Z3 counts neither work nor
  time while it opens a scope, so facts that instantiate without end there are not
  stopped by a query's limits; they take memory (450 MB a second where this was
  seen), and this limit ends them in a few seconds. No proof in the tests, the
  examples, the standard library or the compiler takes 90 MB.
- Since the functions are proved independently, a program with much to prove is
  divided among several Z3 processes that run at once: 8, or `$VOW_JOBS`, and never
  more than the machine has processors. This changes how long a check takes and
  nothing else. A small program is proved by one process.
- Trouble with the solver itself (Z3 is not installed, stops, or rejects a query) is
  an error that names the function being proved. With `--json` it is a diagnostic
  like any other, at that function.

Specification expressions (`requires`, `ensures`, `where`, `invariant`, `decreases`,
`assert`, `check`) are restricted to pure, total-in-the-logic forms: literals,
variables, `it`, `result`, arithmetic, comparisons, boolean operators, quantifiers,
conditional and match expressions, field access, indexing, the built-ins `len`,
`value_or`, `is_some` and `is_none`, calls to specification functions, and (in
`ensures` and loop invariants) `old(x)`.
A specification must also be defined wherever it is checked: its indexes in range, its
`Int` divisors not zero and the preconditions of the functions it calls met, counting
only what runs (the right side of `and`, `or` and `implies` only where the left side
lets it run, and of a conditional or match expression the value chosen). The verifier proves this alongside the specification itself
("cannot prove 'xs[i] > 0' is defined"), because a build with `--check-contracts`
evaluates it. A `requires` may rely on the ones before it: `requires len(xs) > 0`
then `requires xs[0] > 0`; a function's `decreases` measure, evaluated on entry, on all
of them.

Generic functions are verified once for all type arguments (see Generics); calls to
them are checked against their contracts with the type arguments of the call.

**Floats.** A `Float` is a value the verifier knows only two things about: whether it is
a NaN, and, if not, its place in the order of doubles (a real number that is the
double's value, with the infinities beyond every finite double). Comparisons are
defined through these, so facts about order (`x < y` and `y < z` give `x < z`; a
comparison with a NaN is false) come for free. A literal is not a NaN; a literal that
is a whole number below 10^15 has its exact value; and two literals are ordered as their
decimal values are (strictly when both have at most 15 significant digits). Negation,
`abs_float`, `floor`, `ceil`, `sqrt` and `int_to_float` of an integer up to 2^53 have
their exact or monotone facts. Nothing else about arithmetic is assumed, since rounding
makes most algebraic laws false (`(0.1 + 0.2) == 0.3` is false): state what a proof
needs with `check` (tested at runtime), a refinement or a contract.

`==` on `Int` and `Bool` is equality of the logic, and on `String` equality of terms.
On other types `a == b` is `a = b` or `eq_T(a, b)`, where `eq_T` is a predicate
defined by an axiom that unfolds it one level: the fields, the tag and the variant's
fields, or the length and every element, compared the same way. Equal values can
therefore be proved equal however they were built, and equal values have equal parts.
A type that can hold a float is not equal to itself when it holds a NaN, so for such
types `x == x` is not assumed. `==` on a type parameter needs the bound `Eq`, whose type
arguments hold no float: for `T` (and the types built from it) `a == b` is `a = b` or
`eq_T(a, b)`, where `eq_T` is left undefined except that it is stated to be symmetric
and transitive, so a generic function proves only what holds for every such equality.

**Order.** Strings, and the values of a type parameter declared `Ord`, are ordered
through a key: a real number for each value, different for different values (for `T`,
values with equal keys are `==`), with `a < b` exactly when `a`'s key is below `b`'s.
Every countable total order (byte strings, integers) has such keys, so this is true of
the runtime's order, and totality and transitivity come for free. Two string literals
are ordered as their bytes are; nothing else relates a string's order to its bytes or
length.

## Effects

There are six effects, and a built-in function has at most one of them:

| Effect | What a function that declares it may do |
|---|---|
| `console` | read standard input, write standard output and standard error |
| `fs` | read and change files and directories |
| `proc` | read the program's arguments and environment, run other programs, end the program |
| `time` | read the clock, and wait |
| `random` | take random numbers from the operating system |
| `net` | open, use and close network connections |

Built-ins carry the effects listed above. A call is allowed only if the caller declares
every effect the callee uses. `main` may declare any. A function without `uses` is pure:
given the same arguments it returns the same result, which is why `time` and `random`
are effects though they change nothing.

A path with a zero byte in it names no file: the `fs` built-ins fail on it (the
operating system would take the part before that byte for the whole path).

A `Conn` or a `Listener` holds a number the runtime gave out for a socket, not the
socket: it is a value like any other, and may be copied, stored and compared. Closing
it closes the socket, for every copy; a read, write or accept on one that is closed
fails (`None`, `false`), as it does on one built by hand (`Conn(id: 7)`), whose number
names nothing. So no function reaches a connection it was not given. Sockets are
closed when the program ends; a program that serves many connections closes each one
when it is done with it. The connections are plain TCP: there is no encryption (TLS)
in the runtime.

## Extern functions

An extern function is a function of C, declared in Vow and called like any other:

```
extern fn checksum(seed: Int, data: String, size: Int) -> Int
  requires (0 <= size) and (size <= len(data))
  ensures result >= 0
  symbol "crc32"
  header "zlib.h"
  link "z"
end fn checksum
```

It has a signature, `uses`, `requires` and `ensures` as any function has, and no body:
after them come its own clauses, in any order, and `end fn name`.

| Clause | Meaning |
|---|---|
| `symbol "name"` | the C function's name; without it, the Vow name. (A Vow function may not have a built-in's name, so C's `exp` is declared under another name, with `symbol "exp"`) |
| `header "file.h"` | the header that declares the function. The C compiler then checks the call against the declaration, and converts each argument to the type C gives the parameter. Without a header the function is declared from the Vow types below |
| `link "name"` | a library the program is linked with (`link "z"` is `-lz`); may be repeated |
| `source "file.c"` | a C file compiled with the program; may be repeated |

A header and a source are named from the directory of the file the declaration is in,
which is searched for headers before the system's directories. `private extern fn`
keeps the function to its file. An extern function has no type parameters, no `inout`
parameters and no `decreases`, and cannot be `main` or a test.

**Values.** Only these cross to C:

| Vow | C | |
|---|---|---|
| `Int` | `int64_t` | with a header, converted to the parameter's type as C converts it: say in `requires` what range the C type holds (`requires n <= 2147483647` for an `int`) |
| `Float` | `double` | |
| `Bool` | `int` | 0 or 1; a result is true unless it is 0 |
| `String` (parameter) | `const char *` | the string's own bytes, with a zero byte after the last: no copy is made. C may read them until the call returns and must not write to them. A string may hold zero bytes itself: pass `len(s)` too if C is to see past the first |
| `String` (result) | `const char *` | text ending in a zero byte, which is copied: C may then free or reuse its memory. `NULL` is a panic |
| `Option<String>` (result) | `const char *` | the same, with `NULL` for `None` |
| no result | `void` | |

Anything else that C has (a struct, a pointer, a callback, a handle) stays in C: a C
file of the program's own, named with `source`, keeps it and gives Vow a number for it,
as the runtime does for a `Conn`.

**What is checked, and what is trusted.** Nothing is proved of a C function, so:

- its `requires` and parameter refinements are proved where it is called, as for any
  function, and are the place to say what the C function needs;
- its `ensures` and the refinement of its result are **assumed** by its callers, as
  for any function, and **checked each time it returns**, in every build: a C function
  that breaks the contract stops the program (`vow: panic at f.vow:3: contract of
  extern function 'checksum' failed: result >= 0`) before any code that relied on it
  runs. The verifier proves that the contract can be evaluated whatever C returns
  (each part defined, given the parts before it);
- its effects are **trusted**: a C function declared without `uses` is taken to be
  pure, and nothing checks that it is. Declare what it does;
- an extern function cannot be used in a specification, and `check --totality` does not
  count it, or a function that calls it, as proved to terminate;
- C itself is trusted not to break memory: to stay within the strings it is given, to
  return valid text, and to leave the program's own memory alone. A program without
  extern functions needs no such trust, and `extern` is the word to search for in one
  that has them.

In a program built with `--no-verify`, an extern function checks its preconditions
when it is called, as an index is checked.

**Building.** The generated C does not include the headers: each C function is called
through a bridge, a second C file that `vowc` generates and compiles with the program,
so a header and Vow's runtime cannot redefine each other's names. `vowc emit-c` prints
both files. `VOW_CFLAGS` passes options to the C compiler, such as `-I` and `-L` for a
library that is not where the system looks. `vowc check` never runs the C compiler.

A package cannot declare an extern function (see Packages): fetching a package brings
in Vow code, which is checked and verified, and never C.

## Content addressing

For each function the compiler computes:

- **body hash:** FNV-1a over a canonical rendering of the function;
- **contract hash:** over what callers see of it: its signature and specifications, and
  for an expression function its body, which specifications inline;
- **verification key:** over the verifier version and exactly what the function's proof
  sends to Z3: its definitions, each obligation with the facts of its path, and the
  declarations they name. Whatever a proof depends on (a callee's contract, a type's
  refinement, a specification function's body, the function's recursive group) is in
  those queries, so the key changes when any of it does, and an edit that leaves the
  queries as they were (a comment, an unused type, a callee's body) leaves the key.
  The verifier version changes whenever the SMT the verifier emits does, so a result
  is reused only by the verifier that proved it.

Proved keys are kept in one store for all of a user's programs: the directory
`$VOW_CACHE` if that is set, or else `$XDG_CACHE_HOME/vow`, or else `~/.cache/vow`.
Every function's queries are generated on each run, which is quick; those whose key is
in the store are not sent to Z3. So a function is proved once however many programs
import it, the standard library included. A key is 128 bits (two FNV-1a hashes begun
differently), written as 32 hexadecimal digits.

A proof is an empty file, `proofs/<verifier version>/<first two digits>/<key>`, created
after Z3 has proved every obligation of the function and never changed, so programs
running at once need no lock. The store is only a cache: any part of it can be deleted
at any time, and the directories of older verifier versions are never read again.
`--no-cache` neither reads the store nor adds to it. Nothing is kept beside the source
files (the `<file>.vowcache` files of earlier versions are not read and can be
deleted).
`vowc hash file.vow` prints each function's hashes.

## Testing

`vowc test file.vow` checks and verifies the program, then runs each test: a function in
that file (not in the files it imports) whose name starts with `test_`, which must take
no parameters and return nothing. Each test runs in its own process, so a failed
`check` or a panic fails only that test; the report shows the output of each failing
test, including its panic message, and the command exits with status 1 if any failed.
A file of tests needs no `main`. `--json` prints one object per test
(`{"kind":"test","name":...,"status":"pass"|"fail","output":...}`).

## Formatting

`vowc fmt file.vow` rewrites a file in the canonical layout, changing only whitespace:
line breaks, comments and tokens are kept, and the result is written only if it lexes
to the same tokens and has the same comments. `--check` reports instead of writing.

- Indentation is two spaces per block. `end`, `else`, `elif` and `case` line up with the
  line that opened their block (so `case` lines up with `match`). `requires`, `ensures`,
  `invariant`, `decreases` and `uses` on their own lines are indented one step under
  their header. A line that continues a statement (inside an open bracket, or after a
  line ending in a binary operator) is indented one step past the statement, or two
  when the statement opens a block (`fn`, `if`, `elif`, `while`, `for`, `match`,
  `case`). A conditional expression opens no block: a line that continues one is a
  continuing line. A match expression is laid out as the statement is, its `case`
  lines and `end match` under the line it begins on.
- One space separates tokens, except: none just inside `()`, `[]`, `{}`; none before
  `,`, `:` or `.`, or after `.`; none around `..`; none after a unary `-`; none before
  the `(` or `[` of a call or index; none inside type arguments (`Map<String, Int>`). A
  `<` opens type arguments right after a capitalised name written without a space, or
  after the name in a `fn`, `struct`, `enum` or `type` declaration; otherwise it compares.
- A comment on its own line is indented like the code after it (or, before `end`, like
  the block's body). A trailing comment keeps its distance from the code.
- No trailing whitespace; at most one blank line in a row; exactly one blank line
  between top-level declarations; none at the start or end of the file; a final newline.

## Runtime model

Every value is one 64-bit word. Integers and booleans are unboxed. Strings, lists,
maps, structs and enums are pointers to immutable heap objects, each with a reference
count in a header of 8 bytes (a struct of three fields takes 32 bytes). An object is freed as soon as nothing refers to it (cycles cannot occur, because
values are immutable). When an object has a single reference, `with`, `push`, `set_at`,
`insert` and `++` update it in place instead of copying, and `slice` of a list from 0
shortens it in place (`set xs = slice(of: xs, from: 0, to: len(xs) - 1)` takes the last
element off in constant time); nothing else can observe the
difference, so value semantics are preserved. The beginning of a list that has other
references shares the list's buffer when it is at least half of what the buffer holds,
so a function that returns its parameter without the last element does not copy it. A chain of `++` on strings is joined in
one step (string literals next to each other in it are joined by the compiler), and a string that is appended to repeatedly is given room to grow, so
building one with `set s = s ++ x` costs time in proportion to its final length. In `set x = op(x, ...)`, the old value of
`x` is moved into `op`, which is what makes such updates in place. In
`set s = s with (f: op(s.f, ...))` the field is moved out of `s` as well, so a list,
map or string held in a struct is updated in place too: where `s.f` is read only
once, or where `op` is `insert`, `push`, `set_at` or `remove` and its other arguments
read `s.f` again (they are evaluated first), as in `insert(map: s.f, key: k, value:
value_or(opt: lookup(map: s.f, key: k), default: 0) + 1)`.
In `set xs = set_at(list: xs, at: i, value: xs[i] with (...))`, where the index is the
same variable or literal both times, the element is moved out of the list, so a struct
held in a list is updated in place.

An assignment to a place, `set s.items[i].qty = e`, takes each part out of the part it
is in (the list out of `s`, the element out of the list), gives the last its new value
and puts each back: nothing is copied where nothing is shared, however long the path,
and where a part is shared, that part alone is copied (not what it holds). The same is
done for a value written out as nested `with`, `set_at` and `insert` of one place.

A loop that does nothing with a list variable but read its elements and its length,
and assign it with `set xs = set_at(list: xs, ...)`, finds out once, before it begins,
where the elements are and whether the list is unshared; inside it, `xs[i]` is one load
and the `set_at` one store. (For `set_at`, where the elements are `Int`, `Float` or
`Bool`.) `char(c)` is one shared string for each byte, and `s ++ char(c)` appends the
byte to `s` in place.

A `match`, or a `for` over a list, holds a reference to its subject while it runs,
unless the subject is a variable that the function never assigns or passes `inout`
(or a field of one): that cannot change or be released meanwhile, and is borrowed. A
variant without fields is one shared object for each of an enum's first 256 variants.
`value_or`, `is_some` and `is_none` applied directly to a `lookup` read the map
without making the `Option`.

A `Map` is a balanced tree: a shared map copies only the path to the changed key, so
snapshots are cheap. A `HashMap` is an open-addressing hash table: lookups and inserts
are faster, but an insert into a shared table copies the whole table. The two types
hold the same values and are verified identically; only their cost differs.

The generated C carries `#line` directives, so C compiler messages and debuggers refer
to `.vow` lines (`--no-line-directives` leaves them out). A runtime failure prints
`vow: panic at <file>:<line>: <message>` to stderr and exits with status 101: integer
overflow, `panic(msg)`, a failed `check`, and, in programs built with `--no-verify`,
out-of-bounds indexes, slices and `set_at`, division by zero, `char` codes out of
range, a `random_below` bound or a `tcp_read` maximum that is not above zero and a
negative `random_bytes` length (verified programs cannot fail these, so the checks are
compiled out). A program
that cannot write its standard output (it is closed, or the disk is full) fails the
same way, when `print` finds out or when the program ends: `vow: panic: cannot write to
standard output`. Running out of stack or memory is a failure of the same kind:
`vow: panic: stack overflow (recursion too deep)` and `vow: panic: out of memory`. No
proof rules these out: a measure bounds how long a recursion runs, not how deep the
stack is. The default stack (8 MB on Linux and macOS) holds a recursion tens of
thousands of calls deep; write a loop for anything that can go deeper.

`vowc run` builds the program and runs it with `vowc`'s own standard input, output and
error, so it behaves as the built executable does in a pipeline or at a terminal;
`vowc` then exits with the program's status.

`--check-contracts` (with `build`, `run` or `test`) also checks at runtime what the
verifier proves: preconditions and parameter refinements on entry; postconditions,
using `old(x)`, and the result's refinement at every return; the refinements of `let`s
and `var`s whenever they are assigned, including by an inout call; field refinements
wherever a struct or variant value is built, `with` included; loop invariants at the
top of every iteration, when the loop ends and at every `break`; the refinements inside
type arguments wherever a value is stored (every element of a list, the value in an
option, the fields of a generic type's instance); a loop measure's being
non-negative and smaller at the end of every iteration and at every `continue`; at every
call within a group of recursive functions, the caller's measure on entry being
non-negative and the callee's, on the arguments, smaller (a structural measure is
compared by the value's height; a lexicographic measure by the rule above);
`assert`; and the bounds and division checks above. A failure panics with the contract
that failed (`vow: panic at f.vow:3: postcondition failed: result > n`). On a verified
program no such check can fail, so one that does is a bug in the verifier; on a program
built with `--no-verify` they find the contract that does not hold. Measures of
recursive calls are not checked, and a function called while a specification is being
checked does not check its own contracts (they are proved, and a postcondition that
calls its own function would otherwise recurse forever).

A specification is proved over the mathematical integers, so these checks evaluate the
arithmetic written in one (`+`, `-`, `*`, `/`, `%`) in 128 bits: `ensures (result * 2)
<= (lo + hi)` is checked as stated, where the program's own `lo + hi` would trap. A
function that a specification calls computes in 64 bits, as it does anywhere. When a
specification cannot be evaluated, because a result does not fit in 128 bits or a value
passed on (an argument, an index) does not fit in 64, the panic says that and not that
the contract is false: `cannot check postcondition: ... (its arithmetic needs more than
128 bits)`. Measures are evaluated in 64 bits.

## Stability

Vow 1.0 freezes the language of this document, the C backend and runtime model it
describes, and the library that comes with the compiler ([STDLIB.md](STDLIB.md)).
Development is paused after 1.0.0 and no further release is scheduled. This section
is what any 1.x release keeps to, if there is one.

**What 1.x keeps.** A program that `vowc` 1.0.0 accepts is accepted by every 1.x
release, and means the same: on a run that does not stop with a panic, the same
output and the same effects.

- No keyword and no built-in function is added, since either would take a name a
  program may have used.
- No library function is removed, and none has its parameters, its result or its
  contract changed in a way that rejects a call that verified.
- The commands and options that `vowc help` lists stay, with their meanings, and so
  do the fields of `--json` output and the status 101 of a panic.
- `vowc fmt` keeps the layout given under Formatting.

**Three exceptions.**

- **A soundness fix can reject a program that was accepted.** If the verifier or the
  type checker is found to accept what it should not (a contract counted as proved
  that is false, or not proved, on some run), the rule is corrected in the next
  release, without a period of warning: an unsound rule left in place makes every
  proof worth less. A program the fix rejects was never proved. The changelog names
  each such fix as one, with a program that shows it, and
  [SOUNDNESS.md](SOUNDNESS.md) lists every one found so far.
- **A hard proof depends on the solver.** Vow 1.0.0 is tested with Z3 5.3.2
  (`vowc version` shows the version it finds and the one it is tested with). With
  another Z3, a proof near the work limit can fail where it passed, or pass where it
  failed; it is never wrongly accepted, since only `unsat` counts. A 1.x release may
  be tested with a newer Z3 and says which. A program that verified with 1.0.0 and its
  Z3 is expected to verify with a 1.x release and the Z3 that release is tested
  with, and where one does not, that is a bug to report.
- **A library module may gain functions.** A program that imports a module by alias
  or by selected names is not affected. One that merges a whole module
  (`import "std/text.vow"`) and declares a function of the new name is told so by the
  compiler, and is mended by selecting the names it uses.

**What may change in any release.** The wording of diagnostics and the values chosen
for a counterexample; which obligations are reported first; the generated C and the
representation of values; speed and memory use; panic messages other than their
form; the hashes `vowc hash` prints, verification keys, the verifier version and the
layout of the proof store (a new release may prove everything once again); the SMT
sent to Z3 and the limits Z3 runs under; what the language server shows. None of
these is part of the language.

**Versions.** `1.x.y`: a change of `y` fixes faults, soundness fixes included; a
change of `x` adds something (library functions, a platform, a tool). A change that
this section does not allow would be 2.0.

**The bootstrap compiler.** The Rust compiler that first compiled Vow (`bootstrap/`)
is frozen at the v0.3 language and stays in the test suite: it runs every test
program written in that language, and its verifier must emit, byte for byte, the SMT
that the self-hosted verifier emits for each. It is a second implementation of the
proof rules for that part of the language, kept as a check on the first.

**Platforms.** macOS 11 or later (Apple silicon and Intel), Linux on x86-64 and on
arm64. The released binaries are one universal binary for macOS and statically
linked binaries for Linux, which need no particular C library. `vowc` needs a C11
compiler as `cc` (or `$CC`) to build programs and Z3 to verify them. Every commit is
tested on macOS (arm64) and Linux (x86-64), and each release runs the test suite
with the binaries being published on all three targets. Windows is not supported.
