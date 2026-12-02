# Why Vow's verifier is sound

This is the argument that a program `vowc` accepts behaves as its contracts say. It is
an argument, not a machine-checked proof: each rule the verifier uses is stated with
the reason it is sound, so that a reviewer can check the reasons and a change to the
verifier can be checked against them. Where a rule rests on the checker, the runtime or
the cache, that is said too. [SPEC.md](SPEC.md) describes what the verifier assumes and
proves; this says why that is enough.

## The claim

For a program that `vowc check` accepts, every run of it that reaches a point in the
code satisfies everything proved there:

- no index, slice, `set_at` or `char` argument is out of range and no divisor is zero;
- each callee's `requires` and parameter refinements hold when it is called;
- each `ensures` and return refinement holds when a function returns, and each
  refinement of a variable, field or argument holds whenever a value is stored there;
- each loop invariant holds on entry, at the top of every iteration, at `break` and
  `continue`, and when the loop ends; each `assert` holds where it is written;
- where a function or loop has a `decreases` measure, the measure is non-negative and
  decreases (a lexicographic one in the order of its parts), so the loop or recursion
  terminates.

This is partial correctness: a run that does not return (it loops forever without a
measure, overflows, fails a `check`, panics or exits) makes no claim from that point
on. Integer overflow traps at runtime, so every run that continues past an arithmetic
operation has its mathematical value, which is what the verifier reasons with.

`vowc build --check-contracts` compiles every one of these claims into a runtime check
(see SPEC.md, Runtime model), so a failed claim in a run of a verified program shows up
as a panic naming it. That is how the claims are tested (see the last section).

## What is trusted

- **Z3** (version 5.3.2, pinned): `unsat` is taken as a proof. Only `unsat` counts;
  `sat`, `unknown`, reaching the limit or an error are reported as failures. The limit
  is a count of Z3's work, and each function has a solver of its own, so an answer
  does not depend on the machine's speed or on what was proved before it. Before a
  function's obligations, Z3 is asked whether the function's definitions contradict
  one another, with the same limit; if they do, every obligation would be proved
  vacuously, and `vowc` stops with an internal error. That check looks only for a
  contradiction (model-based instantiation is off for it): finding a model when there
  is none to find cost more than the proofs.
- **The C compiler and the runtime** (`runtime/vow_rt.h`): they implement the operations
  as the verifier models them. The runtime's own checks (bounds, division, `char`) are
  compiled out of verified programs, so each of them must be an obligation the verifier
  proves; all eight are (`tests/run/divmod.vow` pins the one place where C and SMT-LIB
  could differ, integer division, which both make Euclidean).
- **The front end**: parsing, module resolution and type checking produce the program
  the verifier sees. What the verifier and the code generator rely on it for is set out
  in "What the checker guarantees", and the rules they rely on are marked *(checker)*
  where they are used.
- **The cache**: a function whose verification key is cached is not verified again
  (see The cache).
- **Extern functions**, in a program that declares any: the C functions they name.
  Of such a function the verifier assumes its contract and its declared effects. The
  contract is not left to trust: it is evaluated each time the function returns, in
  every build, and the program stops if it does not hold, so no run continues past a
  call whose assumed postcondition is false. (For that the contract must be defined
  for every value C could return, which is proved.) What remains trusted is that the
  function has no effect it does not declare, and that the C code keeps to its own
  memory and the strings it is given. A package cannot declare an extern function, so
  this trust is never extended by fetching one.

## What the checker guarantees

The verifier and the code generator both work from the checked program, and both take
its types and names at their word. Runtime values carry no type tags: the generated C
reads each value as its static type says (an `Int` as a number, a struct as a block of
fields, a variant by its tag), and the verifier gives each term the SMT sort its type
says and models each operation on that sort. So the checker's guarantees are premises
of every rule below. Each was probed with programs that break it (all rejected), and the
ones the verifier depends on most also have must-fail tests.

- **Every expression has one type, and every operation gets the types it is defined
  on.** Arithmetic is on `Int` or on `Float`, never mixed and never converted
  implicitly; order comparisons are on `Int`, `Float`, `String` and type parameters
  declared `Ord` only; `==` compares values of one type, never maps, and on a type
  parameter only one declared `Eq` (or `Ord`); indexing is of a `List` or `String`; a field is read from a
  struct that has it; a pattern matches the scrutinee's type; an argument has its
  parameter's type, with each type parameter inferred to one type for the whole call;
  `try` passes on an error of exactly the enclosing function's error type. A program
  that declares its own `Result` (or any type) is checked against its own declaration,
  `try` included.
- **Refinements are only where they are checked.** A refinement can be written on a
  `let` or `var`, a parameter, a result, a field or a type alias, and inside the type
  arguments of `List`, `Option` and generic types (see "Refinements inside type
  arguments"), never inside those of `Map` and `HashMap`, whose values no
  specification can quantify over. Inference never produces one: `[n]` with `n: Nat`
  is a `List<Int>`, and a generic function or struct instantiated at `n` has
  `T = Int`. A refinement inside a type argument names only `it`, and none is the
  argument of a generic type that contains itself (`Tree<Nat>`).
- **A generic function makes no values of its type parameters.** Inside a generic
  function a type parameter `T` is a type of which nothing is known: no literal,
  operation or non-generic function produces a `T`, so every `T` the body has came from
  its parameters, through lists, options, maps, fields and variants that hold `T`s,
  and through calls to other functions that are generic over it (this one included),
  which are bound by the same rule. This is the premise of "Refinements through generic
  functions".
- **Every name means one thing.** No variable, parameter, loop variable, pattern binder
  or quantifier variable is declared while another of that name is in scope (no
  shadowing); a merged import may not declare a name twice; the built-in functions and
  types (`len`, `panic`, `exit`, `Option`, ...) cannot be redeclared, so each call to
  one is the operation the verifier models, and `panic` and `exit` are the only
  functions that never return; a module's private declarations get names of their own;
  no function has the name of a type, so a call is to a function or a constructor, not
  to one for one part of the compiler and the other for another; an enum's variants,
  and a struct's or variant's fields, have distinct names, in generic types as in
  others, so each field has one type. The verifier's state maps each name to one term,
  and the verifier and the code generator resolve every call to the same function. In
  the C a checked build evaluates contracts in, each quantifier's variable has a name of
  its own, so it captures nothing a contract names.
- **Only `var`s change.** `set` and inout arguments need a `var` (an inout parameter
  is one): `let`s, parameters, loop variables and pattern binders never change. A `var`
  is not passed inout twice in one call, nor changed by another argument of a call that
  passes it inout, nor passed inout in a `while` condition, a quantifier, directly as an argument of a `with`, or a
  specification (see "Every change to a variable is seen").
- **Effects are declared, and specifications have none.** A function's `uses` covers
  the effects of everything it calls. A specification may call only specification
  functions: pure (no `uses`), with no inout parameters, with a body of
  `let`, `if`, `match`, `assert` and `return` over specification expressions, and, if
  recursive (directly or through others), with a `decreases` measure. So a
  specification call is a function of its arguments alone, which is how the verifier
  treats it, and evaluating one in a checked build changes nothing.
- **Control flow is complete.** A `match` is exhaustive with pairwise distinct
  patterns (an `else` on `Int` and `String`, and not when an enum's variants are all
  covered, and every enum has a variant); a function with a result cannot reach the end of its body (a loop ends the
  body only if its condition can be false or it has a `break` of its own); nothing
  follows a `return`, `break`, `continue`, `panic` or `exit` in its block; `break` and
  `continue` are in a loop.
- **Specification forms are where they mean something.** `result` is only in
  `ensures`, `it` only in a refinement, `old(x)` only of an inout parameter (in
  `ensures` and invariants), and a measure is an `Int` or a list, struct, enum or
  option value (whose rank is defined) and calls no function of its own function's
  recursive group (see Termination).
- **Literals mean what the verifier says.** An integer literal must fit in 64 bits, so
  its runtime value is the number the verifier reasons with. A `Float` literal must be
  a value a `Float` can hold: one that would be infinity, or `0.0` without being zero,
  is an error, since the verifier orders literals by their decimal values. String and character
  literals have a fixed set of escapes, and the code generator writes every byte back
  explicitly with the string's length, so a literal's bytes (a NUL among them) and
  length are the same at runtime as in the verifier.

## The encoding

Each function is verified on its own, by symbolic execution of its body: every value
gets an SMT term, a *state* maps each variable to its current term and carries the
*path facts* known at that point, and each obligation is a query "path facts and not
goal", which must be unsatisfiable.

**Definitions are consistent.** Facts that hold on every path are asserted globally,
but only about fresh constants (the result of `push`, a literal, a call's result...),
and only facts that some value satisfies whatever else is true: a
fresh constant can always be chosen to satisfy them. Facts that need the operation's
precondition (a slice's length is `to - from`, `char`'s byte is its argument) are path
facts, asserted only after the precondition is proved. Each function's definitions are
checked to be satisfiable before its obligations (an `unsat` there is an internal
error). Quantified content facts (`++`, `push`, `slice`, `set_at`) come after that
check, and are consistent because each describes only the contents of a fresh constant.
The other quantified facts are true of every value: the prelude's (a length is at least
0, a byte is below 256), the float facts (see Floats), the definitions of the structural
equality predicates (a least fixpoint, built one level at a time, see Equality) and the
axioms of specification functions (true of every real value, see below).

**Every field has its own function.** A struct's field is read by an SMT function named
from the struct's and the field's names, and a variant's from the enum's, the variant's
and the field's, each name escaped and joined by `.`, which no escaped name contains;
so no two fields share a function, and each is declared with its own field's sort. As
a guard, the verifier stops with an internal error if any SMT function would be declared
twice with different sorts: Z3 5.3.3 accepts such a pair and chooses between them, which
turned the duplicate variants of a generic enum into a proof of `1 == 2`.

A construction (`S(...)`, a variant with fields, `with`) is the exception: its fields
are path facts, stated after its field refinements are proved, not global ones. A global
fact would describe a value that breaks the refinements wherever the construction cannot
run (on a path whose guard is false, or with an argument that only that path rules
out), and the axioms of specification functions hold only for real values, so together
they could prove anything.

**Values are real.** At runtime every value is a finite tree built bottom-up by
constructors and built-ins; nothing can build a value that breaks its type's field
refinements, because every way of building one checks them: constructors and variant
constructors check each field's refinement, `with` checks the refinements of the fields
it sets and of the fields whose refinements name them, and a generic body that builds a
value of a generic type is checked once for every type argument. The verifier relies on
this in three places: reading a field assumes its refinement; a `match` arm assumes the
variant's field refinements; and a specification being proved assumes the field
refinements of the struct values it names (`struct_hyps`), as hypotheses of the goal
rather than facts, because a term on a path that cannot run need not denote a real
value. `with` also assumes the field refinements of the value it copies, which is real.
And the axioms of a recursive specification function, which state its definition and
postconditions, were proved only for real arguments, so they state them only for
arguments that satisfy its preconditions and whose structs satisfy their field
refinements (and the postconditions only where the result's do too). Unguarded, they
would be false of an unreal argument: for a struct that no value can satisfy, a body
that returns -1 proves `ensures result > 0`, and an axiom saying both of every value is
a contradiction.

**Refinements stay true.** A refinement is checked when a value is stored in a refined
position and assumed when it is read back, and in two places without a fresh check:
at a loop head, for the variables the loop assigns, and in the caller after a call,
for the variables passed inout. Both are sound only if a refinement cannot become false
while its variable is unchanged, which holds because a refinement of a `var` or an
inout parameter may name only variables that cannot change: `let`s and parameters that
are not inout *(checker)*. Field refinements may name sibling fields, but struct values
are immutable, and `with` rechecks the refinements of the fields it leaves when they
name ones it changes.

**Refinements inside type arguments.** `List<Nat>` is a refinement of the list as a
whole: every element in range satisfies `Nat`'s refinement (one quantified formula per
refinement, with the element read as `elem(xs, k)`); `Option<Nat>` says the value is a
`Nat` if the option is `Some`; for an instance of a generic type, each field whose
declared type mentions a refined type parameter gets the refinement that declared type
has with the parameter replaced (a field `items: List<T>` of a `Stack<Nat>` says
`List<Nat>`), under its variant's tag for an enum. These are handled exactly as
refinements of the value itself, at the same places: proved, defined included,
wherever a value is stored where they are declared (a `let`, `var` or `set`, an
argument, a return, a field at a construction or `with`, an inout argument's var after
the call), and assumed where it is read back (a parameter on entry, a call's result and
inout values, a field, a `case` binding, and a var at a loop head, which only `set` and
inout calls change, both checked). Values are immutable, so a list proved to hold
`Nat`s holds them for as long as it exists. A specification function's axioms are
guarded by its parameters' inner refinements too, which its body assumed. Since they
name only `it`, no change to another variable can make them false.

**Refinements through generic functions.** At a call to a generic function, the
verifier takes from each argument's declared type the refinement it gives each type
parameter (`last(xs)` with `xs: List<Nat>`: `T` is refined by `Nat`), and for each such
refinement `R` of a type parameter `T` assumes one implication: if every `T` in the
arguments as passed satisfies `R`, then so does every `T` in the result and in each
inout argument's new value. "Every `T` in" a value is the formula `inner_refs` writes
for the parameter's declared type with `T` refined by `R`, the same formula the rules
above prove and assume. The implication is true of any property `R` because a generic
function makes no value of type `T` *(checker)*: every `T` in its results is one of the
`T`s in its arguments, which satisfies `R` when the antecedent holds. That premise needs
the formula to reach every `T` in the arguments, so no implication is made for a type
parameter that a parameter's or the result's declared type puts inside a `Map` or
`HashMap` (whose values no formula covers) or inside a generic type that contains
itself (which would need a formula about every node); lists, options and the fields
and variants of other generic types are covered completely. `R` must name only `it`,
like any refinement inside a type argument. Where the candidates come from (declared
types of variables, fields, elements and results) does not matter for soundness: the
implication adds no obligation and holds for any `R`.

**Every change to a variable is seen.** A variable changes only by `set` or by being
passed inout, and only a plain variable can be passed inout *(parser)*. The verifier
updates its term at each, and the loop havoc (below) collects them from the whole body,
nested blocks and every expression included. An expression whose evaluation is
conditional, the right operand of `and`, `or` and `implies`, may pass a variable inout:
the variable's term afterwards is "the new value if the operand was evaluated, the old
one otherwise". A quantifier's body runs any number of times, and a `while` condition
once before every iteration, so neither may pass anything inout *(checker)*: a condition
has no effect, which the loop rules rely on. No variable is shadowed *(checker)*, so the state's single
map from names to terms is unambiguous.

## Rules

**Calls.** A call proves the callee's `requires` and parameter refinements for the
arguments, then assumes its `ensures` and return refinement, with `old(x)` the value
passed and `x` a fresh term for each inout argument. This is sound because the callee is
verified to establish those on every return, given those on entry. Recursion makes the
argument circular: for runs that return it is an induction on the depth of the call
tree, which is finite in any run that returns (partial correctness). Arguments are
evaluated in written order, in the verifier and in the generated C alike, and a
variable passed inout may not be changed by another argument of the same call, nor
passed inout twice *(checker)*.

**Branches.** An `if` or `match` verifies each branch from its guard (a `match` arm
from its own pattern only, which is sound because a match's patterns are pairwise
distinct *(checker)*); afterwards the
state assumes that one of the branches that did not end (by `return`, `break`,
`continue` or a call that never returns) was taken, keeps each branch's facts under its
guard, and gives each variable the `ite` of its terms across those branches. A `match` on
an enum or option is exhaustive (its tag is one of the variants'), and one on an `Int`
or `String` must have an `else` *(checker)*, so the assumption that some arm ran holds.
Only `panic` and `exit` are taken never to return, and a program cannot declare
functions with those names *(checker)*. A function with a result cannot reach the end
of its body *(checker)*, so its postconditions are checked only at its `return`s.

**Loops.** At the head of a loop every variable the body may assign gets a fresh term
constrained by its refinement (sound by "Refinements stay true") and the invariants
(proved on entry and at every way back to the head: the end of the body and each
`continue`). After the loop the state is the head's, after the condition (which changes nothing,
so this describes every state the loop can leave in: the values at a `break` satisfy the
invariants and refinements, as the head's do); if the body has no `break` (looking
into nested `if` and `match`, but not nested loops, whose breaks are theirs), the
condition is false there too. A range loop's bounds are evaluated once, before it. A `break` proves the invariants. A range loop's variable is
`lo` on entry and one more on each way back, and after a loop without `break` it is
`hi`, or `lo` if that is larger.
A `for x in xs` loop iterates the list as it was when the loop began (the generated code
holds a reference to it), and `x` is an element of that list.

**Specifications are well defined.** The verifier translates indexing, Int division and
calls in a specification as total functions, but a build with `--check-contracts`
evaluates the specification. So wherever a specification is checked (a parameter
refinement or `requires` on entry, given the ones before it; an `ensures` or result
refinement at each return; an invariant, a loop measure, an `assert`, a stored value's
refinement, a field refinement at a construction, a function's measure on entry), it is
also proved defined: each index
in range, each Int divisor not zero and each call's preconditions true, counting only
the parts that run (the right operand of `and`, `or` and `implies` where the left one
lets it run, a quantifier's body for each value in range). A specification assumed
rather than checked was proved defined where it was checked. In a checked build, a
function called while a specification is evaluated does not check its own contracts:
they are proved, and checking them could recurse forever (a postcondition that calls its
own function).

**Specification functions.** A non-recursive function whose body is `let`, `if`,
`match` and `return` is inlined where a specification calls it. A recursive one is an
uninterpreted function defined by its body, as axioms in three layers so that each use
unfolds it at most twice, and each layer is also given the postconditions; all hold only
where the preconditions do and the arguments are real (see "Values are real"). These axioms are consistent if the function terminates on
every input satisfying its preconditions: then its body defines a unique function, which
satisfies its proved postconditions. So a recursive function may be used in a
specification only with a `decreases` measure *(checker)*, which its own verification
proves decreases, and the axioms are left out of the queries of its own recursive group,
whose proofs establish that termination and so cannot assume it. Groups are the
strongly connected components of the call graph, counting calls in contracts and in the
refinements a proof assumes: those of its parameters, result and annotated locals
(written directly or through a type alias), and the field refinements of the structs and
enums it handles (a node for each type, with edges to the functions its field
refinements call). So specifications can only rely on other groups, which form an
acyclic order. (Which functions are recursive is decided by calls alone.)

**Termination.** A loop measure is proved non-negative at the top of each iteration
and smaller at the end of the body and at each `continue`. A call within the caller's
recursive group proves the callee's measure, on the arguments as passed, smaller than
the caller's, which is non-negative; since every call in a cycle of the group decreases
the same well-founded quantity, no run recurses forever. A structural measure is a
value's rank, which the verifier relates only as a value's real height is related:
a variant's fields and a list's elements are smaller than the value, and a struct's
fields no larger. These facts are stated for the parts the code reads, so every rank
fact is true of heights, and a rank proved smaller is a height that is smaller.
A lexicographic measure `decreases M1, ..., Mn` is proved smaller in the order on
tuples where some part is smaller and was non-negative, and every part before it is
unchanged; for a loop this one condition replaces the two above. The order is
well-founded: in a descending chain the first part never grows and can drop only from
a non-negative value, so finitely often; once it stops, the same holds of the second
part; and so on. Within a recursive group measures may have different lengths, and a
call compares the parts both have. That is still well-founded: in an infinite chain of
calls the first part is eventually constant, from then on every call is between
members with at least two parts and its second part never grows, and so on, until a
call must decrease a part past the length of one of its two measures. With one part,
the condition is the one above, and the SMT is unchanged.
A measure calls no function of its own group *(checker)*: within the group's queries
such a function has no axioms, so it is known only through what the group's calls
assume of it, and a measure built from it would rest on the termination it is meant to
prove. A measure is therefore a quantity defined outside the group, by functions that
terminate before the group is considered. A loop's measure needs no such rule: it may
call only specification functions, and none of those is in the group of a function
with a loop, since a specification function calls only specification functions, which
have no loops.

**Generics.** A generic function is verified once, with each type parameter an
uninterpreted sort about which nothing is known, and its equality an undefined
predicate. A proof that holds for every interpretation of the sort holds for every type
argument, so the contract holds for every instance. `==` on a type that holds a type
parameter needs the parameter to be declared `T: Eq` *(checker)*, and every type
argument for such a parameter holds no float and no map, and a type parameter given for
it is itself declared `Eq` *(checker, at each call)*. Runtime `==` on such types is structural equality over
integers, booleans, strings and tags, which is an equivalence relation; so the
verifier's assumptions about `T`'s equality (reflexive, symmetric, transitive) hold of
every instance, and interpreting `T`'s equality as the runtime one satisfies them.
Likewise `<`, `<=`, `>` and `>=` on a type parameter need it declared `T: Ord`
*(checker)*, whose type arguments are `Int`, `String` or a type parameter declared `Ord`
*(checker, at each call)*. The verifier orders `T` through an uninterpreted key in the
reals, with `a == b` exactly when the keys are equal. Each instance's runtime order is a
strict total order on a countable set whose equality is identity (integers, or byte
strings in lexicographic order), and every countable total order embeds in the
rationals, so interpreting the key as such an embedding satisfies everything the
verifier assumes. A type parameter used as a map key must be declared `Ord`
*(checker)*. A generic struct's or enum's type parameters may have the same bounds,
and every type argument written or inferred for them is checked as a call's is
*(checker)*; inside the declaration, comparisons and map keys need the bounds as in a
function *(checker, once, for the declaration's own parameters)*. So a field refinement
that compares values of a bounded parameter is translated, in any function, with the
order or equality of what the parameter stands for there: a type argument, or a type
parameter of that function with the same bound, whose order and equality are those
described above.

A generic specification function is translated per instance: the instance's own copy of
the body, type-checked with the instance's types (concrete, or another generic
function's type parameters), is inlined or defined by axioms exactly as a non-generic
specification function's body is, and its `==` is that of the type argument, as at
runtime. That copy is the code the instance runs, so it denotes the same function. The
axioms of a recursive one are consistent because the instance terminates: the generic
declaration's measure was proved to decrease for every type argument, by the generic
verification. Its postconditions, which the axioms also state, were proved there too. An
instance belongs to its generic declaration's recursive group (calls to instances are
edges to the declaration), so its axioms are left out of that group's queries, as for
any other function.

**Floats.** A `Float` is known only by whether it is a NaN and, if not, by its position
in the order of doubles. Comparisons are defined through these, and the only other facts
are those true of IEEE doubles under any rounding: the exact values of small whole
literals, the order of literals, and monotonicity or exactness of negation, `abs_float`,
`floor`, `ceil`, `sqrt` and `int_to_float`. Arithmetic results are otherwise unknown.
The generated C performs each operation as written, without fused multiply-add, so the
double computed is the one the program describes.

**Equality.** `==` is equality of the logic on `Int` and `Bool` and equality of terms on
`String`, and on other types either equality of terms or a structural predicate defined
one level at a time. Every fact used is true of the runtime's equality: equal terms
denote the same value, and equal values have equal parts. Nothing is asserted that would
make two terms unequal unless their contents differ.

**String order.** `<` on strings is translated through `skey`, an uninterpreted function
from strings to the reals, and `skey_inv`, stated to undo it (so different strings have
different keys), with the keys of each pair of literals the query uses ordered as their
bytes are. The runtime compares strings byte by byte, lexicographically (`vstr_cmp`),
a strict total order on a countable set, so an order embedding into the rationals
exists; interpreting `skey` as one (and every other value's key as a distinct
irrational) satisfies these facts.

## The cache

A function's queries are not sent to Z3 again when its verification key is in the
user's proof store (`~/.cache/vow`, or `$VOW_CACHE`). The key is a hash of the verifier
version and of exactly what the proof sends: the function's definitions, each
obligation with the facts of its path, and the declarations of the shared symbols
they name. The queries are generated on every run, so nothing has to list what a
proof depends on: a change to a callee's
contract, a type's refinement, a specification function's body or the function's
recursive group changes the queries, and so the key. Earlier keys hashed a list of
such dependencies, and twice the list missed one (see the history below). What the key
does not cover is outside the queries: the two fixed axioms every script starts with
and Z3's options, which change only with the verifier version, and the version of Z3
itself. The verifier version changes whenever the SMT the verifier emits does
(`tests/fingerprint.sh` enforces this), so a result proved by an older verifier, which
may have had a bug since fixed, is proved again. `tests/cache/` edits programs between
two checks with the cache on, and `tests/run.sh` checks which functions are proved
again after each of a series of edits to `tests/reuse/main.vow`. A run with
`VOW_SMT_V03` set (the v0.3 encoding, kept for `tests/differential.sh`) neither reads
the store nor adds to it.

The store is trusted: a file in it says that a query was proved, and vowc believes it.
It belongs to the user and is written only after Z3 has proved every obligation of a
function. Until v0.9.9 the keys were kept in a file beside each program, so a
repository could carry, and a clone would believe, keys that nothing had proved; no
file in a source tree is read now. One store for every program means many more keys
are compared, so a key is 128 bits (it was 64). Two different queries with the same
key would share a proof; the hash is not cryptographic, and nothing defends against
queries built to collide, which is the same trust as writing to the store.

## Known limits

- Termination is proved only where measures are given; elsewhere contracts hold for
  runs that return.
- `--check-contracts` does not check the contracts of functions called while a
  specification is evaluated. It checks a structural measure by the value's height,
  which is one rank the verifier's facts allow, not the only one. It evaluates the
  arithmetic written in a specification in 128 bits; past that, and in the functions a
  specification calls (64 bits), it stops with `cannot check ...` or an overflow, and
  that specification goes unchecked on that run.
- Integer arithmetic is proved for mathematical integers; a run that overflows traps.
- Nothing is proved about memory. A measure shows that a recursion ends, not that the
  stack is deep enough for it: a run that needs more stack or more memory than there
  is panics (`stack overflow`, `out of memory`), and makes no claim from there on.
- The argument above is informal. The rules it lists are the verifier's; a rule the
  verifier applies but that is missing here is a gap in this document, and should be
  treated as a possible soundness bug until it is argued.
- The checker's guarantees are stated, and each was probed, but the type system has no
  proof of type safety.

## How it is tested

- **Must-fail tests** (`tests/fail/`): programs that must be rejected, each with the
  message expected. Every soundness bug found becomes one.
- **Checked builds**: `make test` builds every test program, example and benchmark,
  and the compiler (verifying and compiling itself), with `--check-contracts` under the
  debug runtime. A verified program cannot fail a check, so a failure is a bug.
- **Mutation fuzzing** (`tests/fuzz.py`, `make fuzz` and `make fuzz-compiler`): small
  changes to verified programs, modules, benchmarks and the compiler's own source; a
  mutant that verifies and then fails a runtime check is a soundness bug. With the check
  that loop invariants are preserved deliberately removed, it finds the hole within a
  few hundred mutants.
- **Generated programs** (`tests/genfuzz.py`, `make fuzz-gen`): random well-typed
  programs full of contracts (refined aliases, structs and enums, recursive and mutually
  recursive specification functions, inout parameters with `old`, loops with invariants
  and measures, quantifiers, floats, refined lists and options, calls to generic
  functions bound to refined types, and generic specification functions, recursive
  among them, called in contracts). Each contract the verifier rejects is removed until
  the program verifies; then `main` calls every function over a grid of inputs with
  contract checks on, and a failed check, or a checked build that hangs or crashes where
  the plain build runs, is a soundness bug (`tests/reduce.py` shrinks one to a small
  program). Run against v0.9.2, it finds four of the six bug classes the review found;
  with the check of refinements inside type arguments removed, or with refinements
  through generic functions assumed unconditionally or through maps, it finds each
  hole within a few hundred programs.
- **Differential testing**: the frozen Rust bootstrap verifier and the self-hosted one
  must emit identical SMT for every program in the v0.3 language.

## Soundness bugs found

Each was a rule that assumed something again where the check that justified it did not
reach. Each now has a test.

- v0.9.1: a refinement of a `var` or inout parameter that named another changing
  variable was assumed again at loop heads and after calls, after a change to the
  other variable had made it false (`tests/fail/refine_var_dep.vow`,
  `refine_inout_dep.vow`).
- After v0.9.1: a variable passed inout on the right of `and`, `or` or `implies` kept
  its old term (`tests/fail/inout_and.vow`, `tests/run/short_circuit.vow`), and one
  passed inout in a quantifier body was not modelled at all (`inout_forall.vow`).
- After v0.9.1: a function's cached proof was reused after an edit elsewhere made it part
  of a recursive group, skipping the measure obligations of its calls into the group
  (`tests/cache/group`).

The independent review after v0.9.2 found six more:

- A `Float` literal's exponent was read by its length, not its value, so `1.0e-0000001`
  (0.1) was taken for 10^-1000000 and ordered below `0.05`; that proved false facts, an
  out-of-range index among them (`tests/fail/float_exp_zeros.vow`).
- A variable passed inout in a `while` condition kept its old term at the loop head; a
  `break` left with the state after the condition; and a measure taken after the
  condition could be raised again by it, so a loop proved to terminate did not
  (`inout_while.vow`).
- A construction's fields were global facts, so outside the path that built a value
  (or for an argument its refinement ruled out) the axioms of a specification function,
  true only of real values, proved anything (`unreal_struct.vow`).
- A call in the refinement of a type alias was not an edge of the call graph, so two
  functions proved their postconditions from each other's (`alias_cycle.vow`).
- Specifications were not proved defined: an index out of range, a zero divisor or a
  call breaking its callee's precondition made a checked build fail
  (`spec_index.vow`, `spec_div.vow`, `spec_pre.vow`).
- In a checked build, a postcondition that called its own function recursed forever
  (`tests/run/contract_self.vow`).

The program generator found one more after v0.9.3:

- The axioms of a specification function over a struct were not limited to real
  arguments. When no value could satisfy the struct's field refinements, its
  postconditions were proved vacuously, the axioms contradicted each other, and any
  specification naming the function (a loop measure) proved anything
  (`empty_struct_axiom.vow`).

The follow-ups left open by the review after v0.9.2 were closed after v0.9.6. None was
unsound, but:

- A field's SMT function was named by joining names with `_`, so struct `A_b`'s field
  `c` and struct `A`'s field `b_c` shared one; with different sorts Z3 rejected the
  query, so a correct program could not be verified (`tests/run/field_names.vow`).
  With the same sort the sharing was harmless, since no value has both types.
- A measure could call a function of its own recursive group, whose axioms the group's
  queries leave out. No circular proof was found (the measure's value on entry is then
  unknown, so the obligations fail), but the argument was fragile, and such a measure is
  now an error (`measure_own_group.vow`, `measure_self.vow`).
- The cache key left out whether the program has structural measures, which add rank
  facts to every query. Those facts are true, so a cached proof stayed valid, but the
  key now covers them.

A second independent review, of the type checker against "What the checker
guarantees", after v0.9.6 found:

- Generic enums and structs skipped the checks that their variants and fields have
  distinct names and are not inout. With two variants `A`, a constructor took one and a
  `case` the other, the field's SMT function was declared with two sorts, Z3 5.3.3 chose
  the wrong one, and `assert 1 == 2` was proved (`generic_dup_variant.vow`,
  `generic_dup_field.vow`, `generic_inout_field.vow`).
- A function could have the name of a generic struct. The checker took `P(...)` for the
  constructor, while the search for specification functions took it for the function,
  so a function building a `P` became a specification function whose translation
  treated the construction as `value_or`, proving two different values equal
  (`fn_type_name.vow`).
- A quantifier's variable was written into the C under its own name, so in a checked
  build it captured the refined variable, a field, a parameter or a caller's variable
  of the same name: checks failed on verified programs, one segfaulted, and some C did
  not compile (`tests/run/quantifier_names.vow`). Plain builds were unaffected.
- Fields of generic declarations skipped the check that refuses a refined recursive
  type (`Tree<Nat>`), and one could also be inferred through generic calls; either sent
  the verifier into unbounded recursion (`refined_recursive_generic_field.vow`,
  `tests/run/refined_inferred_tree.vow`).
- An enum with no variants allowed a `match` with no arms, which the verifier could not
  translate (`enum_empty.vow`).
- A function named `Result` removed the prelude's `Result` (`fn_named_result.vow`), and
  a program declaring its own `Result` could not import `std/json`
  (`tests/run/own_result.vow`); `try` accepted any enum with `Ok` and `Err` variants
  (`try_other_enum.vow`).
