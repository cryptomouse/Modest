# Claude Agent Context — Modest Compiler

Quick orientation for working on this codebase without re-reading everything.

## Where things live

| Task | Files to look at |
|------|-----------------|
| Language syntax / grammar | `docs/EBNF.txt`, `src/lexer.py`, `src/parser.py` |
| Type system rules | `src/semantic/typeexpr.py`, `src/semantic/ops.py`, `src/semantic/common_type.py`, `src/hlir/types.py` |
| Semantic analysis / new statement | `src/semantic/` — one module per area, map in `semantic/__init__.py`; statements in `statement.py` |
| HLIR node definitions | `src/hlir/`: `base.py` (Entity, Module, Id, Field, constants), `stmts.py`, `types.py`, `values.py` |
| Byte size, alignment, padding, offsets | `src/layout.py` (pointer width in bits: `hlir_init`, `src/hlir/types.py`) |
| Predefined type singletons | `src/hlir/defs.py` |
| C11 output | `src/backend/c11.py` |
| LLVM IR output | `src/backend/llvm/codegen.py` |
| Debug info (`-g`) | `src/backend/llvm/debug.py`, hooks at the end of `src/backend/llvm/codegen.py`; `docs/compiler/debugging.md` |
| Modest pretty-print | `src/backend/modest.py` (statements); types and expressions in `src/printer.py` |
| Construction `T v`: conversion rules, their constant folding | `src/semantic/cons/` — the table in `cons.py`, one module per kind of type |
| Literal factories (`value_integer_create`, …) | `src/hlir/defs.py` |
| Error reporting | `src/error.py` — use `error(msg, ti)` / `warn(msg, ti)` |
| Symbol table | `src/semantic/symtab.py` — `symtab.value_get(id)`, `symtab.type_get(id)` |
| Order of global definitions, cycles | `src/semantic/resolver.py` — resolution on demand, phases A–E of `process_module`, `*_on_demand` hooks |

## Common tasks

### Add a new statement (e.g. `foreach`)
1. Add token(s) in `src/lexer.py`
2. Parse it in `src/parser.py` → return an AST dict
3. Translate in `src/semantic/statement.py` → return a `StmtXxx` HLIR node (define in `src/hlir/stmts.py`)
4. Emit in `src/backend/c11.py` and `src/backend/llvm/codegen.py`

### Add a new binary operator
1. Add `HLIR_VALUE_OP_XXX` constant in `src/hlir/base.py`
2. Add it to the ops tables in `src/semantic/ops.py` for the types that
   support it (`type_ops`, e.g. `INT_OPS`)
3. Parse in `src/parser.py` (find `parse_binary` or similar)
4. Translate in `src/semantic/ops.py` (`do_value_bin_op`) → return `ValueBin(type, op, left, right, ti)`
5. Emit in both backends
6. For an `op=` form: lex the token (`src/lexer.py`), map it in
   `assign_op_of_token` (`src/parser.py`) and `c_assign_op_token`
   (`src/backend/c11.py`); `do_stmt_assign_op` and the LLVM backend need nothing

### Add a new builtin type
1. Add `type_xxx_create(width)` in `src/hlir/defs.py`
2. Add a singleton (`typeXxx = ...`) in `defs.py`
3. Register in `src/semantic/builtin.py` (`init`)
4. Its construction rules: `value_xxx_can` / `value_xxx_cons` in
   `src/semantic/cons/xxx.py`, and a row for them in both tables of
   `src/semantic/cons/cons.py` (`cons_can`, `value_cons`)

### Fix a type-check error
- Type equality: `Type.eq(a, b)` — structural, brand-aware
- Type compatibility for assignment: see `src/type.py` `can_assign()` or similar
- Common type: `common_type(a, b, ti)` in `src/semantic/common_type.py`

## Pipeline flow

```
source.modest
  └─ lexer.py        → token list
  └─ parser.py       → AST (nested Python dicts)
  └─ semantic/       → HLIR (typed Python objects: Stmt*, Value*, Type*)
       ├─ resolver.py (when each global definition is resolved)
       ├─ symtab.py   (scope stack for type/value lookup)
       └─ type.py    (type checking helpers)
  └─ backend/c11.py  → .c  (walks HLIR, prints C)
  └─ backend/llvm/codegen.py → .ll (walks HLIR, prints LLVM IR)
```

## Key conventions

- `ti` everywhere = `TextInfo` — source position, always thread it through for errors
- `ValueBad` / `TypeBad` = error sentinel; propagates silently to avoid error cascades
- `generic=True` on a type = compile-time-only (Integer, Rational, GenericArray, etc.)
- `stage`: `COMPILETIME` = known at compile time, `RUNTIME` = not
- `is_lvalue` on Value = can appear on left side of assignment
- Backends never call `error()` — all errors come from `semantic/`
- `Id` carries no backend names: a backend builds them from `str`/`prefix`; only `@alias`/`@extern` names live there (`c_alias`, `llvm_alias`, `common`); a builtin type's Id is made with `builtin_id()`
- A comment about a tricky problem shows a **micro-example** (Modest, C or
  LLVM IR, 1–3 lines, often before → after) rather than retelling the code
  in words; the prose keeps only the *why*. Only where it pays off, not on
  plain code. Applies to `src/`, test headers and `docs/BUGS.md` alike; see
  `do_ctype_item` in `src/backend/c11.py` and the Comments section of
  `docs/STYLE.md`

## Existing docs (language-level)

- Language cheatsheet: `docs/docs2/CHEATSHEET.md`
- Compiler structure overview: `docs/docs2/COMPILER_STRUCTURE.md`
- Full language reference: `docs/lang/`
- HLIR internals (types, values, stmts): `docs/agents/claude/hlir-internals.md`
- VLA (variable-length arrays) across semantic and both backends: `docs/agents/claude/vla.md`
