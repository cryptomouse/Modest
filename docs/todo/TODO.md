# Design TODO

## Comment pass-through to output

Design intent (Alex, 2026-07-08): the `c11` and `modest` backends should
carry source comments into the output text; the `llvm` backend is not
required to.

Status: `modest` carries them all, at the top level and inside bodies
(2026-11-24). `c11` prints only the comments that stand on their own
(a blank line under them); a comment above or trailing a definition or
a statement is dropped. `docs/lang/comments.md` documents the current
behavior. To be fixed for `c11`.

## Identifier-class errors: parser → trans

Observation (2026-07-08): the lexical id/Id split produces poor
diagnostics at definition sites — `var Xx: Int32` fails with
`unexpected token 'newline'`, and `type myInt = ...` parses silently
but the name is unusable in type position.

Direction: keep the lexical split itself (it is load-bearing — `Id`
starting a type expression is what disambiguates construction
`Int32 x` from a call/value without semantic lookahead), but let the
parser accept either class at *definition-name* position and report the
mismatch in trans (or at parse time) with a clear message:
`type name must start with an uppercase letter` /
`value name must start with a lowercase letter`.

## Zero-terminated strings via `@zarray`

Design intent (Alex, 2026-06-11):

- A string literal contains **exactly** the characters written — no
    implicit terminator.
- The terminator appears at *construction* of a zero-terminated array.
    `@zarray` marks an array type as zero-terminated; constructing a value
    of such type appends the terminator.
- The built-in string types should carry the attribute:

    ```modest
    type Str8  = @zarray []Char8
    type Str16 = @zarray []Char16
    type Str32 = @zarray []Char32
    ```

- Consequences:
    - `*Str8 "xxx"` → array of 4 chars (terminator appended by
      construction);
    - `[]Char8 "xxx"` → array of exactly 3 chars, **no** terminator.

Status: the `@zarray` annotation is recognized by the compiler
(`hlir/types.py`), but the built-in `Str*` types do not carry it yet;
zero-termination currently comes from the C backend emitting C string
literals. To be implemented.

## Stack budget diagnostics

Idea (2026-06-12): per-target limits in `cfg/*.toml`, each producing a
warning when exceeded (error under `-f paranoid`). Three separate
limits — they answer different questions and have different fixes:

```toml
byvalue_copy_warn  = 64    # 1. implicit copy at a call boundary
stack_object_warn  = 128   # 2. single local object size
frame_warn         = 256   # 3. estimated locals total per function
```

1. **By-value copy** (param / return / assignment of a large value) —
    "you are copying needlessly"; fix: pass `*[N]T` / `*[]T`.

    ```
    warning: array of 4096 bytes passed by value (threshold 64);
             consider *[N]T
    ```

2. **Stack object** — "you are spending the budget"; a large local may
    be intentional but must be visible; fix: move to a global / pool.

3. **Frame size** — sum of locals per function. Honest *lower-bound
    estimate* only: actual layout, spills and alignment are decided by
    the C compiler, and VLAs are unbounded at compile time (warn on VLA
    presence separately?). Embedded analogue: GCC `-fstack-usage`.

Future extension: frame estimates + call graph + recursion ban =
statically provable max stack depth for the whole program — a rare and
valuable guarantee for embedded targets.

(Related but rejected for now: RVO-style lowering of array returns to
write directly into `__out` — deliberately left to the C optimizer.)

## LLVM backend: share stack slots between disjoint scopes

Noted 2026-12-01. Every `var`/`let` slot and every temporary is an
`alloca` taken once for the whole function (BUG#96), and each one keeps
its own memory, even when the scopes never overlap:

```modest
while a { var buf: [256]Word8 ... }
while b { var tmp: [256]Word8 ... }   // 512 bytes of frame, 256 would do
```

Clang marks each local's scope with `llvm.lifetime.start/end`, and the
StackColoring pass then gives such slots one place in the frame:

```llvm
call void @llvm.lifetime.start.p0i8(i64 256, i8* %buf.i8)   ; scope entered
call void @llvm.lifetime.end.p0i8(i64 256, i8* %buf.i8)     ; scope left
```

Direction: `start` where the declaration is, `end` at the end of its
block and on every exit from it: `again`, `break`, `return`. A VLA's
stack is already given back that way: at the end of its block
(`block_stack_mark`) and on `again`/`break` by the loop's mark
(`print_stmt_while`); the same places can emit `lifetime.end`. Matters for
embedded targets, where the frame is the stack budget (see
[Stack budget diagnostics](#stack-budget-diagnostics)). StackColoring
runs only with optimization on.

## Settings hierarchy: config → CLI → pragma

Idea (2026-06-12): one settings model with three layers, closest to the
code wins (same shadowing rule as name scoping):

1. `cfg/*.toml` — target/project knowledge, lives in the repo;
2. CLI flags (`-m`, `-f`) — knowledge of this particular build (CI,
   debugging); already override config;
3. module-level pragmas — the module author's knowledge, travels with
   the code; already exists ad hoc (`pragma prefix`, `pragma c_include`).

Design constraints to resolve **before** implementing:

- **Whitelist.** Only locally-scoped settings are pragma-overridable
  (warning thresholds, unsafe, prefix, output style). Globally-coherent
  settings (type widths, arch/ABI/endianness, backend) must not vary
  per module — differing `intWidth` between modules breaks ABI at the
  module boundary.
- **Tighten-only for safety keys.** A pragma must not weaken what the
  CLI demanded (CI runs `-f paranoid`; a module must not opt out).
  Precedent: Rust `allow`/`warn`/`deny` are overridable, `forbid` is
  final. One rule suffices: inner layers may only increase strictness
  of safety-class keys (or: config/CLI may mark a key `final`).
- **Provenance.** With three layers, diagnostics need "who set this
  value": store the origin (`cfg/avr.toml:12` / CLI / `pragma at
  main.modest:3`) next to the value, show it in `-v` and in warning texts.
  Analogue: `git config --show-origin`.

## Conditional compilation (`$`-directives)

Historical design, not implemented; the `$name` token was removed from
the lexer as unused, so `$` is now a bad symbol:

```
$if (<#immediate Bool#>)
	...
$elseif (<#immediate Bool#>)
	...
$else
	...
$endif
```

Companions from the same design: `__defined("id")`, `@undef("id")`,
compiler messages `@info` / `@warning` / `@error`, `@feature("unsafe")`.
Removed from `docs/lang/directive.md` (which now documents pragmas)
until reimplemented.

## LLVM backend: merge `ass` and `field_get`

Cleanup noted 2026-08-09, while fixing an invalid-IR bug in the LLVM
backend (former BUG#17).

`src/backend/llvm/codegen.py` has two near-identical helpers that turn a value
plus indexes into an address:

| helper | called from | for |
| :-- | :-- | :-- |
| `ass` | `do_eval_index` | array element |
| `field_get` | `do_eval_access` | record field |

They differ in only two ways: `field_get` checks `by_value(left)` and falls
back to `extractvalue` for an operand that has no address, while `ass`
assumes a pointer unconditionally; and `ass` prepends the leading zero
index itself where `field_get` does it in the pointer branch. `ass` also
carries the VLA special case, which `field_get` has no need for.

That asymmetry was the bug: `b.data[0]` on a by-value record parameter
went through `field_get` (correctly producing a register value), then through
`ass` (which emitted `getelementptr` on a non-pointer). The fix gave
composite parameters an address on entry — see `param_needs_holder` — so
`ass` now always gets what it assumes. The duplication remains.

Direction: one helper. `do_eval_slice` contains a *third* copy of the
same by-value check (with a nice `expected immediate index value`
diagnostic for the runtime-index case), so there are three places
encoding one rule. Worth folding together — the class of bug this
produces is silent invalid output, not a compile error.

Also worth revisiting at the same time: `param_needs_holder` must be
consulted in three places (parameter naming, the locals table, the
holder `alloca`) and the emitted IR contradicts itself if they disagree
— that coupling would be better expressed once.

## Opt-out annotation for default initialization

Design intent (Alex, 2026-09-06): a variable declared without an
initializer is initialized to the default value of its type, so reading
one is always defined. Where that costs too much — a large local buffer
that is filled right after — an annotation says "do not initialize this
one".

```modest
var buf: [4096]Byte        // zeroed on entry
@noinit var buf: [4096]Byte    // name not decided
```

Status: the default half landed in `def_var_common` (`src/semantic/def_var.py`)
— an undefined initializer becomes `zero_default_value(var_type)`, the
zero of every type built by `zero_literal` (`src/hlir/values.py`). The annotation
itself is not implemented.

To resolve when implementing:

- **The annotation is not visible where the default is substituted.**
  `def_var_common` runs before annotations are attached:
  `def_add_annotations` is called by `def_var_global` after it returns,
  and `do_stmt_var` attaches local attributes after it too. Either
  materialize the default later (in `def_var_local` / `def_var_global`,
  once the attributes are known) or read `x['anno']` inside
  `def_var_common`.
- **Keep `is_initialized` false for an opted-out variable.** The
  "attempt to use an uninitialized value" diagnostic (`do_rvalue`) is
  driven by that flag; with default init it is now always true, and the
  opted-out case is the only one left that still needs the check.
  Otherwise the annotation is a hole with no diagnostic behind it.
- **`tests/lang/stmt/var/uninitialized.modest` must be rewritten.** It
  currently expects five uninitialized-read errors and fails on all
  three backends; under the new rule it becomes the test for the
  annotation.

Settled (2026-09-06): the default is a real zero value carrying a
`default_value` flag, not a separate `ValueDefault` class. The value is
an ordinary literal everywhere it is printed; the flag holds the one
thing not visible in it — that nobody wrote it — and the two places that
care read it through `is_default()`: a global then gets no initializer
(C and LLVM zero it anyway) and the `modest` backend prints the
declaration back as it was written.

## Brace style: K&R or Allman, one per file

Design intent (Alex, 2026-10-05): allow Allman (`{` on its own line) as
an official style next to K&R (`{` on the header line), but a file must
use **one** of them throughout — never mixed.

Today: `docs/STYLE.md` prescribes K&R only.  The parser already accepts
both forms (`docs/lang/stmt/block.md`, `ALLOW_BRACE_ON_NEXT_LINE` in
`src/parser.py`), and the `modest` backend can emit either
(`backend.modest.brace_style` / `else_style`).  `examples/0` and
`examples/1` are written in Allman.

Open points:

- The rule is about **blocks** only (`func`, `if`, `else`, `while`).
  Record types and literals (`type Sample = {`) are not blocks and keep
  `{` on the same line in either style — otherwise every Allman file with
  a record type would count as mixed.
- Enforcement: the first block of a file fixes its style, every later
  block in the other style is diagnosed (warning or error — to decide).
- Next-line `else` is still experimental; decide whether Allman implies it.
- When adopted: update `docs/STYLE.md`, and pick the style for the
  `modest` backend's output from the source file rather than only from
  the settings.


## `@deprecated` annotation

Design intent (Alex, 2026-10-09): `@deprecated` on a definition marks it
as deprecated; every use site gets a warning.

Status: not implemented — the annotation is rejected with
`annotation 'deprecated' not defined`. The use-site half already exists
(`semantic/util.py`: `using a deprecated type` / `using a deprecated value`
fire on `hasAttribute("deprecated")`), but nothing turns the annotation
into the attribute: the definition loop in `semantic/` maps only
`extern`, `alias`, `c_no_print`, `used`, `unused` and reports everything else. To do:
`anno_to_attribute(df, annos, 'deprecated')` there (and for types in
`def_type_global`), plus a test per definition kind. When done, return
it to `docs/CHEATSHEET.md`.

## `@section(..., alignment=N)` together with `@alignment(M)`

Deferred (Alex, 2026-11-19): when both are given, the separate
`@alignment` silently wins. Intended: an error whenever both are present,
even if N == M, so there is never a question of which one counts.

```modest
@section(".dma", alignment=32) @alignment(16)   // today: align 16, no diagnostic
var buf: [64]Word8
```

## Packages: one API module as the only way out

Design intent (Alex, 2026-11-21): the level above modules. Nothing is
implemented yet. Today there is only "file = module", `import`/`include`,
and `private`/`public`.

**Package = a directory with `modest.toml` at its root.** Subdirectories
only organise files and do not form their own packages. Without a
`modest.toml`, the whole project is one unnamed package, so existing
programs keep working as they do now.

```
mathlib/
  modest.toml        # [package] name = "mathlib"
  mathlib.modest     # the API module: import "mathlib"
  vec.modest         # mathlib/vec
  detail/simd.modest # mathlib/detail/simd
```

**Visibility stays two-level.** There is no `internal`. `public` always
means "exported from the module". The package is a closed box, and its
only exit is the API module, the file named after the package. A
package user sees only what is `public` in that file. Anything `public`
in another module of the package is visible inside the package only.

```modest
// mathlib/vec.modest
public func add (a: Vec2, b: Vec2) -> Vec2 { … }  // visible in mathlib only

// mathlib/mathlib.modest
import "./vec"
public use vec.Vec2, vec.add   // now visible outside as mathlib.add
public func version () -> Word32 { … }  // may also define things itself
```

Rules:

- **`public use` re-exports without making a copy.** `mathlib.Vec2` and
  `vec.Vec2` are the same type, not an alias-made new type. Otherwise a
  user's `mathlib.Vec2` would not be compatible with the package's own
  `Vec2`.
- **The existing "public may not expose private" check extends to the
  package.** What is public in the API module may not expose a type that
  is not visible outside. If `mathlib.add` returns `vec.Vec2`, then
  `Vec2` must be re-exported as well, or it is an error.
- **Importing a non-API module of another package is an error**, and
  the message names the fix:
  `'vec' is internal to package 'mathlib'; use import "mathlib"`.
- **The first import-path segment is a package name**: the package's
  own name or a dependency listed in `modest.toml`. Then `MODEST_LIB` is
  searched, so `libc` is also a package. Importing an undeclared package
  is an error.
- **The module name comes from its path inside the package**
  (`mathlib/detail/simd`). Inside a package, `module "…"` is redundant.
- **Symbols carry the package prefix**: `mathlib_vec_add`. Two packages
  that both have a `vec` module do not clash at link time. A re-export
  keeps the original symbol. A shorter C name such as `mathlib_add` is an
  opt-in through `@alias`.
- **No cycles between packages**, the same as between modules.

Build output for a package:

```
libmathlib.a            # or .o / .ll
include/mathlib.h       # from the API module only: the public C header
mathlib.modi            # interface for Modest importers (no sources needed)
```

Non-API modules produce internal headers that are not installed. When the
package is built as one unit, their symbols can become `static`.

Dependencies, minimal version:

- Sources are `path` and `git` (tag or commit) only, with no central
  registry.
- `modest.lock` records exact commits.
- `modest vendor` copies dependencies into the tree. Embedded builds are
  often required to be reproducible and offline.
- One version of each package per build. Two copies would produce two
  `fixedpt_q16_mul` symbols, so a version conflict is an error for the
  user to resolve.

Explicitly out of scope:

- A `package` keyword in sources. The file system and `modest.toml`
  define the package.
- Implicit module initialization, such as Go's `init()` or C++ static
  constructors. Initialization is an explicit `pkg.init()` call from
  `main`.
- Per-package features or conditional compilation. `cfg/*.toml` and
  pragmas cover that.
- Workspaces with several packages in one toml.

Selective import is a related, independent idea. It would replace
`include` for Modest modules and leave `include` to C bindings:

```modest
import "geo/point" (Point, make)   // only these names, unqualified
```

Suggested order: `modest.toml` with `name` plus the API-module rule →
package prefix and module name from the path → `public use` →
`[dependencies]` (`path`, then `git` with lock) → `.modi` interfaces.
The non-trivial part is making `public use` keep the identity of what it
re-exports.

Open: how tests reach package internals. One option is a `[test]` section
in toml that gives test modules package-level visibility.

## Annotations for the storage of a `const`

Design intent (Alex, 2026-12-06): a `const` does not fix its storage, the
compiler picks it (`docs/lang/def/const.md`, "Storage"); LLVM is the main
backend, C11 an optional one. Annotations to choose the storage by hand
(substitute only, store in the object file) come only when a need shows
up.

Also open: `unnamed_addr` on a stored constant. The language takes no
address of a constant, so LLVM could merge equal ones, but C code linked
against a public constant still may compare addresses.

## Debug info (`-g`): what is left

Status (2026-12-16): lines, local and global variables, parameters,
strings and generic `let` literals are shown
(`docs/compiler/debugging.md`). Not yet:

- **VLA variables.** Plan: save each frozen dimension
    (`frozen_vla_volumes`) in a slot, tie an artificial variable to it
    (`DIFlagArtificial`), and describe the array with
    `!DISubrange(count: !<that variable>)`, as clang does for `int a[n]`.
    Each VLA variable gets its own type node, past the type cache. Out of
    scope: VLA in records, pointers to VLA, VLA parameters.
- **Variant** — shown as a number; an enumeration type
    (`DW_TAG_enumeration_type`) would show the names.
- **`FixedX`** — shown as the raw integer; DWARF has a fixed-point
    encoding, but lldb hardly supports it.
- **`let` of a generic string or array** — no slot and no LLVM type;
    a string could be tied to its `@.strN`, an array would need a slot.
- Checked with lldb on macOS only; gdb on Linux not tried. The tests
    check the `.ll` and that clang accepts it, not a debugger session.
