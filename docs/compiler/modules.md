# Module Architecture

Who owns what, and who depends on whom.

This page is about *responsibility and coupling*. For the file map see
[STRUCTURE.md](./STRUCTURE.md); for the flow of one compilation see
[overview.md](./overview.md).

## Layer map

Arrows point from dependent to dependency (load-time imports only —
the back-edges are listed [below](#cycles-and-deferred-imports)).

```
  layer 6   main.py ──────────────────────────┐  dynamic import:
              │                               │  settings['backend']
              ▼                               ▼
  layer 5   semantic/               backend/c11.py   ──► cshape (external)
              │                     backend/llvm/codegen.py
              │                     backend/modest.py
              ▼                               │
  layer 4   lexer.py  parser.py  printer.py   │
              │                               │
              ▼                               │
  layer 3   ct/ (arith)   layout.py           │
              │                               │
              ▼                               ▼
  layer 2   hlir/  (base → stmts, types → values → defs)    error.py
              │
              ▼
  layer 1   settings.py   textinfo.py   utils/ (bits, real, unicode)
```

Two things are worth reading off this picture:

- **`hlir` is the hub** of the middle and back end: `semantic`, `ct`
  and the backends do `from hlir import *`. It is the shared vocabulary
  — change a field name there and all four consumers (semantic and the
  three backends) move with it. The front end (`lexer`, `parser`) and
  `error` do not import it: what they share with it is the source
  position, `textinfo`.
- **The backends are leaves.** Nothing imports them statically; `main`
  loads one by name. Adding a fourth backend touches no existing
  module.

## Modules

### Layer 1 — foundation (no internal imports)

A module goes into `utils/` only if it imports nothing but the standard
library. `settings.py` qualifies too (its one import of `error` is
deferred, see below), but stays outside: it is configuration, not
computation. So does `textinfo.py`: it is the source position every
layer above carries, not a helper.

`textinfo.py` — `TokenInfo` (one token: file, line, offsets, length),
`TextInfo` (a span of tokens: start, mid, end) and `builtin_ti` (the
position of what the compiler made itself). The lexer makes them, the
parser spans them, `error` prints the source line under them, AST and
HLIR nodes carry them as `.ti`. `hlir` re-exports all three.

| Module | Responsibility | Public surface |
| :-- | :-- | :-- |
| `settings.py` | Global configuration, filled by `main` from `cfg/*.toml`, `--config` and `-m` / `-f` flags. The dict and the feature list are private; a setting that is missing from the config and from `DEFAULTS`, read without a default, is a `fatal`. | `get_setting`, `set_setting`, `merge_settings`, `backend_settings`, `has_feature`, `add_feature` |
| `utils/bits.py` | Integers on the target machine: alignment, bit widths, zero-extension, fixed-width packing. | `align_to`, `align_bits_up`, `nbits_for_num`, `nbytes_for_bits`, `int_zext`, `pack_int` |
| `utils/real.py` | Reals on the target machine: IEEE 754 rounding, range limits, literal printing, the `FixedX` scale. | `pack_float`, `float_max`, `float_overflows`, `float_special`, `str_fractional`, `fixed_from_number`, `fixed_to_number` |
| `utils/unicode.py` | Both encoding directions: UTF-32 ↔ UTF-8/16/32 code units. | `chars_to_utf8/16/32`, `utf32_chars_to_utfx_cc`, `utfx_chars_to_utf32_chars` |

> `utils.bits` and `utils.real` are one model cut along the kind of
> number: what a value looks like on the target machine (`utils.real`
> holds the `FixedX` scale too). Both halves are needed by `semantic`,
> `hlir/types` and two of the backends.

### Layer 2 — `hlir/` — the data model

| File | Responsibility |
| :-- | :-- |
| `base.py` | What every node is made of: `Entity` base, `Module`, `Id`, `Field`, `Initializer`, lookup by id, and the constants several kinds of node share (`HLIR_VALUE_OP_*`, `HLIR_ACCESS_LEVEL_*`, `TYPE_RECORD_LAYOUT_*`). Re-exports `textinfo`. |
| `stmts.py` | ~25 `Stmt*`, definitions included. |
| `types.py` | ~13 `Type*` and `HLIR_TYPE_KIND_*`. |
| `values.py` | ~40 `Value*`, `HLIR_VALUE_STORAGE_CLASS_*`, `HLIR_VALUE_STAGE_*`, the zero of a type (`zero_literal`, `zero_default_value`), `create_default_value`. |
| `defs.py` | Target-independent builtins: factories (`type_int_create`, `type_nat_create`, `type_float_create`, …), singletons (`typeBool`, `typeUnit`, `typeInteger`, `typeNil`, `typeFreePointer`, `typeByte`, `type__VA_List`), selectors (`type_select_int/nat/char`, `type_integer_for`), literals (`value_integer_create`, `value_bool_create`, `value_string_create`, `value_rational_create`). |
| `__init__.py` | Re-exports all five, so `from hlir import *` is the single entry. |

Inside the package the imports form a tree, no cycles: a value has a
type, a type knows nothing of values.  The zero of a type is a value, so
it is built in `values.py` (`zero_literal`), not by the type.  Annotations
are lazy (`from __future__ import annotations`).

Depends only on `utils.bits`, `utils.real` and `textinfo`. Field-level documentation:
[hlir-internals.md](../agents/claude/hlir-internals.md).

### Layer 2 — `error.py`

Diagnostics and the error budget: `note` / `info` / `warning` / `error`
/ `fatal`, warning and error counters, `MAX_ERRORS = 10` hard stop, ANSI
coloring, source-line extraction with caret highlighting, and the
verbose `log` / `log_push` / `log_pop` trace used by `semantic`.

Depends on `settings` (the `paranoid` feature promotes info → warning →
error) and on `textinfo`.

### Layer 3 — `ct/` — compile-time evaluation

| Module | Responsibility | Public surface |
| :-- | :-- | :-- |
| `ct/arith.py` | Operations over bare assets: binary, shift, unary, and the range check. A type comes in as `Num` (kind, width, sign, `FixedX` scale), not as `Type`; errors are exceptions (`ArithError`, `DivByZero`), not `error()` — only the caller knows where to report them. | `Num`, `NUM_*`, `binary`, `shift`, `unary`, `fits`, `div_trunc`, `rem_trunc` |

`semantic/ops.py` folds constants through it, translating `Type` → `Num`
in `num_of_type`. It is also meant as the arithmetic core of a future VM
for compile-time calls. Depends on `hlir.base` for the
`HLIR_VALUE_OP_*` codes only, and on `utils.bits` / `utils.real`.

### Layer 3 — `layout.py` — memory layout on the target

| Module | Responsibility | Public surface |
| :-- | :-- | :-- |
| `layout.py` | Size, alignment, padding and field offsets in bytes — the target's ABI, not the IR. Bit widths stay in HLIR (`Int32` is 32 bits; a pointer's width comes from `hlir_init`). Computed on demand from the type, nothing stored in the nodes. | `size_of(t)`, `align_of(t)`, `offset_of(record, field)` |

The one door to byte layout: `semantic` folds `sizeof`/`alignof`/`offsetof`
through it; the backends and `metrics` read sizes from it.  The rules
for alignment and padding live here and nowhere else.
Since nothing is cached, a record whose field type is completed later
(`update`) or whose `@layout` is set after construction answers with
its current layout.

### Layer 4 — front end

| Module | Responsibility | Entry point |
| :-- | :-- | :-- |
| `lexer.py` | `Lexer` rule engine + the `CmLexer` rule table. Newlines are tokens; capitalized identifiers get their own token class, so the parser can tell types from values lexically. | `CmLexer().run(filename)` → `[(class, text, TokenInfo)]` |
| `parser.py` | Recursive descent with backtracking (`getpos` / `setpos`). Precedence is the call chain `expr_value_1` (loosest) … `expr_value_8` (postfix). Emits plain dicts, not classes. | `Parser().parse(tokens)` → AST |

`parser.py` does **not** import `lexer.py` — it consumes the token list
structurally. The two are coupled only through the token tuple shape.

`printer.py` prints HLIR types and values as Modest source: `str_type`
names a type in a diagnostic of `semantic`, and `backend/modest.py`
prints expressions with it, adding statements and the file around them.
HLIR itself does not print. A multi-line record or literal is
indented from `indent`, the level of the statement it stands in: the
backend passes its own, the nesting below it the printer adds itself.
The one state it holds is `cmodule`, the module being printed (`None` in
a diagnostic), through whose imports types of other modules are named.
Depends on `hlir`, `error`, `utils.real` and on `parser` for the AST
kinds of annotation arguments, printed as written.

### Layer 5 — `semantic/` and the backends

**`semantic/`** — the translator, and by far the largest package
(~6 400 lines: fifteen modules, with `symtab`, `resolver` and
`annotations`, and the `cons/` subpackage; the map is in
`semantic/__init__.py`).
Its mutable state — current module, symtab, definition — lives in
`semantic/state.py`. It owns:

| Area | Module | Functions |
| :-- | :-- | :-- |
| Startup | `builtin` | `init()` — reads `settings`, hands the pointer width to `hlir_init(...)`, builds the `systypes.*` types (`systypes.init`), then builds the `builtin`, `builtin/target` and `builtin/compiler` modules via `create_builtin_module()` |
| Driving | `toplevel` | `translate(abspath)` — lex → parse → `process_module` |
| Module processing | `toplevel` | `collect_items` (`semantic/resolver.py`) puts the module, its directives, definitions and comments, into a list of `Item`; `resolver.resolve_directives` does the imports and the pragmas; `create_prototypes` gives every global definition its prototype (a constant or a variable gets a value with an incomplete type; a lookup that meets it while its item is unresolved resolves it on demand) and parses its annotations; `resolver.resolve_outlines` resolves the headers (constants, types, variables, function signatures) in source order, then `resolver.resolve_bodies` the function bodies, and a lookup resolves a definition on demand, wherever it stands (see [the resolver plan](../todo/resolver.md)) |
| Node translation | `typeexpr`, `ops`, `expr`, `call`, `statement`, `def_type`, `def_const`, `def_var`, `def_func`, `define` | one `do_*` per AST kind: `do_type_*`, `do_value_*`, `do_stmt_*`, `def_*`; the definitions: types in `def_type`, constants in `def_const`, variables in `def_var`, functions in `def_func`, what they share (access level, the public-interface check, name errors) in `define` |
| Construction `T v` | `cons/` | `value_cons_implicit`, `value_cons_implicit_check`, `value_cons_explicit`, `value_cons_default`; the literals `value_array_create`, `value_record_create` |
| Modules | `toplevel` | `do_import`, `get_import_abspath`, the `modules` cache and `import_stack` |
| Decoration | `annotations`, `attributes`, `toplevel`, `def_*` | `do_annotations` (the mechanism: parse the annotations allowed in a place); each `def_*` lists the annotations its definition allows (`FUNC_ANNOS`, ...) and which of them are flags (`FUNC_FLAGS`, ...); `toplevel.annotate` sets those of a global definition on its prototype in phase C through `attributes.def_set_global` (placement, linkage, `@deprecated`, flags), local ones are set where they are defined; `do_directive_pragma`, unused-symbol checks |

**`semantic/cons/`** — the construction rules. Every type module
exposes the same pair, which is the reason this package is uniform:

| Function | Question it answers |
| :-- | :-- |
| `value_<t>_can(to, from_type, method, ti)` | may a value of `from_type` become a `<t>` under this method? |
| `value_<t>_cons(t, v, method, ti)` | do it — fold literals, widen, warn, or emit a runtime conversion |

`cons.py` is the dispatcher: it holds the one table mapping a target
type kind to its handler, and exports `value_cons_implicit`,
`value_cons_implicit_check`, `value_cons_explicit`, `value_cons_default`.
**This is where the type-conversion rules live** — the rest of
`semantic` asks, `cons.py` routes, the per-type module decides.
`__init__.py` re-exports what the rest of the compiler imports.

`bool` · `integer` · `rational` · `int` · `nat` · `word` · `char` ·
`float` · `fixed` · `string` · `array` · `record` · `pointer` ·
`variant` · `bad`. `array`, `record` and `float` also build literals
(`value_array_create`, `value_record_create`, `value_float_create`);
the plain ones come from the factories in `hlir/defs.py`.

The package imports nothing of `semantic` but `state` and `util`, so no
import cycle passes through it, and the rest of `semantic` imports its
names directly (`from .cons import value_cons_implicit`).

**`backend/*`** — each backend is a plugin with a two-function contract:

```python
name = get_setting('backend.default', None)
backend = importlib.import_module("backend." + name)
backend.init(backend_settings(name))         # cache target parameters
backend.run(module, outname)    # walk the HLIR module, write files
```

| Backend | Output | Notes |
| :-- | :-- | :-- |
| `c11.py` | `.c` + `.h` | Builds a `cshape` C AST and renders it. Header skipped for `main` or with the `no-h-file` feature. The only backend with an external dependency and the only one reading features (`has_feature`). |
| `llvm/codegen.py` | `.ll` | Direct textual emission with its own register counter and SSA bookkeeping; takes `target_triple` / `target_datalayout` / `size_width` from settings. |
| `modest.py` | `.modest` | Pretty-printer: statements, definitions and the file; types and expressions come from `printer.py`. |

`backend/common.py` holds what `c11` and `llvm` decide alike from HLIR:
`is_compared_bytewise` (memcmp or field by field), `is_array_widening`,
`vla_literal_type`. It imports only `hlir` and `layout`. Whether a value is
zero is a method of the value: `Value.is_zero_bits` (memset /
zeroinitializer), `Value.is_negated_zero`.

`backend/llvm/abi.py` decides how a value crosses a call, for `llvm` only (a C
compiler decides it for `c11`): `param_passing(t)` and
`result_passing(t)` return a kind, `codegen.py` turns the kind into IR.

```llvm
%Int8 signext %x             ; param_passing(Int8)       PASSING_SIGNEXT
void @f(ptr sret(%Big) %0)   ; result_passing(Big)       PASSING_SRET
ptr @f(%Int32 %k, ptr %0)    ; result_passing([4]Int32)  PASSING_ARRAY_OUT
%I3.regs @f()                ; result_passing(I3)        PASSING_RECORD_REGS
```

For `PASSING_RECORD_REGS`, `record_regs(t)` names the registers without a word of
LLVM (`[int 64, int 64]`); the slots and the loads are `codegen.py`'s.  The
registers get a type named after the record, used only at the call; the
fields are reached through the record's own type:

```llvm
%I3.regs = type [2 x %Nat64]
define %Int32 @f(%I3.regs %__p) {
	%p = alloca %I3.regs                  ; 16 bytes, %I3 is only 12
	store %I3.regs %__p, ptr %p
	%1 = getelementptr %I3, ptr %p, %Int32 0, %Int32 1
```

### Layer 6 — `main.py`

CLI and orchestration, 123 lines: `argparse`, layered TOML config
(`cfg/default.toml` → `--config` → `-m key=value`, where the key may be a
dotted path: `-mbackend.encoding=cp1251`), `MODEST_DIR` /
`MODEST_LIB`, then per input file:

```
semantic.init() → semantic.translate(src) → error gate → backend.init() → backend.run() → error gate
```

## Dependency edges

### Load-time (top-level imports)

| Module | Imports |
| :-- | :-- |
| `main.py` | `error`, `semantic`, `settings` (+ `backend.*` dynamically) |
| `semantic` | `hlir`, `error`, `lexer`, `parser`, `printer`, `settings`, `ct`, `layout`, `utils.bits`, `utils.real`, `utils.unicode` |
| `semantic/cons/` | `hlir`, `error`, `printer`, `settings`, `utils.bits`, `utils.real`, `utils.unicode` + `semantic.state`, `semantic.util`, `semantic.common_type` |
| `lexer.py` | `error`, `textinfo`, `settings` |
| `parser.py` | `textinfo`, `error`, `utils.unicode` |
| `printer.py` | `hlir`, `error`, `parser` (AST kinds), `utils.real` |
| `error.py` | `settings`, `textinfo` |
| `ct/arith.py` | `hlir.base` (op codes), `utils.bits`, `utils.real` |
| `layout.py` | `hlir` (layout constants), `utils.bits` |
| `hlir/base.py` | `textinfo` |
| `hlir/stmts.py` | `hlir.base` |
| `hlir/types.py` | `hlir.base`, `utils.bits` |
| `hlir/values.py` | `hlir.base`, `hlir.stmts`, `hlir.types`, `utils.bits`, `utils.real` |
| `hlir/defs.py` | `hlir.base`, `hlir.stmts`, `hlir.types`, `hlir.values`, `utils.bits` |
| `backend/c11.py` | `hlir`, `backend.common`, `layout`, `error`, `utils.bits`, `utils.real`, `utils.unicode`, `settings`, **`cshape`** |
| `backend/llvm/codegen.py` | `hlir`, `backend.common`, `layout`, `error`, `printer` (debug dumps), `utils.bits`, `utils.real`, `settings` |
| `backend/modest.py` | `hlir`, `error`, `printer`, `settings` |
| `settings.py`, `textinfo.py`, `utils/` | — (stdlib only; `error` deferred) |

### Cycles and deferred imports

One cycle exists. It is broken the same way as the inner ones below —
a function-local `import` at the point of use. Grepping for
`from … import` *inside* function bodies is therefore a map of where
the layering is violated:

| Cycle | Back-edge | Why |
| :-- | :-- | :-- |
| `settings` ↔ `error` | `from error import fatal` | `get_setting` of a setting that is set nowhere; `error` itself reads `paranoid` and `encoding` |

`semantic.cons.int` / `.nat` pull `settings.get_setting` at call time.
Inside a package the same trick breaks the inner cycles: `hlir.values` reaches `hlir.defs`, and in
`semantic/cons/` `array` and `record` reach the dispatcher `cons.py`,
which imports them to fill its table.

## State ownership

The compiler is a single-pass, single-threaded process built on module
globals. Who owns what:

| Owner | State | Reset by |
| :-- | :-- | :-- |
| `settings` | `_settings`, `_features` | never — set up once by `main` |
| `error` | `errcnt`, `warncnt`, `verbose_mode`, `log_ind` | never (counters accumulate across input files) |
| `hlir.types` | `_pointer_width` (read by `TypePointer.width`) | `hlir_init(...)`, by `builtin.init()`, once per run |
| `semantic.state` | `csem` (the `SemModule` of the module being built: the symbol table, the IR `csem.hlir` and, while the module is built, its `Resolver`, `csem.resolver`; `semantic/module.py`), `sem_modules` (`hlir.Module` → `SemModule`, for `sem_of`), `csymtab`, `cdef`, `cfunc`, `modules`, `import_stack`, `builtin_module`, `global_prefix` (the record uid and `@branded` counters stay in `semantic/typeexpr.py`, never reset) | `semantic.init()` per input file |
| `semantic.systypes` | `Word`, `Char`, `Int`, `Float`, `Str`, `Size` — what `Int`, `Size`, `Str`, … mean under the config | `builtin.init()`, once per run |
| `backend.c11` | `csettings`, context stack | `init(settings)` |
| `backend.llvm` | target strings, register counter, locals stack, output handle | `init(settings)` + `run()` |
| `printer` | `cmodule` | set by `backend.modest.run()` |
| `backend.modest` | indent level, output handle | `run()` |

Consequence: **one process compiles one program.** `semantic.translate`
is recursive over imports but not reentrant across programs, and the
error counters are process-wide.

## Where a change lands

| Change | Modules touched, in order |
| :-- | :-- |
| New token | `lexer.py` |
| New syntax | `lexer.py` → `parser.py` (+ dispatch in `stmt_block`) → `semantic/statement.py` → new `Stmt*` in `hlir/stmts.py` → every backend |
| New operator | `hlir/base.py` (op constant) → `parser.py` → `semantic/ops.py` (per-type op tuple in `type_ops`, `do_value_bin_op`) → `ct/arith.py` (folding) → `semantic/cons/` → backends |
| New builtin type | `hlir/defs.py` (factory + singleton) → `semantic/builtin.py` `init` / `create_builtin_module` → `semantic/cons/<t>.py` → `semantic/cons/cons.py` → backends |
| Conversion rule | `semantic/cons/cons.py` + the target type's `semantic/cons/<t>.py` |
| New annotation | `semantic/attributes.py` (definition) or `semantic/typeexpr.py` (type) → backend handling |
| New pragma | `semantic/toplevel.py` `do_directive_pragma` |
| New backend | one file in `src/backend/` exporting `init(settings)` and `run(module, outname)`; nothing else changes |
| C output shape | `backend/c11.py`, or the external `cshape` package |

## Structural observations

- **The front end does not know the IR.** `lexer`, `parser` and
  `error` share only the source position (`textinfo`) with `hlir`, so
  the IR can change without touching them.
- **`semantic` is the only package that reads the target from
  `settings`** (the backends get theirs through `backend.init`).  Of the
  target `hlir` knows only the pointer width, given once through
  `hlir_init(...)`: bit widths are its business, bytes and alignment are
  `layout`'s.  Which type `Int` or `Size`
  is under the config is a language rule: `semantic` builds the
  `typeSys*` types itself and keeps them in `state`.
- **The backend contract is genuinely narrow** (two functions, one
  argument each) — the cleanest seam in the compiler.
- **`semantic/cons/` is the second clean seam**: 14 kinds of type
  behind one uniform `can` / `cons` pair.
