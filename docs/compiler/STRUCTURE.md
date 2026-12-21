# Project Structure

Directory and file map of the repository. How the compiler *works* is
described in [README.md](./README.md).

## Top-Level Files

| File | Purpose |
|------|---------|
| `modest` | Compiler entry point (bash wrapper around `src/main.py`) |
| `modest.bat` | Same, for Windows `cmd.exe` |
| `README.md` | Project overview |
| `LICENSE` | MIT License |
| `requirements.txt` | Python dependencies |
| `bootstrap.sh` | Setup: creates the `venv/`, installs deps, sets the environment variables (Unix) |
| `bootstrap.bat` | Same, for Windows `cmd.exe` |
| `check.sh` | Runs the test suite and builds all examples |


## `src/` — Compiler Source

### Core Modules

| File | Purpose |
|------|---------|
| `main.py` | Entry point: CLI argument parsing, config loading, build orchestration |
| `lexer.py` | Tokenization: source code → tokens with position info |
| `parser.py` | Syntax analysis: tokens → AST (nested Python dicts) |
| `semantic/` | Translation: AST → HLIR (semantic analysis, type-checked IR); one module per area, map in `semantic/__init__.py` |
| `settings.py` | Configuration (populated from config): `get_setting` / `set_setting`, `has_feature` / `add_feature` |
| `error.py` | Error reporting: `error()`, `warning()`, `info()`, `fatal()` with colored output |
| `printer.py` | HLIR types and values printed as Modest source: type names in diagnostics, expressions for `-mbackend=modest` |
| `textinfo.py` | Source position: `TokenInfo` (a token), `TextInfo` (a span), `builtin_ti`; carried as `.ti` by AST and HLIR nodes |
| `layout.py` | Memory layout on the target: `size_of`, `align_of`, `offset_of` in bytes, alignment and padding rules, computed on demand (HLIR nodes hold widths in bits only) |
| `ct/` | Compile-time evaluation: `arith.py` folds operations over bare assets (see below) |
| `utils/` | Foundation helpers: number representation on the target, Unicode (see below) |

### `src/semantic/cons/` — Construction Rules

Construction `T v`: may a value of one type become a `T`, and what it
becomes then. One module per kind of the target type, each with the same
pair `value_<t>_can` / `value_<t>_cons`:

| File | Type | Purpose |
|------|------|---------|
| `__init__.py` | — | What the rest of the compiler imports from the package |
| `cons.py` | — | The dispatcher: picks the pair by the kind of the target type |
| `bool.py` | Bool | Only from `Bool` |
| `integer.py` | Integer | Generic integer: only from a compile-time constant |
| `rational.py` | Rational | Generic rational: only from a compile-time constant |
| `int.py` | IntX | Signed integers: range check of constants, fraction dropped toward zero |
| `nat.py` | NatX | Unsigned integers: range check, `abs()` of a signed source |
| `word.py` | WordX | Bit patterns: zero-extension, the IEEE 754 bits of a `FloatX` |
| `float.py` | FloatX | Range check, a `WordX` read as bits; the generic `Float` literal |
| `fixed.py` | FixedX | Constants scaled on folding (the scale itself is in `utils/real.py`) |
| `char.py` | CharX | From a one-character string, a `CharX`, an integer or a `WordX`; string → character values (UTF-8/16/32) |
| `string.py` | String | Concatenation of string literals |
| `array.py` | Array | Array literals and their generic type, widening, concatenation |
| `record.py` | Record | Record literals and their generic type, field defaults |
| `pointer.py` | Pointer | `Nil`, `FreePointer`, `*[n]T` ↔ `*[]T`, string literal → `*[]CharX` |
| `variant.py` | Variant | From one of the variant's types |
| `bad.py` | Bad | Error sentinel: constructs from anything, gives `ValueBad` |

### `src/ct/` — Compile-Time Evaluation

| File | Purpose |
|------|---------|
| `arith.py` | Operations over bare assets (binary, shift, unary, range check); the type comes in as `Num`, errors as exceptions |

### `src/utils/` — Foundation Helpers

Pure functions over the standard library; nothing here imports another
compiler module.

| File | Purpose |
|------|---------|
| `bits.py` | Integers on the target: alignment, bit widths, zero-extension, packing |
| `real.py` | Reals on the target: IEEE 754 rounding, range limits, literal printing, the `FixedX` scale |
| `unicode.py` | Unicode handling: UTF-8/16/32 conversion |

### `src/hlir/` — High-Level Intermediate Representation

| File | Purpose |
|------|---------|
| `__init__.py` | Package exports (re-exports from types + defs) |
| `base.py` | `Entity`, `Module`, `Id`, `Field`, `Initializer`, lookup by id, op/access/layout constants |
| `stmts.py` | `Stmt*` — statement nodes |
| `types.py` | `Type*` — type nodes, `HLIR_TYPE_KIND_*` |
| `values.py` | `Value*` — value nodes, storage classes, stages, the zero of a type (`zero_literal`), `create_default_value` |
| `defs.py` | Predefined type singletons (`typeInt8`…`typeFloat64`, `typeBool`, `typeUnit`, etc.), factory functions for types and literals (`value_integer_create`, …) |

### `src/backend/` — Code Generation

| File | Purpose |
|------|---------|
| `c11.py` | C11 backend: HLIR → C11 source (lowering; builds a tree from the external `cshape` package) |
| `llvm/codegen.py` | LLVM IR backend: HLIR → LLVM intermediate representation |
| `llvm/llshape.py` | The LLVM IR tree `codegen.py` builds and prints (`render()`); metadata nodes (`LModule.md()`) |
| `llvm/abi.py` | How a parameter or a result of a type is passed between functions (by value, extended, by pointer, `sret`); `codegen.py` asks it and prints the answer |
| `llvm/debug.py` | Debug info for `codegen.py` under `-g`: lines, variables, types ([debugging](./debugging.md)) |
| `modest.py` | Modest backend: HLIR → Modest source code (pretty printer / self-hosted output) |
| `common.py` | Shared by `c11` and `llvm`: zero literals, memcmp or field by field, array widening and VLA literals |

> `c11_old.py` and `c11_old_backend_test.py` are legacy files, not used in the current pipeline.

`c11.py` builds C source via [`cshape`](https://pypi.org/project/cshape/) —
a standalone, dependency-free C AST + printer (`CType*`/`CValue*`/`CStmt*`
→ C11 text) split out of this repo so it can be reused outside Modest.
Installed from PyPI as an ordinary dependency (see `requirements.txt`);
`bootstrap.sh` / `bootstrap.bat` pull it into the project's venv.


## `cfg/` — Configuration

| File | Purpose |
|------|---------|
| `default.toml` | Default target config: architecture, bit widths, backend selection |

Key settings: target name/machine, endianness, ABI, word/pointer/integer/float/char widths, compile-time precision, backend engine, LLVM target triple, feature flags.


## `lib/` — Standard Library

### `lib/libc/` — C Standard Library Bindings

| File | Wraps |
|------|-------|
| `libc.modest` | Main libc aggregator |
| `stdio.modest` | Standard I/O (`printf`, `scanf`, `fopen`, `fclose`, …) |
| `stdlib.modest` | Standard utilities (`malloc`, `free`, `exit`, …) |
| `string.modest` | String functions (`strcpy`, `strlen`, `memcpy`, …) |
| `math.modest` | Math functions (`sin`, `cos`, `sqrt`, `pow`, …) |
| `ctype.modest` | Character classification |
| `ctypes.modest` / `ctypes32.modest` / `ctypes64.modest` | C type aliases (arch variants) |
| `errno.modest` / `errno_abi.modest` | Error codes |
| `assert.modest` | Assertions |
| `fcntl.modest` | File control |
| `stat.modest` | File status |
| `time.modest` | Time functions |
| `unistd.modest` | POSIX API (`read`, `write`, `close`, …) |
| `socket.modest` | Network sockets |
| `arpa/inet.modest` | TCP/IP protocol definitions |

### `lib/lightfood/` — Higher-Level Libraries

| File | Purpose |
|------|---------|
| `console.modest` | Console I/O |
| `memory.modest` | Memory management helpers |
| `str.modest` | String utilities |
| `datetime.modest` | Date/time utilities |
| `delay.modest` | Delay/sleep operations |

### `lib/misc/` — Miscellaneous

| File | Purpose |
|------|---------|
| `sha256.modest` | SHA-256 hashing |
| `aes256.modest` | AES-256 encryption |
| `chacha20.modest` | ChaCha20 stream cipher |
| `crc32.modest` | CRC32 checksum |
| `bit.modest` | Bit manipulation utilities |
| `lohi.modest` | Low/high word operations |
| `minmax.modest` | Min/max utilities |
| `pthread.modest` | POSIX threads |
| `queue.modest` | Generic queue |
| `queueWord8.modest` | Byte queue |
| `termios.modest` | Terminal I/O control |
| `utf.modest` | UTF encoding utilities |


## `examples/` — Example Programs

From `1.hello_world` to network sockets (`10.sockets`), inline assembly
(`asm`) and an AVR microcontroller blink (`m328p_blink`). Each example
contains `src/`, `out/` (generated output) and a `Makefile`.
See [examples/README.md](../../examples/README.md).


## `tests/` — Test Suite

`./run.py` compiles, links and runs every test under every backend; a test
declares what is expected of it in its own leading comment block, and
nothing is built inside the tree. Two namespaces, both testing the
compiler: `lang/` takes the language one feature at a time and mirrors
`docs/lang/`, `prog/` runs whole programs — among them the known-answer
tests for `sha256`, `aes256`, `chacha20`, `crc32` and `xxh64`.
See [tests/README.md](../../tests/README.md).


## `misc/` — Everything Around the Compiler

`misc/editors/vscode/` — the VS Code extension: syntax highlighting for
`.modest` files, plus `install.sh` / `install.bat` that link it into the editor's
extensions directory. See
[misc/editors/vscode/README.md](../../misc/editors/vscode/README.md).


## Error Categories

The first digit of an error code identifies the compiler phase:
**0** OS & environment, **1** lexer, **2** parser, **3** translation,
**4** backend.


## Environment

| Variable | Purpose |
|----------|---------|
| `MODEST_DIR` | Compiler root directory |
| `MODEST_LIB` | Library search path |
