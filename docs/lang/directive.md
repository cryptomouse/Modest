# Pragmas

A *pragma* is a module-level directive: it configures translation of the
current module. Pragmas act on the whole module, so they stand at the
head of the file, with `import` and `include`, before the first
definition; one below a definition is an error.

## Syntax

```
pragma <#name#> [<#arguments#>]
```

## Reference

| Pragma | Effect |
| :-- | :-- |
| `pragma unsafe` | deprecated, warns: `unsafe(...)` no longer needs it |
| `pragma prefix "p"` | output-symbol prefix for this module (empty string disables) |
| `pragma c_include "h.h"` | emit `#include "h.h"` in C output |
| `pragma do_not_include` | importers do not `#include` this module's header |
| `pragma c_no_print` | omit this module's definitions from C output |

## Examples

```modest
// C binding module: no prefix, no own output
pragma prefix ""
pragma do_not_include

@extern
public func write (fd: Int, buf: Ptr, n: Size) -> Size
```

```modest
// the generated C gets #include "./sha256.h"
pragma c_include "./sha256.h"
```

## See also

- [Annotations](./annotation.md) — per-definition metadata
- [Module name](./import.md#module-name) — `module "geo/point"`, which
  also sets the symbol prefix
- [Import](./import.md)
