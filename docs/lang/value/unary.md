# Unary Operations

## Syntax

```
<#operator#> <#value_expression#>
```

| Operator | Operand | Result | Meaning |
| :-- | :-- | :-- | :-- |
| `not` | Bool | Bool | logical negation |
| `~` | WordX, a hex literal | operand type | bitwise inversion |
| `-` | IntX, FloatX, FixedX, Integer, Rational | operand type | arithmetic negation |
| `+` | IntX, FloatX, FixedX, Integer, Rational | operand type | no-op |
| `&` | mutable value or function | pointer | address-of |
| `*` | pointer | pointee | dereference |

## Semantics

- Each operator takes one class of operand and no other. `not` is the
  Bool operator and `~` is the Word one — they are not two spellings of
  one thing, and neither crosses to the other's type. `-` and `+` take a
  number: `IntX`, `FloatX`, `FixedX`, or one of the compile-time literal
  types `Integer` and `Rational` — so `-5` and `-1.5` are negated before
  they ever reach a concrete type. A hex literal is a word as wide as it
  is written ([generic](../type/generic.md)), and `~` inverts it there
  and gives a literal again: `~0x0F` is `0xF0`, `~0x0000000F` is
  `0xFFFFFFF0`, `~0xF` is `0`, `~0x0` is `0xF`; the result keeps the
  width, so `~~0x0F` is `0x0F`. The result never grows past the width:
  `var m: Word32 = ~0x0F` is `0x000000F0`; for a full-width mask write it
  to the width (`~0x0000000F`) or give it its type (`~Word32 0x0F`). A
  decimal literal is a number, not bits, and is refused (`expected word
  value`): `~0` is written `~Word32 0`.
- So `-` requires a *signed* type: negating a `Nat` is an error
  (`expected value with signed type`). It is not defined on `WordX`
  either — a bit pattern is not a quantity, the same split
  [binary](./binary.md) draws for arithmetic and ordering.
- Any other operand is refused with `unsuitable value type '<T>' for
  '<op>' operation` — the same diagnostic the binary operators give.
  `+` goes through the signedness check too, so `+n` on a `NatX` is
  `expected value with signed type`, like `-n`.
- `&` applies to mutable values (variables, fields, elements) and
  functions. Immutable values — `let` bindings, parameters,
  constants — have no address (`expected mutable value or function`).
- `*p` designates the pointed-to value (a place): readable, assignable
  (`*p = 10`). Records and arrays behind pointers are accessed without
  explicit `*` — see [pointer](../type/pointer.md).
- `new` is parsed as a unary operator but is experimental — do not use.

## Examples

```modest
var flag: Bool = false
flag = not flag

var mask: Word8 = 0x0F
mask = ~mask  // 0xF0

var x: Int32 = 5
let neg = -x

var p: *Int32 = &x
*p = 10  // x == 10
```

## See also

- [Pointer type](../type/pointer.md), [Binary operations](./binary.md)
