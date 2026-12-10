# Modest Style Guide

The official way to write Modest source.  Every `.modest` file in this
repository follows it — library, examples, tests and test fixtures alike.

The compiler accepts more than this guide allows: these are rules of
writing, not of the language.  Where a rule *is* enforced by the compiler,
it says so.


## File layout

- Between semantically distinct top-level blocks (type definitions,
  constants, variables) — **one empty line**.
- Single-line `type` definitions may follow each other line by line, with
  no empty line between them.  An empty line between them is still allowed:
  use it to split the types into groups by meaning or purpose.
  ```modest
  type CbC = @abi("C") (v: I3) -> I3
  type CbModest = (v: I3) -> I3

  type Handle = Word32
  ```
- After the `include`/`import` section — **two empty lines**, separating
  it from whatever definitions follow.
- Between function definitions — **one or two empty lines**.
- Before the function-definitions section (after the includes, types,
  constants and variables) — **two empty lines**, so the functions are
  clearly set apart from the preamble.
- A function definition **with a body** is separated from the previous
  definition, of any kind, by **at least one empty line** — never written
  right under it.  Bodiless declarations (e.g. `@extern` prototypes) may
  follow each other line by line.
- A comment or annotation that belongs to a definition sits right above
  it, with no empty line between; the empty lines go above the comment.
- When a function ends and the next function is preceded by comments or
  annotations, they are separated by **exactly one empty line** (not one
  or two, as between bare function definitions) — the comment block
  already sets the next function apart.
- The file ends with exactly **two `\n` characters** after its last
  character, and nothing else — no spaces, no tabs. The last three bytes
  are `}\n\n` (or `<last char>\n\n`):
  ```
  }⏎      ← last line of code, ended by its own \n
  ⏎       ← the one empty line
  ```
  Not `}\n`, not `}\n\n\n`. VS Code numbers one more line after the
  final `\n`, so below `}` it shows two blank line numbers, not three.
  Check: `tail -c 3 file.modest | od -c` prints `}  \n  \n`.
  `misc/stylecheck.py` checks it (rule `eof`), `--fix` repairs it.

```modest
include "libc/ctypes64"
include "libc/stdio"


type Point = {x: Float64, y: Float64}

const maxSize = 100


// set p to the origin
func init (p: *Point) -> Unit {
	p.x = 0.0
	p.y = 0.0
}


func distance (a: Point, b: Point) -> Float64 {
	let dx = a.x - b.x  // x delta
	let dy = a.y - b.y  // y delta
	return sqrt(dx*dx + dy*dy)
}

// true if p lies at the origin
@inline
func isOrigin (p: Point) -> Bool {
	return p.x == 0.0 and p.y == 0.0
}
```


## Indentation

- Indent with **tabs**, one tab per nesting level.


## Names

- *PascalCase* for types, *camelCase* for everything else: variables,
  constants, functions, parameters, fields, modules.
- Identifiers are ASCII only; Unicode belongs in comments and string
  literals.

The case of the first letter is enforced by the compiler — it is what
tells a type identifier from a value identifier
([identifiers](./lang/identifier.md)).  The rest of the casing is style.


## Functions

- In a **definition**, the name is separated from the parameter list by a
  space; in a **call** it is not:

```modest
func add (a: Int32, b: Int32) -> Int32 {
	return a + b
}

func main () -> Int {
	return add(1, 2)
}
```


## Braces

- The opening `{` goes on the same line as its header (`func`, `if`,
  `else`, `while`).  The compiler also accepts it on the next line
  ([block](./lang/stmt/block.md)), but library code does not use that.
  (Planned: Allman as an alternative, one style per file — see
  [TODO](./todo/TODO.md#brace-style-kr-or-allman-one-per-file).)
- `else` follows the closing `}` on the same line: `} else {`.  The
  next-line `else` is experimental and may be dropped.


## Semicolons

- A statement ends at the end of its line.  The compiler also accepts a
  `;` after any statement or top-level definition, but it is **allowed,
  not recommended**.
- The one place it is at home: several short statements on one line —
  `var a: Int32 = 1; var b: Int32 = 2`.
- A file that ends its lines with `;` anyway does so **everywhere**: every
  statement and top-level definition in it ends with `;`.  One style per
  file — never a mix.
- Even then, no `;` after the `}` that closes a body (`func`, `if`, `else`,
  `while`) — the brace already ends it.  A `}` that ends a type or a
  record literal is not a body: `type Point = {x: Int32, y: Int32};`.

```modest
// either — the recommended style
var total: Int32 = 0
total = total + step

// or — consistently, through the whole file
var total: Int32 = 0;
total = total + step;
```


## Comments

- An inline comment (to the right of a line of code) is separated from
  the code by **at least two spaces**: `return 0  // done`.  More spaces
  are fine when they align the comments of neighbouring lines into a
  column; the gap is made of spaces only, never tabs.

```modest
const eperm: Errno = 1   // Operation not permitted
const enoent: Errno = 2  // No such file or directory
const esrch: Errno = 3   // No such process
```

- When a comment explains something hard to grasp (a non-obvious
  transformation, a trap, the reason for a workaround), show it with a
  **micro-example** (one to three lines of Modest, C or LLVM IR, often
  as a before → after pair) instead of describing the code in words.
  Keep the prose for what the example cannot show: the *why*.  Plain
  code does not need an example; add one only where it saves the reader
  real effort.

```modest
// The pointer is the register block itself, not a variable holding it:
//
//   regs[1] = 1   ->   ((volatile uint32_t *)REGS)[1] = 0x1;
//
// so each access reaches the device, and none is merged or dropped
const regs = unsafe(*@volatile [4]Word32 Word32 0x60081000)
```


## See also

- [Cheat sheet](./CHEATSHEET.md) — the language itself
- [Tests](../tests/README.md) — tests follow this guide too
- `misc/stylecheck.py` — checks sources against this guide; `--fix`
  repairs the layout rules in place
