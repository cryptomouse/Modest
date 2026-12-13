# Known Bugs

Found 2026-06-11 while verifying documentation against the compiler
(merged 2026-07-29 with the older, previously-duplicated root-level BUGS.md).

This file is the only place bugs are recorded, so a bug is referred to as
`BUG#N` everywhere — docs, source comments, test `EXPECTED-FAIL` markers,
commit messages — without naming the file.  The number is permanent: an entry
is deleted when the bug is fixed, and numbers are never reused.

Nothing is kept here about fixed bugs.  What survives a fix is the test that
reproduced it: its `EXPECTED-FAIL` marker becomes a `Guards BUG#N (fixed
<date>)` line, so the number still leads to its reproducer (`tests/README.md`,
"Known-broken tests").  Who fixed it and when is git's to answer:
`git log -S '## BUG#N:' -- docs/BUGS.md`.


## BUG#23: Breaking the line-continuation rule gives a diagnostic that does not teach it

```modest
let v = a
	| (a << 8)      // error: unexpected token '|'
```

```modest
let v = a |
return 0            // error: undefined value 'return'
```

- Both messages are technically true and practically useless: neither mentions
  that a continued expression must end the line with its operator.
- Wanted: for a binary operator at the start of a line — "binary operator at
  start of line; to continue an expression, put it at the end of the previous
  line". For a trailing operator with nothing to continue into — point at the
  operator, not at the innocent token on the next line that got swallowed.

## BUG#25: `FixedX` — the gaps left around a working type

The scale itself is right everywhere now: constant folding, run-time
construction and run-time `*` and `/` all apply it, in both backends.  What
is listed here is what still surrounds that.

Constant folding of `FixedX` is implemented: literals, `const`s, arithmetic
between them, array elements, `@fraction(N)` and every construction into and
out of `FixedX` apply the scale. A `FixedX` value stores the number multiplied
by `2^fraction`; the `asset` of an HLIR value with a `FixedX` type is that raw
storage, and `fixed_from_number` / `fixed_to_number` in `src/real.py` are the
only place the scale is applied or removed. Rounding is to the nearest representable step, a half step going away
from zero. Covered by `tests/lang/type/fixed/comptime.modest`.

Run-time arithmetic and construction apply and remove the scale too, in both
backends: `*` and `/` correct it through the `__fixedX_mul` / `__fixedX_div`
helpers (`do_cvalue_fixed_bin` in `src/backend/c11.py`, `llvm_eval_fixed_bin`
against the `fixed_helpers_impl` blob in `src/backend/llvm.py`), while `+`,
`-` and the comparisons need no correction — the scale cancels itself there.
Construction works in every direction the construction table allows — `IntX`,
`FloatX` and a `FixedY` with a different `@fraction`, with `WordX` staying the
raw storage on purpose. C11 goes through the `__fixedX_*` helpers, LLVM prints
the equivalent instructions; both round like the fold.

One deliberate exception, taken for the sake of readable C: where the operand
is a plain literal or a `const`, the C backend emits `FIXED32(1.5, 16)` rather
than the folded number (`fixed_cons_via_macro`, `src/backend/c11.py`). The
macro scales in `double` while the fold is exact, so the two disagree by one
LSB whenever the value needs more than 53 significant bits — reachable only
on `Fixed64`, where the fraction is 32 by default:

```c
FIXED64(1312230.071214217469, 32)   // C:    0x001405e6123b1850
                                    // fold: 0x001405e6123b184f  (LLVM emits this)
```

`Fixed32` can never hit it (32-bit storage against a 53-bit mantissa). Roughly
1 in 50000 random 12-decimal `Fixed64` literals diverges. Emitting the folded
number everywhere removes it — that was the behaviour until 2026-08-23, traded
away for output that reads like the source.

Two constraints on that macro, both load-bearing: it must stay a *constant
expression* (it lands in static initializers, so no function call inside), and
because that forces it to evaluate `(x)` twice, codegen must never hand it an
expression with side effects — run-time values go through
`__fixedX_from_float64` instead.

What is left: `Fixed64` multiplication and division need a `__int128`
intermediate, which exists only on 64-bit targets. Those C helpers sit under
`#ifdef __SIZEOF_INT128__` (`rt/c/fixed.h`), so a module that uses
`Fixed64 *` or `/` on a 32-bit target fails to compile under C11. The LLVM
backend does not share the problem: `i128` is a native IR type there.

Coverage: `tests/lang/type/fixed/runtime.modest` (run-time) and
`tests/lang/type/fixed/comptime.modest` (compile-time); both pass under c11,
llvm and modest. `runtime.modest` also checks that the `modest` backend keeps
the annotation's argument (`@fraction(12) Fixed32`, which once came back out
as `@fraction Fixed32`).

## BUG#50: C backend emits an identifier that is a C keyword as it stands

```modest
var double: Int32 = 2
var switch: Int32 = 1
```

```c
int32_t double = 2;    // error: cannot combine with previous declaration specifier
int32_t switch = 1;
```

- Modest's keywords are not C's, so a perfectly ordinary name — `double`,
  `switch`, `case`, `int`, `union`, `register` — reaches the C backend as
  an identifier and is written out unchanged. The generated translation
  unit does not compile, and the diagnostic points at C the author never
  wrote.
- Functions, variables and fields are all affected.
- The LLVM backend is unaffected: its identifiers are prefixed and quoted
  where they need to be.
- Fix: mangle any identifier that is a C keyword on the way out, the way
  the backend already mangles what it has to.
- No reproducer in the suite.

## BUG#54: An empty record type is emitted as `void` in an initializer

```modest
type Empty = {}
var e: Empty = {}
```

```c
struct empty {uint8_t __placeholder;};
static struct empty e = (void){0};   // error: variable has incomplete type 'void'
```

- The type is declared as a real struct with a placeholder byte, but
  `do_cvalue_cons_record` (`src/backend/c11.py:700`) treats an empty
  record as `Unit` and casts its initializer to `void`. The declaration
  and the initializer disagree, and the translation unit does not
  compile.
- The two views of an empty record need to agree: either it is `Unit` and
  gets no storage, or it is a struct and its initializer is `{0}` under
  the struct's own type.
- No reproducer in the suite: `tests/lang/type/record/` has no empty-record
  case.

## BUG#57: Each written-out variant type becomes its own C struct

```modest
func divide (a: Int32, b: Int32) -> Int32 or Err { ... }

var r: Int32 or Err = divide(10, 2)
```

```c
struct main__anonymous_variant_0 {uint8_t tag; union {int32_t _0; Err _1;} value;};
struct main__anonymous_variant_1 {uint8_t tag; union {int32_t _0; Err _1;} value;};
...
struct main__anonymous_variant_1 r = divide(10, 2);
// error: initializing 'struct main__anonymous_variant_1' with an expression
//        of incompatible type 'struct main__anonymous_variant_0'
```

- Every occurrence of the same variant type is emitted as a fresh
  anonymous struct, so two spellings of one type do not match in C. The
  language has structural types; the C output makes them nominal, and
  identical variants stop being the same type.
- The same across modules: a public function of `geo` returning
  `Point or Id` gives `struct geo__anonymous_variant_N`, and an importer
  that writes `var r: geo.Point or geo.Id = geo.pick(...)` gets its own
  `struct main__anonymous_variant_M` for it — the same error.
- Anonymous *records* have the same two-structs shape and get away with
  it: an assignment between structurally equal records goes through
  `RAWCAST` (`do_cvalue_cast_raw`).  Variants have no such conversion — either
  give them one, or emit one struct per distinct variant (a name derived
  from the members, defined under an `#ifndef` so that two headers can
  both carry it).
- Naming the type once and using the name avoids it: `type Res = Int32
  or Err` is one C struct (`tests/lang/type/variant/named.modest`).
- Coverage: `tests/lang/type/variant/basic.modest` holds the working shape and
  points here.

## BUG#71: `@alignment(N)` on a record type loses its N

```modest
type Aligned = @alignment(2) {
	a: Word8
}

alignof(Aligned)   // c11: 1   llvm: 1   expected 2
sizeof(Aligned)    // c11: 1   llvm: 1   expected 2
```

```c
struct aligned {
	uint8_t a;
};
```

- The argument is dropped in `anno_to_attribute` (`src/semantic/`),
  which stores every type annotation as `x.addAttribute(anno, {})` — the
  fact of the attribute and nothing else. `alignment` is the one type
  attribute that carries a number, and `str_gcc_attributes` (in the
  `cshape` package the C backend prints through) prints an argument only
  when the stored value is not `{}`, so nothing is left to print but a bare
  `aligned`.
- Which is why the C backend drops the attribute instead of emitting it
  (`record_c_attributes`, `src/backend/c11.py:312`): bare `aligned` does
  not mean "as written without it" — it asks for the largest alignment the
  target uses for any type, so a record asking for 2 would come out
  16-aligned and 16 bytes long, further from what was written than saying
  nothing. The position is not the problem: a record's attributes are
  printed after the closing brace, where a compiler reads them for a
  struct type.
- The frontend does not read the attribute either: `calc_record_size_align`
  takes the record's alignment to be the largest of its fields', so
  `alignof` and `sizeof` answer as if the attribute were not written. It
  now knows about `@layout`, and `@alignment` is the same kind of thing
  said about the same record — the layout it computes has to answer for
  both.
- `@alignment` on a global `var` is unaffected — it goes through a
  different path (`def_set_placement`, `src/semantic/attrs.py`) that keeps the
  argument, and both backends read it back.
- No reproducer in the suite. What is pinned there is the blast radius:
  `tests/lang/type/record/layout.modest` checks that a record asking for 2
  is never *more* than 2 bytes, which holds while the annotation is dropped
  and holds once it is honoured, and fails the moment a bare `aligned`
  reaches the C output again.

## BUG#72: C backend loses a layout added to an already named record, outside a `type` alias

The `type Packed = @layout("packed") Padded` form is fixed (2026-09-13,
`tests/lang/type/record/layout_alias.modest`) — see below for what remains.

```modest
type Padded = {
	tag: Word8
	len: Nat32
}

func f (v: @layout("packed") Padded) {
	sizeof(v)          // c11: 8    llvm: 5
	offsetof(v.len)     // c11: 4    llvm: 1
}
```

```c
struct padded {
	uint8_t tag;
	uint32_t len;
};

void f(struct padded v) { ... }   /* the padded one, unpacked */
```

- Writing a layout against a record that already has a name asks for its
  fields laid out another way — two types over one field list. The frontend
  reads it that way: `copy_with_atts` makes a copy of the record and lays it
  out again, and the LLVM backend prints the packed type from it correctly
  wherever it appears.
- `do_def_type` (the `type X = ...` alias declaration) now special-cases
  this: whenever the aliased type is named *and* carries its own
  `ast_annotations` (`@layout`, `@alignment`, ...), it prints a full struct
  literal tagged with the alias's own name instead of a `typedef` to the
  original tag — `do_def_type_record` emits both the forward `typedef` and
  the tagged definition, gated on `is_open_access` (not `is_open_record`:
  an alias needs the C name even when every field stays private).
- What is still lost is any *other* position that carries such an
  annotation directly on a named type reference — a `var` type, a function
  parameter or return type, a field type — since those go straight through
  `do_ctype`/`do_ctype_named`, which only ever prints the plain tag
  (`struct padded`) and drops the annotation. There is no declaration site
  there to hang a second struct off, unlike a `type` alias.
- Whether the language wants this at all outside a named alias is worth
  settling first: one record, one layout is a defensible rule, and then
  this is a diagnostic to write rather than a backend to teach.
- Coverage: `tests/lang/type/record/layout_alias.modest` covers the fixed
  `type` alias form (both `packed` and, per `src/backend/c11.py`'s
  `do_def_type`, `union`). No reproducer yet for the remaining `var`/field/
  parameter case.

## BUG#74: constructing across differing `@layout` evaluates the source once per field

```modest
type Exact = {tag: Word8, len: Nat32}
type Packed = @layout("packed") {tag: Word8, len: Nat32}

func makePacked () -> Packed {
	printf("called\n")
	return {tag = 1, len = 2}
}

func main () -> Int {
	var e = Exact makePacked()
	printf("%x %u\n", Nat32 e.tag, e.len)
	return 0
}
// expected: one "called"
// c11, llvm: two "called" - the second overwrites nothing visible here,
// but the call itself runs twice
```

- Both backends repack a layout-mismatched record field by field: for each
  field of the target type they build a `ValueAccessRecord` reading that
  field off the *same* source `Value` node and evaluate it on the spot -
  `do_cvalue_cast_layout` (`src/backend/c11.py:1000`) and
  `cons_record_repack_layout` (`src/backend/llvm.py:1576`, added fixing
  BUG#73) are the same shape by design, one mirroring the other.
- Neither hoists the source into a temporary first. When the source is a
  plain `var` or `const`, referencing it N times (once per field) is free -
  a name, not a computation - which is the case every existing test
  exercises. When it is anything with a side effect (a call, `new`, an
  assignment-yielding expression), that expression's *tree* is what gets
  referenced N times, and each field access re-evaluates it: the C backend
  prints the call once per field access it emits into the struct literal;
  the LLVM backend re-runs the whole nested construction (its own
  `eval_cons_record`) once per field, discarding every result but the one
  field it needed.
- Only the side effect count is wrong - each individual field value is
  still read correctly off its own (correct) evaluation, so nothing here
  corrupts a result the way BUG#73 did. Also unaffected: record *literals*
  (`{tag = .., len = ..}`) go through `value_record_cons`
  (`src/semantic/cons/record.py`) instead, which resolves each field's value
  once at HLIR level and only ever emits it once.
- Fix belongs above the backend split, in `semantic/cons/record.py` or wherever the
  `ValueCons` for a layout-mismatched record is built: bind the source to a
  temporary once (a `let`-like synthetic local, or a compiler-internal
  `ValueVar`) and have every field's `ValueAccessRecord` read off that
  instead of the raw source expression - one evaluation, N reads, in both
  backends at once.
- No reproducer in the suite yet - `layout_convert.modest` (BUG#73) only
  exercises `var` sources, which this does not affect.

## BUG#95: C backend passes an array return buffer of the other record name as it stands

```modest
type Point = {x: Int32, y: Int32}
type Vec2 = {x: Int32, y: Int32}

func makeVecs () -> [2]Vec2 { ... }

var ps: [2]Point = makeVecs()
```

```c
makeVecs(ps);
// error: incompatible pointer types passing 'struct point[2]' to
// parameter of type 'struct vec2 *'
```

- An array is returned through a buffer the caller passes in (`__out`).
  When the variable is an array of a structurally identical record type
  of another name, the backend hands the variable over as the
  buffer without converting the pointer, and the C compiler rejects the
  call.
- The LLVM backend is unaffected.
- Coverage: `tests/lang/type/record/structural_call_array.modest`, marked
  `EXPECTED-FAIL(c11)`.

## BUG#97: Named arguments and record literal fields are evaluated in declaration order

```modest
ascending(c = tick(), b = tick(), a = tick())   // a = 0, b = 1, c = 2
let r: Triple = {c = tick(), b = tick(), a = tick()}   // same
```

- [Evaluation order](lang/value/README.md#evaluation-order) is the
  order things are written: `c` should take the first `tick()`, so
  `c = 0, b = 1, a = 2`. Both backends give the opposite.
- The frontend sorts the parts into declaration order before anything is
  evaluated, and every backend then evaluates the sorted list: named
  arguments in the call lowering (`src/semantic/call.py`, the `process named
  args` loop walks the parameters and picks the matching argument for
  each), record fields in `value_record_cons` (`src/semantic/cons/record.py`,
  walks `t.fields` and looks up the initializer by name).
- The C backend prints the record literal in the written order
  (`{.c = tick(), .b = tick(), .a = tick()}`), but C leaves the order of
  initializers unspecified, and clang happens to evaluate them in field
  order — so it fails the same way, see BUG#98.
- Fix: keep the written order as the evaluation order, and map each part
  to its parameter or field separately. When the two orders differ, a
  part with a side effect has to be evaluated into a temporary first.
- Coverage: `tests/lang/value/eval_order/written_order.modest`, marked
  `EXPECTED-FAIL(c11, llvm)`.

## BUG#98: C backend leaves evaluation order to the C compiler

```c
(void)ascending(tick(), tick(), tick());
(uint32_t [3]){tick(), tick(), tick()};
tick() - tick();
row[at(1, 2)] = value(2, 7);     // clang: value() runs first
```

- Modest evaluates left to right as written
  ([evaluation order](lang/value/README.md#evaluation-order)). The C
  backend emits arguments, literal elements, binary operands and both
  sides of an assignment as parts of one C expression, and C11 leaves
  their order unspecified (6.5p3, 6.5.2.2p10, 6.5.16p3, 6.7.9p23).
- Assignment already goes wrong: clang evaluates the right-hand side
  first, so `row[at(1)] = value(2)` runs `value` before `at`, and
  `rowPointer(1)[at(2)] = value(3)` traces 3, 1, 2. The rest happens to
  come out left to right under clang on the targets tried — another C
  compiler, or another clang version, may legally pick a different
  order. The LLVM backend emits each part as its own instruction and
  gets these right.
- Fix: when two or more parts of one expression or assignment can have a
  side effect (a call, an assignment), evaluate them into
  temporaries in order first. Expressions without side effects stay as
  they are, so the common `f(x, y + 1)` and `a[i] = x` keep their plain C.
- Coverage: `tests/lang/value/eval_order/assign.modest` and
  `assign_index.modest`, marked `EXPECTED-FAIL(c11)`;
  `basic.modest`, `binary.modest` and `index.modest` pass under clang,
  and are what catches a compiler that disagrees.

## BUG#100: The bounds of a run-time slice are evaluated more than once, or not at all

```modest
s = rowValue(1)[at(2, 1):at(3, 3)]            // c11: 1 2     llvm: 1 2 3 2
row[at(1, 2):at(2, 4)] = [2]Int32 [v3, v4]    // c11: 1 3 4 2 1   llvm: 1 3 4
```

- Each part of `a[i:j]` should run exactly once, `a`, `i`, `j` in that
  order ([evaluation order](lang/value/README.md#evaluation-order)). With
  a bound known only at run time, the slice's length `j - i` is computed
  from the bound *expressions* wherever a length is needed, not from
  their values, so a bound with a side effect runs as many times as the
  length is used — and not at all when the length comes from elsewhere:
  - c11, read: `memcpy(&s, &rowValue(1)[at(2, 1)], sizeof(int32_t [2]))`
    — the length is taken from `s`, so `at(3, 3)` never runs.
  - c11, target: `memcpy(&row[at(1, 2)], ..., sizeof(int32_t) * (at(2, 4)
    - at(1, 2)))` — `at(1, 2)` runs twice, after the value.
  - llvm, read: the lower bound runs once for the address and again for
    the length.
  - llvm, target: the length is taken from the value, so the upper bound
    never runs.
- Worse than an ordering problem: a counter, a read from a device
  register or an allocation in a bound happens the wrong number of times
  on both backends.
- Fix: evaluate each bound once into a temporary and compute the length
  from those.
- Coverage: `tests/lang/value/eval_order/slice.modest`, marked
  `EXPECTED-FAIL(c11, llvm)`.

## BUG#102: `Unit` is accepted as a storage type again (regression of BUG#58)

```modest
type Holder = {u: Unit}           // accepted, should be "unsuitable type"
var globalUnit: Unit              // accepted; in C: `void globalUnit;`
func take (u: Unit) -> Unit {}    // accepted
```

- `Unit` has no storage, so a field, parameter, variable, constant or
  array element of it must be rejected with `unsuitable type`; it is
  fine only as a result type and behind a pointer (`*Unit`).
- The `is_unit()` checks in `Type.is_forbidden_any` /
  `Type.is_forbidden_field` (`src/hlir/types.py`) are commented out
  (fcec4bb9, 2026-10-12), so every such definition compiles silently.
  They were disabled on purpose; what they broke still has to be sorted
  out before they come back.
- Coverage: `tests/lang/type/unit/reject_storage.modest`, marked
  `EXPECTED-FAIL`.

## BUG#104: Bodies of functions in an included module are not emitted

```modest
// bind.modest — pragma do_not_include, pragma prefix ""
public func twice (x: Int32) -> Int32 { return x * 2 }

// main.modest
include "./bind"
twice(21)      // C: undeclared function 'twice'; LLVM: undefined symbol _twice
```

- An `include`d module is never printed by the C backend (`do_cfile`
  marks its definitions as already defined, and a `do_not_include`
  module has no header), and the LLVM backend prints its functions with
  `print_decl_func` only (`print_included`, `src/backend/llvm.py`).  A
  body there is compiled by the front end and then dropped.
- Library bindings get away with it while C has the same name: a
  function-like macro under `@alias("...", backend="c11")` — `sIsdir`/`S_ISDIR` and
  the rest in `lib/libc/stat.modest` — or a libc function that also
  exists as a symbol (`htons` in `lib/libc/arpa/inet.modest`, which LLVM
  then links against libc instead of the body).  The macro case does not
  link in LLVM: `include "libc/stat"` + `sIsdir(m)` gives `undefined
  symbol _sIsdir`.  So the `@alias("...", backend="c11")` + body idiom for macros
  works in the C backend only.
- A function with no C twin (`assert` in `lib/std.modest`, any helper
  written in Modest) does not link in either backend.
- Coverage: `tests/lang/import/include_func_body.modest`, marked
  `EXPECTED-FAIL`.

## BUG#116: An array literal with a VLA value as a row is miscompiled

```modest
var n: Nat32 = 2
var r: [n]Int32 = [5, 6]
var a: [2][n]Int32 = [r, r]
```

- C emits a compound literal of the VLA type, `(int32_t [2][__a_1]){r, r}`:
  `compound literal cannot be of variable-length array type`.
- LLVM compiles it and the program prints garbage.
- A literal whose rows are literals works (BUG#112, BUG#115): the backend
  builds it at its own length and copies it row by row (`vla_literal_type`
  in `src/hlir/types.py`).  A row that is a VLA value is not a literal, so
  it falls back to the old path; it needs a VLA copy of its own, by the
  rules of QUESTION#7.

## BUG#118: LLVM rejects a global union literal through any but its most aligned field

```modest
type Slot = @layout("union") {
	word: Word32
	bytes: [4]Word8
}

var a: Slot = {word = 0xFFFFFFFF}             // fine
var b: Slot = {bytes = [0x11, 0x11, 0x11, 0x11]}
// llvm: error: a global union initialised through a field other than its
//       most aligned one is not supported yet
```

- LLVM has no union type: a union record is emitted as its most aligned
  field, padded with bytes up to the union's size (`str_type_union` in
  `src/backend/llvm.py`).  A constant of that type can only spell out that
  one field, so `do_eval_union` refuses a global literal that names another.
  A local literal is not affected — it writes the field through memory.
- The usual fix, and what clang does for C: give such a global the type of
  its own initializer — `{ [4 x i8], <padding> }` — instead of `%Slot`.
  With opaque pointers every use of the global still works.  The hard part
  is nesting: a union inside a global record (or array) makes the enclosing
  constant need its own literal type too, all the way up.
- The C backend is unaffected — it prints a designated initializer.
- Coverage: `tests/lang/type/record/union_global.modest`, marked
  `EXPECTED-FAIL(llvm)`.


## BUG#122: Two imports with the same basename share one C header

```modest
module "app"

import "./a/point" as pa     // module "a/point", public func one
import "./b/point" as pb     // module "b/point", public func two

// main.c: a single #include "point.h", so one module has no declarations
```

- The C backend includes an import as `basename(impline) + '.h'`
  (`include_imports`, `src/backend/c11.py`), and `include` drops the second
  `point.h` as already included.  Even with distinct headers on disk the two
  could not both be called `point.h` in one include path.
- Since BUG#121 the symbols are already apart (`a_point_one`, `b_point_two`
  with `module "..."`); only the header names collide.  LLVM has no headers
  and is not affected.
- `tests/run.py` refuses two linked sources with the same basename for this
  reason.
- A fix would name the header after the module name when there is one
  (`a_point.h`), with `-o` naming only the `.c`, or let the importer find
  the header by the imported module's own output name.


## BUG#133: C backend emits an array value inside a record or array literal as a pointer

```modest
var r: Triple = {v = x, tag = 7}        // Triple = {v: [3]Int32, tag: Int32}
var m: [2][3]Int32 = [x, a[3:6]]        // x: [3]Int32, a: [6]Int32
```

- clang rejects the program: an array item of a C initializer list has to
  be a brace list, and an array value there decays to a pointer.
  `(struct triple){.v = x, .tag = 7}` and `(int32_t [2][3]){x, &a[3]}`:
  `incompatible pointer to integer conversion`.
- Any array value that is not itself a literal does it — a variable, a
  slice with literal or run-time bounds.  A literal item (`{v = [1, 2, 3]}`)
  works, and so does LLVM.
- Fix, probably: build such a literal in a temporary and `memcpy` the
  array items into it, the way an array *assignment* already goes.
- Reproducer: `tests/lang/value/slice/in_literal.modest`, marked
  `EXPECTED-FAIL(c11)`.


## BUG#148: A local variant variable without an initializer crashes the C backend

```modest
var q: Int32 or Err        // or `var q: Res`, Res = Int32 or Err
```

```
ZeroDivisionError: division by zero
```

- A local variable without an initializer gets a default value, and
  `do_cstmt_var` (`src/backend/c11.py`) prints it as a literal.
  `do_cvalue_literal_with_type` has no case for a variant and falls
  through to a bare `1/0`.
- A global works: `do_def_var` skips a default value and C zeroes the
  variable itself.  The local path has no such skip.
- What the default *is* has to be decided first.  A zeroed struct is
  `tag = 0` with a zero first alternative, which is a valid value of the
  first member type; that matches the global, and C can print it as
  `(struct ...){0}`.
- The LLVM backend crashes on the same line too, but for its own reason:
  it does not lower variants at all (`eval_cons_or`,
  `src/backend/llvm.py`, is a bare `1/0`).
- Coverage: none yet; `tests/lang/type/variant/named.modest` initializes
  every variable to stay clear of it.

## BUG#151: LLVM backend passes and returns records by value against the C ABI

```modest
type I3 = {a: Int32, b: Int32, c: Int32}

@extern("c_ret_i3")
func cRetI3 () -> I3        // C returns {1, 2, 3}, Modest reads {1, 3, garbage}
```

- A record goes in and out of a function as the bare LLVM aggregate, and
  LLVM lays it out field by field.  The C ABI is not LLVM's to apply —
  clang rewrites the signature before the IR (arm64 shown):

  ```llvm
  ; clang                                ; modest
  define [2 x i64] @f()                  define %I3 @f()             ; {i32, i32, i32}
  define i32 @g(i64 %0)                  define %Int32 @g(%B2 %__v)  ; B2 = {Int8, Int8}
  define void @h(ptr sret(%Big) %0)      define void @h(%Big* %0)    ; Big = 3 x Int64
  ```

- What that breaks, measured on arm64 with a C caller and an LLVM-built
  callee (and the other way round through `@extern`):
  - a record of up to 16 bytes, unless all of it is `Int64`s or one float
    type, comes back or arrives wrong, silently: `{Int32 x3}`, `{Int8,
    Int8}`, libc `div()`.  `{Int64, Int64}` and `{Float64, Float64}` happen
    to match.
  - a record over 16 bytes as a result crashes: C hands the result buffer
    over in `x8`, which LLVM uses only for a parameter marked `sret`; the
    attribute is commented out in `str_func_params` since the first commit.
  - over 16 bytes as a parameter it works on arm64 — a pointer to a copy
    is what C does too (`param_by_pointer`).  x86-64 SysV wants
    `byval(%T)` there instead; not run, read from clang's IR.
- Modest calling Modest is fine: both sides break the ABI the same way.
  The C backend is fine: clang lowers its structs.  So it shows only at a
  C boundary — a dylib, a C library, a callback — or when objects from the
  two backends are linked together.
- The fix is a per-target classification of a record, as clang does it,
  used by every place that now asks `need_sret` / `param_by_pointer`: the
  signature, the call, `return`, and the parameter's holder on entry.
  AArch64: an HFA (up to 4 of one float type) as it is, the rest up to 16
  bytes coerced to `i64` / `[2 x i64]`, bigger by pointer / `sret`.
  x86-64: eightbytes classed INTEGER or SSE, bigger by `byval` / `sret`.
  Restoring `sret` alone stops the crash on both targets.
- Coverage: `tests/lang/annotation/extern_record_by_value.modest`
  (`EXPECTED-FAIL(llvm)`) — libc `div()`, the only case a test can reach
  without a C source of its own.  The runner's `LINK` takes Modest
  sources only, so a parameter and a big result are not covered yet.

## BUG#156: An empty literal for `[N][]T` crashes the compiler

```modest
let x = [2][]Int32 []                 // AttributeError in _resolve
var y: [2][]Int32 = []                // the same
```

- An initializer gives the rows of `[N][]T` their length, as it gives
  `[]T` its own: `[[1, 2], [3, 4]]` makes it `[2][2]Int32`.  An empty
  literal has no rows to take a length from, and `_resolve`
  (`src/semantic/cons/array.py`) reaches for `.of` of its undefined
  element type: `'TypeUndefined' object has no attribute 'of'`.
- What it should give is still to be decided: an error (no length for the
  rows), or something else.  Either way not a crash.
- Not covered by a test yet, for that reason.

## BUG#157: An empty row in an array literal crashes the compiler

```modest
let a = [[1], []]                 // AssertionError in cons_can
var b: [2][2]Int32 = [[1], []]    // the same
var c: [2][2]Int32 = [[], []]     // the same
```

- An empty literal `[]` is typed `[0]Undefined`: with no items there is
  nothing to take the element type from (`value_array_create`,
  `src/semantic/cons/array.py`).  The common type of the rows comes from
  `Type.select_common_type_array` (`src/hlir/types.py`), and it lets
  that `Undefined` win:
  `[1]Integer`, `[0]Undefined` -> `[1]Undefined`.  Constructing a row of
  it then hits `assert(False)` in `cons_can`
  (`src/semantic/cons/cons.py`), which has no checker for `Undefined`.
- Not a matter of unsized types: a fixed `[2][2]Int32` crashes the same
  way.  A short row is fine, `[[1, 2], [3]]` is `[2][2]` with the tail
  zero-filled; an empty row is just the shortest one and should be no
  different: `[[1], []]` -> `[2][1]Integer`, the second row all zeros.
- The fix is in `select_common_type`: an `Undefined` element type from an
  empty literal gives way to the other side.  Two empty rows `[[], []]`
  stay `[2][0]Undefined`: against `[2][2]Int32` they take the element
  type from the target, and stored as they are, `let a = [[], []]`, they
  are `[2][0]` and refused (`unsuitable type`, empty level).
- Not covered by a test yet.

## BUG#159: A zero-length array `[0]T` is accepted as any field and as a parameter

```modest
type R = {a: [0]Int32, b: Int32}   // not the last field: accepted
type F = (p: [0]Int32) -> Int32    // a parameter: accepted
```

- `docs/lang/type/record.md` allows `[0]T` only as the last field of a
  record (a flexible array member), and only with `-f unsafe`.  Neither
  is checked: `Type.is_forbidden_field` (`src/hlir/types.py`) lets an
  outer `[0]T` through in any field, and parameters go through the same
  check.  `-f unsafe` is not read anywhere: `features` in
  `src/common.py` knows `paranoid`, `nofp`, `no-h-file`, `no-c-file`.
- C11 breaks on the field once a value of the record is made: the
  default initializer starts on the empty member,
  `struct r_r r = {0};` -> `initializer for aggregate with no elements
  requires explicit braces`.  LLVM takes it, a field zero bytes wide.
- The parameter is dead weight, as a variable of `[0]T` is refused: no
  argument can be made for it.  The function still compiles, to
  `int32_t p[0]; memcpy(p, _p, sizeof(int32_t [0]));` in C, a GNU
  extension.
- To decide: whether the tail needs `-f unsafe` at all (`pragma unsafe`
  is deprecated, `unsafe(...)` at the use site replaced it), and so what
  the check should ask for besides the position.
- Not covered by a test yet.
