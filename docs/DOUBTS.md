# Doubts

Questionable design/implementation choices worth revisiting — not confirmed
bugs (those go in `BUGS.md`), just spots where the current approach feels
like the wrong shape and might be worth a redesign discussion.

An entry here is `DOUBT#2`, the tag its heading carries, the same way a bug is
`BUG#20` and an undecided design question is `QUESTION#4`
(`docs/lang/QUESTIONS.md`).  Numbers are permanent: never reused, never
renumbered.

## DOUBT#2: An array-returning call zeroes its buffer before the callee fills it

A function that returns an array is compiled with an sret parameter and
gives that same pointer back, so the call stays an expression
(`src/backend/c11.py:189`). Where the call stands in a value position there
is no storage to lend it, and the backend supplies one with a compound
literal (`do_cvalue_call`, `src/backend/c11.py:1067`):

```c
__builtin_memcmp(makeVec((Vec3){0}), &v, sizeof(Vec3)) == 0
```

C has no compound literal without an initializer, so `(Vec3){0}` zeroes the
buffer immediately before the callee overwrites every byte of it.

- Cost: real, and it survives optimization. With a 1024-element array and a
  callee the optimizer cannot see into, clang at `-O2` emits a `bzero` of
  4 KiB and then the call that fills the same memory. For the small arrays
  in the tree today it is noise; it scales with the array.
- The shape that has no such cost is an uninitialized temporary declared at
  the top of the enclosing C block, used through the comma operator:
  `(makeVec(__tmp1), __tmp1)`. That needs a small pool of block-scoped
  temporaries in the function context — machinery the C backend does not
  have at all today, which is the only reason it is not doing this.
- Whatever replaces the literal must keep the call **inside** the
  expression. Hoisting it into a statement before the expression would make
  it unconditional as the right operand of `and` / `or`, and C's `&&` / `||`
  is the only reason this backend short-circuits — see
  QUESTION#4. Declaring the temporary is fine; moving the call
  is not.
- The same compound-literal trick gives a record returned by a call an
  address for `memcmp` (`do_cvalue_as_ptr`, `src/backend/c11.py:2694`), and
  there the initializer is the call itself — no wasted store. Only the
  array path pays.
- Open question: introduce block-scoped temporaries and use them for both,
  or keep the literal and accept the zeroing for what are, in practice,
  small arrays?
- Where it stands: the literal stays, deliberately (2026-08-27). Nothing in
  the tree returns an array big enough for the zeroing to matter, and the
  temporaries are a machinery the backend would carry forever for a cost
  nobody is paying yet. What would reopen it: an array-returning function
  whose result is measurably large, or a second place in the backend that
  needs a temporary anyway — at that point the pool earns itself twice.

## DOUBT#3: A local generic `let` is a C macro whose name is only made unlikely to clash

A local `let` of a generic type is printed as a macro, live until `#undef`
at the end of the function (`do_cstmt_const`, `src/backend/c11.py`). A
macro replaces every later token of its name, so the name gets a postfix
(`local_macro_name`) to keep it off record fields (BUG#147):

```c
#define x__ 5
struct point p = (struct point){.x = 10, .y = 20};
```

- The postfix makes a clash unlikely, not impossible: a Modest identifier
  may contain `_` anywhere, so a field or a local variable named `x__`
  next to a `let x` still collides. No spelling is safe — C identifiers
  allow the same characters Modest ones do.
- A prefix is worse: `__x` is reserved for the C implementation and would
  reach into system headers (`let errno_location` → `__errno_location`).
  UPPER_SNAKE, as the global macro uses, is worse too: a local `let maxN`
  would collide with a global `let maxN` (`MAX_N`), and the local `#undef`
  would remove the global macro for the rest of the file.
- The shape with no name at all: print the value at every use, as the
  `cbyvalue` attribute already does (`do_cvalue_const`). The output would
  not change — the macro expands into the same compound literal at each
  use anyway, and in practice the uses already print the literal, not
  the macro name (`b.vals = vals` → `&(int32_t [3]){1, 2, 300}`). What it
  touches: the places that treat such a `let` as a macro root
  (`const_as_macro` in `do_cvalue_mem`, `do_cvalue_index`,
  `do_cvalue_addr_of`).
- Where it stands: the postfix stays for now (2026-12-05). What would
  reopen it: a real clash with a `name__` identifier, or the next change
  in this part of the backend.

## DOUBT#4: A run-time generic `let` loses the field defaults its literal would give

A field an item of an array literal leaves out takes the default of the
record the literal finally becomes (BUG#146). On the way there the items
take a common generic type, and the omitted field holds the generic
default `0` marked as implicit (`Initializer.implicit`); converting to the
concrete record drops the mark and takes the field's own default
(`value_record_cons`, `src/semantic/cons/record.py`). A run-time `let` stores the
generic value as it is, and the mark does not survive memory:

```modest
type Cell = {n: Int32 = 7, m: Int32}
let z = [{n = k}, {}]  // [2]{n} in memory: z[1].n == 0
var b: [2]Cell = z     // b[1].n == 0; [2]Cell [{n = k}, {}] gives 7
```

- The conversion of a run-time generic record reads its fields from
  memory one by one (`generic_record_fields_as_asset`, BUG#142): all it
  knows is a value of type `{n}`, not which of its fields the literal
  named.
- Two readings: `z` is a finished value, so `0` is right; or a generic
  `let` stands for its literal, as a compile-time one does
  (`let c = [{n = 1}, {}]` gives `7`), so `7` is right.
- The second needs the "not named" marks kept beside the value: in the
  `let` definition (its asset holds the run-time initializers) or in the
  generic type itself, per item.
- Where it stands: `0` stays and is documented (2026-12-05,
  [generic](lang/type/generic.md)); the test
  `tests/lang/type/record/literal_common_default.modest` pins it. What
  would reopen it: a real program tripping over it, or a redesign of how
  a run-time generic `let` is kept.
