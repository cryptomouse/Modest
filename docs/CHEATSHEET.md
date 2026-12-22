# Modest Language Cheat Sheet

Quick reference for writing Modest code.

## Not in Modest

Modest looks like Swift/Go/C, but these do **not** exist — reach for the
replacement instead:

| Not in Modest | Write instead |
|---|---|
| `for`, `do … while` | `while cond { … }`, `while true { … break }` |
| `continue` | `again` |
| `switch` / `match` | `if … else if … else` |
| `enum` | branded integer + constants ([Enum Idiom](#enum-idiom)) |
| `c ? a : b` | `if` / `else` |
| `i++`, `--i` | `i += 1`, `i -= 1` (a statement, not an expression) |
| `&&` `||` `!` | `and` `or` `not` |
| `p->f` | `p.f` (auto-deref) |
| `(T)x` casts | value construction `T x`; reinterpreting needs `unsafe(T x)` |
| char literal `'A'` | `Char8 'A'` (`'A'` alone is a string) |
| implicit widening `Int32 + Int64` | `Int64 a + b` — both operands one type |
| `&` `|` `^` `<<` on `Int`/`Nat` | convert to `WordX` first: `Word32 n & 0xFF` |
| `+` `-` `<` on `Word` | convert to `NatX` / `IntX` first |
| `int`, `Int`, `Float` builtin | `Int32`, `Float64`, … (`Int` etc. come from `include "libc/ctypes64"`) |
| array decays to pointer | arrays are values; pass `&arr` as `*[]T` |
| generics, methods, `defer`, `goto`, exceptions, macros | — |

## Types

> Type identifiers always start with a capital letter.
> Variables, constants and function identifiers use camelCase.
> Language style: PascalCase for types, camelCase for everything else.
> Identifiers are ASCII only; Unicode is allowed in comments and string literals.

> Instead of type cast there is a value construction operation: `Int32 5`, `[4]Int32 [1, 2, 3, 4]`, etc.

> Pointers do not work like arrays in C — to index through a pointer you need a pointer to array `*[]Type`.


### Base Types
```modest
Integer                                 // compile-time type for decimal literals — implicitly cast to IntX, NatX, FloatX, FixedX
GenericWord                             // compile-time type for hex literals — a bit pattern, implicitly cast to WordX only
Rational                                // compile-time type for rational literals — implicitly cast to FloatX, FixedX
Unit                                    // void (empty type)
Bool                                    // true, false
Int8, Int16, Int32, Int64, Int128       // signed integers
Nat8, Nat16, Nat32, Nat64, Nat128       // unsigned integers
Word8, Word16, Word32, Word64, Word128  // bitwise integers
Char8, Char16, Char32                   // characters
Float16, Float32, Float64               // floating point (Float16 needs a target that has it)
Fixed32, Fixed64                        // fixed-point; binary point set by @fraction(N)
Str8, Str16, Str32                      // aliases for: []Char8, []Char16, []Char32 (string values are passed as *Str8)
Byte                                    // alias for Word8
Size                                    // target size type (like size_t)
Ptr                                     // alias for *Unit (untyped pointer)
```

> `Int`, `Nat`, `Char`, `Float`, `Double`, `Str`, ... are **not** builtin —
> they are C-named aliases from `include "libc/ctypes64"` (`Int = Int32`,
> `Float = Float32`, `Double = Float64`, `Str = Str8`). Without that include
> `func main () -> Int` gives `undefined type`.

### Compile-time (Generic) Types

Literals have a *compile-time type* that is resolved to a concrete type at use site.
These are sometimes called **generic** types internally.

| Compile-time type  | Literal form              | Implicitly converts to          |
|--------------------|---------------------------|---------------------------------|
| `Integer`          | `0`, `42`                 | IntX, NatX, FloatX, FixedX        |
| `GenericWord`      | `0xFF`, `0x0F`            | WordX at least as wide as written |
| `Rational`         | `3.14`, `0.5`             | FloatX, FixedX                  |
| `String`           | `"hello"`, `'hello'`      | CharX, `*StrX` (= `*[]CharX`)   |
| `GenericArray`     | `[1, 2, 3]`               | same-size array of matching type|
| `GenericRecord`    | `{x=1, y=2}`              | record with same fields         |

```modest
let n = 42           // type is Integer (compile-time), not Int32
var i: Int32 = n     // Integer implicitly cast to Int32
var f: Float64 = n   // Integer implicitly cast to Float64

let pi = 3.14        // type is Rational
var g: Float32 = pi  // Rational implicitly cast to Float32
```

> A *constant* of a concrete type turns generic again by construction:
> `const n: Nat32 = 10` → `Integer n`, `Rational n`. Only a compile-time
> value; `WordX`/`CharX` go into `Integer` only.

> `Rational` is an exact fraction, not a float — see
> [rational precision](lang/type/generic.md#rational-precision).

### Composite Types
```modest
[N]Type                         // fixed array: [10]Int32
[N][M]Type                      // multi-dimensional: [2][3]Int32
[n]Type                         // VLA: n is a run-time integer; local only, never inside a field/param/result/variant
[]Type                          // unsized array (compile-time only, always behind pointer)
*Type                           // pointer: *Int32, **Int32
*Unit                           // untyped pointer (any type)
{field1: Type1, field2: Type2}  // anonymous record
type Name = Type                // type alias
type Name = {f1: T1, f2: T2}    // named record
type Name = @branded Type       // branded type (newtype pattern)
() -> Unit                      // function type: no params, no return
(a: Int32, b: Int32) -> Int32   // function type: two params, return value
*() -> Unit                     // pointer to function
```

> There is no field with a function type — use a pointer to function instead.

> A VLA takes its lengths once, where its `type` / `var` / `let` runs:
> `type Row = [k]Nat32; k = 0` leaves `sizeof(Row)` as it was. To pass one
> to a function, pass `*[]T` and the length. A VLA and a fixed array are
> different types and never copy into each other — go through a slice:
> `fixed = vla[0:4]`. See
> [variable-length arrays](lang/type/array.md#variable-length-arrays).


## Literals

| Literal | Type | Notes |
|---------|------|-------|
| `42` | `Integer` | compile-time; converts to IntX, NatX, FloatX, FixedX. *Not* to `WordX` or `CharX` — that needs value construction: `Word8 255`, `Char8 65` |
| `0xFF` | `GenericWord` | compile-time bit pattern as wide as written; converts to WordX only — `Nat32 0xFF` for a number |
| `3.14`, `0.5` | `Rational` | compile-time; converts to FloatX, FixedX |
| `true`, `false` | `Bool` | non-generic; just Bool |
| `"Hello World"` | `String` | compile-time; converts to CharX or `*StrX` (`*[]CharX`) |
| `'Hello World'` | `String` | same; no char literal — use value construction: `Char8 'A'` |
| `[1, 2, 3]` | `GenericArray` | compile-time; converts to same-size typed array |
| `{x = 10, y = 20}` | `GenericRecord` | compile-time; converts to matching record type |
| `nil` | `*Unit` | null pointer |

```modest
1_000_000                      // `_` separates digits (decimal and hex)
"tab\t quote\" \x41 \u{263A}"  // escapes: \n \t \r \a \b \v \f \\ \" \' \xHH (one byte) \u{H..H} (→ UTF-8)
// line comment
/* block comment */
```

> **Strings**: a literal goes where a `*Str8` (`*[]Char8`) is expected —
> that is what `printf` and the libc bindings take. It does **not** go into
> `*Char8`: `cannot implicitly construct '*Char8' from 'String'`.

## Definitions

> **Access modifiers:** `public` and `private` can be applied to any definition.
> If omitted, the entity gets the internal **default** access, which resolves by context:
> - module-level definitions: default → `private`
> - named record fields: default → `private`; with the `@public` annotation on the record, default → `public`
> - anonymous record fields: default → `public`
>
> Privacy is enforced only across modules — inside the defining module, `private` fields are freely accessible.
>
> **A public definition may not expose a private type** in its interface — the type of a `public const`/`var`, the right-hand side of a `public type`, the params/return of a `public func` — at any depth (pointer, array, func type, variant, non-private record field, anonymous record field). Private fields of a public record and function bodies are not part of the interface.

### Functions
```modest
func add (a: Int32, b: Int32) -> Int32 {
	return a + b
}

func main () -> Int32 {
	return 0
}

func noReturn () -> Unit {
	printf("hello\n")
}

// signature can also be borrowed from a named function type; params come
// from the type
type FailHandler = (code: Int32) -> Unit

func onDiskFail FailHandler {
	printf("disk failed with code %d\n", code)
}

// default parameter values and named arguments
func area (w: Int32, h: Int32 = 1) -> Int32 {
	return w * h
}

// area(3)             — h takes its default 1
// area(h = 4, w = 3)  — named arguments, any order; may mix with positional
```

> **Variadic functions** (C varargs ABI): `...` as the last parameter, the
> extra arguments are read through `__VA_List` and the `__va_*` builtins.
> Count and types are not checked. See [va_arg](lang/va_arg.md).
>
> ```modest
> func sum (count: Int32, ...) -> Int32 {
> 	var va: __VA_List
> 	__va_start(va, count)
> 	let x = __va_arg(va, Int32)  // next argument as Int32
> 	__va_end(va)
> 	return x
> }
> ```

> The opening `{` may go on its own line, one newline after the signature
> (same for `if`, `else` and `while` bodies; `else` itself starting the
> line after the `}` is experimental). A function with no body at
> all (nothing but `{` would follow) is a declaration — see `@extern` below.

> **Parameters are immutable.** A parameter cannot be assigned to, and
> neither can anything inside it — the argument arrives as a value the
> callee may read but not edit. Copy it into a local `var` to modify.
>
> ```modest
> func f (n: Int32, p: Point, a: [2]Int32) -> Int32 {
> 	n = 1      // error: expected lvalue
> 	p.x = 1    // error: expected mutable value
> 	a[0] = 1   // error: expected mutable value
> 	var m = n  // this is how you get something writable
> 	m = 1
> 	return m
> }
> ```

### Variables & Constants
```modest
var x: Int32                 // no initializer: default value of the type (0, false, nil, all fields zero)
var x: Int32 = 10            // with initial value
var x = 10                   // type inferred from value
var x, y, z: Int32           // multiple vars of same type

const max = 100              // module-level constant (type inferred)
const pi: Float64 = 3.14159  // with explicit type

let local = 42               // immutable binding — only inside functions
```

> `let` is only allowed inside function bodies. For module-level values use `var` or `const`.

> `var` always gets a concrete type: declared explicitly, inferred from the initializer, or — for generic literals (`var i = 0`) — the target default type set by `integer_width` / `float_width` / `word_width` in `cfg/*.toml` (`Int32`, `Float64` and, for a hex literal (`var w = 0xFF`), `Word64` in `cfg/default.toml`); the value must fit it: `var x = 3000000000` is an error, write `var x: Int64 = 3000000000`. `const` and `let` retain the compile-time generic type of their initializer.

> A `public const` may stay generic too (`public const msInSecond = 1000`): importers adapt it at each use site; in the C header it is a macro with the bare value.

> How a `const` is stored is the compiler's choice, unless `@section`,
> `@alignment` or `@used` asks for a symbol — then it is one in both
> backends, a scalar too, and needs a concrete type:
> `@used @alias("fw_version") const version: Nat32 = 258`
> ([constant symbol](lang/def/const.md#symbol)).

### Type Definitions
```modest
type Point = {x: Float64, y: Float64}
type IntPtr = *Int32
type CStr = *[]Char8
type Meters = @branded Float64  // newtype (incompatible with Float64)
type Packed = @layout("packed") {a: Bool, b: Int32}
type Volatile = @volatile Word32
type Matrix = *[][]Float64      // pointer to a 2D array of unknown size (see below)

type Config = {
	port: Nat16 = 8080  // field default: used when a literal omits the field
	verbose: Bool       // no default: the type's default (false)
}
let c: Config = {verbose = true}  // c.port == 8080
```

> **A pointer to a multi-dimensional unsized array** (`*[][]T`) can be
> created, stored and passed around, but **not indexed** — the row size is unknown.
> Convert it to a concrete `*[m][n]T` first:
>
> ```modest
> m[1][2]                   // error: cannot index an array of unsized array
> let a = *[2][3]Float64 m  // a[1][2] is fine
> ```

> **Variant** `A or B` (tagged union, `type Result = Int32 or Error`) is
> experimental, C11 backend only, and its value cannot be inspected yet —
> see [variant](lang/type/variant.md).

## Modules

### include vs import

```modest
include "libc/stdio"  // paste module into current namespace (no prefix)
                      // used for C bindings and lib modules

import "mymodule"     // import with namespace prefix
                      // used for your own Modest source modules
```

```modest
// with include — use names directly:
include "libc/stdio"
printf("hello\n")

// with import — use module prefix:
import "utils"
utils.doSomething()

// rename the namespace:
import "./engine" as eng
eng.start()
```

```modest
// included names are NOT passed on to importers of this module:
include "libc/ctypes64"         // Int here only — importers include it themselves
public include "libc/stdio"     // re-export: importers see printf too
```

```modest
module "geo/point"  // optional, first line of the file: the module's name
                    // its last part must be the file name (point.modest)
                    // public symbols become geo_point_<name> in C/LLVM
                    // (default prefix: the source basename, point_)
```

### Common includes
```modest
include "libc/ctypes64"  // C-named aliases: Int, Long, Float, Double, SizeT, Str, Char, ...
include "libc/stdio"     // printf, scanf, fopen, fclose
include "libc/stdlib"    // malloc, free, exit
include "libc/string"    // strcpy, strlen, memcpy
include "libc/math"      // sin, cos, sqrt, pow
include "libc/socket"    // socket, bind, connect, send, recv
include "libc/unistd"    // read, write, close
```

### Built-in constants

Every module sees the `builtin` namespace — compile-time facts about the
compiler and the target (from `cfg/*.toml`):

```modest
builtin.target.pointerWidth  // in bits; also wordWidth, intWidth, floatWidth, charWidth
builtin.target.arch          // compare with builtin.target.archX86_64, .archArm, ...
builtin.target.os            // .osLinux, .osMacos, .osNoos, ...
builtin.Int, builtin.Nat, builtin.Word  // target-width types (no include needed)
builtin.compiler.version.major
```

See [built-in constants](lang/builtin_constants.md) for the full list.

### Pragmas

Module-level directives; each takes effect from its line to the end of the file.

```modest
pragma prefix "p"            // output-symbol prefix for this module ("" disables it)
pragma c_include "header.h"  // emit #include "header.h" in C output
pragma do_not_include        // importers do not #include this module's header
pragma c_no_print            // omit this module's definitions from C output
```


## Statements

### Line breaks

A statement ends at the end of the line, or at a `;` — `a = 1; b = 2` (statements
and top-level definitions only; fields and arguments take `,`). `;` is allowed but
not recommended: a file that uses it uses it everywhere ([style](STYLE.md#semicolons)).

An expression continues on the next line when the line ends with a token that
cannot finish it: a binary operator (`+`, `|`, `and`, `==`, ...), `=`, `,`, `(` or `[`.

```modest
let v = a |
	(a << 8) |
	(a << 16)

printf(
	"%d %d\n",
	first,
	second
)
```

> **The operator goes at the end of the line, not at the start of the next one.**
> It is the mark that the expression continues — the parser decides at the line
> break, using what it has already read. Starting a line with `|` gives
> `unexpected token '|'`.
>
> Blank lines and comments after the trailing operator are fine — annotate the
> terms of a long expression to their right:
> ```modest
> let v = a |   // low bits
> 	(a << 8)  // next byte
> ```
> The same goes after `(`, before `)` and after the `=` of `let`/`var`/assignment.
>
> Nowhere else. The line may not break after the `[` of an index or a slice,
> before its `]` or around its `:`, after the `=` of a record literal field or
> a named argument, or after the `=` of a `type` definition. A comment there
> does not change that.

In a list (record fields, parameters, call arguments, array and record
literals) a newline separates items just as a comma does, so a list laid out
one item per line needs no commas:

```modest
type Point = {
	x: Int32
	y: Int32
}

let p: Point = {
	x = 1
	y = 2
}

func sub (
	a: Nat32
	b: Nat32
) -> Nat32 {
	return a - b
}

let d = sub(
	10
	3
)
```

> **A value construction stays on one line.** `Int32` alone at the end of a
> line with its value on the next one is an error (`value construction split
> across lines`) — in a list it would read as two items. To spread the value
> over several lines, open a parenthesis on the line of the type: `Int32 (`.

### If/Else
```modest
if condition {
	// ...
} else if condition2 {
	// ...
} else {
	// ...
}
```

### While Loop
```modest
while condition {
	// ...
	break  // exit loop
	again  // continue (next iteration)
}

while true {  // endless loop / do-while: test and break inside
	// ...
	if done { break }
}
```

### Assignment
```modest
x = 10
arr[i] = value
arr[1:4] = [1, 2, 3]  // slice assignment
ptr.field = 5         // auto-deref field write
*ptr = 100            // dereference write
```

> Not assignable: `let` bindings, `const`, and function parameters
> (see [Functions](#functions)).

### Compound Assignment
```modest
i += 1         // there is no ++ / --: this is how you count
x -= y         // also *=  /=  %=
w |= m         // also &=  ^=  — WordX only, like the operators themselves
w <<= n        // also >>=
arr[f()] += 1  // f() is called once
```

> `x op= y` is `x = x op y` with `x` evaluated once: the same operator and
> the same type rules (both sides one type, bitwise only on `Word*`, a shift
> count `NatX`). It is a statement, like `=` — not an expression.
> There is no `++` / `--`: `--x` is two unary minuses, `-(-x)`.

### Return
```modest
return value
return  // for Unit functions
```

### Inline Assembly
```modest
__asm("nop")
__asm("add %0, %1, %2", [["=r", sum]], [["r", a], ["r", b]], ["cc"])  // text, outputs, inputs, clobbers
```

> GCC extended-asm constraints; the text must match the target architecture.
> See [asm](lang/stmt/asm_inline.md).


## Operators

> **Both sides of a binary operation must be the same type.** There is no
> implicit widening — even a narrower operand is rejected:
>
> ```modest
> let a = Int32 1
> let b = Int64 2
> let c = a + b        // error: different types 'Int32' & 'Int64' in operation
> let d = Int64 a + b  // this is how you mix widths
> ```
>
> Holds for arithmetic, comparison (`==`, `<`, ...) and bitwise operators alike.
> A literal is not affected — it has a compile-time type and adopts the type of
> the other operand (`a + 5`, `w | 0xFF`).  But only its own kind: a decimal
> literal is a number and a hex one is bits, so `w | 1`, `w == 0` and `a + 0x1`
> are errors.
>
> **Shifts are the exception**: `w << n` pairs a `WordX` left operand with a
> `NatX` count of any width, or a non-negative decimal literal. A hex literal
> may be the left operand too, shifted in its written width by a compile-time
> count: `0x01 << 4` is `0x10`, `0x01 << 8` is `0`.

### Arithmetic
```modest
a + b, a - b, a * b, a / b, a % b
-a  // negation
```

### Comparison
```modest
a == b, a != b                // any two values of the same type
a < b, a > b, a <= b, a >= b  // ordering: IntX, NatX, FloatX only
```

> `==` and `!=` are defined for **every** type, as long as both sides have the
> same type — records, arrays, pointers, `Bool` and `Word*` included:
>
> ```modest
> if a == b { ... }            // Point == Point — field by field
> if hash == expected { ... }  // [32]Word8 == [32]Word8 — element by element
> if p == nil { ... }          // pointer against nil
> ```
>
> Ordering is the narrow one: `<` `>` `<=` `>=` need a type that carries a
> number. A record, array or pointer operand is rejected with
> `unsuitable value type '...' for 'lt' operation`, and so are `Word*` and
> `Char*` — a bit pattern and a code unit are not quantities. Order them
> through an explicit `NatX`: `Nat32 w < Nat32 m`.

### Logical
```modest
a and b
a or b
not a
```

### Bitwise — Word* types only
```modest
w & m, w | m, w ^ m  // and, or, xor — both operands WordX
~w                   // bitwise not
w << n, w >> n       // shifts: left WordX (or a hex literal); right NatX or a non-negative decimal literal
```

> Bit manipulation is only defined for `Word*` types — this is a deliberate split:
> - `Int*` / `Nat*` support arithmetic and ordering, but **no bitwise ops**
> - `Word*` support bitwise ops and `==`/`!=`, but **no arithmetic and no ordering** (`<`, `>`, ...)
>
> To mix, convert explicitly via value construction: `Word32 i`, `Int32 w`.
> There is no `xor` keyword — exclusive-or is `^` (`and`/`or` are Bool-only).
>
> **A hex literal is a word as wide as it is written** (`0x0F` is 8 bits,
> `0x000F` 16), and that width sticks:
> - it goes implicitly only into a `WordX` at least that wide —
>   `var w: Word8 = 0x000F` is an error; into `IntX`/`NatX` only explicitly,
>   and there its value has to fit (`Nat8 0x00FF` is fine, `Int8 0xFF` is not);
> - `~` inverts it in that width: `~0x0F` is `0xF0` even as a `Word32` —
>   write `~0x0000000F` or `~Word32 0x0F` for a full-width mask;
> - it has no arithmetic and no ordering: `0x0F + 1` is an error.
>
> **A decimal literal is a number, not bits**: it does not go into a `WordX`
> implicitly (`var w: Word8 = 0`, `w == 1` are errors), and it is no operand of
> `~`, `&`, `|`, `^` nor the left side of a shift — write `0x0`, `w == 0x1`,
> `w & 0x1`, `~Word32 0`, `Word32 1 << 4` or `0x01 << 4`.  Explicitly it goes
> in by value: `Word8 255`, `Word32 -1`.
>
> Details: [literals](lang/value/literal.md), [unary](lang/value/unary.md),
> [binary](lang/value/binary.md).

### Unary / Special
```modest
&x                             // address of
*ptr                           // dereference
sizeof(Type), sizeof(value)    // size in bytes
alignof(Type), alignof(value)  // alignment in bytes
lengthof(ArrayType)            // number of elements in array type
offsetof(RecordType.field)     // byte offset of field
```

> `sizeof` / `alignof` / `lengthof` / `offsetof` fold at compile time into a value that carries the width it needs,
> so it goes into any `NatX` that fits — `var x: Nat16 = sizeof(T)` — and
> mixes with any numeric variable. With no type to take, it becomes `Size`
> (`var x = sizeof(T)`). Of a VLA, the size is a run-time `Size`.
> `sizeof` / `alignof` of a value without a type (`5`, `let a = [1, 2]`) is an error.

> `new(value)` (experimental) copies an aggregate value (record or array)
> to the heap via `malloc` and gives a pointer: `let p = new(Point {x = 1, y = 2})`.

### Access
```modest
arr[i]        // index (element)
arr[i:j]      // slice (sub-array)
record.field  // field access
ptr.field     // auto-deref field access (no -> needed)
func(args)    // call
```

### Precedence

Loosest to tightest — each level binds tighter than the one above it.
Every binary level is left-associative: `10 - 3 - 2` is `5`, and a chain of
`or`, `and` or the bitwise operators groups the same way.

| # | Operators | |
|---|---|---|
| 1 | `or` | loosest |
| 2 | `and` | |
| 3 | `==` `!=` `<` `>` `<=` `>=` | |
| 4 | `+` `-` `&` <code>&#124;</code> `^` `<<` `>>` | |
| 5 | `*` `/` `%` | |
| 6 | prefix: `Type value` (construction), unary `-` `+` `not` `~` `&x` `*p`, `sizeof` `alignof` `lengthof` `offsetof`, `unsafe(...)` `new(...)` | |
| 7 | postfix: `f(args)` `x.field` `a[i]` `a[i:j]` | tightest |

> **All comparisons share one level, and all the bitwise operators share
> another.** Bitwise sits below (level 4), comparisons above (level 3), so the
> classic C parenthesis trap is gone: `crc & 0x1 != 0x0` means `(crc & 0x1) != 0x0`, as
> it reads. (Ordering never meets a bitwise expression anyway — there is no
> `<` on `WordX`.) Chaining two comparisons is rejected — `a == b < c` and
> `a == b == c` both give `required parentheses`, because the left half of
> such a chain is a `Bool` and comparing *that* is never what was meant.

> **Level 4 is flat, so a chain that mixes two bitwise operators is refused,
> not grouped.** `a | b & c` gives `required parentheses` — `(a | b) & c` and
> `a | (b & c)` are different answers and the level has no order to pick
> between them. Same-kind chains are fine (`s ^ 0x0F ^ 0x30`, `x >> 1 >> 2`);
> `<<` and `>>` count as one kind. Arithmetic shares the level without ever
> meeting the bitwise half — `+` `-` want `IntX` / `NatX` / `FloatX`, the
> others want `WordX`, so a mixed chain there is a type error and says so.

> **Construction binds tighter than every binary operator** (level 6):
> `Word64 b << 8` is `(Word64 b) << 8`, not `Word64 (b << 8)`.

> **Prefix forms nest freely, innermost first.** Construction and the unary
> operators share level 6 and apply right to left: `~Word64 w` is
> `~(Word64 w)`, `Int64 -x` is `Int64 (-x)`, `- -x` is `-(-x)`, `**pp` is
> `*(*pp)`. Postfix binds tighter: `&arr[0]` is `&(arr[0])`, `-p.x` is
> `-(p.x)`. `unsafe(...)` and `new(...)` are call-shaped like `sizeof(...)` —
> the parentheses delimit a full expression (`unsafe(Nat64 &x)`).

## Value Construction

Explicit type construction — not a cast. Takes a value of type A and produces a new value of type B.
Syntax: `TargetType sourceValue`

```modest
Int32 10              // integer literal → Int32
Float64 3.14          // rational literal → Float64
Nat8 0xFF             // integer literal → Nat8
unsafe(*Int32 ptr)    // pointer reinterpretation
Point {x = 1, y = 2}  // record construction
[4]Int32 [1, 2, 3]    // explicit array (fills remaining with 0)
Unit value            // discard a value (suppress warnings)
```

### Construction rules

> **Safe** — written as plain construction: `Nat8 x`.
> **Unsafe** — needs the `unsafe(...)` operator at the use site:
> `unsafe(Nat8 x)`. Permission lives in the source, not on the command line.
> (`pragma unsafe` is deprecated: still accepted, with a warning.)
> Width notation: `Y≤X` means source width is narrower or equal; `Y>X` means wider.

| Target | Safe sources | Unsafe sources | Comment |
|---|---|---|---|
| `IntX` | `Integer`, `IntY`(Y≤X), `NatY`(Y≤X), `WordY`(Y≤X), `FloatY`, `FixedY`, `Rational` | `IntY`(Y>X), `NatY`(Y>X), `WordY`(Y>X), `*T` | `FloatY→IntX` and `FixedY→IntX` truncate the fraction toward zero, at any width; compile-time overflow = error, run-time = UB#3; `*T` only if pointer width ≤ X |
| `NatX` | `Integer`, `NatY`(Y≤X), `WordY`(Y≤X), `IntY`(Y≤X), `FloatY`, `FixedY`, `Rational` | `NatY`(Y>X), `WordY`(Y>X), `IntY`(Y>X), `*T` | `IntY→NatX` applies `abs()`; `FloatY→NatX` and `FixedY→NatX` truncate toward zero, then `abs()`; a negative generic value (`-1`, `-1.5`) is an error, even explicit |
| `WordX` | `Integer`, `WordY`(any Y), `IntY`(Y≤X), `NatY`(Y≤X), `CharY`(Y≤X), `FloatY`(Y≤X), `FixedY`(Y≤X), `Bool` | `IntY`(Y>X), `NatY`(Y>X), `FloatY`(Y>X), `FixedY`(Y>X), `*T` | `WordY`(Y>X) truncates to the low X bits; signed→Word zero-extends (not sign-extends); `FloatY→WordX` reinterprets bits; `FixedY→WordX` gives the raw scaled storage |
| `FloatX` | `Integer`, `Rational`, `IntY`, `NatY`, `FloatY`, `FixedY` | `WordY` | `WordY→FloatX` reinterprets bits; `FixedY→FloatX` removes the scale; compile-time overflow = error (`Float16 70000.0`), at run time IEEE infinity |
| `FixedX` | `Integer`, `Rational`, `IntY`, `NatY`, `FloatY`, `FixedY` | `WordY` | applies the scale of the target's own `@fraction`; `WordY→FixedX` takes the raw storage as is |
| `*T` | `nil`, `*[N]T→*[]T`, `*Unit`, `String→*[]CharX`, `*[]T→*[N]T` | `*U`, `WordY`, `IntY` | `*[]T→*[N]T` safe only if element types match; otherwise full reinterpret = unsafe |
| `CharX` | `Integer`(≤X), `WordY`(Y≤X), `String`(len=1) | any numeric but `FloatY` | `String→CharX` compile-time only; string must be exactly 1 character. `FloatY→CharX` is refused even under `unsafe` — go through `IntY` |
| `Bool` | `Bool` | — | no construction from other types; use `==` / `!=` to produce Bool |
| `[N]T` | `GenericArray` (len≤N), `[M]T` (M≤N, same `T`) | — | missing elements take the element default (zero / record field defaults); `[M]T` source only by explicit construction, never shortens (use a slice); never from or to a VLA `[n]T` |
| `RecordT` | `GenericRecord` | — | omitted fields take their default: the type's default value (`0`/`false`/`nil`/...) or the field's explicit `= value` |
| `Unit` | any | — | discards the value; suppresses unused-value warning |

> **Non-obvious behaviors to keep in mind:**
> - `IntY → NatX` applies `abs()` — this is a semantic conversion, not a bitwise reinterpretation. A negative generic value has no signed type to take `abs()` of: `Nat8 -1` and `var n: Nat8 = -1` are errors.
> - `WordY → WordX` narrows without `unsafe` and keeps the low X bits — `Word8 (Word32 0x12345)`
>   is `0x45`. A `WordX` is a bag of bits with neither arithmetic nor ordering, so dropping the
>   high ones is the operation being asked for. `IntX`/`NatX` carry a number and still need `unsafe`.
>   Only the written construction narrows: `var b: Word8 = w` is still a type error.
> - `signed → WordX` zero-extends, **not** sign-extends. `Int32 -1` → `Word64` gives `0x00000000FFFFFFFF`, not `0xFFFFFFFFFFFFFFFF`.
> - `FloatY → WordX` and `WordY → FloatX` always **reinterpret bits** (like `memcpy`), never do numeric conversion.
> - `FixedX` values are stored scaled by `2^fraction`. Every construction into or out of `FixedX`
>   applies or removes that scale — except `WordX`, which is the raw storage in both directions.
>   Anything that does not land on a representable step is rounded to the nearest one,
>   with a half step going away from zero.

## Annotations

### Inlining
```modest
@inline      // suggest inlining to backend
@inlinehint  // weak inline hint (weaker than @inline)
@noinline    // forbid inlining
```

### Compile-time evaluation
```modest
@runtime  // never fold calls to this function at compile time
```

> A function whose body is one `return <expr>` over its parameters (no
> pointers in or out, no variables read) is **pure**: a call with
> compile-time arguments is folded into a constant (`const n = square(3)`,
> `[square(3)]Int32`). `@runtime` keeps such a function a run-time call —
> e.g. a test helper `func opaque (n: Int32) -> Int32 { return n }`.

### Linkage & C interop
```modest
@extern                          // declaration of a symbol defined elsewhere (no body)
@extern("symbol_name")           // ... under a different symbol name
@extern("name", backend="llvm")  // ... symbol name for one backend ("c11" or "llvm")
@alias("name")                   // definition emitted under another name (all backends)
@alias("name", backend="c11")    // output name for one backend ("c11" or "llvm")
@c_no_print                      // keep the definition out of C output (the C side already has it)
@cbyvalue                        // on a const: print its literal value at each use (C backend only)
@weak                            // weak symbol (global var, func): a strong one from another module replaces it
@extern @weak                    // weak reference: may stay unresolved, its address is then nil
```

> **`@extern` is for declarations, `@alias` for definitions.** A body —
> the block of a `func`, the initializer of a `var`/`const`, the right side
> of a `type` — makes a definition. `@extern` goes only where there is none
> (the symbol is defined outside the module, nothing is emitted for it);
> `@alias` only where there is one (defined here, emitted under another
> name). The two never go together.
>
> The first argument is the name; anything after it is named
> (`backend="c11"`). Without `backend` the name holds for every backend;
> different names per backend take one annotation each:
> `@alias("x", backend="c11") @alias("y", backend="llvm")`. On a record
> field `@alias` names the field in the output: `@alias("tm_mday") day: Int`.
>
> ```modest
> @extern("malloc")
> func myAlloc (size: Size) -> Ptr  // declaration: links to malloc
>
> @alias("INT8_MIN", backend="c11")
> const int8MinValue: Int8 = -128   // definition: C code says INT8_MIN
>
> @extern("SDL_Window")
> public type Window                // opaque C type: no right side
> ```
>
> **Extern type** — `@extern type T` (no `=`) declares an opaque C type: only
> `*T` is usable. A value of `T` (var/const/field/param/return), `[N]T`,
> `*p`, `sizeof(T)` and `alignof(T)` are errors. The name must be a C
> typedef (`"FILE"`, not `"struct dirent"`); two extern types are distinct
> even under one C name (go through `Ptr`), an alias `type U = T` is the
> same type. Top level only.
>
> A C macro or a typedef is a definition on the Modest side: the compiler
> needs its value or layout, so it is written out and named with `@alias`.
> In a module that is `include`d it is never printed anyway; elsewhere
> `@c_no_print` keeps it from clashing with the header.

> `@extern` applies to global definitions only — a local `var` cannot be
> external.

> `@weak` makes the symbol visible to the linker even when private (no
> `static` / `internal`), and calls to a weak function are never folded.
> Not on a `const` (its value is put in at each use site — use a
> `@weak var`) and not on a local `var`.

> To emit `#include` in C output use the **pragma** (module-level), not an annotation:
> `pragma c_include "header.h"`

### Symbol lifetime & diagnostics
```modest
@used    // keep symbol even if unreferenced (prevent dead-code elimination); on a global const it makes one
@unused  // suppress unused warning (`-> @unused Int`, param `x: @unused Int`)
```

> `@deprecated` is planned but not implemented yet — the compiler rejects it
> with `annotation 'deprecated' not defined` (see `docs/todo/TODO.md`).

### Type layout & memory
```modest
@branded                       // newtype wrapper (nominal typing)
@layout("packed")              // packed struct (no padding)
@layout("union")               // union-style record (all fields at offset 0)
@layout("exact")               // exact layout (no reordering/padding changes)
@volatile                      // volatile memory
@restrict                      // restrict qualifier (pointers/arrays)
@alignment(N)                  // set alignment to N bytes (C: __attribute__((aligned(N))), LLVM: align N)
@section("segment,section")    // place symbol in a specific linker section (not on a local var or const)
@section("name", alignment=N)  // same + alignment, a shorthand for @section("name") @alignment(N)
@fraction(N)                   // in a type, before FixedX: N fractional bits — `x: @fraction(16) Fixed32`
```

### Access control
```modest
type Vec2 = @public {x: Float32, y: Float32}  // on a named record: fields without a modifier become public
```

> `@const`, `@zarray`, `@no_print` / `@ll_no_print` show up
> in compiler internals, but are not accepted in source (`annotation '...' not
> defined`). To keep a module out of C output use `pragma c_no_print`.
> `@nonstatic` (no `static` in C output, no `internal` in LLVM) works on a
> global `var` and on a `func`.

### Examples
```modest
@inline
func min (a: Int32, b: Int32) -> Int32 {
	if a < b { return a }
	return b
}

@noinline
func expensive (x: Int32) -> Int32 {
	// ...
	return x
}

@extern("malloc")
func myAlloc (size: Nat64) -> *Unit

@used
var table: [256]Word8  // kept even if never referenced

@alignment(8)
var alignedBuf: [64]Word8

@section("__DATA,.xdata")
var xdata: [16]Word8

@section("__DATA,.dma", alignment=32)  // == @section("__DATA,.dma") @alignment(32)
var dmaBuf: [64]Word8

@section("__TEXT,.lut", alignment=64)  // on a global const: makes it a symbol
const sinTable: [4]Int16 = [0, 23170, 32767, 23170]

type Vec2 = @public {
	x: Float32
	y: Float32
}

type Color = @layout("union") {
	rgba: Word32
	component: [4]Word8
}
```


## Code Style

The full rules are in the [Style Guide](./STYLE.md); in short:

- Tabs for indentation; `{` on the same line as its header; `} else {`
- `func name (params)` in a definition, `name(args)` in a call
- One empty line between top-level blocks, one or two between function definitions, **two** after the `include`/`import` section and before the first function; a function with a body is never written right under the previous definition
- The file ends in exactly `}\n\n`: two `\n` after the last character, i.e. the last line plus one empty line (VS Code shows two blank line numbers below `}`, not three) — not `}\n`, not `}\n\n\n`
- Two spaces before an inline `//` comment


## Examples

### Hello World
```modest
include "libc/ctypes64"
include "libc/stdio"


func main () -> Int {
	printf("Hello World!\n")
	return 0
}
```

### Working with Records
```modest
include "libc/ctypes64"
include "libc/math"
include "libc/stdio"


type Point = {
	x: Double
	y: Double
}


@inline
func distance (a: Point, b: Point) -> Double {
	let dx = a.x - b.x
	let dy = a.y - b.y
	return sqrt(dx * dx + dy * dy)
}


func main () -> Int {
	let a = Point {x = 0.0, y = 0.0}
	let b = Point {x = 3.0, y = 4.0}
	printf("distance = %f\n", distance(a, b))
	return 0
}
```

### Pointer to Record
```modest
include "libc/ctypes64"
include "libc/stdlib"
include "libc/stdio"


type Node = {
	value: Int32
	next: *Node
}


func main () -> Int {
	let n = *Node malloc(sizeof(Node))
	n.value = 42
	n.next = nil
	printf("value = %d\n", n.value)
	free(n)
	return 0
}
```

### Arrays and Loops
```modest
include "libc/ctypes64"
include "libc/stdio"


// an array of any length arrives as a pointer to an unsized array + its length
func sum (p: *[]Int32, n: Size) -> Int32 {
	var total: Int32 = 0
	var i: Size = 0
	while i < n {
		total += p[i]  // indexing works through *[]T, not through *T
		i += 1
	}
	return total
}


func main () -> Int {
	var arr: [5]Int32 = [1, 2, 3, 4, 5]
	let first = arr[0]    // 1
	let part = arr[1:3]   // sub-array [2, 3]
	let copy = arr        // arrays are values: this copies all 5 elements

	printf("%d %d\n", first, part[1])
	printf("sum = %d\n", sum(&arr, lengthof(arr)))  // &arr: *[5]Int32 → *[]Int32
	return 0
}
```

### Pointer to Function
```modest
include "libc/ctypes64"
include "libc/stdio"


type Handler = *(payload: *Unit) -> Unit


func onEvent (payload: @unused *Unit) -> Unit {
	printf("event!\n")
}


func main () -> Int {
	var handler: Handler = &onEvent
	handler(nil)
	return 0
}
```

### Enum Idiom

Modest has no built-in enum type. The idiomatic pattern is a branded integer type plus module-level constants:

```modest
type Color = @branded Nat8
const colorRed = Color 0
const colorGreen = Color 1
const colorBlue = Color 2
```

The `@branded` annotation makes `Color` nominally distinct from `Nat8` — you cannot mix them accidentally.
Use `Nat8` for up to 256 variants, or `Nat16`/`Nat32` for larger enumerations.

### Multi-source Module
```modest
// main.modest
include "libc/ctypes64"
include "libc/stdio"
import "utils"


func main () -> Int {
	utils.greet()
	return 0
}
```

```modest
// utils.modest
include "libc/stdio"


public func greet () -> Unit {
	printf("hello from utils\n")
}
```


## Name Mapping (Modest → C / LLVM IR)

By default, symbol names are emitted as-is. Module imports add a prefix for public symbols.

| Situation | Modest | C / LLVM IR |
|---|---|---|
| Private symbol | `myFunc` | `myFunc` |
| Public symbol in module `utils` | `public myFunc` | `utils_myFunc` |
| `include`d symbol | used directly | original name, no prefix |
| `@extern` | `myFunc` | `myFunc` (no module prefix) |
| `@extern("malloc")` | `myAlloc` | `malloc` |
| `@alias("myAlias")` | `myFunc` | `myAlias` (C and LLVM) |
| `@alias("myAlias", backend="c11")` | `myFunc` | `myAlias` (C only) |
| `@alias("myAlias", backend="llvm")` | `myFunc` | `myAlias` (LLVM only) |

```modest
// module: utils

public func greet () -> Unit { ... }     // emitted as: utils_greet
private func helper () -> Unit { ... }   // emitted as: helper  (private, no prefix)

@extern("log_write")
public func logWrite (s: *Str8) -> Unit  // emitted as: log_write
```

> `public` marks a symbol as public (visible to importers). The module name becomes a prefix in the output.
> `private` (default) keeps the symbol local — no module prefix is added.
> `@extern` declares a symbol defined elsewhere, so it never carries the module prefix — it links directly to the external name.

> Because names are emitted as-is, a value identifier that is a **C keyword**
> (`double`, `switch`, `union`, `register`, ...) produces C that does not
> compile — the C backend does no mangling. Type identifiers are safe (C
> keywords are all lowercase); the LLVM backend is unaffected. See
> [identifiers](lang/identifier.md#names-reserved-by-the-c-backend).


## Key Differences from C

| Feature          | C                              | Modest                                    |
|------------------|--------------------------------|-------------------------------------------|
| Function sig     | `int add(int a, int b)`        | `func add (a: Int32, b: Int32) -> Int32` |
| Variable decl    | `int x = 10;`                  | `var x: Int32 = 10`                       |
| Struct           | `struct Point { int x; int y; }` | `type Point = {x: Int32, y: Int32}`     |
| Field via ptr    | `ptr->field`                   | `ptr.field` (auto-deref)                  |
| Arrays           | `int arr[10]`                  | `var arr: [10]Int32`                      |
| Array semantics  | decays to pointer              | ordinary value type: passed, returned, assigned **by value** (no decay) |
| Return type      | `int func()`                   | `func name () -> Int32`                  |
| Void             | `void func()`                  | `func name () -> Unit`                   |
| Logical ops      | `&&`, `\|\|`, `!`              | `and`, `or`, `not`                        |
| Bitwise ops      | any integer type               | only `Word*` types (`&` `\|` `^` `~` `<<` `>>`) |
| Continue         | `continue`                     | `again`                                   |
| Increment        | `i++`, `++i` (expressions)     | `i += 1` (statement; no `++` / `--`)      |
| Type system      | implicit/weak                  | strict, explicit                          |
| Namespaces       | none                           | `import "mod"` → `mod.name`               |


## Compilation

```bash
modest -o main -mbackend=c11 main.modest       # translate to C (main.c)
modest -o main -mbackend=llvm main.modest      # translate to LLVM IR (main.ll)
modest -o fmt -mbackend=modest main.modest     # re-emit Modest source (fmt.modest, pretty-printed)

modest -o main -mbackend=c11 -fparanoid main.modest   # warnings as errors
```

> The compiler needs `MODEST_DIR` (the repository root) and `MODEST_LIB`
> (where `include`d modules live, normally `$MODEST_DIR/lib`) in the environment.
