# Generic Types

A *generic type* is the compile-time type of a literal or constant
expression. Generic values exist only at compile time; at a use site they
implicitly construct a value of the required concrete type.

## Syntax

| Generic type | Produced by | Implicitly converts to |
| :--- | :--- | :--- |
| `Integer` | `0`, `42`, `1_000` | IntX, NatX, FloatX, FixedX (width permitting) |
| `GenericWord` | `0xFF`, `0x0F` | WordX at least as wide as written |
| `Rational` | `3.14`, `0.5` | FloatX, FixedX |
| `String` | `"abc"`, `'abc'` | `[N]CharX` arrays (see [array](./array.md)), `StrX`, and `CharX` if the length is exactly 1 |
| generic char | `"A"[0]` | CharX |
| generic array | `[1, 2, 3]` | same-size array of compatible element type |
| generic record | `{x=1, y=2}` | record with the same fields |

## Semantics

- A decimal literal is a number, `Integer`. It tracks a width: the
  fewest bits that hold the value, and never fewer than one —
  `Integer(6)` for `42`, `Integer(1)` for `0`; arithmetic gives the width
  of its result the same way. No width is rounded up to 8/16/32 bits.
  `Integer` has arithmetic and ordering, but no bitwise operators: a
  number is not a bit pattern (see [binary](../value/binary.md)). For
  the same reason it goes into a `WordX` only explicitly, by its value:
  `Word8 255`, `Word32 -1`; `var w: Word8 = 0` and `w == 1` are errors.
- Into `IntX` and `NatX` the value is what has to fit, sign included:
  `var a: Int8 = 127` is fine, `var a: Int8 = 200` is not. A negative
  value does not fit `NatX` even explicitly (`Nat8 -1`): the `abs()` of
  `IntY → NatX` is for a value that has a signed type. Where nothing
  gives a type (`var x = 3000000000`, a variadic argument) the default
  (`Int32`) has to hold the value just the same.
- A hex literal is a word, `GenericWord`: a bit pattern as wide as it is
  *written*. Every digit after the first significant one is 4 bits, the
  first one as many as it needs, and a leading zero is a digit too —
  `0x7` is `GenericWord(3)`, `0xF` `GenericWord(4)`, `0x0F`
  `GenericWord(8)`, `0x000F` `GenericWord(16)`, `0x0` `GenericWord(4)`.
  Like `WordX` it has `==`, `!=`, `~`, `&`, `|`, `^` and the shifts, and
  they keep the width (see [binary](../value/binary.md) and
  [unary](../value/unary.md)); it has no arithmetic, no ordering and no
  sign, and it does not meet a decimal `Integer` in one operation
  (`0xFF == 255` is an error).
- Into `IntX` and `NatX` a hex literal goes only explicitly, and there
  it is a number whose value has to fit: `Nat8 0x00FF` is fine,
  `Int8 0xFF` is not. Where nothing gives a type (`var x = 0xFF`) the
  default is the target's machine word, `Word`.
- A variable initialized by a generic array or record literal gets the
  default type for every item or field: `var a = [1, 2]` is `[2]Int32`,
  `var w = {a = 2.5, n = 1}` is `{a: Float64, n: Int32}`. The record
  stays generic and still converts to any record with the same field
  names.
- Into `WordX` a hex literal is a bit pattern of its written width: the
  implicit conversion succeeds if the target is at least that wide —
  `var w: Word8 = 0x000F` is an error, even though 15 fits. Write the
  literal to fit (`0x0F`) or construct explicitly (`Word8 0x000F`) — the
  explicit form checks only the value. Overflow is a compile-time error
  either way.
- Expressions over generic values are evaluated at compile time and stay
  generic: `const two = 1 + 1` is still `Integer`, `const m = 0x0F | 0x30`
  a `GenericWord(8)`.
- `Rational` is backed by an exact arbitrary-precision fraction (unlike
  `FloatX`, which is a fixed-width IEEE754 value) — a literal can carry
  more significant digits than any `FloatX` can hold, and folding
  `+ - * /` between `Rational` values never rounds (division by a
  `Rational` zero is a compile-time error). See
  [Rational precision](#rational-precision) below for how much of that
  exactness survives into generated code.
- `const` and `let` preserve the generic type of their initializer; the
  value adapts independently at each use site. `var` forces a concrete
  type (the target default for a bare literal — see
  [var](../def/var.md)).
- A constant of a concrete type becomes generic again by explicit
  construction — `Integer c`, `Rational c` (see
  [value construction](../value/cons.md)); a run-time value cannot:
  ```modest
  public const limit: Nat32 = 100  // public const: no generic type
  let a: Int8 = Integer limit      // at the use site it adapts again
  ```
- The **empty literals** `[]` and `{}` implicitly convert to *any* array
  or record type and zero-fill it.
- A generic array converts implicitly to an array of the same length;
  construction to a longer array zero-fills the tail:
  `[10]Int32 [1, 2, 3]`.
- A generic record converts implicitly to a record with exactly the same
  field names; construction to a record with extra fields zero-fills
  them.
- ⚠️ A field an item of a literal leaves out takes the default of the
  record the literal finally becomes — unless the literal was first
  stored in a run-time `let`. Such a `let` keeps the common generic type
  of the items, where the omitted field holds the generic default `0`,
  and a later conversion copies that `0` (DOUBT#4):
  ```modest
  type Cell = {n: Int32 = 7, m: Int32}
  var a: [2]Cell = [{n = k}, {}]  // a[1].n == 7
  let z = [{n = k}, {}]           // [2]{n}: z[1].n == 0
  var b: [2]Cell = z              // b[1].n == 0, not 7
  ```
  A `let` of compile-time values (`let c = [{n = 1}, {}]`) is a literal
  at every use and gives `7`.
- Branded types are never an implicit target — see
  [branded](./branded.md).

## Examples

```modest
const n = 42        // Integer
var a: Int8 = n     // fits: ok
var b: Float64 = n  // Integer -> Float64
var w = Word16 n    // Integer -> Word16: only explicitly

var buf: [256]Word8 = []  // zero-filled
var v: [4]Int32 = [1, 2, 3, 4]
var p: Point = {x = 1, y = 2}
```

## Rational precision

```modest
// more digits than a Float64 can represent — kept exactly at compile time
const pi = 3.14159265358979323846264338327950288419716939937510582097494459
```

- [`builtin.target.rationalPrecision`](../builtin_constants.md) (an
  `Integer` constant, 256 by default) is how many significant decimal
  digits the **C backend** writes out when it renders a
  `Rational`/`Float` constant literal as text. It mirrors `precision` in
  `cfg/*.toml` and is otherwise unused — `Rational` arithmetic itself is
  already exact regardless of this setting.
- Raising `precision` only helps a *single literal* wider than the
  default 256 digits — a real but narrow case. It does not increase the
  precision of a `FloatX`-typed variable at runtime: once the C compiler
  parses the emitted text, the value still rounds to the target's actual
  width (`double`, etc.).
- The **LLVM backend** rounds every `Rational`/`Float` constant to
  `Float64` immediately during code generation, so `rationalPrecision`
  has no effect there.
- Compound expressions carry through: `3.14 + 0.5` is folded as an exact
  `Fraction` and written out at `precision` digits, the same as a bare
  literal. The arithmetic is never handed back to the C compiler to redo
  — that would round twice and land on a different number (`0.1 + 0.2`
  is `0.29999999999999998890` folded exactly, `0.30000000000000004441`
  added as two doubles).

## See also

- [Value construction](../value/cons.md) — explicit conversions
- [Literals](../value/literal.md)
- [Builtin constants](../builtin_constants.md) — `builtin.target.rationalPrecision`
