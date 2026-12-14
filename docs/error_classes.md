<!-- {% raw %} -->
# Классы ошибок компилятора

Разбор сообщений из [raw_errors.md](raw_errors.md) (233 вызова `error/fatal/warning/note/info`) по смысловым классам. Несколько сообщений попадают в два класса (например, `module '%s' not found` — и «неизвестное имя», и «импорт»), такие продублированы.

## Сводка

| # | Класс | Сколько | Основной источник |
|---|---|---|---|
| 1 | Драйвер, окружение, конфигурация | 7 | main.py, semantic.py, backend |
| 2 | Лексические ошибки | 10 | lexer.py, parser.py |
| 3 | Синтаксис: ожидался / неожиданный токен | 23 | parser.py |
| 4 | Синтаксис: стиль и соглашения | 6 | parser.py |
| 5 | Неизвестное имя | 16 | semantic.py |
| 6 | Повторное определение | 9 | semantic.py |
| 7 | Доступ и видимость | 7 | semantic.py |
| 8 | Несоответствие типов операндов / присваивания | 6 | semantic.py, cons.py |
| 9 | Ожидалась другая категория типа | 23 | semantic.py |
| 10 | Тип запрещён в этой позиции | 17 | semantic.py |
| 11 | Неполные типы и рекурсивные зависимости | 7 | semantic.py |
| 12 | Конструирование значения | 13 | value/*.py, backend/c11.py |
| 13 | Переполнение и арифметика констант | 13 | semantic.py, value/*.py |
| 14 | Индексы, срезы, границы | 10 | semantic.py |
| 15 | Требуется значение времени компиляции | 8 | semantic.py |
| 16 | Изменяемость, lvalue, инициализация | 7 | semantic.py |
| 17 | Вызов функции: аргументы | 6 | semantic.py |
| 18 | Управление потоком: return, break, again | 4 | semantic.py |
| 19 | Импорт и модули | 9 | semantic.py |
| 20 | Предупреждения о качестве кода | 5 | semantic.py, backend/c11.py |
| 21 | Аннотации, прагмы и extern-объявления | 20 | semantic.py |
| 22 | Внутренние ошибки / не реализовано | 13 | backend, semantic.py |

## Наблюдения

**Отладочные / временные тексты, видимые пользователю.** `undefined type2`, `expected immediate value2`, `type error2`, `annotation '%s' not defined`, `do_eval_string??` (`rec dep!` и `is_incompleted` удалены вместе с мертвой проверкой). Цифра в конце — явно метка «второй экземпляр», её надо убрать и дать нормальный текст.

**Нет имени виновника.** `undefined type`, `undefined type2`, `unsuitable type`, `unknown value`, `expected mutable value`, `type redefinition`, `using of an incompleted type` — не говорят, *какой* тип/значение. Рядом `undefined value '%s'` и `undefined field '%s'` имя дают — стоит выровнять.

**Разнобой в формулировках одного и того же:**
- неполный тип: `incompleted type` (×4), `incomplete value`, `is_incompleted`;
- переполнение: `integer overflow`, `word overflow`, `float overflow`, `fixed point overflow`, `fixed point (%d.%d) overflow`;
- конструирование: `cannot implicitly construct`, `cannot construct '%s' from '%s' value`, `cannot implicitly cons to common type`, `attempt to construct`;
- ожидание категории: `expected value with array type` vs `expected array type`, `expected value with signed type` vs `expected integral value`;
- кавычки вокруг имён: то `'%s'`, то `` `%s` ``, то без кавычек (`module %s not found` рядом с `module '%s' not found`).

**Уровни сообщений.**
- Пояснения к ошибке идут через `info` (`previous definition was here`, `` `%s` holds at most %s ``, `attempt to construct ...`, `give the literal a type first ...`), хотя для этого есть `note` — используется он ровно один раз (`to match this '{'`).
- `extra argument with generic type` — `warning`, непонятно, почему не ошибка.
- Внутренние ошибки (класс 22) оформлены как обычные `error` — пользователь не отличит свою ошибку от бага компилятора. Стоит завести отдельный уровень вроде `internal error:`.

**Хвостовой `\n` в тексте.** `no input files\n`, `annotation '%s' not defined\n` (×3), `cannot implicitly construct ...\n` — `str_common_message` и так добавляет перевод строки, получается пустая строка.

**Опечатки и грамматика.** `unised import`, `has not attribute`, `sizeof(...) are forbidden`, `using of an incompleted type` и `non local VLA are forbidden` (рядом уже правильное `VLA in %s is forbidden`).

**Дубли одного сообщения в соседних строках** (возможно, одно из мест мёртвое или стоит различить по тексту): `slice index out of bounds` (semantic.py:1953/1956), `word overflow` (word.py:60/63), `unsuitable value type` для левого/правого операнда (semantic.py:1006/1010 — текст не говорит, какой операнд).

**Ошибки без позиции (`ti`)** — помимо драйверных, `fatal("Object %s has not attribute %s")` в semantic.py:3944/3954 и проверка `backend.modest` — выдаются без указания места в исходнике.

## Классы подробно

### 1. Драйвер, окружение, конфигурация

Нет входных файлов, путей, бэкенда, неверная настройка. Все — `fatal`, без позиции в исходнике.

| Где | Ур. | Сообщение |
|---|---|---|
| [main.py:51](../src/main.py#L51) | fatal | `"no input files\n"` |
| [main.py:62](../src/main.py#L62) | fatal | `"required path to library"` |
| [main.py:104](../src/main.py#L104) | fatal | `"file \"%s\" not found" % src_name` |
| [main.py:120](../src/main.py#L120) | fatal | `"backend not specified (cfg: backend.default)"` |
| [backend/c11.py:3338](../src/backend/c11.py#L3338) | fatal | `"runtime header not found: %s" % src` |
| [backend/modest.py:83](../src/backend/modest.py#L83) | fatal | `"backend.modest.%s: expected 'same-line' or 'next-line', got '%s'" % (name, v)` |
| [semantic.py:405](../src/semantic.py#L405) | fatal | `"config: unknown %s = \"%s\" (expected one of %s)" % (cfg_key, cfg_value, known)` |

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
| [parser.py:1511](../src/parser.py#L1511) | error | `"expected exactly 2 hex digits after \\x"` |
| [parser.py:1520](../src/parser.py#L1520) | error | `"expected '{' after \\u"` |
| [parser.py:1529](../src/parser.py#L1529) | error | `"expected \\u{H...H} with 1-6 hex digits"` |
| [parser.py:1538](../src/parser.py#L1538) | error | `"\\u{%s} is outside the Unicode range (max 10FFFF)" % cod` |

### 3. Синтаксис: ожидался токен / неожиданный токен

Самый однородный класс; заметная часть — «unexpected end of file» для незакрытых скобок.

| Где | Ур. | Сообщение |
|---|---|---|
| [parser.py:332](../src/parser.py#L332) | error | `"expected '%s' token" % token` |
| [parser.py:388](../src/parser.py#L388) | error | `"expected separator"` |
| [parser.py:434](../src/parser.py#L434) | error | `"expected '}' (unexpected end of file)"` |
| [parser.py:620](../src/parser.py#L620) | error | `"expected ')' (unexpected end of file)"` |
| [parser.py:1361](../src/parser.py#L1361) | error | `"expected ']' (unexpected end of file)"` |
| [parser.py:1415](../src/parser.py#L1415) | error | `"expected '}' (unexpected end of file)"` |
| [parser.py:2079](../src/parser.py#L2079) | error | `"expected '}' (unexpected end of file)"` |
| [parser.py:2080](../src/parser.py#L2080) | note | `"to match this '{'"` |
| [parser.py:1215](../src/parser.py#L1215) | error | `"expected ')' token"` |
| [parser.py:1255](../src/parser.py#L1255) | error | `"expected ')' token"` |
| [parser.py:2239](../src/parser.py#L2239) | error | `"expected ':' token"` |
| [parser.py:651](../src/parser.py#L651) | error | `"expected -> return type"` |
| [parser.py:677](../src/parser.py#L677) | error | `"expected type expr"` |
| [parser.py:1234](../src/parser.py#L1234) | error | `"expected identifier"` |
| [parser.py:850](../src/parser.py#L850) | error | `"required parentheses"` |
| [parser.py:938](../src/parser.py#L938) | error | `"required parentheses"` |
| [parser.py:1844](../src/parser.py#L1844) | error | `"unexpected token '%s'" % tokstr` |
| [parser.py:2592](../src/parser.py#L2592) | error | `"unexpected token '%s'" % self.ctok()` |
| [parser.py:299](../src/parser.py#L299) | error | `"expected newline or ';'"` |
| [parser.py:632](../src/parser.py#L632) | error | `` "unexpected annotation in parameter list (an annotation goes before the type: `x: @%s T`)" % x['kind'] `` |
| [parser.py:634](../src/parser.py#L634) | error | `"unexpected token '%s' in parameter list" % self.ctok()` |
| [parser.py:2383](../src/parser.py#L2383) | error | `"expected type expr"` |
| [parser.py:2282](../src/parser.py#L2282) | error | `"invalid field definition: expected 'name: Type', got type '%s'" % self.ctok()` |

### 4. Синтаксис: стиль и соглашения

Регистр первой буквы идентификатора, пропущенный `:`, недопустимый модификатор доступа.

| Где | Ур. | Сообщение |
|---|---|---|
| [parser.py:363](../src/parser.py#L363) | error | `"value identifier must start with a small letter; '%s' names a type" % s` |
| [parser.py:372](../src/parser.py#L372) | error | `"type identifier must start with a capital letter; '%s' names a value" % s` |
| [parser.py:2241](../src/parser.py#L2241) | warning | `"function signature should be preceded by ':' — write 'func %s: (...) -> ...'" % id['str']` |
| [parser.py:2301](../src/parser.py#L2301) | warning | `"missing ':' before type"` |
| [parser.py:2602](../src/parser.py#L2602) | error | `"%s cannot have any access level modifier" % x['kind']` |
| [parser.py:1101](../src/parser.py#L1101) | error | `"value construction split across lines: the value must start on the line of its type"` |

### 5. Неизвестное имя (undefined / unknown / not found)

Имя типа, значения, поля, модуля, аннотации, прагмы не найдено.

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic.py:588](../src/semantic.py#L588) | error | `"undefined type"` |
| [semantic.py:567](../src/semantic.py#L567) | error | `"undefined type2"` |
| [semantic.py:557](../src/semantic.py#L557) | error | `"unknown namespace"` |
| [semantic.py:551](../src/semantic.py#L551) | error | `"module '%s' not found" % left_id_str` |
| [semantic.py:3503](../src/semantic.py#L3503) | error | `"module %s not found" % impline` |
| [semantic.py:2074](../src/semantic.py#L2074) | error | `"undefined value '%s'" % id_str` |
| [semantic.py:1994](../src/semantic.py#L1994) | error | `"unknown value"` |
| [semantic.py:2023](../src/semantic.py#L2023) | error | `"undefined field '%s'" % field_id['str']` |
| [hlir/types.py:2615](../src/hlir/types.py#L2615) | error | `"undefined field '%s'" % field_id.str` |
| [semantic.py:1549](../src/semantic.py#L1549) | error | `"unknown argument '%s'" % a['key']['str']` |
| [semantic.py:1584](../src/semantic.py#L1584) | error | `"unspecified parameter '%s'" % p_id_str` |
| [semantic.py:875](../src/semantic.py#L875) | error | `"annotation '%s' not defined\n" % a['kind']` |
| [semantic.py:2792](../src/semantic.py#L2792) | error | `"annotation '%s' not defined\n" % a['kind']` |
| [semantic.py:3889](../src/semantic.py#L3889) | error | `"annotation '%s' not defined\n" % a['kind']` |
| [semantic.py:3636](../src/semantic.py#L3636) | error | `"unknown pragma '%s'" % id` |
| [semantic.py:2430](../src/semantic.py#L2430) | error | `"unknown value kind '%s'" % k` |

### 6. Повторное определение

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic.py:2446](../src/semantic.py#L2446) | error | `"redefinition of '%s'" % x['id']['str']` |
| [semantic.py:2472](../src/semantic.py#L2472) | error | `"redefinition of '%s'" % x['id']['str']` |
| [semantic.py:3231](../src/semantic.py#L3231) | error | `"redefinition of '%s'" % x['id']['str']` |
| [semantic.py:3255](../src/semantic.py#L3255) | error | `"redefinition of '%s'" % x['id']['str']` |
| [semantic.py:3294](../src/semantic.py#L3294) | error | `"redefinition of '%s'" % x['id']['str']` |
| [semantic.py:3295](../src/semantic.py#L3295) | info | `"previous definition was here"` |
| [semantic.py:2958](../src/semantic.py#L2958) | error | `"type redefinition"` |
| [semantic.py:699](../src/semantic.py#L699) | error | `"redefinition of '%s' field" % field_id_str` |
| [semantic.py:2844](../src/semantic.py#L2844) | error | `` "redefinition of builtin type `%s`" % id_str `` |

### 7. Доступ и видимость (private/public)

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic.py:2034](../src/semantic.py#L2034) | error | `"access to private field of record"` |
| [semantic.py:3128](../src/semantic.py#L3128) | error | `"public constant must have a non-generic type"` |
| [semantic.py:3171](../src/semantic.py#L3171) | error | `"public variables are forbidden"` |
| [semantic.py:545](../src/semantic.py#L545) | error | `"via import is forbidden"` |
| [semantic.py:3035](../src/semantic.py#L3035) | error | `` "access to private %s `%s.%s`" % (kind, ns, name) `` |
| [semantic.py:3037](../src/semantic.py#L3037) | error | `` "%s `%s.%s` is not exported: `%s` includes it without `public`" % (kind, ns, name, ns) `` |
| [semantic.py:3044](../src/semantic.py#L3044) | error | `` "public %s `%s` exposes private type `%s`" % (kind, name, pt.to_str()) `` |

### 8. Несоответствие типов операндов / присваивания

Два значения разных типов там, где нужен один.

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic.py:991](../src/semantic.py#L991) | error | `"different types '%s' & '%s' in operation" % (l.type.to_str(), r.type.to_str())` |
| [semantic.py:1014](../src/semantic.py#L1014) | error | `"cannot implicitly cons to common type '%s' & '%s'" % (l.type.to_str(), r.type.to_str())` |
| [semantic.py:976](../src/semantic.py#L976) | error | `"cannot concat arrays"` |
| [semantic.py:3025](../src/semantic.py#L3025) | error | `"type mismatch %s & %s" % (var_type.to_str(), init_value.type.to_str())` |
| [value/cons.py:142](../src/value/cons.py#L142) | error | `"type error2"` |
| [semantic.py:2676](../src/semantic.py#L2676) | error | `"cannot assign '%s' to '%s'" % (v.type.to_str(), l.type.to_str())` |

### 9. Ожидалась другая категория типа

Значение есть, но его тип не той «породы»: нужен указатель, массив, запись, функция, целое, Bool, Word, строка и т.п.

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic.py:1006](../src/semantic.py#L1006) | error | `"unsuitable value type '%s' for '%s' operation" % (l.type.to_str(), op)` |
| [semantic.py:1010](../src/semantic.py#L1010) | error | `"unsuitable value type '%s' for '%s' operation" % (r.type.to_str(), op)` |
| [semantic.py:1137](../src/semantic.py#L1137) | error | `"unsuitable value type '%s' for '%s' operation" % (v.type.to_str(), op)` |
| [semantic.py:894](../src/semantic.py#L894) | error | `"expected word value"` |
| [semantic.py:898](../src/semantic.py#L898) | error | `"expected natural or non-negative integer value"` |
| [semantic.py:1186](../src/semantic.py#L1186) | error | `"expected non-negative integer value"` |
| [semantic.py:1236](../src/semantic.py#L1236) | error | `"expected value with signed type"` |
| [semantic.py:1283](../src/semantic.py#L1283) | error | `"expected value with signed type"` |
| [semantic.py:1771](../src/semantic.py#L1771) | error | `"expected integral value"` |
| [semantic.py:1781](../src/semantic.py#L1781) | error | `"expected value with Bool type"` |
| [semantic.py:1367](../src/semantic.py#L1367) | error | `"expected pointer value"` |
| [semantic.py:1383](../src/semantic.py#L1383) | error | `"cannot dereference the pointer"` |
| [semantic.py:1401](../src/semantic.py#L1401) | error | `"expected value with array type"` |
| [semantic.py:1418](../src/semantic.py#L1418) | error | `"expected array type"` |
| [semantic.py:1498](../src/semantic.py#L1498) | error | `"expected function or pointer to function"` |
| [semantic.py:1840](../src/semantic.py#L1840) | error | `"expected array, pointer to array, or string"` |
| [semantic.py:1917](../src/semantic.py#L1917) | error | `"expected array or pointer to array"` |
| [semantic.py:2016](../src/semantic.py#L2016) | error | `"expected record or pointer to record"` |
| [semantic.py:2338](../src/semantic.py#L2338) | error | `"expected string value"` |
| [semantic.py:3340](../src/semantic.py#L3340) | error | `"expected a function type"` |
| [semantic.py:1348](../src/semantic.py#L1348) | error | `"operation new requires value with aggregate type"` |
| [value/array.py:38](../src/value/array.py#L38) | error | `"value with unsuitable type"` |
| [semantic.py:2662](../src/semantic.py#L2662) | error | `"unsuitable value type '%s' for '%s' operation" % (l.type.to_str(), op)` |

### 10. Тип запрещён в этой позиции

Тип допустим вообще, но не как поле / параметр / результат / константа / переменная / аргумент sizeof.

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic.py:493](../src/semantic.py#L493) | error | `"unsuitable type"` |
| [semantic.py:3124](../src/semantic.py#L3124) | error | `"unsuitable type"` |
| [semantic.py:3180](../src/semantic.py#L3180) | error | `"unsuitable type"` |
| [semantic.py:765](../src/semantic.py#L765) | error | `"forbidden param type"` |
| [semantic.py:779](../src/semantic.py#L779) | error | `"forbidden retval type"` |
| [semantic.py:658](../src/semantic.py#L658) | error | `"non local VLA are forbidden"` |
| [semantic.py:2237](../src/semantic.py#L2237) | error | `"sizeof(<#type_function#>) are forbidden"` |
| [semantic.py:2246](../src/semantic.py#L2246) | error | `"sizeof(<#value_function#>) are forbidden"` |
| [semantic.py:604](../src/semantic.py#L604) | error | `"unsupported layout"` |
| [semantic.py:3191](../src/semantic.py#L3191) | error | `"variable of unsized array type requires an initializer"` |
| [semantic.py:641](../src/semantic.py#L641) | error | `"array of an extern type, use a pointer"` |
| [semantic.py:744](../src/semantic.py#L744) | error | `"VLA in %s is forbidden" % where` |
| [semantic.py:1380](../src/semantic.py#L1380) | error | `"cannot dereference a pointer to an extern type"` |
| [semantic.py:2239](../src/semantic.py#L2239) | error | `"sizeof of an extern type: its size is unknown"` |
| [semantic.py:2248](../src/semantic.py#L2248) | error | `"sizeof of an extern type: its size is unknown"` |
| [semantic.py:2256](../src/semantic.py#L2256) | error | `"alignof of an extern type: its alignment is unknown"` |
| [semantic.py:2968](../src/semantic.py#L2968) | error | `"value of extern type '%s', use a pointer" % t.to_str()` |

### 11. Неполные типы и рекурсивные зависимости

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic.py:496](../src/semantic.py#L496) | error | `"using of an incompleted type"` |
| [semantic.py:639](../src/semantic.py#L639) | error | `"using of an incompleted type"` |
| [semantic.py:774](../src/semantic.py#L774) | error | `"using of an incompleted type"` |
| [semantic.py:2093](../src/semantic.py#L2093) | error | `"use of incomplete value"` |
| [semantic.py:2942](../src/semantic.py#L2942) | error | `"is_incompleted"` |
| [semantic.py:2938](../src/semantic.py#L2938) | error | `"rec dep!"` |
| [value/cons.py:71](../src/value/cons.py#L71) | error | `"cannot construct value of incompleted type"` |

### 12. Конструирование значения (value cons)

Нельзя построить значение типа T из значения типа U — явно или неявно.

| Где | Ур. | Сообщение |
|---|---|---|
| [value/cons.py:150](../src/value/cons.py#L150) | error | `` "cannot implicitly construct `%s` from `%s`\n" % (t.to_str(), v.type.to_str()) `` |
| [value/cons.py:175](../src/value/cons.py#L175) | error | `"cannot construct '%s' from '%s' value" % (t.to_str(), from_type.to_str())` |
| [value/char.py:52](../src/value/char.py#L52) | error | `"cannot construct %s value from String with length != 1" % t.to_str()` |
| [value/char.py:59](../src/value/char.py#L59) | error | `"cannot construct %s value from String" % t.to_str()` |
| [value/cons.py:193](../src/value/cons.py#L193) | error | `"cannot select default type for value with generic type"` |
| [value/int.py:42](../src/value/int.py#L42) | info | `` "attempt to construct `%s` from `%s`" % (t.to_str(), v.type.to_str()) `` |
| [value/nat.py:70](../src/value/nat.py#L70) | info | `` "attempt to construct `%s` from `%s`" % (t.to_str(), v.type.to_str()) `` |
| [value/cons.py:74](../src/value/cons.py#L74) | info | `str(to)` |
| [value/cons.py:171](../src/value/cons.py#L171) | info | `"explicit cons from the same type"` |
| [value/int.py:45](../src/value/int.py#L45) | error | `` "cannot construct `%s` from %s" % (t.to_str(), what) `` |
| [value/int.py:119](../src/value/int.py#L119) | info | `` "attempt to construct `%s` from `%s`" % (t.to_str(), v.type.to_str()) `` |
| [backend/c11.py:653](../src/backend/c11.py#L653) | error | `"FixedX -> FloatX requires floating point (-fnofp)"` |
| [backend/c11.py:1289](../src/backend/c11.py#L1289) | error | `"FloatX -> FixedX at runtime requires floating point (-fnofp)"` |

### 13. Переполнение и арифметика констант

Значение не влезает в целевой тип при вычислении на этапе компиляции; деление на ноль.

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic.py:1062](../src/semantic.py#L1062) | error | `"fixed point overflow" if t.is_fixed() else "integer overflow"` |
| [value/int.py:41](../src/value/int.py#L41) | error | `"integer overflow"` |
| [value/nat.py:69](../src/value/nat.py#L69) | error | `"integer overflow"` |
| [value/word.py:60](../src/value/word.py#L60) | error | `"word overflow"` |
| [value/word.py:63](../src/value/word.py#L63) | error | `"word overflow"` |
| [value/fixed.py:94](../src/value/fixed.py#L94) | error | `"fixed point (%d.%d) overflow" % (t.width - t.fraction, t.fraction)` |
| [semantic.py:1055](../src/semantic.py#L1055) | error | `"float overflow"` |
| [value/float.py:56](../src/value/float.py#L56) | error | `"float overflow"` |
| [semantic.py:1056](../src/semantic.py#L1056) | info | `` "`%s` holds at most %s" % (t.to_str(), str_fractional(float_max(t.width), 64)) `` |
| [value/float.py:57](../src/value/float.py#L57) | info | `` "`%s` holds at most %s" % (t.to_str(), str_fractional(float_max(t.width), 64)) `` |
| [semantic.py:1031](../src/semantic.py#L1031) | error | `"division by zero"` |
| [semantic.py:1103](../src/semantic.py#L1103) | error | `"division by zero"` |
| [value/int.py:118](../src/value/int.py#L118) | error | `"integer overflow"` |

### 14. Индексы, срезы, границы

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic.py:1811](../src/semantic.py#L1811) | error | `"array index must be non-negative"` |
| [semantic.py:1823](../src/semantic.py#L1823) | error | `"string index out of bounds"` |
| [semantic.py:1857](../src/semantic.py#L1857) | error | `"array index out of bounds"` |
| [semantic.py:1937](../src/semantic.py#L1937) | error | `"slice index must be non-negative"` |
| [semantic.py:1942](../src/semantic.py#L1942) | error | `"empty slice"` |
| [semantic.py:1945](../src/semantic.py#L1945) | error | `"wrong slice direction"` |
| [semantic.py:1953](../src/semantic.py#L1953) | error | `"slice index out of bounds"` |
| [semantic.py:1956](../src/semantic.py#L1956) | error | `"slice index out of bounds"` |
| [semantic.py:1846](../src/semantic.py#L1846) | error | `"cannot index an array of unsized array"` |
| [semantic.py:1924](../src/semantic.py#L1924) | error | `"cannot slice array of an unsized array"` |

### 15. Требуется значение времени компиляции

Операция возможна только с immediate-значением (литерал/константа).

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic.py:905](../src/semantic.py#L905) | error | `"a literal can only be shifted by a compile-time count"` |
| [semantic.py:906](../src/semantic.py#L906) | info | `` "give the literal a type first, e.g. `Word32 0x01 << n`" `` |
| [semantic.py:1816](../src/semantic.py#L1816) | error | `"cannot index string in runtime"` |
| [semantic.py:1850](../src/semantic.py#L1850) | error | `"cannot index array with generic type in runtime"` |
| [semantic.py:2325](../src/semantic.py#L2325) | error | `"expected immediate value2"` |
| [semantic.py:3242](../src/semantic.py#L3242) | error | `"expected immediate value"` |
| [semantic.py:3630](../src/semantic.py#L3630) | error | `"expected string literal"` |
| [semantic.py:1688](../src/semantic.py#L1688) | info | `"in compile-time call of '%s'" % fn.id.str` |

### 16. Изменяемость, lvalue, инициализация

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic.py:2601](../src/semantic.py#L2601) | error | `"expected lvalue"` |
| [semantic.py:2605](../src/semantic.py#L2605) | error | `"expected mutable value"` |
| [semantic.py:2653](../src/semantic.py#L2653) | error | `"expected mutable value"` |
| [semantic.py:1329](../src/semantic.py#L1329) | error | `"expected mutable value or function"` |
| [semantic.py:2369](../src/semantic.py#L2369) | error | `"attempt to use an uninitialized value"` |
| [semantic.py:2649](../src/semantic.py#L2649) | error | `"expected lvalue"` |
| [semantic.py:2657](../src/semantic.py#L2657) | error | `"attempt to use an uninitialized value"` |

### 17. Вызов функции: аргументы и параметры

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic.py:1508](../src/semantic.py#L1508) | error | `"too many arguments"` |
| [semantic.py:1591](../src/semantic.py#L1591) | error | `"not enough arguments"` |
| [semantic.py:1569](../src/semantic.py#L1569) | error | `"positional argument follows keyword argument"` |
| [semantic.py:1549](../src/semantic.py#L1549) | error | `"unknown argument '%s'" % a['key']['str']` |
| [semantic.py:1584](../src/semantic.py#L1584) | error | `"unspecified parameter '%s'" % p_id_str` |
| [semantic.py:1613](../src/semantic.py#L1613) | warning | `"extra argument with generic type"` |

### 18. Управление потоком: return, break, again

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic.py:2540](../src/semantic.py#L2540) | error | `"expected return value"` |
| [semantic.py:3414](../src/semantic.py#L3414) | warning | `"expected return operator at end"` |
| [semantic.py:2581](../src/semantic.py#L2581) | error | `` "`again` outside of a loop" `` |
| [semantic.py:2588](../src/semantic.py#L2588) | error | `` "`break` outside of a loop" `` |

### 19. Импорт и модули

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic.py:545](../src/semantic.py#L545) | error | `"via import is forbidden"` |
| [semantic.py:551](../src/semantic.py#L551) | error | `"module '%s' not found" % left_id_str` |
| [semantic.py:3503](../src/semantic.py#L3503) | error | `"module %s not found" % impline` |
| [semantic.py:3518](../src/semantic.py#L3518) | error | `"recursive import detected"` |
| [semantic.py:3524](../src/semantic.py#L3524) | fatal | `"recursive import detected '%s'" % abspath` |
| [semantic.py:3541](../src/semantic.py#L3541) | fatal | `"cannot import module"` |
| [semantic.py:3777](../src/semantic.py#L3777) | warning | `"unised import"` |
| [semantic.py:3700](../src/semantic.py#L3700) | error | `"bad module name \"%s\": expected identifiers separated by '/'" % name` |
| [semantic.py:3706](../src/semantic.py#L3706) | error | `"module name \"%s\" does not match the file name: expected it to end in \"%s\"" % (name, cmodule.id)` |

### 20. Предупреждения о качестве кода

Не ошибки: устаревшее, неиспользуемое.

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic.py:3777](../src/semantic.py#L3777) | warning | `"unised import"` |
| [semantic.py:3466](../src/semantic.py#L3466) | warning | `"parameter '%s' is not used" % p.id.str` |
| [semantic.py:4228](../src/semantic.py#L4228) | warning | `"using a deprecated %s: %s" % (what, msg)` |
| [semantic.py:4230](../src/semantic.py#L4230) | warning | `"using a deprecated %s" % what` |
| [backend/c11.py:2313](../src/backend/c11.py#L2313) | warning | `"@alignment(%d) is below the natural alignment %d of the type; C ignores it, the variable stays aligned to %d" % (n, natural, natural)` |

### 21. Аннотации, прагмы и extern-объявления

Аннотация не к месту, с неверными аргументами или в недопустимом сочетании; `extern`-объявления и `pragma unsafe`.

| Где | Ур. | Сообщение |
|---|---|---|
| [semantic.py:797](../src/semantic.py#L797) | error | `"@%s is not allowed on a %s" % (kind, for_what)` |
| [semantic.py:3613](../src/semantic.py#L3613) | warning | `"'pragma unsafe' is deprecated: 'unsafe(...)' no longer needs it"` |
| [semantic.py:2549](../src/semantic.py#L2549) | error | `"type declaration is allowed only at the top level, with @extern"` |
| [semantic.py:2975](../src/semantic.py#L2975) | error | `"type declaration without @extern, expected '='"` |
| [semantic.py:2984](../src/semantic.py#L2984) | error | `"@extern on a type takes a typedef name, like \"FILE\""` |
| [semantic.py:3188](../src/semantic.py#L3188) | error | `"initializer in extern variable definition"` |
| [semantic.py:3878](../src/semantic.py#L3878) | error | `"@extern and @alias cannot be used together"` |
| [semantic.py:3996](../src/semantic.py#L3996) | error | `"@section expects the section name as its first argument"` |
| [semantic.py:4001](../src/semantic.py#L4001) | error | `"@section: arguments after the name must be named, like alignment=16"` |
| [semantic.py:4005](../src/semantic.py#L4005) | error | `"unknown argument '%s' in @section" % arg['key']['str']` |
| [semantic.py:4022](../src/semantic.py#L4022) | error | `"@%s expects the symbol name as its first argument" % kind` |
| [semantic.py:4029](../src/semantic.py#L4029) | error | `"@%s: arguments after the name must be named, like backend=\"llvm\"" % kind` |
| [semantic.py:4036](../src/semantic.py#L4036) | error | `"unknown backend in @%s, expected \"c11\" or \"llvm\"" % kind` |
| [semantic.py:4040](../src/semantic.py#L4040) | error | `"unknown argument '%s' in @%s" % (key, kind)` |
| [semantic.py:4058](../src/semantic.py#L4058) | error | `"duplicate @%s without a backend" % a['kind']` |
| [semantic.py:4060](../src/semantic.py#L4060) | error | `"duplicate @%s for backend '%s'" % (a['kind'], backend)` |
| [semantic.py:4077](../src/semantic.py#L4077) | error | `"@alias on a declaration, use @extern for a symbol defined elsewhere"` |
| [semantic.py:4091](../src/semantic.py#L4091) | error | `"@extern on a definition, use @alias to rename a symbol defined here"` |
| [semantic.py:4100](../src/semantic.py#L4100) | error | `"bare @extern together with a named one"` |
| [semantic.py:4219](../src/semantic.py#L4219) | error | `"expected string literal"` |

### 22. Внутренние ошибки компилятора / не реализовано

Пользователь не должен их видеть; по сути это assert-ы.

| Где | Ур. | Сообщение |
|---|---|---|
| [backend/c11.py:730](../src/backend/c11.py#L730) | error | `"str_value_literal not implemented for %s" % str(t)` |
| [backend/c11.py:1952](../src/backend/c11.py#L1952) | error | `"value undef in C backend"` |
| [backend/c11.py:1955](../src/backend/c11.py#L1955) | error | `"value bad in C backend"` |
| [backend/c11.py:3429](../src/backend/c11.py#L3429) | error | `"attempt to load non aggregate"` |
| [backend/llvm.py:341](../src/backend/llvm.py#L341) | error | `"undefined value in llvm backend"` |
| [backend/llvm.py:731](../src/backend/llvm.py#L731) | info | `"<llvm::unknown_value_kind '%s'>" % k` |
| [backend/llvm.py:2530](../src/backend/llvm.py#L2530) | info | `"do_eval_string??"` |
| [backend/llvm.py:2716](../src/backend/llvm.py#L2716) | error | `"do_eval_literal: unknown literal"` |
| [backend/llvm.py:2882](../src/backend/llvm.py#L2882) | error | `"llvm do_eval cannot eval (%s) value" % 'k'` |
| [hlir/types.py:2124](../src/hlir/types.py#L2124) | info | `msg` |
| [semantic.py:3944](../src/semantic.py#L3944) | fatal | `"Object %s has not attribute %s" % (str(x), step)` |
| [semantic.py:3954](../src/semantic.py#L3954) | fatal | `"Object %s has not attribute %s" % (str(x), step)` |
| [backend/llvm.py:2640](../src/backend/llvm.py#L2640) | error | `"LLVM backend: a global union initialised through a field " "other than its most aligned one is not supported yet"` |


<!-- {% endraw %} -->
