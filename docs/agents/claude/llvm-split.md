# Разделение LLVM-бэкенда на два слоя

План перехода `src/backend/llvm/codegen.py` на дерево IR (`src/backend/llvm/llshape.py`),
по образцу C-бэкенда и `cshape`. Сейчас бэкенд печатает текст за один
проход; дерево позволит печатать функцию целиком, нумеровать регистры при
рендере и класть `alloca` в entry-блок.

## Правило перехода

Шаги 1–4 **не меняют вывод**: `.ll` всех LLVM-тестов совпадает с эталоном
побайтово. Еще не переведенный текст попадает в дерево как `LLRaw`:

```
lo("br label %.temps")  ->  LLRaw("\n\tbr label %.temps")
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
1. ✅ Скелет `llshape`: `LLRaw`, `LLBlock`, `LLFunction`.
2. ✅ Вывод функции копится в `fctx['ir']`: `out()` дописывает `LLRaw` в
   текущий блок, `llvm_label()` открывает `LLBlock`, `print_function()`
   печатает дерево. Так устроены `print_def_func` и `print_eq_helper`.
3. ✅ Помощники → узлы. Все инструкции в телах функций — узлы
   (`LLInstrBr`, `LLInstrCondBr`, `LLInstrLoad`, `LLInstrStore`,
   `LLInstrAlloca`, `LLInstrGEP`, `LLInstrBin`, `LLInstrCast`, `LLInstrSelect`,
   `LLInstrExtractValue`, `LLInstrInsertValue`, `LLInstrVaArg`, `LLInstrFNeg`,
   `LLInstrPhi`, `LLInstrCall`, `LLInstrAsm`, `LLInstrRet`), комментарии —
   `LLComment`. `ll_reg_operation`
   удален. Операнды пока текстом: `ll_op(LLVMValue) -> LLOp(type, value)`
   снимает его старым кодом печати через `capture()`.
   Регистры пока именуются сразу (`reg_get()`), как раньше.
   `LLRaw` в функции остался только в заголовке `define ... {` (уйдет в
   шаге 4 вместе с сигнатурами) и в заглушках `<??>` / `<stmt ...>`.
   Попутно (осознанное изменение эталона, отдельно от остального):
   `br i1 %c , label` → `br i1 %c, label`, без пробела в конце
   `call i8* @llvm.stacksave()`.
4. Уровень модуля и типы.
   - ✅ 4a. Модуль — дерево `LLModule`, печатается целиком в конце `run()`.
     Узлы `LLDeclare`, `LLTypeDef`, `LLGlobal` (var, const, строки,
     `@llvm.used`), `LLComment`; у `LLFunction` поля `linkage`, `signature`,
     `attrs`. Тела типов, сигнатуры и инициализаторы пока текстом.
     `LLRaw` остался только для пустых строк между частями модуля и для
     готовых хелперов (`memeq_impl`, `fixed_helpers_impl`, `memfill_impl`) —
     они законченный текст и останутся `LLRaw`.
   - ✅ 4b. Типы и операнды — узлы. `ll_type(HLIR) -> LLType` (`str_type` —
     его render, для немногих текстовых потребителей), `ll_value(LLVMValue) ->
     LLValue`, `ll_op(LLVMValue) -> LLOp(LLType, LLValue)`; сигнатуры — `LLSignature`.
     `llvm_print_*`, `print_type`, `capture()`, `lo()` удалены. Ради
     побайтового совпадения узлы помнят оформление, выбранное при
     построении: `LLTypeStruct.multiline` (запись на уровне модуля — поле на
     строку), `sep` (у union `, `, у записи `,`), `LLValueArray.level`
     (отступ агрегата), `LLTypeDef.tail` (`;` / `;\n` после тела).
   - ✅ 4c. Оформление (осознанное изменение эталона, только пробельные
     символы и `;` после тел типов — проверено сравнением без пробелов):
     запись в одну строку `{%A, %B}`, по полю на строку — только тело в
     `LLTypeDef`; `;` после тел типов убран; пролог — блок типов, пустая
     строка, все `declare`, пустая строка; файл без пустой первой строки и
     кончается одним `\n`. Пустые строки модуля — узел `LLBlank`. Флаги
     `multiline`/`sep`/`tail` удалены; `LLValueArray.level` остался — это
     место агрегата (модуль или функция), а не причуда.
5. Вывод меняется, каждый пункт — отдельно, проверка по тестам:
   - ✅ нумерация регистров при рендере. Безымянный регистр — `LLValueReg()`,
     номер дает `LLFunction.number()`: безымянные параметры (sret), блоки
     без метки (entry и блок после терминатора), результаты инструкций.
     Инструкция после `ret`/`br` сама открывает безымянный блок
     (`LLFunction.add`), он печатается с меткой `N:`. Ушли `reg_get()`,
     `free_reg`, хак `entry_label`, резерв `%0` под sret, `reg_get()` после
     `ret`/`again`/`break`. Вывод: те же номера, плюс метки `N:` (проверено:
     без них — побайтово прежний);
   - ✅ `alloca` фиксированного размера — в начало entry-блока
     (`place_temps`), без блоков `.temps` / `.start`; комментарий-хвост
     в начале entry остается у заголовка. Проверено: вывод отличается от
     прежнего ровно этим переносом;
   - ✅ `ptr` вместо typed pointers (`i8*`, `T*`): `LLTypePtr` печатается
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

## Префиксы

Префикс сразу говорит, к какому слою относится имя:

| Префикс | Слой | Примеры |
|---|---|---|
| `LL*` | узел дерева в `llshape.py` | `LLType`, `LLValue`, `LLOp`, `LLInstrLoad` |
| `ll_*` | перевод в узел llshape (сам ничего не добавляет) | `ll_type(Type) -> LLType`, `ll_value`, `ll_op` |
| `LLVMValue` | значение codegen: HLIR-тип, `kind`, `is_adr` | `LLVMValue.num(typeInt32, 0)` |
| `llvm_*` | добавляет инструкции в текущую функцию | `llvm_load`, `llvm_store`, `llvm_cast`, `llvm_convert` |
| `do_eval_*` | HLIR `Value` -> `LLVMValue` | `do_eval_index`, `do_reval` |

`l`/`ll` без подчеркивания не используется: `lval`, `lt` читаются как
lvalue и левый операнд.

## Узлы

Все — в `src/backend/llvm/llshape.py`.

- типы (`LLType`): `LLTypeInt(width)`, `LLTypeFloat(kind)`, `LLTypeVoid`,
  `LLTypeOpaque`, `LLTypePtr(to)` (печатается `ptr`, `to` — для понижения),
  `LLTypeNamed`, `LLTypeArray(size, of)`, `LLTypeStruct(fields, packed)`,
  `LLTypeFunc(ret, params, variadic)`, `LLTypeBad` (заглушка ошибки);
- операнд: `LLOp(type, value)`;
- значения (`LLValue`): `LLValueReg` (без имени — номер при рендере),
  `LLValueSym` (`@name`), `LLValueInt`, `LLValueFloat`, `LLValueNull`,
  `LLValueZero`, `LLValueUndef`, `LLValueBad`, `LLValueArray`, `LLValueStruct`,
  константные выражения `LLValueInlineCast`, `LLValueInlineGEP`. Строки —
  `LLValueArray` из `i8`, отдельного узла нет;
- инструкции (`LLInstr`; результат — `res`, `None` если его нет):
  `LLInstrAlloca`, `LLInstrLoad`, `LLInstrStore`, `LLInstrGEP`, `LLInstrBin` (и `icmp`/`fcmp`),
  `LLInstrCast`, `LLInstrSelect`, `LLInstrExtractValue`, `LLInstrInsertValue`,
  `LLInstrVaArg`, `LLInstrFNeg`, `LLInstrPhi`, `LLInstrCall`, `LLInstrAsm`,
  `LLInstrBr`, `LLInstrCondBr`, `LLInstrRet`, `LLComment`;
- структура: `LLBlock`, `LLFunction` (+ `LLSignature`), `LLDeclare`, `LLGlobal`,
  `LLTypeDef`, `LLBlank`, `LLModule`;
- `LLRaw` — готовый текст: хелперы `memeq_impl`, `fixed_helpers_impl`,
  `memfill_impl` и заглушки ошибок `<??>` / `<stmt ...>`.

`is_adr` у значений — понятие понижения, а не IR: в `llshape` его нет.
Узел добавляется, когда его требует переводимый помощник, а не заранее.
