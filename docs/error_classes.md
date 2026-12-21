<!-- {% raw %} -->
# Классы ошибок компилятора

Разбор сообщений из [raw_errors.md](raw_errors.md) (231 вызов `error/fatal/warning/note/info`) по смысловым классам. Несколько сообщений попадают в два класса (например, `module '%s' not found` — и «неизвестное имя», и «импорт»), такие продублированы.

## Сводка

| # | Класс | Сколько | Основной источник |
|---|---|---|---|
| 1 | Драйвер, окружение, конфигурация | 8 | main.py, backend, semantic/builtin.py |
| 2 | Лексические ошибки | 10 | lexer.py, parser.py |
| 3 | Синтаксис: ожидался / неожиданный токен | 23 | parser.py |
| 4 | Синтаксис: стиль и соглашения | 6 | parser.py |
| 5 | Неизвестное имя | 14 | semantic/expr.py, typeexpr.py |
| 6 | Повторное определение | 9 | semantic/define.py, statement.py |
| 7 | Доступ и видимость | 6 | semantic/define.py |
| 8 | Несоответствие типов операндов / присваивания | 6 | semantic/ops.py, cons/cons.py |
| 9 | Ожидалась другая категория типа | 24 | semantic/expr.py, ops.py |
| 10 | Тип запрещён в этой позиции | 18 | semantic/typeexpr.py, expr.py, define.py |
| 11 | Неполные типы и рекурсивные зависимости | 4 | semantic/resolver.py |
| 12 | Конструирование значения | 15 | semantic/cons/*.py, backend/c11.py |
| 13 | Переполнение и арифметика констант | 15 | semantic/ops.py, cons/*.py |
| 14 | Индексы, срезы, границы | 10 | semantic/expr.py |
| 15 | Требуется значение времени компиляции | 11 | semantic/expr.py, ops.py, define.py |
| 16 | Изменяемость, lvalue, инициализация | 7 | semantic/statement.py |
| 17 | Вызов функции: аргументы | 6 | semantic/call.py |
| 18 | Управление потоком: return, break, again | 4 | semantic/statement.py |
| 19 | Импорт и модули | 9 | semantic/toplevel.py |
| 20 | Предупреждения о качестве кода | 5 | semantic/util.py, toplevel.py |
| 21 | Аннотации, прагмы и extern-объявления | 18 | semantic/attributes.py, define.py, annotations.py |
| 22 | Внутренние ошибки / не реализовано | 11 | backend/llvm/codegen.py, backend/c11.py |

## Наблюдения

**Отладочные / временные тексты, видимые пользователю.** `undefined type2`, `expected immediate value2`, `type error2`, `annotation '%s' not defined` (`do_eval_string??`, `rec dep!` и `is_incompleted` уже удалены). Цифра в конце — явно метка «второй экземпляр», её надо убрать и дать нормальный текст.

**Нет имени виновника.** `undefined type`, `undefined type2`, `unsuitable type`, `unknown value`, `expected mutable value`, `type redefinition`, `using of an incompleted type` — не говорят, *какой* тип/значение. Рядом `undefined value '%s'` и `undefined field '%s'` имя дают — стоит выровнять.

**Разнобой в формулировках одного и того же:**
- неполный тип: `cannot construct value of incompleted type`, `using of an incompleted type`, `use of incomplete value`;
- переполнение: `integer overflow`, `word overflow`, `float overflow`, `fixed point overflow`, `fixed point (%d.%d) overflow`;
- конструирование: `cannot implicitly construct`, `cannot construct '%s' from '%s' value`, `cannot implicitly cons to common type`, `attempt to construct`;
- ожидание категории: `expected value with array type` vs `expected array type`, `expected value with signed type` vs `expected integral value`;
- кавычки вокруг имён: то `'%s'`, то `` `%s` ``, то без кавычек (`module %s not found` рядом с `module '%s' not found`).

**Уровни сообщений.**
- Пояснения к ошибке идут через `info` (`previous definition was here`, `` `%s` holds at most %s ``, `attempt to construct ...`, `give the literal a type first ...`), хотя для этого есть `note` — используется он ровно один раз (`to match this '{'`).
- `extra argument with generic type` — `warning`, непонятно, почему не ошибка.
- Внутренние ошибки (класс 22) оформлены как обычные `error` — пользователь не отличит свою ошибку от бага компилятора. Стоит завести отдельный уровень вроде `internal error:`.

**Хвостовой `\n` в тексте.** Остался один: `annotation '%s' not defined\n` — `str_common_message` и так добавляет перевод строки, получается пустая строка.

**Опечатки и грамматика.** `sizeof(...) are forbidden`, `using of an incompleted type` и `non local VLA are forbidden` (рядом уже правильное `VLA in %s is forbidden`).

**Дубли одного сообщения в соседних строках** (возможно, одно из мест мёртвое или стоит различить по тексту): `slice index out of bounds` (semantic/expr.py:395/398), `word overflow` (cons/word.py:59/62), `unsuitable value type` для левого/правого операнда (semantic/ops.py:162/166 — текст не говорит, какой операнд).

**Ошибки без позиции (`ti`)** — помимо драйверных, проверка настроек `backend.modest` (backend/modest.py:68) — выдаётся без указания места в исходнике.

## Классы подробно

### 1. Драйвер, окружение, конфигурация

Нет входных файлов, путей, бэкенда, неверная настройка. Все — `fatal`, без позиции в исходнике.

| Где | Ур. | Сообщение |
|---|---|---|
| [main.py:51](../src/main.py#L51) | fatal | `"no input files"` |
| [main.py:62](../src/main.py#L62) | fatal | `"required path to library"` |
| [main.py:104](../src/main.py#L104) | fatal | `"file \"%s\" not found" % src_name` |
| [main.py:120](../src/main.py#L120) | fatal | `"backend not specified (cfg: backend.default)"` |
| [backend/c11.py:3875](../src/backend/c11.py#L3875) | fatal | `"runtime header not found: %s" % src` |
| [backend/modest.py:68](../src/backend/modest.py#L68) | fatal | `"backend.modest.%s: expected 'same-line' or 'next-line', got '%s'" % (name, v)` |
| [semantic/builtin.py:183](../src/semantic/builtin.py#L183) | fatal | `"config: unknown %s = \"%s\" (expected one of %s)" % (cfg_key, cfg_value, known)` |
| [settings.py:69](../src/settings.py#L69) | fatal | `"config: setting \"%s\" is not set" % path` |

### 2. Лексические ошибки

Литералы, комментарии, идентификаторы, escape-последовательности. Escape-ы проверяются в парсере, но по сути это лексика.

| Где | Ур. | Сообщение |
|---|---|---|
| [lexer.py:217](../src/lexer.py#L217) | error | `"identifier '%s' contains non-ASCII characters" % s` |
| [lexer.py:272](../src/lexer.py#L272) | error | `"hexadecimal literal cannot have a fractional part"` |
| [lexer.py:274](../src/lexer.py#L274) | error | `"number literal has more than one '.'"` |
| [lexer.py:276](../src/lexer.py#L276) | error | `"expected digit after '.' in number literal"` |
| [lexer.py:354](../src/lexer.py#L354) | error | `"unexpected EOF in a string literal"` |
| [lexer.py:440](../src/lexer.py#L440) | error | `"unexpected EOF in a block comment"` |
| [parser.py:1510](../src/parser.py#L1510) | error | `"expected exactly 2 hex digits after \\x"` |
| [parser.py:1519](../src/parser.py#L1519) | error | `"expected '{' after \\u"` |
| [parser.py:1528](../src/parser.py#L1528) | error | `"expected \\u{H...H} with 1-6 hex digits"` |
| [parser.py:1537](../src/parser.py#L1537) | error | `"\\u{%s} is outside the Unicode range (max 10FFFF)" % cod` |

### 3. Синтаксис: ожидался токен / неожиданный токен

Самый однородный класс; заметная часть — «unexpected end of file» для незакрытых скобок.

| Где | Ур. | Сообщение |
|---|---|---|
| [parser.py:332](../src/parser.py#L332) | error | `"expected '%s' token" % token` |
| [parser.py:388](../src/parser.py#L388) | error | `"expected separator"` |
| [parser.py:434](../src/parser.py#L434) | error | `"expected '}' (unexpected end of file)"` |
| [parser.py:620](../src/parser.py#L620) | error | `"expected ')' (unexpected end of file)"` |
| [parser.py:1360](../src/parser.py#L1360) | error | `"expected ']' (unexpected end of file)"` |
| [parser.py:1414](../src/parser.py#L1414) | error | `"expected '}' (unexpected end of file)"` |
| [parser.py:2078](../src/parser.py#L2078) | error | `"expected '}' (unexpected end of file)"` |
| [parser.py:2079](../src/parser.py#L2079) | note | `"to match this '{'"` |
| [parser.py:1214](../src/parser.py#L1214) | error | `"expected ')' token"` |
| [parser.py:1254](../src/parser.py#L1254) | error | `"expected ')' token"` |
| [parser.py:2238](../src/parser.py#L2238) | error | `"expected ':' token"` |
| [parser.py:651](../src/parser.py#L651) | error | `"expected -> return type"` |
| [parser.py:677](../src/parser.py#L677) | error | `"expected type expr"` |
| [parser.py:1233](../src/parser.py#L1233) | error | `"expected identifier"` |
| [parser.py:850](../src/parser.py#L850) | error | `"required parentheses"` |
| [parser.py:938](../src/parser.py#L938) | error | `"required parentheses"` |
| [parser.py:1843](../src/parser.py#L1843) | error | `"unexpected token '%s'" % tokstr` |
| [parser.py:2592](../src/parser.py#L2592) | error | `"unexpected token '%s'" % self.ctok()` |
| [parser.py:299](../src/parser.py#L299) | error | `"expected newline or ';'"` |
| [parser.py:632](../src/parser.py#L632) | error | `` "unexpected annotation in parameter list (an annotation goes before the type: `x: @%s T`)" % x['kind'] `` |
| [parser.py:634](../src/parser.py#L634) | error | `"unexpected token '%s' in parameter list" % self.ctok()` |
| [parser.py:2382](../src/parser.py#L2382) | error | `"expected type expr"` |
| [parser.py:2281](../src/parser.py#L2281) | error | `"invalid field definition: expected 'name: Type', got type '%s'" % self.ctok()` |

### 4. Синтаксис: стиль и соглашения

Регистр первой буквы идентификатора, пропущенный `:`, недопустимый модификатор доступа.

| Где | Ур. | Сообщение |
|---|---|---|
| [parser.py:363](../src/parser.py#L363) | error | `"value identifier must start with a small letter; '%s' names a type" % s` |
| [parser.py:372](../src/parser.py#L372) | error | `"type identifier must start with a capital letter; '%s' names a value" % s` |
| [parser.py:2240](../src/parser.py#L2240) | warning | `"function signature should be preceded by ':' — write 'func %s: (...) -> ...'" % id['str']` |
| [parser.py:2300](../src/parser.py#L2300) | warning | `"missing ':' before type"` |
| [parser.py:2614](../src/parser.py#L2614) | error | `"%s cannot have any access level modifier" % x['kind']` |
| [parser.py:1101](../src/parser.py#L1101) | error | `"value construction split across lines: the value must start on the line of its type"` |

### 5. Неизвестное имя (undefined / unknown / not found)

Имя типа, значения, поля, модуля, аннотации, прагмы не найдено.

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic/typeexpr.py:103](../src/semantic/typeexpr.py#L103) | error | `"undefined type"` |
| [semantic/typeexpr.py:92](../src/semantic/typeexpr.py#L92) | error | `"undefined type2"` |
| [semantic/typeexpr.py:82](../src/semantic/typeexpr.py#L82) | error | `"unknown namespace"` |
| [semantic/typeexpr.py:76](../src/semantic/typeexpr.py#L76) | error | `"module '%s' not found" % left_id_str` |
| [semantic/toplevel.py:46](../src/semantic/toplevel.py#L46) | error | `"module %s not found" % impline` |
| [semantic/expr.py:509](../src/semantic/expr.py#L509) | error | `"undefined value '%s'" % id_str` |
| [semantic/expr.py:431](../src/semantic/expr.py#L431) | error | `"unknown value"` |
| [semantic/expr.py:460](../src/semantic/expr.py#L460) | error | `"undefined field '%s'" % field_id['str']` |
| [semantic/expr.py:743](../src/semantic/expr.py#L743) | error | `"undefined field '%s'" % field_id.str` |
| [semantic/call.py:91](../src/semantic/call.py#L91) | error | `"unknown argument '%s'" % a['key']['str']` |
| [semantic/call.py:126](../src/semantic/call.py#L126) | error | `"unspecified parameter '%s'" % p_id_str` |
| [semantic/annotations.py:189](../src/semantic/annotations.py#L189) | error | `"annotation '%s' not defined\n" % a['kind']` |
| [semantic/toplevel.py:171](../src/semantic/toplevel.py#L171) | error | `"unknown pragma '%s'" % id` |
| [semantic/expr.py:935](../src/semantic/expr.py#L935) | error | `"unknown value kind '%s'" % k` |

### 6. Повторное определение

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic/define.py:427](../src/semantic/define.py#L427) | error | `"redefinition of '%s'" % x['id']['str']` |
| [semantic/define.py:459](../src/semantic/define.py#L459) | error | `"redefinition of '%s'" % x['id']['str']` |
| [semantic/define.py:500](../src/semantic/define.py#L500) | error | `"redefinition of '%s'" % x['id']['str']` |
| [semantic/statement.py:14](../src/semantic/statement.py#L14) | error | `"redefinition of '%s'" % x['id']['str']` |
| [semantic/statement.py:39](../src/semantic/statement.py#L39) | error | `"redefinition of '%s'" % x['id']['str']` |
| [semantic/define.py:501](../src/semantic/define.py#L501) | info | `"previous definition was here"` |
| [semantic/define.py:123](../src/semantic/define.py#L123) | error | `"type redefinition"` |
| [semantic/typeexpr.py:228](../src/semantic/typeexpr.py#L228) | error | `"redefinition of '%s' field" % field_id_str` |
| [semantic/define.py:27](../src/semantic/define.py#L27) | error | `` "redefinition of builtin type `%s`" % id_str `` |

### 7. Доступ и видимость (private/public)

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic/expr.py:471](../src/semantic/expr.py#L471) | error | `"access to private field of record"` |
| [semantic/define.py:347](../src/semantic/define.py#L347) | error | `"public variables are forbidden"` |
| [semantic/typeexpr.py:70](../src/semantic/typeexpr.py#L70) | error | `"via import is forbidden"` |
| [semantic/define.py:199](../src/semantic/define.py#L199) | error | `` "access to private %s `%s.%s`" % (kind, ns, name) `` |
| [semantic/define.py:201](../src/semantic/define.py#L201) | error | `` "%s `%s.%s` is not exported: `%s` includes it without `public`" % (kind, ns, name, ns) `` |
| [semantic/define.py:208](../src/semantic/define.py#L208) | error | `` "public %s `%s` exposes private type `%s`" % (kind, name, str_type(pt)) `` |

### 8. Несоответствие типов операндов / присваивания

Два значения разных типов там, где нужен один.

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic/ops.py:146](../src/semantic/ops.py#L146) | error | `"different types '%s' & '%s' in operation" % (str_type(l.type), str_type(r.type))` |
| [semantic/ops.py:170](../src/semantic/ops.py#L170) | error | `"cannot implicitly cons to common type '%s' & '%s'" % (str_type(l.type), str_type(r.type))` |
| [semantic/ops.py:131](../src/semantic/ops.py#L131) | error | `"cannot concat arrays"` |
| [semantic/define.py:188](../src/semantic/define.py#L188) | error | `"type mismatch %s & %s" % (str_type(var_type), str_type(init_value.type))` |
| [semantic/cons/cons.py:150](../src/semantic/cons/cons.py#L150) | error | `"type error2"` |
| [semantic/statement.py:218](../src/semantic/statement.py#L218) | error | `"cannot assign '%s' to '%s'" % (str_type(v.type), str_type(l.type))` |

### 9. Ожидалась другая категория типа

Значение есть, но его тип не той «породы»: нужен указатель, массив, запись, функция, целое, Bool, Word, строка и т.п.

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic/ops.py:162](../src/semantic/ops.py#L162) | error | `"unsuitable value type '%s' for '%s' operation" % (str_type(l.type), op)` |
| [semantic/ops.py:166](../src/semantic/ops.py#L166) | error | `"unsuitable value type '%s' for '%s' operation" % (str_type(r.type), op)` |
| [semantic/ops.py:285](../src/semantic/ops.py#L285) | error | `"unsuitable value type '%s' for '%s' operation" % (str_type(v.type), op)` |
| [semantic/ops.py:57](../src/semantic/ops.py#L57) | error | `"expected word value"` |
| [semantic/ops.py:29](../src/semantic/ops.py#L29) | error | `"expected natural or non-negative integer value"` |
| [semantic/ops.py:342](../src/semantic/ops.py#L342) | error | `"expected value with signed type"` |
| [semantic/ops.py:386](../src/semantic/ops.py#L386) | error | `"expected value with signed type"` |
| [semantic/expr.py:215](../src/semantic/expr.py#L215) | error | `"expected integral value"` |
| [semantic/expr.py:225](../src/semantic/expr.py#L225) | error | `"expected value with Bool type"` |
| [semantic/expr.py:107](../src/semantic/expr.py#L107) | error | `"expected pointer value"` |
| [semantic/expr.py:123](../src/semantic/expr.py#L123) | error | `"cannot dereference the pointer"` |
| [semantic/expr.py:139](../src/semantic/expr.py#L139) | error | `"expected value with array type"` |
| [semantic/expr.py:156](../src/semantic/expr.py#L156) | error | `"expected array type"` |
| [semantic/call.py:40](../src/semantic/call.py#L40) | error | `"expected function or pointer to function"` |
| [semantic/expr.py:283](../src/semantic/expr.py#L283) | error | `"expected array, pointer to array, or string"` |
| [semantic/expr.py:359](../src/semantic/expr.py#L359) | error | `"expected array or pointer to array"` |
| [semantic/expr.py:453](../src/semantic/expr.py#L453) | error | `"expected record or pointer to record"` |
| [semantic/expr.py:817](../src/semantic/expr.py#L817) | error | `"expected string value"` |
| [semantic/define.py:641](../src/semantic/define.py#L641) | error | `"expected a function type"` |
| [semantic/expr.py:91](../src/semantic/expr.py#L91) | error | `"operation new requires value with aggregate type"` |
| [semantic/cons/array.py:27](../src/semantic/cons/array.py#L27) | error | `"value with unsuitable type"` |
| [semantic/statement.py:204](../src/semantic/statement.py#L204) | error | `"unsuitable value type '%s' for '%s' operation" % (str_type(l.type), op)` |
| [semantic/expr.py:738](../src/semantic/expr.py#L738) | error | `"expected record type"` |
| [semantic/ops.py:59](../src/semantic/ops.py#L59) | info | `` "a decimal number is not a bit pattern: write it in hex (`0x1`) or construct a word (`Word32 n`)" `` |

### 10. Тип запрещён в этой позиции

Тип допустим вообще, но не как поле / параметр / результат / константа / переменная / аргумент sizeof.

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic/define.py:294](../src/semantic/define.py#L294) | error | `"unsuitable type"` |
| [semantic/define.py:356](../src/semantic/define.py#L356) | error | `"unsuitable type"` |
| [semantic/typeexpr.py:21](../src/semantic/typeexpr.py#L21) | error | `"unsuitable type"` |
| [semantic/typeexpr.py:276](../src/semantic/typeexpr.py#L276) | error | `"forbidden param type"` |
| [semantic/typeexpr.py:290](../src/semantic/typeexpr.py#L290) | error | `"forbidden retval type"` |
| [semantic/typeexpr.py:172](../src/semantic/typeexpr.py#L172) | error | `"non local VLA are forbidden"` |
| [semantic/expr.py:685](../src/semantic/expr.py#L685) | error | `"sizeof(<#type_function#>) are forbidden"` |
| [semantic/expr.py:699](../src/semantic/expr.py#L699) | error | `"sizeof(<#value_function#>) are forbidden"` |
| [semantic/typeexpr.py:122](../src/semantic/typeexpr.py#L122) | error | `"unsupported layout"` |
| [semantic/define.py:373](../src/semantic/define.py#L373) | error | `"variable of unsized array type requires an initializer"` |
| [semantic/typeexpr.py:156](../src/semantic/typeexpr.py#L156) | error | `"array of an extern type, use a pointer"` |
| [semantic/typeexpr.py:256](../src/semantic/typeexpr.py#L256) | error | `"VLA in %s is forbidden" % where` |
| [semantic/expr.py:120](../src/semantic/expr.py#L120) | error | `"cannot dereference a pointer to an extern type"` |
| [semantic/expr.py:687](../src/semantic/expr.py#L687) | error | `"sizeof of an extern type: its size is unknown"` |
| [semantic/expr.py:701](../src/semantic/expr.py#L701) | error | `"sizeof of an extern type: its size is unknown"` |
| [semantic/expr.py:713](../src/semantic/expr.py#L713) | error | `"alignof of an extern type: its alignment is unknown"` |
| [semantic/define.py:133](../src/semantic/define.py#L133) | error | `"value of extern type '%s', use a pointer" % str_type(t)` |
| [semantic/define.py:369](../src/semantic/define.py#L369) | error | `"extern variable of array of unsized arrays type"` |

### 11. Неполные типы и рекурсивные зависимости

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic/resolver.py:223](../src/semantic/resolver.py#L223) | error | `"using of an incompleted type"` |
| [semantic/expr.py:528](../src/semantic/expr.py#L528) | error | `"use of incomplete value"` |
| [semantic/cons/cons.py:72](../src/semantic/cons/cons.py#L72) | error | `"cannot construct value of incompleted type"` |
| [semantic/resolver.py:281](../src/semantic/resolver.py#L281) | error | `"'%s' depends on itself: %s" % (item.name, " -> ".join(cycle_chain(item)))` |

### 12. Конструирование значения (value cons)

Нельзя построить значение типа T из значения типа U — явно или неявно.

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic/cons/cons.py:158](../src/semantic/cons/cons.py#L158) | error | `` "cannot implicitly construct `%s` from `%s`" % (str_type(t), str_type(v.type)) `` |
| [semantic/cons/cons.py:184](../src/semantic/cons/cons.py#L184) | error | `"cannot construct '%s' from '%s' value" % (str_type(t), str_type(from_type))` |
| [semantic/cons/char.py:42](../src/semantic/cons/char.py#L42) | error | `"cannot construct %s value from String with length != 1" % str_type(t)` |
| [semantic/cons/char.py:49](../src/semantic/cons/char.py#L49) | error | `"cannot construct %s value from String" % str_type(t)` |
| [semantic/cons/cons.py:202](../src/semantic/cons/cons.py#L202) | error | `"cannot select default type for value with generic type"` |
| [semantic/cons/int.py:42](../src/semantic/cons/int.py#L42) | info | `` "attempt to construct `%s` from `%s`" % (str_type(t), str_type(v.type)) `` |
| [semantic/cons/int.py:125](../src/semantic/cons/int.py#L125) | info | `` "attempt to construct `%s` from `%s`" % (str_type(t), str_type(v.type)) `` |
| [semantic/cons/cons.py:75](../src/semantic/cons/cons.py#L75) | info | `str(to)` |
| [semantic/cons/cons.py:180](../src/semantic/cons/cons.py#L180) | info | `"explicit cons from the same type"` |
| [semantic/cons/int.py:45](../src/semantic/cons/int.py#L45) | error | `` "cannot construct `%s` from %s" % (str_type(t), what) `` |
| [semantic/cons/nat.py:80](../src/semantic/cons/nat.py#L80) | info | `` "attempt to construct `%s` from `%s`" % (str_type(t), str_type(v.type)) `` |
| [backend/c11.py:867](../src/backend/c11.py#L867) | error | `"FixedX -> FloatX requires floating point (-fnofp)"` |
| [backend/c11.py:1582](../src/backend/c11.py#L1582) | error | `"FloatX -> FixedX at runtime requires floating point (-fnofp)"` |
| [semantic/cons/cons.py:140](../src/semantic/cons/cons.py#L140) | info | `` "a decimal number is not bits: write it in hex (`0x0`) or construct the word (`%s n`)" % str_type(to) `` |
| [semantic/cons/integer.py:43](../src/semantic/cons/integer.py#L43) | error | `` "cannot construct `%s` from %s" % (name, what) `` |

### 13. Переполнение и арифметика констант

Значение не влезает в целевой тип при вычислении на этапе компиляции; деление на ноль.

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic/ops.py:223](../src/semantic/ops.py#L223) | error | `"fixed point overflow" if t.is_fixed() else "integer overflow"` |
| [semantic/cons/int.py:41](../src/semantic/cons/int.py#L41) | error | `"integer overflow"` |
| [semantic/cons/int.py:124](../src/semantic/cons/int.py#L124) | error | `"integer overflow"` |
| [semantic/cons/word.py:59](../src/semantic/cons/word.py#L59) | error | `"word overflow"` |
| [semantic/cons/word.py:62](../src/semantic/cons/word.py#L62) | error | `"word overflow"` |
| [semantic/cons/fixed.py:45](../src/semantic/cons/fixed.py#L45) | error | `"fixed point (%d.%d) overflow" % (t.width - t.fraction, t.fraction)` |
| [semantic/ops.py:217](../src/semantic/ops.py#L217) | error | `"float overflow"` |
| [semantic/cons/float.py:57](../src/semantic/cons/float.py#L57) | error | `"float overflow"` |
| [semantic/ops.py:218](../src/semantic/ops.py#L218) | info | `` "`%s` holds at most %s" % (str_type(t), str_fractional(float_max(t.width), 64)) `` |
| [semantic/cons/float.py:58](../src/semantic/cons/float.py#L58) | info | `` "`%s` holds at most %s" % (str_type(t), str_fractional(float_max(t.width), 64)) `` |
| [semantic/ops.py:187](../src/semantic/ops.py#L187) | error | `"division by zero"` |
| [semantic/cons/nat.py:76](../src/semantic/cons/nat.py#L76) | error | `"integer overflow"` |
| [semantic/ops.py:279](../src/semantic/ops.py#L279) | error | `str(e)` |
| [semantic/cons/nat.py:77](../src/semantic/cons/nat.py#L77) | info | `` "attempt to construct `%s` from negative `%s`" % (str_type(t), str_type(v.type)) `` |
| [semantic/cons/nat.py:79](../src/semantic/cons/nat.py#L79) | error | `"integer overflow"` |

### 14. Индексы, срезы, границы

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic/expr.py:254](../src/semantic/expr.py#L254) | error | `"array index must be non-negative"` |
| [semantic/expr.py:266](../src/semantic/expr.py#L266) | error | `"string index out of bounds"` |
| [semantic/expr.py:300](../src/semantic/expr.py#L300) | error | `"array index out of bounds"` |
| [semantic/expr.py:379](../src/semantic/expr.py#L379) | error | `"slice index must be non-negative"` |
| [semantic/expr.py:384](../src/semantic/expr.py#L384) | error | `"empty slice"` |
| [semantic/expr.py:387](../src/semantic/expr.py#L387) | error | `"wrong slice direction"` |
| [semantic/expr.py:395](../src/semantic/expr.py#L395) | error | `"slice index out of bounds"` |
| [semantic/expr.py:398](../src/semantic/expr.py#L398) | error | `"slice index out of bounds"` |
| [semantic/expr.py:289](../src/semantic/expr.py#L289) | error | `"cannot index an array of unsized array"` |
| [semantic/expr.py:366](../src/semantic/expr.py#L366) | error | `"cannot slice array of an unsized array"` |

### 15. Требуется значение времени компиляции

Операция возможна только с immediate-значением (литерал/константа).

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic/ops.py:35](../src/semantic/ops.py#L35) | error | `"a literal can only be shifted by a compile-time count"` |
| [semantic/ops.py:36](../src/semantic/ops.py#L36) | info | `` "give the literal a type first, e.g. `Word32 0x01 << n`" `` |
| [semantic/expr.py:259](../src/semantic/expr.py#L259) | error | `"cannot index string in runtime"` |
| [semantic/expr.py:293](../src/semantic/expr.py#L293) | error | `"cannot index array with generic type in runtime"` |
| [semantic/expr.py:804](../src/semantic/expr.py#L804) | error | `"expected immediate value2"` |
| [semantic/define.py:438](../src/semantic/define.py#L438) | error | `"expected immediate value"` |
| [semantic/toplevel.py:165](../src/semantic/toplevel.py#L165) | error | `"expected string literal"` |
| [semantic/call.py:240](../src/semantic/call.py#L240) | info | `"in compile-time call of '%s'" % fn.id.str` |
| [semantic/define.py:473](../src/semantic/define.py#L473) | error | `"a global initializer must be a compile-time expression"` |
| [semantic/cons/integer.py:37](../src/semantic/cons/integer.py#L37) | error | `` "cannot construct `%s` from run-time value" % name `` |
| [semantic/cons/integer.py:38](../src/semantic/cons/integer.py#L38) | info | `"only a compile-time constant can become generic"` |

### 16. Изменяемость, lvalue, инициализация

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic/statement.py:160](../src/semantic/statement.py#L160) | error | `"expected lvalue"` |
| [semantic/statement.py:164](../src/semantic/statement.py#L164) | error | `"expected mutable value"` |
| [semantic/statement.py:195](../src/semantic/statement.py#L195) | error | `"expected mutable value"` |
| [semantic/expr.py:62](../src/semantic/expr.py#L62) | error | `"expected mutable value or function"` |
| [semantic/expr.py:876](../src/semantic/expr.py#L876) | error | `"attempt to use an uninitialized value"` |
| [semantic/statement.py:191](../src/semantic/statement.py#L191) | error | `"expected lvalue"` |
| [semantic/statement.py:199](../src/semantic/statement.py#L199) | error | `"attempt to use an uninitialized value"` |

### 17. Вызов функции: аргументы и параметры

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic/call.py:50](../src/semantic/call.py#L50) | error | `"too many arguments"` |
| [semantic/call.py:133](../src/semantic/call.py#L133) | error | `"not enough arguments"` |
| [semantic/call.py:111](../src/semantic/call.py#L111) | error | `"positional argument follows keyword argument"` |
| [semantic/call.py:91](../src/semantic/call.py#L91) | error | `"unknown argument '%s'" % a['key']['str']` |
| [semantic/call.py:126](../src/semantic/call.py#L126) | error | `"unspecified parameter '%s'" % p_id_str` |
| [semantic/call.py:155](../src/semantic/call.py#L155) | warning | `"extra argument with generic type"` |

### 18. Управление потоком: return, break, again

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic/statement.py:102](../src/semantic/statement.py#L102) | error | `"expected return value"` |
| [semantic/define.py:608](../src/semantic/define.py#L608) | warning | `"expected return operator at end"` |
| [semantic/statement.py:140](../src/semantic/statement.py#L140) | error | `` "`again` outside of a loop" `` |
| [semantic/statement.py:147](../src/semantic/statement.py#L147) | error | `` "`break` outside of a loop" `` |

### 19. Импорт и модули

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic/typeexpr.py:70](../src/semantic/typeexpr.py#L70) | error | `"via import is forbidden"` |
| [semantic/typeexpr.py:76](../src/semantic/typeexpr.py#L76) | error | `"module '%s' not found" % left_id_str` |
| [semantic/toplevel.py:46](../src/semantic/toplevel.py#L46) | error | `"module %s not found" % impline` |
| [semantic/toplevel.py:61](../src/semantic/toplevel.py#L61) | error | `"recursive import detected"` |
| [semantic/toplevel.py:67](../src/semantic/toplevel.py#L67) | fatal | `"recursive import detected '%s'" % abspath` |
| [semantic/toplevel.py:84](../src/semantic/toplevel.py#L84) | fatal | `"cannot import module"` |
| [semantic/toplevel.py:307](../src/semantic/toplevel.py#L307) | warning | `"unused import"` |
| [semantic/toplevel.py:250](../src/semantic/toplevel.py#L250) | error | `"bad module name \"%s\": expected identifiers separated by '/'" % name` |
| [semantic/toplevel.py:256](../src/semantic/toplevel.py#L256) | error | `"module name \"%s\" does not match the file name: expected it to end in \"%s\"" % (name, state.csem.hlir.id)` |

### 20. Предупреждения о качестве кода

Не ошибки: устаревшее, неиспользуемое.

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic/toplevel.py:307](../src/semantic/toplevel.py#L307) | warning | `"unused import"` |
| [semantic/define.py:657](../src/semantic/define.py#L657) | warning | `"parameter '%s' is not used" % p.id.str` |
| [semantic/util.py:86](../src/semantic/util.py#L86) | warning | `"using a deprecated %s: %s" % (what, msg)` |
| [semantic/util.py:88](../src/semantic/util.py#L88) | warning | `"using a deprecated %s" % what` |
| [backend/c11.py:2696](../src/backend/c11.py#L2696) | warning | `"@alignment(%d) is below the natural alignment %d of the type; C ignores it, the variable stays aligned to %d" % (n, natural, natural)` |

### 21. Аннотации, прагмы и extern-объявления

Аннотация не к месту, с неверными аргументами или в недопустимом сочетании; `extern`-объявления и `pragma unsafe`.

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic/annotations.py:183](../src/semantic/annotations.py#L183) | error | `"@%s is not allowed on a %s" % (kind, for_what)` |
| [semantic/toplevel.py:161](../src/semantic/toplevel.py#L161) | warning | `"'pragma unsafe' is deprecated: 'unsafe(...)' no longer needs it"` |
| [semantic/statement.py:110](../src/semantic/statement.py#L110) | error | `"type declaration is allowed only at the top level, with @extern"` |
| [semantic/define.py:140](../src/semantic/define.py#L140) | error | `"type declaration without @extern, expected '='"` |
| [semantic/define.py:149](../src/semantic/define.py#L149) | error | `"@extern on a type takes a typedef name, like \"FILE\""` |
| [semantic/define.py:364](../src/semantic/define.py#L364) | error | `"initializer in extern variable definition"` |
| [semantic/attributes.py:59](../src/semantic/attributes.py#L59) | error | `"@extern and @alias cannot be used together"` |
| [semantic/annotations.py:37](../src/semantic/annotations.py#L37) | error | `msg` |
| [semantic/attributes.py:138](../src/semantic/attributes.py#L138) | error | `"unknown backend in @%s, expected \"c11\" or \"llvm\"" % args.kind` |
| [semantic/attributes.py:115](../src/semantic/attributes.py#L115) | error | `"duplicate @%s without a backend" % a.kind` |
| [semantic/attributes.py:117](../src/semantic/attributes.py#L117) | error | `"duplicate @%s for backend '%s'" % (a.kind, backend)` |
| [semantic/attributes.py:71](../src/semantic/attributes.py#L71) | error | `"@alias on a declaration, use @extern for a symbol defined elsewhere"` |
| [semantic/attributes.py:85](../src/semantic/attributes.py#L85) | error | `"@extern on a definition, use @alias to rename a symbol defined here"` |
| [semantic/attributes.py:94](../src/semantic/attributes.py#L94) | error | `"bare @extern together with a named one"` |
| [semantic/toplevel.py:165](../src/semantic/toplevel.py#L165) | error | `"expected string literal"` |
| [parser.py:2605](../src/parser.py#L2605) | error | `"%s must come before the first definition" % x['kind']` |
| [semantic/define.py:447](../src/semantic/define.py#L447) | error | `` "@%s needs a constant of a concrete type, like `const k: Int32 = 4`" % a['kind'] `` |
| [semantic/annotations.py:162](../src/semantic/annotations.py#L162) | error | `"duplicate @%s" % kind` |

### 22. Внутренние ошибки компилятора / не реализовано

Пользователь не должен их видеть; по сути это assert-ы.

| Где | Ур. | Сообщение |
|---|---|---|
| [backend/c11.py:950](../src/backend/c11.py#L950) | error | `"str_value_literal not implemented for %s" % str(t)` |
| [backend/c11.py:2267](../src/backend/c11.py#L2267) | error | `"value undef in C backend"` |
| [backend/c11.py:2270](../src/backend/c11.py#L2270) | error | `"value bad in C backend"` |
| [backend/c11.py:3991](../src/backend/c11.py#L3991) | error | `"attempt to load non aggregate"` |
| [backend/llvm/codegen.py:412](../src/backend/llvm/codegen.py#L412) | error | `"undefined value in llvm backend"` |
| [backend/llvm/codegen.py:520](../src/backend/llvm/codegen.py#L520) | info | `"<llvm::unknown_value_kind '%s'>" % k` |
| [backend/llvm/codegen.py:2557](../src/backend/llvm/codegen.py#L2557) | error | `"do_eval_literal: unknown literal"` |
| [backend/llvm/codegen.py:2725](../src/backend/llvm/codegen.py#L2725) | error | `"llvm do_eval cannot eval (%s) value" % 'k'` |
| [semantic/cons/cons.py:75](../src/semantic/cons/cons.py#L75) | info | `str(to)` |
| [backend/llvm/codegen.py:2482](../src/backend/llvm/codegen.py#L2482) | error | `"LLVM backend: a global union initialised through a field " "other than its most aligned one is not supported yet"` |
| [printer.py:734](../src/printer.py#L734) | info | `msg` |


<!-- {% endraw %} -->
