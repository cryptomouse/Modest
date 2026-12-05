# Modest

Modest is a Swift/Go-inspired compiled language for medium-level system
programming and embedded development. Python-based compiler (`src/`),
transpiles `.modest` sources to C11 or LLVM IR.

## Language reference — READ THIS

The language cheatsheet is imported below. **Always follow it when writing,
reviewing or explaining Modest code** — Modest looks like Swift/Go but
differs in important ways (no `for`, no `switch`, `again` instead of
`continue`, bitwise ops only on `Word*` types, value construction instead
of casts).

read docs/CHEATSHEET.md before writing Modest code

## Code style — READ THIS before writing Modest code

Before creating or editing any `.modest` file, **read `docs/STYLE.md` in
full** and follow it: empty lines between definitions, spacing, braces,
names, and the file ending (exactly `}\n\n`). The cheatsheet's style
summary is not a substitute. Reviewing or explaining code does not need it.

## Deeper docs

- `docs/agents/claude/context.md` — task-oriented guide: where to look for each task type
- `docs/agents/claude/hlir-internals.md` — HLIR Type/Value/Stmt classes with fields
- `docs/lang/` — per-feature language documentation
- `docs/EBNF.txt` — grammar
- `docs/DOCS_STYLE.md` — how to write pages under `docs/`

## Comments

A comment about a tricky problem shows a micro-example (Modest, C or LLVM
IR, 1–3 lines, often before → after) instead of retelling the code in
words; prose keeps only the *why*. Only where it pays off, not on plain
code. Applies to `src/`, tests and `docs/` alike.

## Build & test

- Compile: `./modest -o <out> -mbackend=c11|llvm|modest <file.modest>` (needs `MODEST_DIR`, `MODEST_LIB` env vars)
- Tests: `./tests/run.py` (one `.modest` file per test; expectations in its header — see `tests/README.md`)
- Config: `cfg/*.toml` (target arch, type widths, backend)
