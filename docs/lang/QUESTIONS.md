# Open Questions

Language design decisions that have not been made yet — places where the
compiler already does *something*, but the language has not said what the
right thing is.

This is deliberately separate from the two other lists:

| List | Holds |
| :-- | :-- |
| [`BUGS.md`](../BUGS.md) | the compiler does not do what the language says |
| [`DOUBTS.md`](../DOUBTS.md) | the implementation works but is the wrong shape inside |
| here | the **language** has not decided, so there is nothing to be wrong about yet |

A question is referred to as `QUESTION#4` — the tag its heading carries — the
same way a bug is `BUG#20`, so copying the tag out of any mention finds the
entry. The number is permanent: it is never reused or renumbered.

A question leaves this page when it is answered: the answer goes into the
reference page it belongs to, and whatever the compiler does differently
becomes an ordinary entry in `BUGS.md`.

Unlike the reference pages, entries here are not Form/Semantics/Examples.
Each one states the question, what the compiler happens to do today, the
options with their consequences, and what an answer would touch.

---

## QUESTION#1: Should a function return something by default?

**Question.** Must every non-`Unit` function return a value on every path,
or is falling off the end legal — with the language supplying a default
value?

`Unit` functions are not in question: they may end without `return`, and
that is settled.

### Where it stands today

A missing `return` is a **warning** (`expected return operator at end`),
and the frontend then appends a `return` of the **default value** of the
return type, so every backend gives the same answer:

```modest
func maybe (a: Int32) -> Int32 {
	if a > 0 {
		return 111
	}
}

printf("%d\n", maybe(0))  // 0 everywhere
```

That makes the behaviour uniform, but it does not answer the question —
it is option C below, taken so the divergence would stop costing anything
while the question is open. Two things about the current state are worth
knowing before deciding, because both are consequences of not having
decided:

- **The check is syntactic, not flow-based.** It asks whether the last
    statement of the body is a `return`, nothing more. So a function whose
    every path demonstrably returns still gets the warning — and an
    unreachable `return` appended after it:

    ```modest
    func sign (a: Int32) -> Int32 {
    	if a > 0 {
    		return 1
    	} else {
    		return 0
    	}
    }  // warning, though no path falls through

    func spin () -> Int32 {
    	while true {
    		return 1
    	}
    }  // warning, though the body cannot be left
    ```

- **The default value is the language's, not a backend's.** It is built
    in the frontend, exactly as a written `T {}` / `T []` / `0` would be,
    which is why a record return type gets its fields' own defaults rather
    than zeroed storage:

    ```modest
    type Marked = {
    	tag: Int32 = 7
    	n: Int32
    }

    func makeMarked (a: Int32) -> Marked {
    	if a > 0 {
    		return Marked {tag = 1, n = 2}
    	}
    }  // falls through to Marked {} = {7, 0}
    ```

    Covered by `tests/lang/stmt/return/basic.modest`.

### Options

**A. Make it an error.** Every non-`Unit` function must return on every
path. Nothing falls off the end, so backends have nothing to disagree
about and no default value is ever needed.

- Fits a language that already refuses to guess elsewhere: no implicit
  numeric conversion, no implicit `Bool`, no implicit widening.
- Costs nothing at runtime.
- Requires the check to become real reachability analysis. The two
  examples above must stop warning, or the error would reject correct
  programs — this is the actual work in this option.

**B. Make the default explicit and legal.** Falling off the end returns
the type's default value, as a defined language rule.

- The machinery is already there (option C below built it); what is left
  is the language's word for it — dropping the warning and saying in the
  reference that this is a legal thing to write.
- Makes a silently incomplete function a legal thing to write, which is
  the part worth weighing: the warning exists because that is usually a
  mistake.

**C. Keep the warning, just make the backends agree.** The smallest
change: pick one behaviour and implement it once. **This is what the
compiler does today** — the frontend appends the default `return`, so
there is nothing left for a backend to decide.

- Closes the divergence without deciding anything.
- Leaves a construct that is only warned about, and whose value the
  reference has to describe without blessing — the state this list exists
  to get out of.

### What an answer touches

- [`stmt/return.md`](./stmt/return.md) — currently documents the warning
  and the default `return` that follows it
- the end-of-body check in `semantic/def_func.py`, under either option: option A
  replaces it with reachability analysis, option B drops the warning
- `tests/lang/stmt/return/basic.modest` — pins down today's behaviour

---

## QUESTION#3: Should `NatX` accept a `CharY` source?

**Question.** A `CharX` is a code unit — a number in an encoding. Ordering
it is settled: `<` `>` `<=` `>=` are rejected on `Char`, because comparing
characters means nothing without a collation, and the language does not
guess ([`type/base.md`](./type/base.md),
[`value/binary.md`](./value/binary.md)). What is *not* settled is the way
out: to compare two code units by their numeric value, should
`Nat8 c` be enough, or is the trip through `WordX` the point?

### Where it stands today

`WordX` is the only safe target a `CharY` has, and it is a one-way street.
Reading a code unit as a number takes two constructions:

```modest
const zero: Char8 = '0'
const nine: Char8 = '9'

func isDigit (c: Char8) -> Bool {
	return Nat8 Word8 c >= Nat8 Word8 zero and Nat8 Word8 c <= Nat8 Word8 nine
}
```

What each direction does today:

| Construction | Result |
| :-- | :-- |
| `Word8 c` | safe |
| `Nat8 c` | `cannot construct 'Nat8' from 'Char8' value` |
| `Int32 c` | `cannot construct 'Int32' from 'Char8' value` |
| `unsafe(Nat8 c)` | rejected too — there is no escape hatch at all |
| `Char8 w` (`WordX`), `Char8 65` (literal) | safe |
| `Char8 n` (`NatX`) | needs `unsafe`, and then works |

Two things follow from that table. The first is the cost: a range test
over characters — the most ordinary thing anyone does with them — spends
two constructions per operand, and the expression stops reading like what
it means. The second is that the ban is asymmetric in a way nobody chose:
`Nat` reaches `Char` through `unsafe`, while `Char` cannot reach `Nat`
even through `unsafe`.

The library already writes the numeric-ordering idiom for `Word`, and it
is the one this question would extend to `Char`:

```modest
if Nat32 x <= Nat32 0x0000007F {  // lib/misc/utf.modest
```

### Options

**A. Allow `NatX ← CharY`(Y≤X), safe.** The mirror of the `WordX ← CharY`
rule that already exists.

- `isDigit` becomes `Nat8 c >= Nat8 zero and Nat8 c <= Nat8 nine`.
- Adds no capability: the value is reachable today through `WordX`, only
  longer. Nothing becomes expressible that was not.
- Keeps the ordering ban doing its job — the conversion is still written
  out, and it still says "I mean the number".
- Leaves open whether `IntX ← CharY` follows. A code unit is never
  negative, so `NatX` alone is defensible, but then `Int` is the odd one
  out of the three.

**B. Leave it as it is.** The two-step conversion *is* the statement: bit
pattern first, quantity second.

- Costs nothing to implement, and keeps `CharX` maximally apart from the
  numeric types.
- But the ritual is not one the language asks for anywhere else, and the
  `unsafe` asymmetry above stays unexplained.

**C. Make `CharX` an ordinary member of the numeric conversion family** —
`NatX` and `IntX` both accept it, and `CharX` accepts them back safely
instead of through `unsafe`.

- The most symmetric table, and the shortest rule to state.
- Also the loosest: `Char8 n` silently accepting any `Nat8` is exactly
  what the current `unsafe` requirement is there to slow down.

### What an answer touches

- the construction table in [`value/cons.md`](./value/cons.md) and in
  [`CHEATSHEET.md`](../CHEATSHEET.md)
- `value_nat_can` / `value_int_can` in the semantic pass, under A and C
- [`type/base.md`](./type/base.md) — says "no ordering on `Char`, convert
  explicitly", without saying to what
- a test: the accepted conversions are observable; the rejected ones are
  compile errors and stay outside the suite

### Related

- [`value/binary.md`](./value/binary.md) — ordering is IntX, NatX, FloatX
- [`type/base.md`](./type/base.md) — the strict split between the classes

---

## QUESTION#4: Does `and` / `or` evaluate the right operand when the left one decides?

**Question.** Is short-circuit evaluation part of the language? `false and
f()` and `true or f()` already know their answer from the left operand
alone — may the right one be skipped, must it be skipped, or is it
unspecified?

### Where it stands today

The backends disagree, and the program can tell:

```modest
var calls: Int32 = 0

func mark (v: Bool) -> Bool {
	calls = calls + 1
	return v
}

calls = 0
let r = mark(false) and mark(true)  // c11: calls = 1    llvm: calls = 2
```

Each backend inherits the behaviour of what it emits, and neither chose it:

- The C backend emits `mark(false) && mark(true)`, and C's `&&` is
    short-circuiting by definition — the second call does not happen.
- The LLVM backend emits the two calls as instructions and then an `and`
    of their results:

    ```llvm
    %2 = call %Bool @mark(%Bool 0)
    %3 = call %Bool @mark(%Bool 1)
    %4 = and %Bool %2, %3
    ```

    Both calls happen, always. Short-circuiting in LLVM IR needs branches
    and a `phi`, which is a shape the backend does not build today.

`docs/lang/value/binary.md` says only that `and` / `or` take Bool operands
and give a Bool.

### Options

**A. Guarantee short-circuit.** The right operand is evaluated only if the
left one does not settle the answer — the rule C, Go and Swift all have.

- Makes the guard idiom legal: `p != nil and p.field == 1`, `i < len and
  arr[i] == x`. Without it, both are a crash waiting for the wrong input,
  and a language with pointers and no bounds checking needs them.
- The LLVM backend has to emit a branch and a `phi` for every `and` / `or`
  whose right operand is not already a value — the actual work in this
  option.

**B. Guarantee that both operands are evaluated.** The simpler rule to
state, and the one that makes `and` symmetric with `&`.

- The C backend then has to stop delegating: both operands into
  temporaries, then `&&`, or plain `&` on two Bools.
- Costs the guard idiom above, and makes every `and` pay for the right
  operand even when the left one already decided.
- Nothing else in the language works this way — `if` does not evaluate the
  branch it does not take.

**C. Leave it unspecified.** Cheapest, and the trap
[evaluation order](./value/README.md#evaluation-order) was settled to
avoid: the same program behaves differently under the two backends, and the
difference only shows when an operand has a side effect — which is exactly
when it hurts.

### What an answer touches

- [`value/binary.md`](./value/binary.md) — says nothing about evaluation
  today
- the LLVM backend, under option A; the C backend, under option B
- `tests/lang/value/binary/logical.modest` — written to avoid the question
  entirely, and the place a decision would be pinned down

### Related

- [evaluation order](./value/README.md#evaluation-order) — the same shape,
  for argument order, settled as left to right as written
- question 1 above — backends disagreeing about unstated behaviour

---

## QUESTION#5: Should `<<` `>>` `&` move down to the multiplicative level?

**Question.** Level 4 currently holds `+` `-` together with `&` `|` `^`
`<<` `>>`. Go and Swift split that group differently — the shifts and `&`
go down with `*` `/` `%`, and only `|` and `^` stay with `+` `-`. Both
arrangements have five binary levels; the difference is which chains a
reader can write without parentheses and get what a C habit expects.

### Where it stands today

Everything bitwise is on level 4 with no order inside it, and a chain that
mixes two kinds is refused ([`value/README.md`](./value/README.md)):

```modest
let m = a | b & c    // error: required parentheses
let m = (a | b) & c  // says which one
```

That refusal is what makes the question cheap to leave open: since no
mixed chain compiles, nothing in the tree can depend on how the level
orders itself, and moving the operators later would not change the meaning
of any program that compiles today. It would only turn some of the
currently rejected lines back into legal ones.

The other half of the C fix is already settled and is not in question:
the comparisons sit *above* the bitwise operators, so `crc & 0x1 != 0x0` means
`(crc & 0x1) != 0x0` and needs no parentheses. Both arrangements keep that.

### The options

**A. Leave the flat level and keep refusing mixed chains.** One rule to
state — "different bitwise operators need parentheses" — and it holds
without exceptions.

- A reader never has to know an order, because there is none to know.
- Every mixed chain costs two characters, including the ones C would have
  read the same way: `a & b | c` groups identically in both languages and
  is still rejected.
- The refusal is a Modest-only rule. Code moved from C compiles or does
  not, but never changes meaning silently — which is the point.

**B. Adopt the Go/Swift split** — `<<` `>>` `&` to level 5, `|` `^` stay
on level 4.

- Every unparenthesised bitwise chain then groups exactly as in C, so a
  reader coming from C is never wrong and the `required parentheses` rule
  for the bitwise operators can be dropped.
- Costs an order that has to be remembered again, and it is the C order,
  including the part of it that was never intuitive: `&` tighter than `^`
  tighter than `|`.
- `a | b & c` becomes legal and means `a | (b & c)` — so this direction is
  only open while option A keeps such lines out of the tree.

**C. Split, and keep the refusal on top of it.** The order exists, but a
mixed chain still asks for parentheses.

- The order then only decides what parenthesised code means, which it
  already does — so the level assignment stops being observable at all,
  and the question becomes one about the grammar rather than the language.

### What an answer touches

- the precedence table in [`value/README.md`](./value/README.md) and in
  [`CHEATSHEET.md`](../CHEATSHEET.md)
- [`EBNF.txt`](../EBNF.txt) — `expr_4`, and a new level under B and C
- `expr_value_4` in `src/parser.py`, and `bitwise_kind_of_op` there under B
- `tests/lang/value/binary/precedence.modest` and
  `reject_bitwise_mix.modest` — the latter is what would shrink under B

### Related

- [`value/binary.md`](./value/binary.md) — which types each group takes,
  which is why arithmetic and bitwise can share a level at all

---

## QUESTION#6: What does a numeric construction give when the value does not fit?

**Question.** `Int8 f` where `f: Float64` holds ten billion, `Int32 x` where
`x: Fixed64` holds a million, `Fixed32 i` where `i: Int64` holds a million:
the construction is explicit and legal, the width of the source says
nothing about whether the value fits, and only the value at run time
decides. What is the result when it does not fit?

### Where it stands today

Undefined — [`UB#3`](../UB.md). A constant source is checked at compile
time (`integer overflow`, `fixed point overflow`); a run-time one is
converted with whatever the backend emits:

- `FloatY → IntX/NatX`: `(int8_t)f` in C, `fptosi` / `fptoui` in LLVM. Out
  of range — and NaN — is UB in C and `poison` in LLVM, so the backends
  may disagree.
- `FixedY → IntX/NatX`: the integer part is computed in the width of the
  source and then truncated to X bits — wraps in practice.
- `IntY/NatY → FixedX`: the C helper is called at the target width
  (`__fixed32_from_int32`) — the source is truncated first, then
  multiplied by the scale with a signed overflow, which is UB in C. LLVM
  truncates and multiplies without `nsw` — a defined wrap.
- `FloatY → FixedX`: the same `fptosi` as above, after scaling.

`FloatY → FloatX` is not in question: IEEE 754 already says it gives an
infinity.

### Options

**A. Leave it undefined.** What there is today, written down.

- Free, and it is what C does.
- The same program may behave differently under the two backends, and a
  conversion that "works" today may stop working at a higher optimisation
  level — LLVM is free to assume `poison` never happens.

**B. Saturate.** Out of range gives the nearest edge of the target type,
NaN gives 0 — what `as` does in Rust.

- Defined on every backend and every target. Rounding code that clamps by
  hand (`if f > 127.0 { ... }`) becomes unnecessary.
- LLVM has it ready: `llvm.fptosi.sat.*` / `llvm.fptoui.sat.*`. C needs a
  small helper per pair of types, and the Fixed paths need compares.
- Costs a few instructions per conversion — on a target without an FPU,
  where every float operation is a library call anyway, next to nothing;
  in a hot loop on a target with one, measurable.
- Gives `unsafe` a meaning for these pairs: explicit saturates, `unsafe`
  is the bare conversion with option A's semantics, for code that has
  already checked the range.

**C. Trap.** Out of range stops the program.

- The most honest answer, but a trap path on every conversion and no good
  story for embedded code, which is half of what the language is for.

### What an answer touches

- [`value/cons.md`](./value/cons.md) — the conversion rules
- [`UB.md`](../UB.md) — `UB#3` goes away under B and C, or shrinks to the
  `unsafe` form under B
- the conversion code of both backends, and the Fixed helpers in the C
  runtime (`__fixedX_from_*`, `__fixedX_to_*`)

### Related

- BUG#35 (fixed) — the backends used to disagree about `!=` on a NaN

---

## QUESTION#7: What does copying between two VLAs of different lengths do?

**Question.** For fixed arrays the length is part of the type and the
rules are static: `[N]T` takes `[N]T` implicitly, a shorter `[M]T` only by
explicit construction (zero-filled tail), never a longer one. Between two
VLAs the lengths are known only at run time. What does `a = b` do when
they differ?

```modest
var a: [n]Int32
var b: [m]Int32
a = b  // n != m?
```

A VLA and a fixed array are already decided: they are different types
and are not copied into each other at all (see
[array](./type/array.md#variable-length-arrays)).

### Where it stands today

Accepted, and copies as many bytes as the *destination* holds —
`memcpy(&a, &b, sizeof(int32_t) * n)`:

- destination shorter — the source is cut silently;
- destination longer — the copy reads past the end of the source.

A slice with run-time bounds behaves the same way, whatever it is
copied to or from, and there a mismatch is already undefined
([`UB#1`](../UB.md)).

### Options

**A. Undefined unless the lengths match** — what a slice already is
(`UB#1`); a new `UB#` next to it, or `UB#1` widened to cover VLAs.

- Nothing to emit; the compiler stays as it is.
- The reads past the end are real — the silent cut is the friendlier of
  the two outcomes.

**B. Trap on a mismatch.** A run-time compare before the copy.

- One compare per copy, only where a VLA is involved.
- Same objection as for any trap in embedded code.

**C. Copy the shorter length, zero-fill the rest** — what explicit
construction of a longer fixed array already does.

- Never reads past the source; but silently loses data when the
  destination is shorter, which the fixed-array rules never allow.
- Fits only if it requires explicit construction (`[n]Int32 b`), as for
  fixed arrays; implicit `a = b` would then need equal lengths — back to
  A or B for that case.

### What an answer touches

- [`type/array.md`](./type/array.md) — "Variable-length arrays"
- [`value/cons.md`](./value/cons.md) — array construction rules
- the array copy in both backends, and the generic literal into a VLA,
  which needs the same answer for a literal of the wrong length.  For now
  (BUG#112, BUG#115) the literal is copied min(L, n) items at every
  level and the rest of the VLA is zero-filled — option C, taken only because it never reads or writes
  past either end, not as the answer

---

## QUESTION#8: What does a negative value known at compile time give in NatX?

**Question.** `IntY → NatX` is `abs()`, and so are `FloatY → NatX` and
`FixedY → NatX` after truncation. For a value at run time that is the
rule, written down. But when the value is known at compile time and is
negative, should the compiler still take `abs()` quietly, or say that a
negative value does not fit `NatX`?

```modest
const x: Int8 = -1
var a = Nat8 x                  // 1, or an error?
var b = Nat8 (Fixed32 -2.75)    // 2, or an error?
var c = Nat8 -1                 // an error (generic, settled)
```

### Where it stands today

Split by the type of the source:

- a **generic** value (`Integer`, `Rational`) is an error, implicitly,
  explicitly and under `unsafe`: it has no signed type to take `abs()`
  of, and the backends used to disagree on it (BUG#145, fixed — C wrapped
  `-1` to 255, LLVM gave 1);
- a **typed** constant (`IntY`, `FloatY`, `FixedY`) gives `abs()`,
  folded at compile time — so `Nat8 x` gives the same for `const x` as
  for `var x`.

The split is a deliberate stop-gap, not a decision: the line runs where
it did least damage while fixing BUG#145.

### Options

**A. Keep the split.** What there is today, written down.

- A constant and a variable of the same type behave the same — folding
  never changes what a program means.
- But `Nat8 -1` is an error while `Nat8 (Int8 -1)` is 1: the visible
  difference between the two is only a type in the middle.

**B. Every known negative value is an error.** Typed constants too.

- Consistent with how a known overflow is treated everywhere else
  (`Int8 200`, `Nat8 300.0` are errors, not wraps).
- `Nat8 x` would then compile for `var x` and fail for `const x` with
  the same value — folding starts to decide what is legal. Tests that
  pin `abs()` on constants would turn into reject tests:
  `type/fixed/comptime`, `type/float/nat_magnitude`,
  `type/float/nat_negative`, `value/cons/reject_fractional_to_int_overflow`.

**C. Rethink `IntY → NatX` itself.** The quiet `abs()` is the dark corner
this question sits in. Alternatives: a negative source is out of range
like any other overflow (and then QUESTION#6 decides what happens at run
time — undefined, saturate to 0, or trap); `abs()` only when written out;
bit reinterpretation only under `unsafe`.

- Removes the split at its root: known negative → error, run-time
  negative → whatever QUESTION#6 says.
- The largest change: every `NatX` construction from a signed source in
  the library and the examples needs a look, and both backends lose the
  `abs()` they emit today.

### What an answer touches

- [`value/cons.md`](./value/cons.md) — the `IntY → NatX` rule
- [`CHEATSHEET.md`](../CHEATSHEET.md) — the conversion table and the
  notes under it
- `value_nat_cons` (`src/semantic/cons/nat.py`) — the generic-only check
- the `abs()` emitted by both backends for `IntY → NatX` (option C)

### Related

- QUESTION#6 — what a run-time value that does not fit gives
- BUG#145 (fixed) — `tests/lang/value/literal/nat_negative_reject.modest`
