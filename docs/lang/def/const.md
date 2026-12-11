# Constant Definition

Binds an [identifier](../identifier.md) to a compile-time value. A constant
has no address, so whether and where its value is stored is up to the
compiler (see [Storage](#storage)).

## Syntax

```
const <#identifier#> = <#value_expression#>
const <#identifier#>: <#type_expression#> = <#value_expression#>
```

## Semantics

- The initializer must be evaluable at compile time. A runtime value is an
  error: `expected immediate value`.
- Without a type annotation the constant keeps the *generic* type of its
  initializer (`Integer`, `Rational`, `String`, ...) and adapts to the
  required concrete type at each use site (see
  [generic types](../type/generic.md)).
- With a type annotation the value is implicitly
  [constructed](../value/cons.md) to that type at the definition.
- Constants may be defined at module level and inside functions.
- A module-level constant may be used above its definition, like a type
  or a function: `const b = a + 1` above `const a = 1` is fine.  A
  constant that depends on itself is an error, which names the chain:
  `'a' depends on itself: a -> b -> a`.  Inside a function a constant is
  visible below its definition only.
- A `public const` may keep a generic type, like a private one: the
  importer gets the value and adapts it to its own types at each use site.
- For immutable *runtime* bindings inside functions use
  [`let`](../stmt/let.md).

### Storage

A `const` does not say how its value is stored: the compiler picks the
form, and the program cannot tell which one it got. The value is known at
every use site, the importer's included, and a constant has no address:
`&tbl` is an error (`expected mutable value or function`).

What does show is the object file: which symbols a module defines, and so
what code in another language can link against. That is up to the backend:

| | C11 | LLVM |
| :-- | :-- | :-- |
| Generic constant | macro with the bare value | value at each use site |
| Scalar | macro with a cast: `#define WIDTH ((uint32_t)640)` | value at each use site |
| Array, record | macro: `{1, 2, 3}`, `((Point){.x = 1, .y = 2})` | `@m_tbl = constant [...]` |
| `*StrX` | macro: `((char *)"hi")` | the string itself: `@m_msg = constant [3 x i8] [...]` |

- Accesses known at compile time fold to a value in both backends:
  `tbl[2]`, `origin.x`. Storage matters only for what is known at run time
  alone: an index `tbl[i]`, a copy of the whole value.
- LLVM: a private constant is `internal`, a public one is a symbol of its
  module. A string inside a public aggregate is a symbol too
  (`@m_items.str1`). An importer gets each of them with its value,
  `available_externally`: LLVM folds the accesses it can and links the rest
  to the one definition, and no copy is made.
- C11 defines no symbol for a constant: a `public const` reaches an
  importer and C code through the module's header. The C backend is not
  bound to match the LLVM one beyond what the program can see.

### Symbol

The program still cannot see the storage, but sometimes the outside world
needs it: a table placed in flash, an aligned block, a value that C code,
the linker or a debugger looks up by name. `@section`, `@alignment` and
`@used` on a global constant make it a symbol of its module in both
backends, a scalar too. The constant still has no address in Modest.

```modest
@section("__TEXT,.lut", alignment=64)
const sinTable: [4]Int16 = [0, 23170, 32767, 23170]

@used @alias("fw_version")
const version: Nat32 = 0x0102
```

| | C11 | LLVM |
| :-- | :-- | :-- |
| Private | `static const int16_t sinTable[4] = {...};` | `@sinTable = internal constant [...]` |
| Public | `const` object, `extern const` in the header | a symbol of its module |
| `*StrX` | the characters: `static const char msg[3] = "hi";` | the string itself |

- Such a constant needs a concrete type: a generic one gets its type only
  at the use site, so `@section(...) const k = 4` is an error.
- `@alias` names the symbol but does not make one: on a plain constant it
  only names its C macro.
- Inside a function the symbol is read like a global `var`: `sinTable[i]`
  indexes the placed table, not a copy. In the initializer of a global the
  value is used, because C needs a constant expression there. LLVM, as
  before, uses a scalar's value at each use site.
- A local constant has no symbol: `@section` and `@alignment` on a `let` or
  on a `const` inside a function are errors, as on a local `var`.

> Notes:
>
> - Without `@used` a private symbol nobody refers to may still be dropped
>   by the optimizer, as a private `var` would be.
> - `box.a[i]` on a record constant still fails in C (BUG#150), with or
>   without a symbol.

## Examples

```modest
const one = 1                // generic Integer
const two = one + 1          // constant expressions fold
const pi: Float64 = 3.14159  // concrete type
const message = "Hello!\n"

const a: Int8 = one   // Integer adapts to Int8
const b: Nat64 = one  // ... and to Nat64

public const answer: Int32 = 42  // public + explicit type: concrete, OK
public const msInSecond = 1000   // public + generic: adapts at each use site
```
