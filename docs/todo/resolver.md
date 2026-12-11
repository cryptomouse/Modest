# Semantic: resolving declarations on demand

Plan (2026-12-11).  Status: not started.

`semantic.py` walks a module in two fixed passes, but definitions need each
other in a different order than the one it walks them in.  This page is the
plan for replacing the passes with resolution on demand: a declaration is
resolved when something first needs it, wherever that is in the file.


## The problem

Today a module goes through:

1. **step 0** of `translate()` — imports and directives;
2. **`def_phase1`** — every global type gets an empty `Type(...)` prototype
   and every function a `ValueFunc` with an incomplete type, so that both
   can be named before they are defined;
3. **`def_phase2`** — every definition, in source order, completely.

Order in the file and order of need differ, and each place where they
meet has its own patch:

| Symptom | Patch it has now |
|---|---|
| a function called above its definition gets its signature built at the call site, where constants above `f` may still be missing (BUG#152) | `value_update_incompleted_type` re-runs `do_type` on the signature from the caller |
| an undefined global name is followed by a false `redefinition` (BUG#153) | `do_value_named` registers a `ValueBad` placeholder in the module's table |
| `@deprecated` must apply to uses above the definition, so it is read in `def_phase1` — where no constant exists, and its message can only be a literal | read in `def_type1` / `def_func1` |
| `@alignment(N)` on a global may name a constant, which must become its dependency | `def_set_placement` is called before `cdef` is restored, by hand, in `def_const_common` and `def_var_common` |
| a global constant cannot be used above its definition | not a rule of the language, a consequence of the walk |
| `pragma prefix` holds from its place to the end of the file, so a pragma is visited in step 0, `def_phase1` and `def_phase2` | `pragma_seen`: only the first visit reports (BUG#91) |

The next feature on this road — annotation arguments given as constant
expressions (`@fraction(n)`, `@section(sec)`) — would add one more row:
when an argument is evaluated depends on which pass reads the annotation.


## The model

### Directives

All directives (`module`, `import`, `include`, `pragma`) stand at the
head of the file, before the first definition, and act on the whole
module.  They are done once, in step 0 of `translate()`, before any
declaration is collected:

```modest
pragma prefix "p"     // fine: the head of the file
include "libc/stdio"

func f () -> Unit {
}

pragma prefix "q"     // error: a directive after a definition
```

Comments may stand between directives, as now.  A directive below a
definition is an error, not a switch: a `pragma prefix` at the end of
the file would otherwise rename the definitions above it.

Directives scoped to a part of a file ("regions") are a later question;
until then `global_prefix` is one per module.

### Declarations

Before anything is resolved, every global definition of the module goes
into a declaration table: name → the AST, the context it was written in
(see below), and a state:

```
unresolved  ->  resolving  ->  resolved
```

### Resolution on demand

A lookup of a global name that finds an `unresolved` declaration resolves
it there and then, in the declaration's own context, and returns the
result.  The result is cached: a second lookup gets it as is.

The hook is a miss in the module's symbol table: local tables and the
builtin one stay as they are (`Symtab.value_get` / `type_get` walk
`parent` up to the module, `src/symtab.py`).

### Two phases

After step 0 (directives), a module goes through two phases:

- **Phase A — headers.**  Walk the declarations in source order and
  resolve the header (see below) of each one still `unresolved`.  A name
  met on the way that is `unresolved` too is resolved on demand, then the
  walk goes on; a declaration already resolved that way is skipped.
  Source order only says where to start.
- **Phase B — bodies.**  Walk the declarations in source order again and
  resolve the bodies: function statements, global `var` initializers.

```modest
const c1 = sum(1, c0)       // A: c1 -> sum (header), c0 -> c1 done
const c0 = 10               // A: already resolved, skipped
func sum (a: Int32, b: Int32) -> Int32 {
	return a + b            // B
}
```

(`c0` used above its definition is the open question of
[forward references to constants](#decision-to-make-forward-references-to-global-constants);
with types and functions the walk is the same.)

In phase B every header is resolved, so a lookup that finds an
`unresolved` declaration there is a compiler bug: an `assert`, not an
error.  It is what catches a header that was missed.

### Header and body

A declaration resolves its *header*: what a user of the name needs to
know.

| Kind | Header | Body |
|---|---|---|
| `const` | type and value (it is used by value) | — |
| `type` | the type, its annotations | — |
| `func` | signature, annotations | statements |
| `var` | type, annotations, placement | initializer |

Nobody asks for a body, so bodies need no resolution on demand: they are
walked in phase B, once every header is resolved.  This is what
removes `value_update_incompleted_type` — a signature is always built where
it stands.

### Cycles

A lookup that finds a declaration `resolving` is a cycle.  Not every cycle
is an error:

```modest
type Node = {next: *Node}         // fine: a pointer needs no size
type A = {b: B}                   // error: A holds B holds A
type B = {a: A}
const a = b                       // error: a needs b needs a
const b = a
```

A pointer (and a function type) to a type being resolved gets its
prototype, as today: the prototype object stays, only its filling moves
(`nt.update(...)` in `def_type_common`).  Anything that needs the size or
the value is a cycle, reported with the chain: `a -> b -> a`.  This
replaces the `rec dep!` check in `def_type_common`.

### Context of a declaration

`semantic.py` keeps its state in module globals: `cmodule`, `csymtab`,
`cdef`, `cfunc`, `loop_depth`, `global_prefix`.  A declaration resolved
from the middle of another one must not see that one's state, so it runs
with its own and restores the caller's afterwards:

- `cmodule`, `csymtab` — the module's (a global declaration);
- `cdef` — the declaration itself, `cfunc` — none, `loop_depth` — 0.

`global_prefix` is not part of it: directives are done before any
declaration (see [Directives](#directives)), so it is the module's.

Today `prev_cdef` saves part of this by hand in several places; one
`with`-style helper should do all of it.

### What does not change

- **Local scope** stays sequential: inside a body a name is visible below
  its definition only.
- **`cmodule.defs` stays in source order.**  The `modest` backend prints
  the module back from it, comments included.  The order a declaration
  was resolved in is not the order it is printed in; the C backend already
  orders its output by `deps` (`src/backend/c11.py`, `do_deps`), and the
  resolver gives it those dependencies as it goes.
- **Imports**: an imported module is translated whole before the importer
  goes on, as today.


## Decision to make: forward references to global constants

With resolution on demand, `const b = a` above `const a = 8` costs nothing:
the lookup of `a` resolves it.  Go allows it at package level.

- **Allow** — the rule becomes the same for every global name: types,
  functions and constants can all be used above their definition.
- **Keep forbidding** — then it is a check of its own ("`a` is defined
  below"), because the walk no longer enforces it.

Either way the error is a real one, not the `undefined value` +
`redefinition` pair of BUG#153.


## Steps

Each step ends with the whole suite green.

0. **Directives at the head only.**  Split `lib/misc/pthread.modest` in
   two: the types and constants (`prefix ""`) and the functions
   (`prefix "pthread_"`), the second importing the first — it is the only
   file in `lib/` and `tests/` that switches `prefix` in the middle.  A
   directive after a definition becomes an error; `def_phase1` and
   `def_phase2` stop visiting pragmas, `pragma_seen` goes away (the
   comment in `tests/lang/import/reject_pragma.modest` about three visits
   goes with it).  `docs/lang/directive.md`: "act on the whole module"
   instead of "from their position to the end of the file".
1. **Declaration table and context helper.**  Collect the declarations,
   record their context; resolve them all in source order, as
   `def_phase2` does now.  No behavior changes — it is the scaffolding.
2. **Constants on demand**, with cycle errors.  Decide on forward
   references (above).
3. **Types on demand.**  Prototypes stay, `def_type1` stops filling
   anything; `rec dep!` becomes the cycle error.
4. **Function signatures on demand.**  Remove
   `value_update_incompleted_type`; closes BUG#152.
5. **Remove `def_phase1`** and the `ValueBad` placeholder in the module's
   table; closes BUG#153.  `@deprecated` is read with the header, so its
   message may be a constant.
6. **Annotation arguments as constant expressions**: `AnnoArgs.int()` /
   `.str()` evaluate their argument through `do_value` (passed in from
   `semantic.py`, so that `annotations.py` does not import it).
   `do_alignment` becomes `.int()`.

Each closed bug gets its regression test, per `tests/README.md`.


## Risks

- **Hidden order dependence.**  Code that relies on "everything above is
  done" without saying so.  The suite catches most of it; a debug mode
  that resolves the declarations in *reverse* source order would catch the
  rest — whatever breaks there depends on the walk.
- **Global state.**  A missed global in the context helper shows up as a
  dependency recorded on the wrong definition, or a loop/function state
  leaking into a declaration resolved from inside a body.
- **Error order.**  Diagnostics come in resolution order, not file order;
  tests with several `EXPECT-ERROR` lines match them in order.
- **Size.**  The largest change to `semantic.py` so far; steps 1–5 touch
  `def_phase1`, `def_phase2`, `def_type_common`, `def_func1/2`,
  `def_const_common`, `def_var_common`, `do_value_named` and
  `do_type_named`.
