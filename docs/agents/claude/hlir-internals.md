# HLIR Internals

Node classes live in `src/hlir/`: `base.py` (`Entity`, `Module`, `Id`, `Field`, `Initializer`, op/access/layout constants), `stmts.py` (`Stmt*`), `types.py` (`Type*`, `HLIR_TYPE_KIND_*`), `values.py` (`Value*`, storage classes, stages). Singletons and factory functions in `src/hlir/defs.py`. `from hlir import *` gives all of them.

## Base classes

```
Entity          — has .ti (TextInfo), .attributes dict, .parent
  ├─ Type       — has .kind, .width, .generic, .brand (no byte size: see `src/layout.py`)
  ├─ Value      — has .type, .id, .asset, .stage, .is_lvalue, .is_immutable
  └─ Stmt       — has .ti, .nl (newlines before), .deps
```

---

## Types

### Type hierarchy

```
Type
  ├─ TypeBad                      # error sentinel — eq to anything
  ├─ TypeUndefined
  ├─ TypeSimple                   # all scalar types
  │    ├─ TypeInteger             # generic Integer: decimal literal, width by value
  │    ├─ TypeGenericWord         # hex literal: kind WORD + generic, width as written
  │    └─ TypeRational            # generic Rational literal type
  ├─ TypeFunc      .params .to .extra_args(bool)
  ├─ TypeArray     .of .volume(Value)
  ├─ TypeRecord    .fields(list[Field])
  ├─ TypePointer   .to
  └─ TypeVaList
```

### TypeSimple kinds (`.kind` field)

| Constant | Types |
|----------|-------|
| `HLIR_TYPE_KIND_INT` | Int8..Int256 |
| `HLIR_TYPE_KIND_NAT` | Nat8..Nat256 |
| `HLIR_TYPE_KIND_WORD` | Word8..Word256; generic `TypeGenericWord` (`is_generic_word()`) |
| `HLIR_TYPE_KIND_FLOAT` | Float16, Float32, Float64 |
| `HLIR_TYPE_KIND_FIXED` | Fixed32, Fixed64 |
| `HLIR_TYPE_KIND_CHAR` | Char8, Char16, Char32 |
| `HLIR_TYPE_KIND_BOOL` | Bool |
| `HLIR_TYPE_KIND_STRING` | generic string literal |
| `HLIR_TYPE_KIND_INTEGER` | generic Integer literal |

### Predefined singletons (from `hlir/defs.py`)

```python
typeUnit          # void — TypeSimple; `{}` is a separate, storable type
typeBool
typeInteger       # generic
typeRational      # generic
typeNil           # generic *Unit (null pointer)
typeFreePointer   # Ptr: generic *Unit
typeStr8/16/32    # open []Char* with @zarray attribute
typeWord8..256
typeInt8..256
typeNat8..256
typeChar8/16/32
typeFloat16/32/64
typeFixed32/64
typeByte          # alias for typeWord8
```

HLIR holds widths in bits only. A pointer's width is the target's: it is
given once by `hlir_init(pointer_width=...)` at startup, and every
`TypePointer.width` reads it (a property, not a field). Byte size,
alignment, padding and field offsets are the target's ABI, in
`src/layout.py`, computed on demand:

```python
layout.size_of(t)   layout.align_of(t)   layout.offset_of(record, field)
```

The types the config picks for `Int`, `Size`, `Str`, … are semantic, not
HLIR: `systypes.Int` etc. in `semantic/systypes.py`, built by
`builtin.init()`.

### Key Type methods

```python
t.is_int()          t.is_nat()          t.is_word()
t.is_float()        t.is_char()         t.is_bool()
t.is_unit()         t.is_record()       t.is_array()
t.is_pointer()      t.is_func()         t.is_string()
t.is_generic()      t.is_branded()

t.is_unsized_array()   # []Type  (volume is ValueUndefined)
t.is_sized_array() # [N]Type (volume is known)
t.is_free_pointer() # *Unit
t.is_pointer_to_record()
t.is_pointer_to_array()
t.is_pointer_to_func()

Type.eq(a, b)                      # structural equality, brand-aware
str_type(t)                        # human-readable name: src/printer.py, not a method
```

### Field (record field)

```python
Field(id: Id, type: Type, init_value: Value, access_level, ti)
  .field_no   # index in record
  .access_level  # HLIR_ACCESS_LEVEL_{PUBLIC,PRIVATE,LOCAL,UNDEFINED}
```

---

## Values

### Value hierarchy

```
Value
  ├─ ValueBad                   # error sentinel
  ├─ ValueUndefined    .type        # uninitialized / unknown
  ├─ ValueLiteral  .asset       # compile-time scalar
  ├─ ValueArray    .asset       # list of Values
  ├─ ValueRecord   .asset       # list of Initializer
  ├─ ValueVar      .id .init_value          # variable reference (lvalue)
  ├─ ValueConst    .id .init_value          # constant reference
  ├─ ValueFunc     .id .type(TypeFunc)      # function reference
  ├─ ValueBin      .op .left .right         # binary operation
  ├─ ValueNot      .value                   # logical/bitwise not
  ├─ ValueNeg      .value                   # unary minus
  ├─ ValuePos      .value                   # unary plus
  ├─ ValueShl      .left .right
  ├─ ValueShr      .left .right
  ├─ ValueCons     .value .oftype .method   # type construction (not cast!)
  ├─ ValueCall     .func .args(list)
  ├─ ValueRef      .value                   # & address-of
  ├─ ValueDeref    .value                   # * dereference (lvalue)
  ├─ ValueSubexpr  .value                   # parenthesized subexpression
  ├─ ValueIndex    .left .index             # arr[i] (lvalue)
  ├─ ValueSlice    .left .index_from .index_to
  ├─ ValueAccessRecord  .left .field(Field) # record.field (lvalue)
  ├─ ValueAccessModule  .imp .id .value
  ├─ ValueNew      .value                   # heap allocation
  ├─ ValueSizeofType    .oftype
  ├─ ValueSizeofValue   .ofvalue
  ├─ ValueAlignofType   .oftype
  ├─ ValueAlignofValue  .value
  ├─ ValueLengthofType  .oftype
  ├─ ValueLengthofValue .value
  ├─ ValueOffsetof      .oftype .field(Field)
  ├─ ValueVaStart  .va_list .last_param
  ├─ ValueVaArg    .va_list
  ├─ ValueVaEnd    .va_list
  └─ ValueVaCopy   .dst .src
```

### Value.stage

| Constant | Meaning |
|----------|---------|
| `HLIR_VALUE_STAGE_COMPILETIME` | known at compile time (`.asset` is set) |
| `HLIR_VALUE_STAGE_LINKTIME` | known at link time |
| `HLIR_VALUE_STAGE_RUNTIME` | runtime value |

### ValueCons.method

| Value | Meaning |
|-------|---------|
| `'implicit'` | automatic coercion (generic → concrete) |
| `'explicit'` | `Int32 x` — explicit construction |
| `'unsafe'`   | `unsafe(Nat64 &ptr)` — reinterpret |
| `'default'`  | zero/default value |
| `'extra_arg'`| variadic argument promotion |

### Binary op constants (`HLIR_VALUE_OP_*`)

```python
# arithmetic
HLIR_VALUE_OP_ADD, SUB, MUL, DIV, REM, NEG, POS
# comparison
HLIR_VALUE_OP_LT, GT, LE, GE, EQ, NE
# logical
HLIR_VALUE_OP_LOGIC_OR, LOGIC_AND, LOGIC_NOT
# bitwise
HLIR_VALUE_OP_BITWISE_AND, BITWISE_OR, BITWISE_XOR, BITWISE_NOT
HLIR_VALUE_OP_SHL, SHR
# string / array concatenation (`+`), set by semantic/cons
HLIR_VALUE_OP_STRCAT, ARRCAT
```

---

## Statements

```
Stmt
  ├─ StmtBad
  ├─ StmtComment / StmtCommentLine / StmtCommentBlock
  ├─ StmtImport        .module .name .include(bool)
  ├─ StmtDef           (abstract, has .id .access_level)
  │    ├─ StmtDefType  .type .original_type
  │    ├─ StmtDefVar   .value(ValueVar) .init_value
  │    ├─ StmtDefConst .value(ValueConst) .init_value
  │    └─ StmtDefFunc  .value(ValueFunc) .stmt(StmtBlock)
  ├─ StmtBlock         .stmts(list)
  ├─ StmtValueExpression .value
  ├─ StmtAssign        .left .right
  ├─ StmtAssignOp      .op .left .right .value   # left op= right; .value is `left op right`, its .left is the same node
  ├─ StmtIf            .cond .then .els(optional)
  ├─ StmtWhile         .cond .stmt
  ├─ StmtReturn        .value(optional)
  ├─ StmtBreak
  ├─ StmtAgain
  ├─ StmtAsm           .text .outputs .inputs .clobbers
  └─ StmtDirective
       ├─ StmtDirectivePragma    .name .args
       └─ StmtDirectiveCInclude  .c_name
```

### Checking statement kind

```python
stmt.is_stmt_def_func()
stmt.is_stmt_block()
stmt.is_stmt_assign()
stmt.is_stmt_if()
stmt.is_stmt_while()
stmt.is_stmt_return()
# etc. — all is_stmt_XXX() methods on Stmt base class
```

---

## Module

```python
Module
  .id           # module name string
  .imports      # dict id_str → StmtImport
  .defs         # list of top-level Stmt
  .anon_types   # anonymous record & variant types of the module, in order
  .symbol_prefix  # `m_` of the module's symbols
```

The symbol table is not in the IR: it is in `SemModule`
(`src/semantic/module.py`), with the module's `Resolver` while
`process_module` runs, reached from a `Module` with
`sem_of(m)` — `sem_of(imp.module).public_type_get(name)`.

---

## Id (identifier)

```python
Id(str)
  .str         # source name
  .prefix      # module prefix of a global symbol (`m_`)
  .c_alias     # output name from @alias(..., backend="c11")
  .llvm_alias  # output name from @alias(..., backend="llvm")
  .common      # output name from @alias / @extern (all backends)
  .is_builtin  # the name is the language's (Word32, Bool, Size); builtin_id()
```

Each backend builds its own output name from `str` and `prefix`; a builtin
type gets its backend name by kind and width (`c_builtin_name` in
`c11.py`: `Word32` -> `uint32_t`).  Create the Id of a builtin type with
`builtin_id()`, not `Id()`.

---

## Access levels

```python
HLIR_ACCESS_LEVEL_PUBLIC    # exported from module
HLIR_ACCESS_LEVEL_PRIVATE   # module-private (default for typedef fields)
HLIR_ACCESS_LEVEL_LOCAL     # function-local
HLIR_ACCESS_LEVEL_UNDEFINED # not yet resolved
```
