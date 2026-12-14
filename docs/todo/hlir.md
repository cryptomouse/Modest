# HLIR: что лежит не на своем месте

Ревизия пакета `src/hlir/` (2026-12-13). Сделано (2026-12-14):

- свертка `sizeof`/`lengthof`/`alignof`/`offsetof` — из конструкторов
  узлов в `semantic/expr.py`;
- сравнение констант `Value.eq` — в `semantic/ops.py` (`value_eq`);
- таблицы операций (`INT_OPS`, ...), поле `Type.ops` и `Type.supports` —
  в `semantic/ops.py` (`type_ops`, `type_supports`, по виду типа);
- вывод общего типа `Type.select_common_type` — в
  `semantic/common_type.py`; `backend/c11.py` больше не выводит его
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

- **`ValueRef.__init__`** ставит глобалу `COMPILETIME` и `asset = 1`, а
  `do_value_ref` потом переписывает stage на `LINKTIME`/`RUNTIME`. Проверки
  расходятся: конструктор смотрит на сам `value.is_global()`, `expr` - на
  корень пути, так что у `&table[1]` stage `LINKTIME`, а `asset` нет.
- **`Type.update()`**: подмена `__dict__` и `__class__` на месте, так
  что все, кто уже держит тип-заглушку, видят определение. Решение, когда
  подменять, уже в `semantic/define.py` (три вызова); в HLIR только
  механика. Пока оставлен как есть: сделан наспех, ждет переосмысления
  целиком, а не переноса.


## 3. Состояние и решения бэкендов

Поля, которые заводит и читает конкретный бэкенд:

- `Module.strings` — для LLVM;
- `Module.helpers` — для обоих;
- `TypeRecord.is_open_record`, `is_open_access` (комментарий: «идет через
  typedef в C backend»);
- `TypeArray.frozen_volume` (комментарий: «заполняет backend»).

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

Имена C и LLVM в `defs.py`: `uint%d_t`, `__int128`, `_Float16`,
`__fixed32` и комментарии про ppc64le, wasm и msp430. Это знания C-бэкенда;
он может сам выводить имя из вида и ширины. Сами поля `Id.c`, `Id.llvm`,
`Id.cm` — задокументированное соглашение, вопрос не к ним, а к тому, кто
их заполняет.

Хелперы, которые зовут только бэкенды (`is_array_widening`,
`vla_literal_type`, `is_compared_bytewise`, `is_negated_zero`,
`is_zero`), — сделано (2026-12-14): функциями в `backend/common.py`.
Состояние — в контексты бэкендов, еще не сделано.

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
`semantic/state.py`: в HLIR остались `pointer_width`, `typeNil`,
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
8. Бэкендовое состояние из узлов и `Module` (п. 3, первая часть) и
   состояние резолвера (п. 4) — меняют устройство бэкендов и резолвера.
9. ~~Раскладка в байтах из HLIR (п. 8).~~ Сделано.

Каждый шаг проверяется полным прогоном `./tests/run.py`; шаги 1–6 не
должны менять вывод ни одного бэкенда.
