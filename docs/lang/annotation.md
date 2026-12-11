# Annotations

An *annotation* is the source form that attaches *attributes* to a
definition or a type expression and influences translation. The attribute
is a property of the entity itself; the annotation is how it is written.

## Syntax

```
@<#name#>
@<#name#>(<#arguments#>)
```

Annotations are written before a definition, or inside a type expression
(qualifying the type to the right of them).

An argument is a constant expression: a literal, or a constant of the
kind the annotation wants (a string, an integer), from anywhere in the
module:

```modest
const bits = 12
type Q = @fraction(bits) Fixed32
```

## Reference

### Inlining

| | |
| :-- | :-- |
| `@inline` | request inlining |
| `@inlinehint` | weak inlining hint |
| `@noinline` | forbid inlining |

### Compile-time evaluation

| | |
| :-- | :-- |
| `@runtime` | the function is never pure: its calls are not folded at compile time (see [compile-time calls](value/call.md#compile-time-calls)) |

### Linkage & C interop

| | |
| :-- | :-- |
| `@extern` | declaration: the symbol is defined outside the module |
| `@extern("name")` | declaration of the symbol `name` |
| `@extern("name", backend="c11"\|"llvm")` | symbol name for one backend |
| `@alias("name")` | definition emitted under another name (all backends) |
| `@alias("name", backend="c11"\|"llvm")` | output name for one backend |
| `@c_no_print` | keep the definition out of C output: the C side already has it (a header) |
| `@cbyvalue` | on a `const`: print its literal value at each use site instead of the identifier (C backend only) |
| `@nonstatic` | on a global `var` or a `func`: suppress `static` in C output (`internal` in LLVM) |
| `@weak` | on a global `var` or a `func`: a weak symbol — a strong one of the same name from another module replaces it; with `@extern`, a reference that may stay unresolved (its address is then `nil`) |

> **`@extern` declares, `@alias` renames a definition.** Whether there is a
> body decides which one fits: the block of a `func`, the initializer of a
> `var` or `const`, the right side of a `type`. `@extern` is for a symbol
> defined outside the module — no body, nothing is emitted for it, and the
> module prefix never applies. `@alias` is for a symbol defined here — it
> needs the body and only changes the name in the output. The wrong one is
> an error (`@extern on a definition`, `@alias on a declaration`,
> `initializer in extern variable definition`), and so are both together.
>
> The first argument is the name; anything after it must be named
> (`backend="c11"` or `backend="llvm"`, the `-mbackend` names). Without
> `backend` the name holds for every backend. Each annotation sets one
> name, so different names per backend take several:
> `@alias("x", backend="c11") @alias("y", backend="llvm")`; two for the
> same backend are an error.
>
> On a record field `@alias` names the field in the output, by the same
> rules — a C struct can be bound under Modest names:
> `@alias("tm_mday") day: Int`. LLVM has no field names, so there it
> changes nothing.
>
> On a `type` without a right side `@extern` declares an opaque type
> defined in C — `@extern("FILE") public type File` — usable only behind a
> pointer; the name must be a typedef (see [type definition](def/type.md)).
>
> A C macro or typedef the compiler must know the value or layout of
> (`INT8_MIN`, `ino_t`, `struct dirent`) is a definition on the Modest
> side: write it out and name it with `@alias("...", backend="c11")`. In
> an `include`d module it is never printed; in the module being compiled add
> `@c_no_print` so that it does not clash with the header. A function
> body under `@c_no_print` still serves the LLVM backend, which has no
> headers — that is how a C function-like macro (`S_ISDIR`) gets bound.
>
> `@extern` belongs to a global definition only — on a local `var` it is an
> error (`extern is allowed only for global definitions`).

> **`@weak`** gives a default that another module may override — the
> usual way to write interrupt handlers of a firmware:
>
> ```modest
> @weak @alias("SysTick_Handler")
> func sysTick () -> Unit {
> }
>
> @extern("board_init") @weak
> func boardInit () -> Unit  // &boardInit == nil if nobody defines it
> ```
>
> A weak definition is visible to the linker even when it is private
> (no `static` in C, `weak` instead of `internal` in LLVM), since an
> `internal` symbol cannot be replaced. Its calls are never folded at
> compile time: the body written here may not be the one that runs. A
> constant cannot be weak — its value is put in at each use site, so an
> override would not reach them; use a `@weak var`. A local `var` cannot
> be weak either.
>
> An unresolved `@extern @weak` links as is on ELF; macOS wants the
> symbol named to the linker: `-Wl,-U,_board_init`.

### Diagnostics & lifetime

| | |
| :-- | :-- |
| `@used` | keep symbol even if unreferenced; on a global `const` it also makes the symbol (see [constant symbol](./def/const.md#symbol)) |
| `@unused` | suppress unused warnings (on return types: `-> @unused Int`; on parameters: `x: @unused Int`) |

### Type layout & memory

| | |
| :-- | :-- |
| `@layout("packed"\|"union"\|"exact")` | record layout |
| `@alignment(N)` | alignment in bytes, not on a local constant (`let`, `const` in a function); on a global `const` it makes a [symbol](./def/const.md#symbol); may be below the type's natural one — LLVM takes N as written, C cannot lower it and the C backend warns |
| `@volatile` | volatile qualifier |
| `@restrict` | restrict qualifier |
| `@section("name")` | linker section; functions, global variables and global constants (a [symbol](./def/const.md#symbol)) — not a local variable or constant |
| `@section("name", alignment=N)` | linker section and alignment, a shorthand for `@section("name") @alignment(N)` |
| `@branded` | nominal type (see [branded](./type/branded.md)) |
| `@fraction(N)` | in a type, before `FixedX` (`x: @fraction(16) Fixed32`): N fractional bits, the binary point (applied by the fold and at run time alike; remaining limitations in BUG#25) |

### Access

| | |
| :-- | :-- |
| `@public` | on a record type: default-access fields become public |

### Not implemented

These names appear in the compiler's internals or in older docs, but the
compiler rejects them in source with `annotation '...' not defined`:

| | |
| :-- | :-- |
| `@deprecated` | planned: warn at use sites (see `docs/todo/TODO.md`) |
| `@const` | const qualifier |
| `@zarray` | zero-terminated array (see `docs/todo/TODO.md`) |
| `@no_print`, `@ll_no_print` | omit the definition from output; for C there is `@c_no_print`, for a whole module `pragma c_no_print` |

## Examples

```modest
@inline
func min (a: Int32, b: Int32) -> Int32 {
	if a < b { return a }
	return b
}

@extern("malloc")
func myAlloc (size: Nat64) -> Ptr

@alias("INT8_MIN", backend="c11")
const int8MinValue: Int8 = -128  // a C macro: the value is known here too

@used @section("__DATA,.table")
var table: [256]Word8 = []

@section("__TEXT,.lut", alignment=64)
const sinTable: [4]Int16 = [0, 23170, 32767, 23170]  // a symbol in that section

@extern
var environ: []Ptr  // an extern global may leave the array unsized

@extern("FILE")
type CFile  // opaque: only *CFile is usable

type Packet = @layout("packed") {
	tag: Word8
	len: Nat32
}

var uartByte: @volatile Word8
```

## See also

- [Pragmas](./directive.md) — module-level directives
- [Type definitions](./def/type.md)
