# Import & Include

Bring another module's public definitions into the current module —
under a namespace (`import`) or directly (`include`).

## Syntax

```
import <#"path"#> [as <#identifier#>]
[public] include <#"path"#>
```

## Semantics

- `import "m"` — public definitions of `m` are accessed as `m.name`;
  `as x` renames the namespace to `x`.
- `include "m"` — public definitions enter the current namespace and
  are used unqualified. Idiomatic for C bindings (`libc/*`).
- An included module's names stay inside the module that includes it:
  whoever includes or imports that module does not see them.
  `public include "m"` passes them on as if they were the module's own
  public definitions — for modules that gather others (`libc/libc`).
  `private include` is the same as a plain `include`.
- Path resolution (`.modest` appended automatically; a legacy `.m` file
  is tried next, so unrenamed modules still resolve):
  1. paths starting with `./` or `../` — relative to the importing file;
  2. otherwise, the importing file's directory;
  3. otherwise, the library directory (`MODEST_LIB` / `-L`).
- A module is translated once; repeated imports reuse it. Recursive
  imports are an error (`recursive import detected`).
- In output, public symbols and all types of an imported module get its
  name as a prefix (`utils_f`); `include`d modules keep original names
  (see [access modifiers](./access_modifiers.md)).

### Re-export

```modest
// inner.modest
public const answer: Int32 = 42

// outer.modest
public include "./inner"   // answer is outer's export too
include "libc/ctypes64"    // Int etc. only inside outer

// main.modest
include "./outer"          // answer: yes; Int: no — include it yourself
```

> Notes:
>
> - Importing works the same way: with `import "./outer"`, `outer.answer`
>   is there, `outer.Int` is an error
>   (`` type `outer.Int` is not exported ``).
> - A public function of `outer` may still take or return a type from a
>   privately included module: the type is public where it is defined.
>   To name the type, the caller includes that module itself.

## Module name

```modest
module "geo/point"
```

An optional first line of the file names the module.  The name is one or
more identifiers separated by `/`, and its last part is the file name
without the extension: `module "geo/point"` belongs in `point.modest`, and
in any other file it is an error.  With `/` turned into `_` the name becomes
the prefix of the module's public symbols: `make` is `geo_point_make` in
C and LLVM.  Without it the prefix is the source basename (`point_make`).

The name is written in the module itself, so every compilation that meets
the module — its own and each importer's — gives its symbols the same
names.  That is what lets two modules with the same file name, such as
`geo/point.modest` and `ui/point.modest`, be linked into one program.

- It does not change how the module is imported: importers still use its
  path, and `import "geo/point"` still names the namespace `point`.
- It does not change file names: the C header, its include guard and the
  output files still follow `-o`.
- `pragma prefix "p"` later in the file overrides the prefix it sets.

## Examples

```modest
include "libc/stdio"      // printf, unqualified
import "misc/sha256"      // namespace sha256
import "./engine" as eng  // relative path, renamed

func main () -> Int {
	var h: sha256.Hash
	sha256.hash(data, len, &h)
	eng.start()
	printf("done\n")
	return 0
}
```

## See also

- [Pragmas](./directive.md) — `pragma prefix`, `pragma do_not_include`
- [Access modifiers](./access_modifiers.md)
