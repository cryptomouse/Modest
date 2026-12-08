# Разделение LLVM-бэкенда на два слоя

План перехода `src/backend/llvm.py` на дерево IR (`src/backend/llshape.py`),
по образцу C-бэкенда и `cshape`. Сейчас бэкенд печатает текст за один
проход; дерево позволит печатать функцию целиком, нумеровать регистры при
рендере и класть `alloca` в entry-блок.

## Правило перехода

Шаги 1–4 **не меняют вывод**: `.ll` всех LLVM-тестов совпадает с эталоном
побайтово. Еще не переведенный текст попадает в дерево как `LRaw`:

```
lo("br label %.temps")  ->  LRaw("\n\tbr label %.temps")
```

Эталон снимается до начала шага (рабочее дерево чистое) и сверяется после:

```sh
./tests/run.py -b llvm            # .ll остаются в tests/**/out/llvm/
find tests -path '*/out/llvm/*' -name '*.ll'   # их и сравнивать (diff -r)
```

Плюс `examples/*/src/main.modest`, собранные `-mbackend=llvm` старым
(из worktree, см. MODEST_DIR) и новым компилятором.

## Шаги

0. ✅ Эталон: 299 `.ll` тестов, вывод детерминирован.
1. ✅ Скелет `llshape`: `LRaw`, `LBlock`, `LFunction`.
2. ✅ Вывод функции копится в `fctx['ir']`: `out()` дописывает `LRaw` в
   текущий блок, `llvm_label()` открывает `LBlock`, `print_function()`
   печатает дерево. Так устроены `print_def_func` и `print_eq_helper`.
3. ✅ Помощники → узлы. Все инструкции в телах функций — узлы
   (`LBr`, `LCondBr`, `LLoad`, `LStore`, `LAlloca`, `LGEP`, `LBin`, `LCast`,
   `LSelect`, `LExtractValue`, `LInsertValue`, `LVaArg`, `LFNeg`, `LPhi`,
   `LCall`, `LAsm`, `LRet`), комментарии — `LComment`. `ll_reg_operation`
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
   - 4b. `str_type(HLIR)` → `ltype(HLIR) -> LType` (`str_type` = его render,
     пока есть текстовые потребители); `LOp` → операнды-узлы (`LReg`,
     `LGlobal`, `LInt`, ..., константные агрегаты и выражения).
   - 4c. Пустые строки модуля: вместо `LRaw('\n')` — разделители, которые
     ставит `LModule.render()` (осознанное изменение эталона, проверка
     `diff -B`).
5. Вывод меняется, каждый пункт — отдельно, проверка по тестам:
   - нумерация регистров при рендере (уходят `reg_get()`, хак
     `entry_label`, резерв `%0` под sret);
   - `alloca` в entry-блок, без блоков `.temps` / `.start`;
   - `ptr` вместо typed pointers (`i8*`, `T*`).

## Узлы (цель)

- типы: `LTypeInt(w)`, `LTypeFloat`, `LTypeVoid`, `LTypePtr(to)`,
  `LTypeNamed`, `LTypeArray(n, of)`, `LTypeStruct(fields, packed)`,
  `LTypeFunc(ret, params, variadic)`;
- операнды (у каждого `type`): `LReg`, `LGlobal`, `LInt`, `LFloat`, `LZero`,
  `LUndef`, `LConstArray`, `LConstStruct`, `LConstString`, константные
  выражения `LConstCast`, `LConstGEP`;
- инструкции: `Alloca`, `Load`, `Store`, `GEP`, `Bin`, `Cmp`, `Cast`,
  `Select`, `ExtractValue`, `InsertValue`, `Call`, `Asm`, `VaArg`, `Br`,
  `CondBr`, `Ret`, `LComment`;
- структура: `LBlock`, `LFunction`, `FuncDecl`, `Global`, `TypeDef`, `Module`.

`is_adr` у значений — понятие понижения, а не IR: в `llshape` его нет.
Узел добавляется, когда его требует переводимый помощник, а не заранее.
