# Разделение LLVM-бэкенда на два слоя

План перехода `src/backend/llvm/codegen.py` на дерево IR (`src/backend/llvm/llshape.py`),
по образцу C-бэкенда и `cshape`. Сейчас бэкенд печатает текст за один
проход; дерево позволит печатать функцию целиком, нумеровать регистры при
рендере и класть `alloca` в entry-блок.

## Правило перехода

Шаги 1–4 **не меняют вывод**: `.ll` всех LLVM-тестов совпадает с эталоном
побайтово. Еще не переведенный текст попадает в дерево как `LRaw`:

```
lo("br label %.temps")  ->  LRaw("\n\tbr label %.temps")
```

Эталон снимается до начала шага (рабочее дерево чистое) и сверяется после.
Перед прогоном старые `.ll` удаляются: иначе упавший компилятор оставит
прежний файл, и сравнение ложно пройдет:

```sh
find tests -path '*/out/llvm/*' -name '*.ll' -delete
./tests/run.py -b llvm            # .ll остаются в tests/**/out/llvm/
find tests -path '*/out/llvm/*' -name '*.ll'   # их и сравнивать (diff -r)
```

Плюс `examples/*/src/main.modest`, собранные `-mbackend=llvm` старым
(из worktree, см. MODEST_DIR) и новым компилятором.

## Шаги

0. ✅ Эталон: 268 `.ll` тестов, вывод детерминирован.
1. ✅ Скелет `llshape`: `LRaw`, `LBlock`, `LFunction`.
2. ✅ Вывод функции копится в `fctx['ir']`: `out()` дописывает `LRaw` в
   текущий блок, `llvm_label()` открывает `LBlock`, `print_function()`
   печатает дерево. Так устроены `print_def_func` и `print_eq_helper`.
3. ✅ Помощники → узлы. Все инструкции в телах функций — узлы
   (`LInstrBr`, `LInstrCondBr`, `LInstrLoad`, `LInstrStore`,
   `LInstrAlloca`, `LInstrGEP`, `LInstrBin`, `LInstrCast`, `LInstrSelect`,
   `LInstrExtractValue`, `LInstrInsertValue`, `LInstrVaArg`, `LInstrFNeg`,
   `LInstrPhi`, `LInstrCall`, `LInstrAsm`, `LInstrRet`), комментарии —
   `LComment`. `ll_reg_operation`
   удален. Операнды пока текстом: `lop(ll_value) -> LOp(type, value)`
   снимает его старым кодом печати через `capture()`.
   Регистры пока именуются сразу (`reg_get()`), как раньше.
   `LRaw` в функции остался только в заголовке `define ... {` (уйдет в
   шаге 4 вместе с сигнатурами) и в заглушках `<??>` / `<stmt ...>`.
   Попутно (осознанное изменение эталона, отдельно от остального):
   `br i1 %c , label` → `br i1 %c, label`, без пробела в конце
   `call i8* @llvm.stacksave()`.
4. Уровень модуля и типы.
   - ✅ 4a. Модуль — дерево `LModule`, печатается целиком в конце `run()`.
     Узлы `LDeclare`, `LTypeDef`, `LGlobal` (var, const, строки,
     `@llvm.used`), `LComment`; у `LFunction` поля `linkage`, `signature`,
     `attrs`. Тела типов, сигнатуры и инициализаторы пока текстом.
     `LRaw` остался только для пустых строк между частями модуля и для
     готовых хелперов (`memeq_impl`, `fixed_helpers_impl`, `memfill_impl`) —
     они законченный текст и останутся `LRaw`.
   - ✅ 4b. Типы и операнды — узлы. `ltype(HLIR) -> LType` (`str_type` —
     его render, для немногих текстовых потребителей), `lval(ll_value) ->
     LValue`, `lop(ll_value) -> LOp(LType, LValue)`; сигнатуры — `LSignature`.
     `llvm_print_*`, `print_type`, `capture()`, `lo()` удалены. Ради
     побайтового совпадения узлы помнят оформление, выбранное при
     построении: `LTypeStruct.multiline` (запись на уровне модуля — поле на
     строку), `sep` (у union `, `, у записи `,`), `LValueArray.level`
     (отступ агрегата), `LTypeDef.tail` (`;` / `;\n` после тела).
   - ✅ 4c. Оформление (осознанное изменение эталона, только пробельные
     символы и `;` после тел типов — проверено сравнением без пробелов):
     запись в одну строку `{%A, %B}`, по полю на строку — только тело в
     `LTypeDef`; `;` после тел типов убран; пролог — блок типов, пустая
     строка, все `declare`, пустая строка; файл без пустой первой строки и
     кончается одним `\n`. Пустые строки модуля — узел `LBlank`. Флаги
     `multiline`/`sep`/`tail` удалены; `LValueArray.level` остался — это
     место агрегата (модуль или функция), а не причуда.
5. Вывод меняется, каждый пункт — отдельно, проверка по тестам:
   - ✅ нумерация регистров при рендере. Безымянный регистр — `LValueReg()`,
     номер дает `LFunction.number()`: безымянные параметры (sret), блоки
     без метки (entry и блок после терминатора), результаты инструкций.
     Инструкция после `ret`/`br` сама открывает безымянный блок
     (`LFunction.add`), он печатается с меткой `N:`. Ушли `reg_get()`,
     `free_reg`, хак `entry_label`, резерв `%0` под sret, `reg_get()` после
     `ret`/`again`/`break`. Вывод: те же номера, плюс метки `N:` (проверено:
     без них — побайтово прежний);
   - ✅ `alloca` фиксированного размера — в начало entry-блока
     (`place_temps`), без блоков `.temps` / `.start`; комментарий-хвост
     в начале entry остается у заголовка. Проверено: вывод отличается от
     прежнего ровно этим переносом;
   - ✅ `ptr` вместо typed pointers (`i8*`, `T*`): `LTypePtr` печатается
     `ptr` (тип объекта хранится в `to`), шаблоны `memeq_impl`/
     `memfill_impl` переведены так же. Проверено: вывод отличается от
     прежнего ровно заменой `T*` -> `ptr`. Затем убраны пустые
     `bitcast ptr -> ptr` (`llvm_cast`, `const_cast`, строки, `@llvm.used`,
     параметры eq-хелперов): ~5000 инструкций; проверено сравнением с
     перенумерацией. В тестах `EXPECT-CODE(llvm)` переписаны на `ptr`.
     `memeq_impl` переписан на именованные регистры, без `bitcast` и
     мертвых `br` после `ret`; псевдонимы указателей (`%RowPtr = type
     ptr`) тоже считаются указателями.

Разделение закончено: LLVM-бэкенд строит дерево `llshape` и печатает его
одним `render()`.

## Узлы

Все — в `src/backend/llvm/llshape.py`.

- типы (`LType`): `LTypeInt(width)`, `LTypeFloat(kind)`, `LTypeVoid`,
  `LTypeOpaque`, `LTypePtr(to)` (печатается `ptr`, `to` — для понижения),
  `LTypeNamed`, `LTypeArray(size, of)`, `LTypeStruct(fields, packed)`,
  `LTypeFunc(ret, params, variadic)`, `LTypeBad` (заглушка ошибки);
- операнд: `LOp(type, value)`;
- значения (`LValue`): `LValueReg` (без имени — номер при рендере),
  `LValueSym` (`@name`), `LValueInt`, `LValueFloat`, `LValueNull`,
  `LValueZero`, `LValueUndef`, `LValueBad`, `LValueArray`, `LValueStruct`,
  константные выражения `LValueInlineCast`, `LValueInlineGEP`. Строки —
  `LValueArray` из `i8`, отдельного узла нет;
- инструкции (`LInstr`; результат — `res`, `None` если его нет):
  `LInstrAlloca`, `LInstrLoad`, `LInstrStore`, `LInstrGEP`, `LInstrBin` (и `icmp`/`fcmp`),
  `LInstrCast`, `LInstrSelect`, `LInstrExtractValue`, `LInstrInsertValue`,
  `LInstrVaArg`, `LInstrFNeg`, `LInstrPhi`, `LInstrCall`, `LInstrAsm`,
  `LInstrBr`, `LInstrCondBr`, `LInstrRet`, `LComment`;
- структура: `LBlock`, `LFunction` (+ `LSignature`), `LDeclare`, `LGlobal`,
  `LTypeDef`, `LBlank`, `LModule`;
- `LRaw` — готовый текст: хелперы `memeq_impl`, `fixed_helpers_impl`,
  `memfill_impl` и заглушки ошибок `<??>` / `<stmt ...>`.

`is_adr` у значений — понятие понижения, а не IR: в `llshape` его нет.
Узел добавляется, когда его требует переводимый помощник, а не заранее.
