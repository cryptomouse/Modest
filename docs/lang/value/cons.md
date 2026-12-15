# Value Construction

Modest has no type casts. A value of one type is obtained from another by
*construction*: the target type applied to a source value produces a new
value. Construction is *implicit* (at assignment, initialization, call,
return), *explicit* (written in code) or *unsafe* (explicit, requires the
`unsafe` keyword at the use site).

## Syntax

### Form

```
<#type#> <#value_expression#>            // explicit
unsafe(<#type#> <#value_expression#>)    // unsafe
```

The value starts on the line of the type: a type left alone at the end of
a line, with the value on the next one, is an error (`value construction
split across lines`). In a list, where a newline separates items, it would
read as two items; to spread the value over several lines, open a
parenthesis on the line of the type:

```modest
let v = Int32 (
	a +
	b
)
```

### Instances

```modest
Int32 x
Float64 (a + b)
*Point nil
unsafe(Nat64 p)  // pointer address as integer
```

## Semantics

Per-target rules (`X`, `Y` — widths; verified against the compiler):

| Target | Implicit | Explicit | Unsafe only |
| :-- | :-- | :-- | :-- |
| `IntX` | `Integer`, `IntY` Y≤X | + `NatY`, `WordY` Y≤X; `FloatY`, `FixedY`; `Rational`; hex literal (its value) | wider sources; `*T` |
| `NatX` | `Integer`, `NatY` Y≤X | + `IntY`, `WordY` Y≤X; `FloatY`, `FixedY` (`IntY` applies `abs`; `FloatY` and `FixedY` truncate, then `abs`); hex literal (its value) | wider sources; `*T` |
| `WordX` | `WordY` Y≤X, hex literal written ≤X | + `Integer` and a hex literal of any width (their value); `WordY` any Y (truncates); `IntY`, `NatY`, `CharY`, `FloatY` Y≤X; `Bool` | wider `IntY`/`NatY`/`FloatY`; `*T` |
| `FloatX` | `Rational`, `Integer` | + `FloatY` any Y; `IntY`, `NatY`, `FixedY` | `WordY` (bit reinterpret) |
| `CharX` | length-1 `String`; generic char | + `Integer`, `WordY` Y≤X | any numeric but `FloatY` (never: go through `IntY`) |
| `Bool` | `Bool` | — (use `x != 0`) | — |
| `*T` | `nil`; `*[N]T`→`*[]T`; `String`→`*[]CharX` | `*Unit`→`*T`, `*T`→`*Unit` | `*U` (other pointee); integer sources |
| `[N]T` | generic array, same length | generic array, shorter (zero-fills tail); `[M]T` M≤N (tail takes the element default) | — |
| record | generic record, same fields | generic record, missing fields zero-fill | — |
| `Integer` | `Integer` | + `Rational`; hex literal; **constant** `IntY`, `NatY`, `WordY`, `CharY`, `FloatY`, `FixedY` | — |
| `Rational` | `Integer`, `Rational` | + **constant** `IntY`, `NatY`, `FloatY`, `FixedY` | — |
| `Unit` | — | any (discards the value) | — |
| `@branded T` | nothing implicit | parent `T` and back | — |

Key behaviors:

- Compile-time overflow is an error: `Nat8 256` does not compile, and
  neither does `Float16 70000.0` — the diagnostic names the edge the type
  actually stops at (65504 for binary16). At run time the answer stays
  IEEE 754's: an overflowing float is an infinity, and `unsafe` asks for
  that answer at compile time too.
- `IntY → NatX` applies `abs()` — a numeric conversion, not bit
  reinterpretation. `FloatY → NatX` and `FixedY → NatX` truncate and
  then apply it: `Nat8 f` with `f = -2.75` is 2. A negative generic
  value has no signed type to take `abs()` of, so it does not fit
  `NatX` at all: `Nat8 -1` is an error, even under `unsafe`.
- signed → `WordX` zero-extends, **not** sign-extends.
- `WordY → WordX` narrows without `unsafe`, keeping the low X bits: a
  `WordX` holds bits, not a number — it has neither arithmetic nor
  ordering (see [binary](./binary.md)) — so dropping the high ones is the
  operation asked for, not a value quietly going wrong. `IntX` and `NatX`
  do carry a number and still guard their narrowing. Only the written
  construction narrows: an initializer, an argument or a return never
  truncates on its own.
- `[N]T a` out of a shorter `a: [M]T` copies `a` into the head and fills
  the tail with the element type's default (zero, or a record's field
  defaults). Only the written construction widens — `var b: [N]T = a` is
  a type error; the element type must match exactly (`[N]Nat32` out of
  `[M]Nat8` is rejected); and it never shortens — take a slice `a[0:n]`.
- `FloatY ↔ WordX` reinterprets bits (like `memcpy`), never converts
  numerically. The bits move between equal widths, and the width then
  changes on the `WordX` side, as in `WordY → WordX`: `Word64` of a
  `Float32` is its pattern zero-extended, `unsafe(Float32 w)` of a
  `Word64` takes the low 32 bits.
- `CharX` is never built from a `FloatY`, not even under `unsafe`: a
  character is a code, and truncating a fraction to one means nothing.
  When a code really is held in a float, the conversion is written out —
  `unsafe(Char8 Int32 f)`.
- `FloatY → IntX/NatX` and `FixedY → IntX/NatX` truncate the fraction
  toward zero, at any width: the width of a fractional source says nothing
  about whether its value fits. A constant is checked by its value
  (`Int8 c` with `c = 200.0` is `integer overflow`); a run-time value that
  does not fit is undefined, see [UB#3](../../UB.md).
  A constant NaN or infinity fits no integer: `Int32 builtin.nan` is
  `integer overflow`, and unlike a finite value out of range it stays an
  error under `unsafe` too — there is no integer to give.
- `Integer c` and `Rational c` turn a *constant* of a concrete type
  back into a generic value, which adapts to each use site like a
  literal: `const limit: Nat32 = 100` does not go into an `Int8`,
  `Integer limit` does. A run-time source is an error
  (``cannot construct `Integer` from run-time value``). The value is what the
  constant holds: a `FloatY` is already rounded to its width
  (`Rational f` with `f: Float32 = 0.1` is not `0.1`), and `Integer`
  drops a fraction toward zero. The result is as wide as its value,
  out of a `WordY` too: `Integer m` with `m: Word8 = 0x0F` is `15`, a
  number with no bitwise operators. `WordY` and `CharY` are not numbers and
  do not go into `Rational` — write `Rational Integer w`. A brand is
  dropped.
- Operands of binary operations are **not** promoted implicitly —
  construct explicitly to a common type first
  (see [binary](./binary.md)).

## Examples

```modest
var i: Int32 = 5
var f: Float64 = Float64 i  // numeric conversion
var w: Word32 = Word32 i    // zero-extending reinterpret
var b: Bool = i != 0        // no Bool construction

var a: [10]Int32 = [10]Int32 [1, 2, 3]  // tail zero-filled
var p: Point3D = Point3D {x = 1}        // y, z zero-filled

let addr = unsafe(Nat64 &i)  // pointer -> address
let q = unsafe(*Float32 &i)  // reinterpret pointee
```

## See also

- [Generic types](../type/generic.md) — what converts implicitly
- [Branded types](../type/branded.md)
