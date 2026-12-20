# Compiler usage

```sh
export MODEST_DIR=/path/to/Modest      # compiler root
export MODEST_LIB=$MODEST_DIR/lib      # library search path

modest -o main -mbackend=c11 main.modest       # → main.c + main.h
modest -o main -mbackend=llvm main.modest      # → main.ll
modest -o main -mbackend=modest main.modest    # → main.modest (pretty-printed)
```

## Flags

| Flag | Meaning |
| :-- | :-- |
| `-o <path>` | output base name (extension is added by the backend) |
| `-mbackend=c11\|llvm\|modest` | backend selection (any `-m<key>=<value>` overrides a config key) |
| `-g` | llvm: debug info — a debugger steps through the `.modest` lines and shows variables with their Modest types ([details](./compiler/debugging.md)) |
| `--metrics` | print a report about each source to stdout ([details](./compiler/usage.md#metrics)) |
| `--metrics-format=yaml\|json` | format of that report (default `yaml`; implies `--metrics`) |
| `--verbose` | log to stderr the order in which definitions are resolved |
| `-fparanoid` | warnings become errors |
| `-fnofp` | c11: target without floating point. `FixedX` literals are printed as folded storage (`/*1.5*/98304`), the copied `fixed.h` has no FP helpers, and a run-time `FixedX` ↔ `FloatX` conversion is an error |
| `--config=<file.toml>` | target config, applied over `cfg/default.toml` |

The compiler emits source; producing a binary is the build system's job —
run `cc`/`clang` on the output.

Full reference (config layering, `-L`, `-i`, testing):
[compiler/usage.md](./compiler/usage.md).
