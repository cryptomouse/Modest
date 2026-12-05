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
