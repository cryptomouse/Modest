# Semantic: resolving definitions on demand

Plan (2026-12-11).  Status: steps 0–7, the phases and global variables on
demand done.

`semantic.py` walked a module in two fixed passes, but definitions need each
other in a different order than the one it walked them in.  This page is the
plan for replacing the passes with resolution on demand: a definition is
resolved when something first needs it, wherever that is in the file.

*Declaration* keeps its meaning of the language here: a name defined
elsewhere (`type T` with `@extern`).  The record the resolver keeps of each
element of a module (a directive, a definition or a comment) is an *item*.


## The problem

Before the resolver a module went through:

1. **step 0** of `translate()` — imports and directives;
2. **`def_phase1`** — every global type gets an empty `Type(...)` prototype
   and every function a `ValueFunc` with an incomplete type, so that both
   can be named before they are defined;
3. **`def_phase2`** — every definition, in source order, completely.

Order in the file and order of need differ, and each place where they
met had its own patch:

| Symptom | Patch it had |
|---|---|
| a function called above its definition gets its signature built at the call site, where constants above `f` may still be missing (BUG#152) | `value_update_incompleted_type` re-runs `do_type` on the signature from the caller |
| an undefined global name is followed by a false `redefinition` (BUG#153) | `do_value_named` registers a `ValueBad` placeholder in the module's table |
| `@deprecated` must apply to uses above the definition, so it is read in `def_phase1` — where no constant exists, and its message can only be a literal | read in `def_type_proto` / `def_func_proto` |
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
module.  They are resolved first, in phase B of `process_module`, before
any definition:

```modest
pragma prefix "p"     // fine: the head of the file
include "libc/stdio"

func f () -> Unit {
}

pragma prefix "q"     // error: a directive after a definition
```

Comments may stand between directives, as now.  A directive below a
definition is an error of the parser, not a switch: a `pragma prefix` at the end of
the file would otherwise rename the definitions above it.

Directives scoped to a part of a file ("regions") are a later question;
until then `global_prefix` is one per module.

### Items

The resolution state of a module is a `Resolver` (`semantic/resolver.py`):
`process_module` makes it, the module holds it while it runs
(`SemModule.resolver`, so a hook reaches it as `state.csem.resolver`) and
drops it after phase E.

Before anything is resolved, the module goes into a list of items
(`Resolver.items`, source order): every directive, global definition and
comment.  An `Item` (`semantic/resolver.py`) holds its AST, the HLIR made of
it (`hlir`, what goes into `defs`) and a state:

```
unresolved  ->  resolving  ->  resolved
```

The definitions also go into `Resolver.item_table`: name → its first
item.  A directive or a comment has no name, so no lookup meets it.

### Resolution on demand

A lookup of a global name that finds an `unresolved` item resolves it
there and then, in the item's own context, and returns the result.  The result is cached: a second lookup gets it as is.

The hook is a miss in the module's symbol table: local tables and the
builtin one stay as they are (`Symtab.value_get` / `type_get` walk
`parent` up to the module, `src/symtab.py`).

### Phases

`process_module` (`src/semantic.py`) takes a module through five phases;
the order lives in `src/resolver.py`, what resolving an item means in
`semantic.py` (`define_item`):

- **Phase A — items.**  `collect_items`: a record for every
  directive, definition and comment; no semantics yet.
- **Phase B — directives.**  `resolve_directives`: the imports (an
  imported module goes through its own phases A–E) and the pragmas.
- **Phase C — prototypes.**  `create_type_and_func_prototypes`: every
  type gets an empty `Type` and every function a `ValueFunc` with an
  incomplete type, so a pointer or a lookup has an object to hold before
  the definition is resolved; `@deprecated` is read here.
- **Phase D — outlines.**  `resolve_outlines`: walk the items in
  source order and resolve the outline (see below) of each one still
  `unresolved`.  A name met on the way that is `unresolved` too is
  resolved on demand, then the walk goes on; an item already resolved
  that way is skipped.  Source order only says where to start.  A comment
  is resolved in its turn: its `StmtComment`.
- **Phase E — bodies.**  `resolve_bodies`: walk the items in source
  order again and resolve the bodies of the functions.

```modest
const c1 = sum(1, c0)       // D: c1 -> sum (signature), c0 -> c1 done
const c0 = 10               // D: already resolved, skipped
func sum (a: Int32, b: Int32) -> Int32 {
	return a + b            // E
}
```

(`c0` above its definition is [allowed](#decided-forward-references-to-global-constants-are-allowed).
The call of `sum` folds only once the body of `sum` is resolved, which
this example does not do yet: see [Open questions](#open-questions).)

In phase E every outline is resolved, so a lookup that finds an
`unresolved` item there is a compiler bug: an `assert`, not an
error.  It is what catches an outline that was missed.

### Outline and body

A definition resolves its *outline*: what a user of the name needs to
know.

| Kind | Outline | Body |
|---|---|---|
| `const` | type and value (it is used by value) | — |
| `type` | the type, its annotations | — |
| `func` | signature, annotations | statements |
| `var` | type, annotations, placement, initializer | — |

Nobody asks for a body, so bodies need no resolution on demand: they are
walked in phase E, once every outline is resolved (a compile-time call is
the exception: [Open questions](#open-questions)).  This is what
removes `value_update_incompleted_type` — a signature is always built where
it stands.

### Cycles

A lookup that finds an item `resolving` is a cycle.  Not every cycle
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
the value is a cycle, reported with the chain: `a -> b -> a`, read from
the stack of the items being resolved.  Each module has its own stack
(`Resolver.resolving_stack`): an import stays `resolving` while the module it
brings goes through its phases, and a cycle never leaves a module.  This
replaced the `rec dep!` check in `def_type_common` (removed).

### Context of an item

`semantic.py` keeps its state in module globals: `cmodule`, `csymtab`,
`cdef`, `cfunc`, `loop_depth`, `global_prefix`.  A definition resolved
from the middle of another one must not see that one's state, so it runs
with its own and restores the caller's afterwards (`save_context`,
`enter_item`, `restore_context`):

- `cmodule`, `csymtab` — the module's (a global definition);
- `cdef` — none until the definition sets its own, `cfunc` — none,
  `loop_depth` — 0.

`global_prefix` is not part of it: directives are resolved before any
definition (see [Directives](#directives)), so it is the module's.

### What does not change

- **Local scope** stays sequential: inside a body a name is visible below
  its definition only.
- **`cmodule.defs` stays in source order.**  The `modest` backend prints
  the module back from it, comments included; it is built from the
  items, in their order, once all are resolved.  The order an item
  was resolved in is not the order it is printed in; the C backend already
  orders its output by `deps` (`src/backend/c11.py`, `do_deps`), and the
  resolver gives it those dependencies as it goes.
- **Imports**: an imported module is translated whole before the importer
  goes on, as today.


## Decided: forward references to global constants are allowed

With resolution on demand, `const b = a` above `const a = 8` costs nothing:
the lookup of `a` resolves it.  Go allows it at package level, and the
rule becomes the same for every global name: types, functions and
constants can all be used above their definition.

It is handy while a program is being written; if it proves a bad habit
in finished code, a warning can come later.


## Steps

Each step ends with the whole suite green.

> Steps 0–6 and the [Open questions](#open-questions) use the names of
> their time.  Step 7 renamed them: `Decl` → `Entity`, `decls` /
> `decl_table` → `entities` / `entity_table`, `resolve_decl` →
> `resolve_entity`, `define_decl` → `define_entity`, `declare_decls` →
> `create_type_and_func_prototypes`; `def_phase2` and `resolve_module`
> are gone, their phases A / B are D / E now.  Later `Entity` became `Item`
> (`entities` / `entity_table` → `items` / `item_table`, `resolve_entity`
> → `resolve_item`, …): a comment or a directive is no named entity.

0. **Directives at the head only.**  Done: the parser refuses a directive
   after a definition (`tests/lang/import/reject_directive_after_def.modest`);
   `def_phase1` and `def_phase2` no longer visit pragmas, and
   `pragma_seen` is gone.  `lib/misc/pthread.modest`, the one file that
   switched `prefix` in the middle, needed no split: everything above the
   switch has an `@alias`, so a single `prefix "pthread_"` at the head
   gives the same C (in LLVM only the names of its types change).
1. **Declaration table and context helper.**  Done: `collect_decls` puts
   every global definition into `Module.decls` (source order) and
   `Module.decl_table` (name -> its first `Decl`); the order of
   resolution lives in `src/resolver.py`, which does not import
   `semantic.py`: `resolve_decl(decl, define)` is given `define_decl`.
   That one resolves a declaration in `decl_context`, a helper that saves
   and restores `cmodule`, `csymtab`, `cdef`, `cfunc`, `loop_depth`.  `def_phase2`
   resolves them all in source order, then builds `cmodule.defs` by a
   walk of the AST, so the order of `defs` no longer follows the order of
   resolution.  The output of the whole suite is byte for byte the same.
2. **Constants on demand**, with cycle errors.  Done:
   `value_on_demand` (now in `resolver.py`) is called on a miss in the symbol
   table; an `unresolved` constant is resolved there, one still
   `resolving` is a cycle (`'a' depends on itself: a -> b -> a`, the
   chain from `resolver.resolving`).  A global `var` used above its
   definition is one error of its own, with no `ValueBad` left in the
   module's table: this closes BUG#153.  Tests:
   `tests/lang/def/const/forward_use.modest`, `reject_cycle.modest`,
   `reject_var_above_def.modest`.
3. **Types on demand.**  Done: `do_type_named` fills the prototype of a
   module's type not resolved yet (`type_on_demand`); prototypes stay, the
   object is the same.  The named type behind a pointer is *not* resolved
   on demand (`type_on_demand_off`, set by `do_type_pointer`): in
   `type L = {head: *M}` resolving `M`, which holds `L`, would make a
   cycle out of nothing.  Where a type is needed whole (a field, an
   array element, a result, the right side of an alias), a prototype
   still `resolving` is the cycle error with its chain
   (`error_incompleted_type`), and the type turns `TypeBad`, so nothing
   follows from it.  An alias cycle (`type A = B`, `type B = A`), accepted
   in silence before (and a crash with more types around), is an error
   now.  `rec dep!` in `def_type_common`, kept for a while as a safety net,
   is removed: nothing reached it.  Tests: `tests/lang/def/type/forward_use.modest`,
   `reject_cycle.modest`.
4. **Function signatures on demand.**  Done: a `Decl` has a
   `signature_state` of its own; `resolve_signature` builds a function's
   signature (`define_func_signature` -> `build_func_type`) in the
   function's context, from `define_decl` before the body, or from
   `do_value_named` (`func_signature_on_demand`) when a function is met with
   its type still incomplete.  `value_update_incompleted_type` is gone;
   BUG#152 is closed.  A function on the stack twice (body, then signature)
   makes `cycle_chain` start at the innermost entry.  A bad parameter or
   result makes the whole signature `TypeBad`, and a call of such a
   function stays quiet, so a cycle through a signature is one error.
   Tests: `tests/lang/def/func/signature_own_scope.modest`,
   `reject_signature_cycle.modest`.
5. **Remove `def_phase1`** — revised: the prototypes stay.  A pointer to
   a type needs its prototype before the type is resolved, and a
   function's value has to be in the table before its signature is, so
   `def_phase1` became `declare_decls`: it only creates the prototypes,
   over `Module.decls`.  `@deprecated` is read in a pass after it, once
   every prototype is in place, so its message may name a constant
   (resolved on demand); it is still read before any use, the ones above
   the definition too.  The `ValueBad` placeholder for an undefined name
   stays: a name with a declaration never reaches it now, so it can no
   longer make a false `redefinition` (BUG#153).
6. **Annotation arguments as constant expressions.**  Done:
   `AnnoArgs.str()` / `.int()` take a literal as before, and evaluate
   anything else through `annotations.eval_value` (set by `semantic.py`
   to `do_value`).  A string constant typed `Str8` comes as an array of
   chars and is joined back.  The errors are `expected string constant`,
   `expected integer constant`, `expected constant` (not known at compile
   time).  `@alignment` takes `.int_value()`: the same check, but the
   result is a `Value` the backends read.  `pragma` arguments stay literals: they
   are done in step 0, before any declaration is collected.  Tests:
   `tests/lang/annotation/const_args.modest`, `reject_const_args.modest`.
7. **Entities and phases A–E** (2026-12-12).  Done: the module is one
   list of entities — directives, definitions and comments — and
   `cmodule.defs` is built from it, with no walk of the AST beside it.
   `process_module` names its five phases ([Phases](#phases));
   `resolve_module` split into `resolve_outlines` and `resolve_bodies`,
   and `def_phase2` went into `process_module`.  A definition knows its
   entity (`StmtDef.entity`), so the lookups of the hooks (`entity_of`)
   no longer go through the name and the symbol table, and the hooks
   alone decide by the entity's state whether to resolve.
   `type_on_demand_off` gave way to a parameter: `do_type(...,
   on_demand=False)` from `do_type_pointer`.  The stack of the entities
   being resolved moved into the module (`Module.resolving`).  The output
   of the suite did not move.

Each closed bug gets its regression test, per `tests/README.md`.


## Open questions

- **A compile-time call needs the body.**  Done: `ct_call` resolves the
  whole function on demand (`func_body_on_demand`) before it looks at
  `is_pure`, so `const c1 = sum(1, c0)` with `sum` below folds, and a call
  folds the same wherever the function stands (before, only a function
  above its call did).  A cycle through the body
  (`const k = f()`, `f` returning `k + 1`) is one error: the call turns
  bad once the body has reported it.  Tests:
  `tests/lang/def/func/ct_call_forward.modest`,
  `reject_ct_call_cycle.modest`.

  The case with the function above the constant (`func g` returning
  `m`, `const m = g()` below) is the same cycle since phase B: `m` is
  resolved before any body.
- **Phase B.**  Done: `def_phase2` resolves the outlines of every
  declaration first (constants, types, variables whole, function
  signatures), then the function bodies; `Module.outlines_done` marks the
  switch, and a lookup that finds an outline unresolved after it is an
  `assert`.  A body sees a global `var` below it now.  The C backend
  prints the definitions in source order, so a function or a variable
  defined below the declaration that uses it goes into its `deps`
  (`defined_below`, by `Decl.index`; for a function it used to be "its
  signature was not built yet", which meant the same thing), and
  `do_decl_var` (`src/backend/c11.py`) declares such a variable before the
  use: `static int32_t counter;`.  The output of the suite moved by two
  blank lines (a function whose deps hold only what is printed already).
  Test: `tests/lang/def/var/body_sees_below.modest`.
- **Global variables on demand.**  Done: `value_on_demand` resolves a
  `var` as it does a `const`, so a global initializer may name a variable
  below it (`var p = &w` above `var w`); `defined_below` and `do_decl_var`
  give C the declaration.  A variable has no prototype (its type may come
  from the initializer), so two variables taking each other's address are
  a cycle error, though C would accept them.  The output of the suite did
  not move.  Tests: `tests/lang/def/var/init_sees_below.modest`,
  `reject_cycle.modest`.
- **`src/resolver.py` holds the order.**  Done: the hooks
  (`value_on_demand`, `type_on_demand`, `func_signature_on_demand`,
  `func_body_on_demand`, `error_incompleted_type`, `defined_below`), the
  lookups of a declaration (`value_decl`, `func_decl`, `type_decl`), the
  cycle message (`error_cycle`) and the two phases (`resolve_module`)
  moved there from `semantic.py`; each takes the module.  The phase-B
  `assert` lives in `resolve_decl` / `resolve_signature` only.  `semantic.py`
  keeps what a definition means: `define_decl` and `define_func_signature`,
  registered as `resolver.define` / `resolver.define_signature`,
  `decl_context`, `declare_decls`, `type_on_demand_off`.  The output of
  the suite did not move.


## Risks

- **Hidden order dependence.**  Code that relies on "everything above is
  done" without saying so.  The suite catches most of it; a debug mode
  that resolves the items in *reverse* source order would catch the
  rest — whatever breaks there depends on the walk.
- **Global state.**  A missed global in the context helper shows up as a
  dependency recorded on the wrong definition, or a loop/function state
  leaking into a definition resolved from inside a body.
- **Error order.**  Diagnostics come in resolution order, not file order;
  tests with several `EXPECT-ERROR` lines match them in order.
- **Size.**  The largest change to `semantic.py` so far; steps 1–5 touch
  `def_phase1`, `def_phase2`, `def_type_common`, `def_func1/2`,
  `def_const_common`, `def_var_common`, `do_value_named` and
  `do_type_named`.
