# HLIR: что лежит не на своем месте

Ревизия пакета `src/hlir/` (2026-12-13). Сделано (2026-12-14):

- свертка `sizeof`/`lengthof`/`alignof`/`offsetof` — из конструкторов
  узлов в `semantic/expr.py`;
- сравнение констант `Value.eq` — в `semantic/ops.py` (`value_eq`);
- таблицы операций (`INT_OPS`, ...), поле `Type.ops` и `Type.supports` —
  в `semantic/ops.py` (`type_ops`, `type_supports`, по виду типа);
- вывод общего типа `Type.select_common_type` — в
  `semantic/common_type.py` (`common_type`); `backend/c11.py` больше не выводит его
  заново для `memcmp`, а берет тип операнда;
- где тип допустим, `Type.is_forbidden_*` — функциями в
  `semantic/typeexpr.py`;
- анализ чистоты `is_pure_expr`, `is_pure_func`, `type_has_ref` — в
  `semantic/purity.py`, вместе с `func_is_pure` из `define.py`;
- счетчик `@branded` `get_brand()` — в `semantic/typeexpr.py`, рядом с
  `get_record_uid()`;
- мертвый код (п. 7) удален, включая `get_dir_deps` и проверку
  `rec dep!` в `def_type_common`;
- позиция в исходнике (п. 1) — в `src/textinfo.py`;
- печать типов и значений (п. 5) — в `src/printer.py`;
- хелперы, которые зовут только бэкенды (п. 3) — в `backend/common.py`;
- `types.py` разделен на `base`/`stmts`/`types`/`values`;
- конфигурация цели (п. 6, 8) — `hlir/target.py` больше нет: ширина
  указателя — `hlir_init()`, раскладка в байтах — в `src/layout.py`; `typeSys*` (какой тип
  стоит за `Int`, `Size`, ... — правило языка) — в `semantic/state.py`,
  строит их `builtin.init()`; `llvm` заводит свой `%Size`.

Остальное не сделано.

HLIR — типизированное дерево между семантикой и бэкендами: узлы
`Type*`, `Value*`, `Stmt*` и то, что нужно для их описания. Пакет со
временем вобрал в себя гораздо больше: правила языка, состояние
бэкендов и резолвера, отладочную печать, конфигурацию цели. Здесь
перечислено, что и куда стоит вынести.

Сделано (2026-12-14): `src/hlir/types.py` (было 2840 строк, все узлы в
одном файле) разделен на `base.py` (`Entity`, `Module`, `Id`, `Field`,
общие константы), `stmts.py`, `types.py`, `values.py`.  Имена без
единственного числа: `from hlir import *` отдает и сами подмодули, а
`type` затенил бы встроенный.  Цикл types ⇄ values держался на одном
`create_zero_literal` (ноль типа - значение): он стал функцией
`zero_literal` в `values.py`, и типы значений больше не знают.


## Что в HLIR остается

- узлы `Type*`, `Value*`, `Stmt*`, `Id`, `Field`, `Initializer`;
- константы операций и видов (`HLIR_VALUE_OP_*`, `HLIR_TYPE_KIND_*`),
  классы хранения и стадии значений;
- структурное `Type.eq`, предикаты вида `is_*`;
- встроенные типы и фабрики литералов в `defs.py`;
- `create_default_value`: его зовут бэкенды, когда семантика уже
  отработала, и комментарий при нем это объясняет.


## 1. Позиция в исходнике — не IR

Сделано (2026-12-14): `TokenInfo`, `TextInfo` и `builtin_ti` — в
`src/textinfo.py`; `hlir` их реэкспортирует.  Лексер, парсер и
`error.py` больше не импортируют `hlir`.


## 2. Правила языка — это семантика

Решения «что допустимо» и «что из чего выводится», а не описание
структуры. Снаружи их зовет почти только `semantic/`.

- ~~**`ValueRef.__init__`** ставил глобалу `COMPILETIME` и `asset = 1`~~.
  Сделано (2026-12-14): блок удален, stage `&` решает только
  `do_value_ref` (`LINKTIME` от корня пути, иначе `RUNTIME`).  Бага за
  расхождением не было: `ValueRef` создает один `do_value_ref`, он stage
  сразу переписывал, а `asset` указателя никто не читает (`is_zero_bits`
  смотрит `asset == 0`, ложно и для 1, и для `None`).  «Затычка
  единицей» против пропуска в составной константе LLVM устарела: вывод
  с ней и без нее одинаков, тест
  `tests/lang/def/var/init_address_in_aggregate.modest` (адреса в
  массивах и записях — глобальных, константах, локальных).
- **`Type.update()`**: подмена `__dict__` и `__class__` на месте, так
  что все, кто уже держит тип-заглушку, видят определение. Решение, когда
  подменять, уже в `semantic/def_type.py` (три вызова); в HLIR только
  механика. Пока оставлен как есть: сделан наспех, ждет переосмысления
  целиком, а не переноса.


## 3. Состояние и решения бэкендов

Сделано (2026-12-14) целиком: поля, которые заводили и читали бэкенды,
убраны все (ниже).

Сделано: `TypeRecord.is_open_record` / `is_open_access` — решение C,
печатать ли typedef записи, его считала семантика.  Теперь его считает
C-бэкенд из того, что есть в HLIR: доступа полей и правой части
определения (`has_public_fields`, `has_typedef` в `c11.py`).  У
аннотированной копии нет `definition`, но `Id` общий с оригиналом, и
определение находится по нему:

```modest
type Alias = Rec
var q: @branded Alias  // m_Alias q, а не struct m_alias (такой нет)
```

Совпадение со старыми полями проверено на всех тестах и на копиях
псевдонимов: ни одного расхождения.

Сделано: `TypeArray.frozen_volume`. Снятую на объявлении границу VLA
бэкенд дописывал в узел типа; теперь она в его словаре
`frozen_vla_volumes` (`id` типа → значение), вывод не изменился.

Сделано: `Module.strings` и `Module.helpers`. Семантика решала за
бэкенд, что ему понадобится: регистрировала строки для LLVM и ставила
метки `use_abs`, `use_memcmp`, `use_fixed_point`, … Теперь метку ставит
то место бэкенда, что печатает имя из пролога (`use()` в `c11.py` и
`backend/llvm/codegen.py`), а пролог вставляется на свое место, когда файл уже собран;
строки LLVM получает имя при первом обращении (`string_id`):

```c
abs(x)  // use('use_abs')  ->  #include <stdlib.h> в прологе
```

Пролог стал точнее: ушли `#include "fixed.h"` в заголовках без Fixed,
`LENGTHOF` при свернутом `lengthof`, неиспользуемые `__fixed*`/`memeq` в
LLVM; `.strN` нумеруются по первому обращению.  Заодно у строки нет
больше поля `strid`: имя хранит словарь бэкенда.  Мертвая ветка
`module.hasAttribute('use_va_arg')` в `backend/llvm/codegen.py` осталась: атрибут никто
не ставит, объявления `llvm.va_*` не выходят и раньше.

Сделано: C-имена анонимных типов. Были `Module.anon_recs`, `anon_vars`,
`anon_count` и `TypeVariant.c_anon_id`; имя считала семантика, она же
вычищала его, когда тип получал имя. Теперь в HLIR нейтральный список
`Module.anon_types` (анонимные записи и варианты модуля по порядку) и
`Module.symbol_prefix`, а имя строит C-бэкенд (`anon_names` в `c11.py`)
по месту типа в списке:

```c
struct shape__anonymous_struct_1 shape_origin(shape_Id id);  // в .h и у импортирующего
```

Ищет по `(вид, uid)`: копии типа сохраняют `uid`. Номера стали плотными
(тип, получивший имя, номер больше не занимает); `rec_uid`/`var_uid`
начинаются с 1, чтобы запись с `uid` по умолчанию 0 не совпала с
анонимной.

Сделано: имена бэкендов в `Id`.  Поля `Id.c`, `Id.llvm`, `Id.cm`
удалены: в них лежали встроенные имена C (`uint%d_t`, `__int128`,
`_Float16`, `__fixed32`, `size_t`, а у обобщенных Integer/String — в
`c_alias`), у прочих — копия `str`; семантика задавала LLVM-имя
локального типа, а LLVM-бэкенд дописывал в него суффикс.  Теперь имя
строит бэкенд: `c_builtin_name`/`c_name` в `c11.py` (по виду и ширине),
`llvm_name` в `backend/llvm/codegen.py` (локальные типы — в его словаре).  В `Id`
остались имена из исходника (`c_alias`, `llvm_alias`, `common` от
`@alias`/`@extern`) и признак `is_builtin` (`builtin_id()`): встроенный
тип нельзя узнать по имени без префикса —

```modest
func f () -> Unit {
	type Size = {w: Int32}  // свой тип, не size_t (builtin_name_allowed)
}
```

Совпадение с прежними полями проверено на всех тестах; вывод не
изменился.

Хелперы, которые зовут только бэкенды (`is_array_widening`,
`vla_literal_type`, `is_compared_bytewise`), — сделано (2026-12-14):
функциями в `backend/common.py`.  `is_zero_bits` и `is_negated_zero`
вернулись методами `Value` (2026-12-21): это свойства самого значения.
Состояние — в контексты бэкендов, еще не сделано.

Сделано: `StmtDefConst.needs_symbol`.  Это не решение бэкенда, а правило
языка: `@section`, `@alignment`, `@used` делают глобальную константу
символом модуля в обоих бэкендах (`docs/lang/def/const.md`), и семантика
по нему же требует конкретного типа.  Теперь решает семантика
(`def_const.const_requires_symbol`, вызов в `toplevel` — когда атрибуты все на
месте), а в IR лежит готовый факт `StmtDefConst.required_symbol`.


## 4. Состояние резолвера и семантики в `Module`

Сделано (2026-12-14) целиком; `Module` теперь — только IR.

Шаг 1: состояние резолвера — `ast`, `entities`,
`entity_table`, `resolving`, `outlines_done` и `StmtDef.entity` — ушло
из HLIR в `SemModule` (`semantic/module.py`).  Бэкенды его не получают:
текущий модуль — `state.csem`, а его IR — `state.csem.hlir`: прежний
`state.cmodule` убран, чтобы два поля нельзя было рассинхронизировать.  Связь определения с его `Entity` —
словарь `SemModule.entity_by_def` (`id(StmtDef)` → `Entity`); раньше
`entity_of` сверял `entity.module`, теперь чужой модуль просто не
найдет определения в своем словаре.

Шаг 2: таблица символов — `symtab` и обертки над ней
(`public_value_get`, `public_type_get`, `private_value_get`,
`private_type_get`, `get_import`) — тоже в `SemModule`; неиспользуемые
`type_add` и `value_add` удалены.  Семантика доходит до чужого модуля
через IR (`StmtImport.module`, `included_modules`), а до его таблицы —
через `sem_of(m)` (`state.sem_modules`: `hlir.Module` → `SemModule`,
встроенный модуль тоже там):

```python
imp.module.public_type_get(n)  ->  sem_of(imp.module).public_type_get(n)
```

Счетчики `usecnt` (2026-12-14) тоже ушли из HLIR: это рабочее состояние
прохода, а не результат.  Использованные параметры —
`state.used_params`, импорты — `SemModule.used_imports` (оба — множества
`id()` узлов).  В узле остался только итог, который читает `--metrics`:
`StmtImport.is_used`, его ставит `process_module`.  Мертвые `usecnt` у
`ValueVar`/`ValueFunc` и `ValueConst.used_in_global` удалены.


## 5. Печать: HLIR зависит от бэкенда

Сделано (2026-12-14): HLIR больше не печатает.  Печать типов и значений
как исходника Modest вынесена из `backend/modest.py` в `src/printer.py`;
`Type.to_str()` заменен на `str_type(t)` оттуда, `Type.print()` и
`Value.print()` (отладочный дамп, теперь `printer.value_dump`) удалены,
как и отладочный параметр `debug` у `Type.eq`.


## 6. Конфигурация цели — глобальное состояние в `types.py`

Сделано (2026-12-14): `pointer_width`, `typeSys*`, `typeNil`,
`typeFreePointer` и `init()` — в `src/hlir/target.py`; читаются как
`target.typeSysInt`, `TypePointer` берет ширину оттуда же.  Ширина
указателя по-прежнему глобал, а не параметр.  Затем `typeSys*` ушли в
`semantic/systypes.py` (`systypes.Int`, ...): в HLIR остались `pointer_width`, `typeNil`,
`typeFreePointer` — их уберет вынос раскладки (п. 8).  Было:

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

Удален (2026-12-14): `is_composite_type`, `is_composite_type2`,
`is_numeric_type`, `deep_copy`, `HLIR_TYPE_SIGNEDNESS_*`, старая версия
`TypeFunc.get_dir_deps` и ветка словарей AST в
`get_index_of_item_with_id`.

Удалена и проверка `rec dep!` / `is_incompleted` в `def_type_common`
вместе с `type_deps`.  До нее нельзя дойти: пока тип определяется, он
incompleted, а поле, элемент массива и результат функции такого типа
отвергаются при построении (`error_incompleted_type`), цикл — с
цепочкой от резолвера:

```modest
type A = record {
	x: [2]A  // 'A' depends on itself: A -> A
}
```

На всем наборе тестов ветки не срабатывали ни разу (тест
`tests/lang/def/type/reject_cycle.modest`).


## 8. Раскладка в байтах — свойство цели, а не IR

Ширина в битах — язык (`Int32` — 32 бита), а `size`, `align` и
`Field.offset` — ABI цели.  HLIR считает их в конструкторах (`Type`,
`TypeArray`, `TypeRecord` через `calc_record_size_align`), поэтому
`TypePointer` нужна ширина указателя прямо при создании, а `typeNil` и
`typeFreePointer` нельзя создать при импорте `defs.py`:

```python
TypePointer(to=typeUnit)   # при импорте: int(None), ширины еще нет
```

Совсем без размеров компилятор не обойдется: `sizeof`/`alignof`/
`offsetof` сворачиваются в константы в семантике, и c11 печатает уже
число — раскладка обязана совпадать с C-компилятором цели.

Куда: модуль раскладки вне HLIR (слой 3, рядом с `ct`) —
`layout.size_of(t)`, `align_of(t)`, `offset_of(field)`, по запросу и с
кэшем; ширину указателя получает в `init`.  В HLIR остается атрибут
`@layout` (решение программиста), числа уходят.  По шагам:

1. ~~`layout.*`, пока читающие поля узлов; перевести на них ~40 вызовов.~~
   Сделано (2026-12-14).
2. ~~Перенести вычисление в `layout`, убрать поля из `Type`/`Field` и
   `pointer_width` из HLIR; `typeNil`, `typeFreePointer` — в `defs.py`,
   `hlir/target.py` удалить.~~  Сделано (2026-12-14): считается по
   запросу, без кэша (на наборе тестов не медленнее).
   Затем ширина указателя вернулась в HLIR: ширина в битах - его дело,
   а `layout` - правила выравнивания и добивки (ABI).  Ее дает
   `hlir_init(pointer_width)` при старте, `TypePointer.width` читает ее
   при обращении, поэтому `typeNil` и `Ptr` создаются при импорте.
   Семантике снова хватает `t.width` (`Word32(p)`, свертка).
   Заодно ушла протухшая раскладка: `_resolve` в `cons/array.py` копирует
   тип литерала и меняет ему `of`, а `align` оставался от `Integer`:
   `var a: []Int32 = [1, 2]` давал `alignof(a) == 1` (тест
   `tests/lang/value/sizeof/alignof_open_array.modest`).

`Type.update()` и `change_type_layout` больше не трогают раскладку:
ее нет в узлах.  У
`TypeVariant` ширина теперь 0: прежняя ширина указателя была выбором
представления, а сам вариант пока под вопросом.


## Порядок работ

От механического к рискованному:

1. ~~Мертвый код (п. 7).~~ Сделано.
2. ~~`TextInfo`/`TokenInfo` в свой модуль (п. 1).~~ Сделано.
3. ~~Деление `types.py` на файлы — без изменения поведения, только
   перенос; `hlir/__init__.py` реэкспортирует все, как сейчас.~~ Сделано.
4. ~~Печать типов в HLIR (п. 5) — убирает зависимость от бэкенда.~~ Сделано.
5. ~~Бэкендовые хелперы в `backend/common.py` (п. 3, вторая часть).~~ Сделано.
6. ~~Конфигурация цели (п. 6).~~ Сделано.
7. Правила языка в семантику (п. 2) — много мест вызова.
8. ~~Бэкендовое состояние из узлов и `Module` (п. 3) и состояние
   резолвера (п. 4).~~ Сделано.
9. ~~Раскладка в байтах из HLIR (п. 8).~~ Сделано.

Каждый шаг проверяется полным прогоном `./tests/run.py`; шаги 1–6 не
должны менять вывод ни одного бэкенда.
