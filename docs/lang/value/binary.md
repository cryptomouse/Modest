# Binary Operations

## Syntax

```
<#left#> <#operator#> <#right#>
```

| Group | Operators | Operand types | Result |
| :-- | :-- | :-- | :-- |
| Equality | `==` `!=` | Bool, IntX, NatX, WordX, CharX, FloatX, arrays, records, pointers | `Bool` |
| Ordering | `<` `>` `<=` `>=` | IntX, NatX, FloatX | `Bool` |
| Arithmetic | `+` `-` `*` `/` `%` | IntX, NatX, FloatX (`%`: integers only) | operand type |
| Logical | `and` `or` | Bool | `Bool` |
| Bitwise | `&` `\|` `^` | WordX | operand type |
| Shift | `<<` `>>` | left: WordX; right: NatX or a non-negative decimal literal | left type |

## Semantics

- The left operand is evaluated before the right one (see
  [evaluation order](./README.md#evaluation-order)); whether `and` / `or`
  skip the right one is QUESTION#4.
- **Operand types must match exactly** — there are no implicit numeric
  promotions: `Int32 + Int64` is an error (`different types ... in
  operation`). Construct to a common type explicitly. Generic literals
  adapt to the other operand: `i + 1` works for any integer `i`.
- A hex literal is a word ([generic](../type/generic.md)) and can be
  shifted: it is as wide as it is written, and it is shifted in that
  width — `0x01 << 4` is `0x10`, `0x01 << 8` is `0`, `0x0001 << 8` is
  `0x0100`. The result is a literal of the same width. The count has to
  be known at compile time (`a literal can only be shifted by a
  compile-time count`): a literal has no type to shift in at run time.
- A decimal literal is a number, not bits: it is not an operand of `&`,
  `|`, `^` nor the left side of a shift — not even next to a `WordX`.
  `1 << 4` and `w & 1` are errors (`expected word value`); write the bits
  in hex (`w & 0x1`) or construct a word (`Word32 1 << 4`). Nor does it
  meet a `WordX` in `==` / `!=`: `w == 0` is `different types`, write
  `w == 0x0`. A hex literal next to a `WordX` takes its type: `w & 0x0F`.
- A pair of hex literals under `&`, `|` or `^` is fine: each bit of the
  result depends only on the same bit of the operands. `0x0F | 0x30`
  folds into the literal `0x3F`, which then adapts to what it meets like
  any other literal — `const mask: Word8 = 0x0F | 0x30`. The result is as
  wide as the wider operand: `0x0F | 0x0` is 8 bits, and `0x0F | 0x0100`
  is 16 and does not go into a `Word8`.
- The only exception is shift: the right operand's type may differ from
  the left's. It is a count, not a bit pattern — a decimal literal is at
  home there (`w << 4`), while a `WordX`, an `IntX`, a hex literal and a
  negative literal are all rejected with `expected natural or
  non-negative integer value`.
- Equality extends to composites: arrays and records compare element- /
  field-wise, pointers compare addresses (`p == nil`). The padding between
  fields takes no part, and a `FloatX` field compares as a float: a record
  holding `-0.0` equals one holding `0.0`, and one holding a NaN is unequal
  to itself. A `@layout("union")` record has no live field to compare by,
  so it compares as its bytes.
- No ordering on `Char`, `Word`, `Bool`, pointers.
- There is no `xor` keyword: exclusive-or is `^` (Word). `and` / `or`
  are Bool-only.
- Division of integers truncates toward zero, and `%` is the remainder
  that truncation leaves — its sign follows the dividend: `-10 / 3` is
  `-3` and `-10 % 3` is `-1`.
- Which division you get is decided by the operands, not by where the
  result goes: `22 / 7` is `Integer / Integer` and folds to `3` even
  under `const x: Float64`. Write `22.0 / 7` to divide as `Rational`.

### Folding

An operation on values known at compile time is folded by the compiler,
and folded exactly: `Integer` in arbitrary width, `Rational` as a true
fraction, `FloatX` rounded once, at the end. The program gets that value
whatever the backend:

| | C11 | LLVM |
| :-- | :-- | :-- |
| C gets the same number | the expression as written: `#define KK (10 * C0)` | the value |
| C gets another number | the folded value: `#define SUM 0.3` | the value |

C would compute the expression again, in its own types, and sometimes
gets it wrong. That is a limitation of C, and the backend works around it
only where it has to:

- `Integer` is computed in `int`, so an operation that leaves its range
  overflows: `2147483647 + 1` is `-2147483648` in C. Where every operand
  and every intermediate result fits an `int`, the expression stays.
- `Rational` and `FloatX` are rounded at every step in C, once per
  operation: `0.1 + 0.2` is `0.30000000000000004` there, while the exact
  `3/10` rounds to `0.3`. Where each step lands on the same number as the
  exact fold, as in `0.25 * 2.0 + 1.0`, the expression stays.

## Examples

```modest
var a: Int32 = 10
var b: Int32 = 3
let q = a / b  // 3
let r = a % b  // 1

const whole: Float64 = 22 / 7    // 3.0 — both operands are Integer
const exact: Float64 = 22.0 / 7  // 3.142857… — one operand is Rational

var w: Word8 = 0x0F
let m = (w << 4) | (w & 0x3)  // bit manipulation

let inRange = x >= lo and x <= hi

var h1, h2: [32]Word8
// ...
if h1 == h2 { printf("hashes match\n") }
```

## See also

- [Unary operations](./unary.md), [Construction](./cons.md)
- [Operator precedence](./README.md#operator-precedence)
