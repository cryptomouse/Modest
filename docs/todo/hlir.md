# HLIR: что лежит не на своем месте

Ревизия пакета `src/hlir/` (2026-12-13). Статус: свертка
`sizeof`/`lengthof`/`alignof`/`offsetof` перенесена из конструкторов
узлов в `semantic/expr.py` (2026-12-14); остальное не сделано.

HLIR — типизированное дерево между семантикой и бэкендами: узлы
`Type*`, `Value*`, `Stmt*` и то, что нужно для их описания. Пакет со
временем вобрал в себя гораздо больше: правила языка, состояние
бэкендов и резолвера, отладочную печать, конфигурацию цели. Здесь
перечислено, что и куда стоит вынести.

`src/hlir/types.py` — 2840 строк, все узлы в одном файле. После выноса
его естественно разделить на `hlir/type.py`, `hlir/value.py`,
`hlir/stmt.py`, `hlir/module.py`.


## Что в HLIR остается

- узлы `Type*`, `Value*`, `Stmt*`, `Id`, `Field`, `Initializer`;
- константы операций и видов (`HLIR_VALUE_OP_*`, `HLIR_TYPE_KIND_*`,
  `*_OPS`), классы хранения и стадии значений;
- структурное `Type.eq`, предикаты вида `is_*`;
- раскладка записей `calc_record_size_align` — это свойство типа;
- встроенные типы и фабрики литералов в `defs.py`;
- `create_default_value`: его зовут бэкенды, когда семантика уже
  отработала, и комментарий при нем это объясняет.


## 1. Позиция в исходнике — не IR

`TokenInfo`, `TextInfo` (начало `types.py`) и `builtin_ti` (`defs.py`).

Из-за них зависимости идут вверх по конвейеру: пакет IR импортируют
лексер, парсер и `error.py`:

```python
from hlir import TokenInfo, TextInfo   # lexer.py, error.py
from hlir import *                     # parser.py - а нужен ему только TextInfo
```

Куда: отдельный модуль, например `src/textinfo.py`. `hlir` реэкспортирует
его, так что остальной код можно переводить постепенно.


## 2. Правила языка — это семантика

Решения «что допустимо» и «что из чего выводится», а не описание
структуры. Снаружи их зовет почти только `semantic/`.

- **`Type.select_common_type`** и `select_common_type_simple/record/array`:
  около 170 строк правил вывода общего типа. Зовут `semantic/ops.py`,
  `semantic/cons/array.py` — и `backend/c11.py` (`get_cvalue_size_for`),
  который заново выводит общий тип двух операндов, чтобы узнать размер
  для `memcmp`. Бэкенду правильнее получить готовый тип от семантики.
- **`is_forbidden_any/field/param/retval/var/const`**: где тип допустим.
  Зовут только `semantic/define.py`, `semantic/typeexpr.py`.
- **`Value.is_pure_expr`, `TypeFunc.is_pure_func`, `type_has_ref`**:
  анализ чистоты, нужен только `semantic/define.py` и `semantic/cons/record.py`.
- **`Value.eq`, `ValueArray.eq`, `ValueRecord.eq`**: сравнение констант
  при свертке, зовет только `semantic/ops.py`.
- **Таблицы операций** `WORD_OPS`, `INT_OPS`, ... и `Type.ops`,
  `Type.supports(op)`: какие операторы допустимы для типа. `supports` зовет
  только `semantic/ops.py`; туда же функцией `supports(t, op)` по виду
  типа, и поле `ops` не нужно. Заодно: `TypeVariant` получает `PTR_OPS`
  (с `deref`), похоже на копипасту с `TypePointer`.
- **`ValueRef.__init__`** ставит глобалу `COMPILETIME` и `asset = 1`, а
  `do_value_ref` потом переписывает stage на `LINKTIME`/`RUNTIME`. Проверки
  расходятся: конструктор смотрит на сам `value.is_global()`, `expr` - на
  корень пути, так что у `&table[1]` stage `LINKTIME`, а `asset` нет.
- **`get_brand()`**: глобальный счетчик для `@branded`, зовут
  `semantic/builtin.py` и `semantic/typeexpr.py`.
- **`Type.update()`**: подмена `__dict__` и `__class__` на месте. Нужна
  только `semantic/define.py`, чтобы заместить тип-заглушку определением
  (`nt.update(ty)`). Это механизм резолвера, а не операция над типом.

Куда: в `semantic/` по областям — `select_common_type` рядом с
`semantic/ops.py`, `is_forbidden_*` к `typeexpr.py`/`define.py`, чистота
— отдельным модулем. Сложность: все это сейчас методы `Type`/`Value`, и
вызовы вида `t.is_forbidden_var()` придется переписать на функции.


## 3. Состояние и решения бэкендов

Поля, которые заводит и читает конкретный бэкенд:

- `Module.strings` — для LLVM;
- `Module.anon_recs`, `Module.anon_vars`, `Module.anon_count` — для C;
- `Module.helpers` — для обоих;
- `TypeVariant.c_anon_id`;
- `TypeRecord.is_open_record`, `is_open_access` (комментарий: «идет через
  typedef в C backend»);
- `TypeArray.frozen_volume` (комментарий: «заполняет backend»).

Хуже того, состояние C-бэкенда правит семантика: `semantic/define.py`
при связывании типа с именем вычищает его из `anon_recs`/`anon_vars` и
сбрасывает `c_anon_id`. Семантика не должна знать, что C-бэкенду нужны
имена для анонимных типов, — бэкенд может собрать их сам, обходя HLIR.

Имена C и LLVM в `defs.py`: `uint%d_t`, `__int128`, `_Float16`,
`__fixed32` и комментарии про ppc64le, wasm и msp430. Это знания C-бэкенда;
он может сам выводить имя из вида и ширины. Сами поля `Id.c`, `Id.llvm`,
`Id.cm` — задокументированное соглашение, вопрос не к ним, а к тому, кто
их заполняет.

Хелперы, которые зовут только бэкенды:

- `is_array_widening`, `vla_literal_type` — c11 и llvm;
- `Type.is_compared_bytewise` — решение «`memcmp` или сравнение по
  полям», c11 и llvm;
- `Value.is_negated_zero` — только llvm;
- `Value.is_zero` — по нему бэкенды выбирают `memset`/`zeroinitializer`.

Куда: общий модуль бэкендов, например `backend/common.py`; состояние —
в контексты бэкендов.

На границе: `StmtDefConst.needs_symbol` — решает бэкенд, но
`semantic/define.py` тоже его зовет.


## 4. Состояние резолвера и семантики в `Module`

- `entities`, `entity_table`, `resolving`, `outlines_done` — рабочее
  состояние `semantic/resolver.py`, больше его никто не читает;
- `StmtDef.entity` — ссылка на `Entity` резолвера;
- `ast`, `symtab` и обертки над таблицей символов: `type_add`,
  `value_add`, `public_value_get`, `public_type_get`, `private_value_get`,
  `private_type_get`, `get_import`.

По сути `Module` — объект семантики. Варианты: держать состояние
резолвера в его собственной структуре, связанной с модулем, или
разделить `Module` на HLIR-часть (определения, импорты, имя) и
семантическую.


## 5. Печать: HLIR зависит от бэкенда

- `Type.to_str()` и `Type.print()` импортируют `backend.modest.str_type`
  — нижний слой тянет верхний. `to_str` зовут по всей семантике для
  текста ошибок, так что это интерфейс, а не случайность. Куда:
  печать типов — модулем уровня HLIR (`hlir/printer.py`), а
  modest-бэкенд пусть использует ее.
- `Value.print()` — отладочный дамп через `error.info`; вызывается из
  двух мест в `backend/llvm.py`. Куда: в отладочные утилиты или удалить.


## 6. Конфигурация цели — глобальное состояние в `types.py`

`pointer_width`, `typeSysWord/Char/Int/Float/Str/Size`, `typeNil`,
`typeFreePointer` и `init()` живут среди классов узлов, а `TypePointer`
читает ширину из глобала модуля. Ловушку комментарий описывает сам:

```python
types.typeSysInt   # Int32 при integer_width = 32
typeSysInt         # None: from hlir import * скопировал его до init()
```

Куда: к остальным встроенным типам в `defs.py` или отдельным модулем
цели. Ширину указателя лучше передавать явно, чем читать из глобала.


## 7. Мертвый код

- `Type.is_composite_type()`, `Type.is_numeric_type()` — не вызываются нигде;
- `Type.is_composite_type2()` — псевдоним `is_aggregate()`, зовется только
  из `get_dir_deps` внутри пакета;
- `Type.deep_copy()`, `HLIR_TYPE_SIGNEDNESS_*`, `UNIT_OPS` — не
  используются;
- закомментированная старая версия `TypeFunc.get_dir_deps`;
- ветка `item['id']` (словари AST) в `get_index_of_item_with_id`, похоже,
  тоже мертвая: все вызывающие передают списки `Field`/`Initializer`.
  Проверить перед удалением.


## Порядок работ

От механического к рискованному:

1. Мертвый код (п. 7).
2. `TextInfo`/`TokenInfo` в свой модуль (п. 1).
3. Деление `types.py` на файлы — без изменения поведения, только
   перенос; `hlir/__init__.py` реэкспортирует все, как сейчас.
4. Печать типов в HLIR (п. 5) — убирает зависимость от бэкенда.
5. Бэкендовые хелперы в `backend/common.py` (п. 3, вторая часть).
6. Конфигурация цели (п. 6).
7. Правила языка в семантику (п. 2) — много мест вызова.
8. Бэкендовое состояние из узлов и `Module` (п. 3, первая часть) и
   состояние резолвера (п. 4) — меняют устройство бэкендов и резолвера.

Каждый шаг проверяется полным прогоном `./tests/run.py`; шаги 1–6 не
должны менять вывод ни одного бэкенда.
