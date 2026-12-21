# Debugging

With `-g` the LLVM backend adds debug info to the `.ll`, and a debugger
(lldb, gdb) works in terms of the `.modest` source: breakpoints on its
lines, stepping, the call stack and variables with their Modest types.

The `c11` backend ignores `-g`: compile its `.c` with `clang -g`, and the
debugger shows the C code.


## Building

```sh
modest -g -mbackend=llvm -o main main.modest
clang -g -c main.ll -o main.o
clang main.o -o main
lldb ./main
```

> On macOS link from the object file, as above. A one-step
> `clang -g main.ll -o main` deletes its temporary `.o`, and the debug
> info lives there: the debugger then finds none.


## What the debugger sees

Lines: `b main.modest:14`, `next`, `step`, `finish`, `bt`. A function
without a closing `return` leaves on the line of its `}`.

Variables, with the types as written in Modest:

| Source | lldb |
| :-- | :-- |
| `var i: Int32 = 0` | `(Int32) i = 0` |
| `var pt = Point {x = 3, y = 4}` | `(Point) pt = {x = 3, y = 4}` |
| `var arr: [3]Int32 = [10, 20, 30]` | `(Int32[3]) arr = ([0] = 10, [1] = 20, [2] = 30)` |
| `n1: Node` with `next: *Node` | `p n1.next->value` |
| `s: *Str8` | `(Char8 *) s = 0x… "hello"` |
| `xs: *[]Int32` | `(Int32 *) xs = 0x…`, `p xs[2]` |
| `let k = 5`, `let r = 1.5` | `(Integer) k = 5`, `(Rational) r = 1.5` |
| `var counter: Int32` at the top level | `p counter`, `target variable` |
| `public const greeting: *Str8 = "hi"` | `(Char8[3]) greeting = "hi"` |

Parameters and `let` are shown like `var`. A variable of a nested block
(`while`, `if`) is visible only inside it.

> Notes:
>
> - Not shown yet: VLA variables, a `let` of a generic string or array
>     (`let xs = [1, 2, 3]`), a string constant without a type
>     (`const greeting = "hi"` is substituted at each use and has no
>     symbol, like a `#define` in C).
> - A variant is shown as its number, `FixedX` as its raw integer.
> - lldb prints an array of 8-bit integers as a string, as it does for
>     `int8_t` in C; `p/d table` prints the numbers.
> - Before its own line a variable shows garbage, as in C.


## What `-g` changes in the code

Only under `-g`:

- a function keeps a frame pointer (`"frame-pointer"="non-leaf"`, as
    with `clang -g`); without it lldb, at the `ret`, does not find the
    caller and `next` from the last line stops twice;
- a parameter or a `let` that lives in a register gets a stack slot
    with its copy, for the debugger to point at — the code still reads
    the register:

```llvm
let k = n * 2   ->   %.tmp3 = alloca i32 ; store i32 %5, ptr %.tmp3
```

Without `-g` the output is the same as before, byte for byte.


## How it works

`src/backend/llvm/debug.py` writes the debug info as LLVM metadata: DWARF 4,
language `DW_LANG_C11`. Each function gets a `!DISubprogram`, each
instruction the `!DILocation` of the statement it came from, each
variable a `!DILocalVariable` tied to its slot:

```llvm
%7 = call %Int32 @add(%Int32 %5, %Int32 %6), !dbg !15
call void @llvm.dbg.declare(metadata ptr %s, metadata !12, metadata !DIExpression())
```

The metadata nodes are numbered by `LModule.md()` in
`src/backend/llvm/llshape.py`. Tests: `tests/backend/llvm/debug_info*.modest`.
