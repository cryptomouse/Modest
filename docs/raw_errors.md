<!-- {% raw %} -->
# Raw errors — обзор сообщений компилятора

Автоматически собранный список всех вызовов `error()`, `fatal()`, `warning()`, `note()`, `info()` из `src/` (кроме самого `src/error.py`). Сообщение приведено как Python-выражение из исходника (f-строки / `%`-форматирование как есть). Закомментированные вызовы не включены. Обновляется скриптом `misc/raw_errors.py`.

## Сводка

| Уровень | Кол-во |
|---|---|
| fatal | 11 |
| error | 200 |
| warning | 10 |
| note | 1 |
| info | 15 |
| **всего** | **237** |

| Файл | Кол-во |
|---|---|
| [src/semantic.py](../src/semantic.py) | 150 |
| [src/parser.py](../src/parser.py) | 33 |
| [src/backend/c11.py](../src/backend/c11.py) | 8 |
| [src/value/cons.py](../src/value/cons.py) | 7 |
| [src/backend/llvm.py](../src/backend/llvm.py) | 6 |
| [src/lexer.py](../src/lexer.py) | 6 |
| [src/value/int.py](../src/value/int.py) | 5 |
| [src/main.py](../src/main.py) | 4 |
| [src/value/nat.py](../src/value/nat.py) | 4 |
| [src/value/integer.py](../src/value/integer.py) | 3 |
| [src/hlir/types.py](../src/hlir/types.py) | 2 |
| [src/value/char.py](../src/value/char.py) | 2 |
| [src/value/float.py](../src/value/float.py) | 2 |
| [src/value/word.py](../src/value/word.py) | 2 |
| [src/backend/modest.py](../src/backend/modest.py) | 1 |
| [src/value/array.py](../src/value/array.py) | 1 |
| [src/value/fixed.py](../src/value/fixed.py) | 1 |

## По файлам

### src/semantic.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic.py:405](../src/semantic.py#L405) | fatal | `add_choices` | `"config: unknown %s = \"%s\" (expected one of %s)" % (cfg_key, cfg_value, known)` |
| [semantic.py:493](../src/semantic.py#L493) | error | `do_field` | `"unsuitable type"` |
| [semantic.py:496](../src/semantic.py#L496) | error | `do_field` | `"using of an incompleted type"` |
| [semantic.py:545](../src/semantic.py#L545) | error | `do_type_named` | `"via import is forbidden"` |
| [semantic.py:551](../src/semantic.py#L551) | error | `do_type_named` | `"module '%s' not found" % left_id_str` |
| [semantic.py:557](../src/semantic.py#L557) | error | `do_type_named` | `"unknown namespace"` |
| [semantic.py:567](../src/semantic.py#L567) | error | `do_type_named` | `"undefined type2"` |
| [semantic.py:588](../src/semantic.py#L588) | error | `do_type_named` | `"undefined type"` |
| [semantic.py:604](../src/semantic.py#L604) | error | `change_type_layout` | `"unsupported layout"` |
| [semantic.py:639](../src/semantic.py#L639) | error | `do_type_array` | `"using of an incompleted type"` |
| [semantic.py:641](../src/semantic.py#L641) | error | `do_type_array` | `"array of an extern type, use a pointer"` |
| [semantic.py:658](../src/semantic.py#L658) | error | `do_type_array` | `"non local VLA are forbidden"` |
| [semantic.py:699](../src/semantic.py#L699) | error | `do_type_record` | `"redefinition of '%s' field" % field_id_str` |
| [semantic.py:744](../src/semantic.py#L744) | error | `check_no_vla` | `"VLA in %s is forbidden" % where` |
| [semantic.py:765](../src/semantic.py#L765) | error | `do_type_func` | `"forbidden param type"` |
| [semantic.py:774](../src/semantic.py#L774) | error | `do_type_func` | `"using of an incompleted type"` |
| [semantic.py:779](../src/semantic.py#L779) | error | `do_type_func` | `"forbidden retval type"` |
| [semantic.py:797](../src/semantic.py#L797) | error | `ast_annos_not_allowed` | `"@%s is not allowed on a %s" % (kind, for_what)` |
| [semantic.py:875](../src/semantic.py#L875) | error | `append_common_type_annos` | `"annotation '%s' not defined\n" % a['kind']` |
| [semantic.py:894](../src/semantic.py#L894) | error | `do_value_shift_op` | `"expected word value"` |
| [semantic.py:898](../src/semantic.py#L898) | error | `do_value_shift_op` | `"expected natural or non-negative integer value"` |
| [semantic.py:905](../src/semantic.py#L905) | error | `do_value_shift_op` | `"a literal can only be shifted by a compile-time count"` |
| [semantic.py:906](../src/semantic.py#L906) | info | `do_value_shift_op` | `` "give the literal a type first, e.g. `Word32 0x01 << n`" `` |
| [semantic.py:976](../src/semantic.py#L976) | error | `do_value_bin_op` | `"cannot concat arrays"` |
| [semantic.py:991](../src/semantic.py#L991) | error | `do_value_bin_op` | `"different types '%s' & '%s' in operation" % (l.type.to_str(), r.type.to_str())` |
| [semantic.py:1006](../src/semantic.py#L1006) | error | `do_value_bin_op` | `"unsuitable value type '%s' for '%s' operation" % (l.type.to_str(), op)` |
| [semantic.py:1010](../src/semantic.py#L1010) | error | `do_value_bin_op` | `"unsuitable value type '%s' for '%s' operation" % (r.type.to_str(), op)` |
| [semantic.py:1014](../src/semantic.py#L1014) | error | `do_value_bin_op` | `"cannot implicitly cons to common type '%s' & '%s'" % (l.type.to_str(), r.type.to_str())` |
| [semantic.py:1031](../src/semantic.py#L1031) | error | `do_value_bin_op` | `"division by zero"` |
| [semantic.py:1055](../src/semantic.py#L1055) | error | `do_value_bin_op` | `"float overflow"` |
| [semantic.py:1056](../src/semantic.py#L1056) | info | `do_value_bin_op` | `` "`%s` holds at most %s" % (t.to_str(), str_fractional(float_max(t.width), 64)) `` |
| [semantic.py:1062](../src/semantic.py#L1062) | error | `do_value_bin_op` | `"fixed point overflow" if t.is_fixed() else "integer overflow"` |
| [semantic.py:1103](../src/semantic.py#L1103) | error | `do_bin_immediate` | `"division by zero"` |
| [semantic.py:1137](../src/semantic.py#L1137) | error | `do_value_unary_check` | `"unsuitable value type '%s' for '%s' operation" % (v.type.to_str(), op)` |
| [semantic.py:1186](../src/semantic.py#L1186) | error | `do_value_bitwise_not_op` | `"expected non-negative integer value"` |
| [semantic.py:1236](../src/semantic.py#L1236) | error | `do_value_neg_op` | `"expected value with signed type"` |
| [semantic.py:1283](../src/semantic.py#L1283) | error | `do_value_pos_op` | `"expected value with signed type"` |
| [semantic.py:1329](../src/semantic.py#L1329) | error | `do_value_ref` | `"expected mutable value or function"` |
| [semantic.py:1348](../src/semantic.py#L1348) | error | `do_value_new` | `"operation new requires value with aggregate type"` |
| [semantic.py:1367](../src/semantic.py#L1367) | error | `do_value_deref` | `"expected pointer value"` |
| [semantic.py:1380](../src/semantic.py#L1380) | error | `do_value_deref` | `"cannot dereference a pointer to an extern type"` |
| [semantic.py:1383](../src/semantic.py#L1383) | error | `do_value_deref` | `"cannot dereference the pointer"` |
| [semantic.py:1401](../src/semantic.py#L1401) | error | `do_value_lengthof_value` | `"expected value with array type"` |
| [semantic.py:1418](../src/semantic.py#L1418) | error | `do_value_lengthof_type` | `"expected array type"` |
| [semantic.py:1498](../src/semantic.py#L1498) | error | `do_value_call` | `"expected function or pointer to function"` |
| [semantic.py:1508](../src/semantic.py#L1508) | error | `do_value_call` | `"too many arguments"` |
| [semantic.py:1549](../src/semantic.py#L1549) | error | `do_value_call` | `"unknown argument '%s'" % a['key']['str']` |
| [semantic.py:1569](../src/semantic.py#L1569) | error | `do_value_call` | `"positional argument follows keyword argument"` |
| [semantic.py:1584](../src/semantic.py#L1584) | error | `do_value_call` | `"unspecified parameter '%s'" % p_id_str` |
| [semantic.py:1591](../src/semantic.py#L1591) | error | `do_value_call` | `"not enough arguments"` |
| [semantic.py:1613](../src/semantic.py#L1613) | warning | `do_value_call` | `"extra argument with generic type"` |
| [semantic.py:1688](../src/semantic.py#L1688) | info | `ct_call` | `"in compile-time call of '%s'" % fn.id.str` |
| [semantic.py:1771](../src/semantic.py#L1771) | error | `do_rvalue_integral` | `"expected integral value"` |
| [semantic.py:1781](../src/semantic.py#L1781) | error | `do_rvalue_bool` | `"expected value with Bool type"` |
| [semantic.py:1811](../src/semantic.py#L1811) | error | `do_value_index` | `"array index must be non-negative"` |
| [semantic.py:1816](../src/semantic.py#L1816) | error | `do_value_index` | `"cannot index string in runtime"` |
| [semantic.py:1823](../src/semantic.py#L1823) | error | `do_value_index` | `"string index out of bounds"` |
| [semantic.py:1840](../src/semantic.py#L1840) | error | `do_value_index` | `"expected array, pointer to array, or string"` |
| [semantic.py:1846](../src/semantic.py#L1846) | error | `do_value_index` | `"cannot index an array of unsized array"` |
| [semantic.py:1850](../src/semantic.py#L1850) | error | `do_value_index` | `"cannot index array with generic type in runtime"` |
| [semantic.py:1857](../src/semantic.py#L1857) | error | `do_value_index` | `"array index out of bounds"` |
| [semantic.py:1917](../src/semantic.py#L1917) | error | `do_value_slice` | `"expected array or pointer to array"` |
| [semantic.py:1924](../src/semantic.py#L1924) | error | `do_value_slice` | `"cannot slice array of an unsized array"` |
| [semantic.py:1937](../src/semantic.py#L1937) | error | `do_value_slice` | `"slice index must be non-negative"` |
| [semantic.py:1942](../src/semantic.py#L1942) | error | `do_value_slice` | `"empty slice"` |
| [semantic.py:1945](../src/semantic.py#L1945) | error | `do_value_slice` | `"wrong slice direction"` |
| [semantic.py:1953](../src/semantic.py#L1953) | error | `do_value_slice` | `"slice index out of bounds"` |
| [semantic.py:1956](../src/semantic.py#L1956) | error | `do_value_slice` | `"slice index out of bounds"` |
| [semantic.py:1994](../src/semantic.py#L1994) | error | `do_value_access` | `"unknown value"` |
| [semantic.py:2016](../src/semantic.py#L2016) | error | `acc` | `"expected record or pointer to record"` |
| [semantic.py:2023](../src/semantic.py#L2023) | error | `acc` | `"undefined field '%s'" % field_id['str']` |
| [semantic.py:2034](../src/semantic.py#L2034) | error | `acc` | `"access to private field of record"` |
| [semantic.py:2074](../src/semantic.py#L2074) | error | `do_value_named` | `"undefined value '%s'" % id_str` |
| [semantic.py:2093](../src/semantic.py#L2093) | error | `do_value_named` | `"use of incomplete value"` |
| [semantic.py:2237](../src/semantic.py#L2237) | error | `do_value_sizeof_type` | `"sizeof(<#type_function#>) are forbidden"` |
| [semantic.py:2239](../src/semantic.py#L2239) | error | `do_value_sizeof_type` | `"sizeof of an extern type: its size is unknown"` |
| [semantic.py:2246](../src/semantic.py#L2246) | error | `do_value_sizeof_value` | `"sizeof(<#value_function#>) are forbidden"` |
| [semantic.py:2248](../src/semantic.py#L2248) | error | `do_value_sizeof_value` | `"sizeof of an extern type: its size is unknown"` |
| [semantic.py:2256](../src/semantic.py#L2256) | error | `do_value_alignof_type` | `"alignof of an extern type: its alignment is unknown"` |
| [semantic.py:2325](../src/semantic.py#L2325) | error | `do_value_immediate` | `"expected immediate value2"` |
| [semantic.py:2338](../src/semantic.py#L2338) | error | `do_value_immediate_string` | `"expected string value"` |
| [semantic.py:2366](../src/semantic.py#L2366) | error | `do_rvalue` | `"attempt to use an uninitialized value"` |
| [semantic.py:2427](../src/semantic.py#L2427) | error | `do_value` | `"unknown value kind '%s'" % k` |
| [semantic.py:2443](../src/semantic.py#L2443) | error | `do_stmt_let` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic.py:2469](../src/semantic.py#L2469) | error | `do_stmt_var` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic.py:2537](../src/semantic.py#L2537) | error | `do_stmt_return` | `"expected return value"` |
| [semantic.py:2546](../src/semantic.py#L2546) | error | `do_stmt_type` | `"type declaration is allowed only at the top level, with @extern"` |
| [semantic.py:2578](../src/semantic.py#L2578) | error | `do_stmt_again` | `` "`again` outside of a loop" `` |
| [semantic.py:2585](../src/semantic.py#L2585) | error | `do_stmt_break` | `` "`break` outside of a loop" `` |
| [semantic.py:2598](../src/semantic.py#L2598) | error | `do_stmt_assign` | `"expected lvalue"` |
| [semantic.py:2602](../src/semantic.py#L2602) | error | `do_stmt_assign` | `"expected mutable value"` |
| [semantic.py:2630](../src/semantic.py#L2630) | error | `do_stmt_assign_op` | `"expected lvalue"` |
| [semantic.py:2634](../src/semantic.py#L2634) | error | `do_stmt_assign_op` | `"expected mutable value"` |
| [semantic.py:2638](../src/semantic.py#L2638) | error | `do_stmt_assign_op` | `"attempt to use an uninitialized value"` |
| [semantic.py:2643](../src/semantic.py#L2643) | error | `do_stmt_assign_op` | `"unsuitable value type '%s' for '%s' operation" % (l.type.to_str(), op)` |
| [semantic.py:2657](../src/semantic.py#L2657) | error | `do_stmt_assign_op` | `"cannot assign '%s' to '%s'" % (v.type.to_str(), l.type.to_str())` |
| [semantic.py:2773](../src/semantic.py#L2773) | error | `do_stmt` | `"annotation '%s' not defined\n" % a['kind']` |
| [semantic.py:2825](../src/semantic.py#L2825) | error | `def_type1` | `` "redefinition of builtin type `%s`" % id_str `` |
| [semantic.py:2919](../src/semantic.py#L2919) | error | `def_type_common` | `"rec dep!"` |
| [semantic.py:2923](../src/semantic.py#L2923) | error | `def_type_common` | `"is_incompleted"` |
| [semantic.py:2939](../src/semantic.py#L2939) | error | `def_type_global` | `"type redefinition"` |
| [semantic.py:2949](../src/semantic.py#L2949) | error | `error_extern_type_value` | `"value of extern type '%s', use a pointer" % t.to_str()` |
| [semantic.py:2956](../src/semantic.py#L2956) | error | `def_type_extern` | `"type declaration without @extern, expected '='"` |
| [semantic.py:2965](../src/semantic.py#L2965) | error | `def_type_extern` | `"@extern on a type takes a typedef name, like \"FILE\""` |
| [semantic.py:3006](../src/semantic.py#L3006) | error | `process_field_common` | `"type mismatch %s & %s" % (var_type.to_str(), init_value.type.to_str())` |
| [semantic.py:3016](../src/semantic.py#L3016) | error | `error_not_exported` | `` "access to private %s `%s.%s`" % (kind, ns, name) `` |
| [semantic.py:3018](../src/semantic.py#L3018) | error | `error_not_exported` | `` "%s `%s.%s` is not exported: `%s` includes it without `public`" % (kind, ns, name, ns) `` |
| [semantic.py:3025](../src/semantic.py#L3025) | error | `error_private_in_public` | `` "public %s `%s` exposes private type `%s`" % (kind, name, pt.to_str()) `` |
| [semantic.py:3105](../src/semantic.py#L3105) | error | `def_const_common` | `"unsuitable type"` |
| [semantic.py:3154](../src/semantic.py#L3154) | error | `def_var_common` | `"public variables are forbidden"` |
| [semantic.py:3163](../src/semantic.py#L3163) | error | `def_var_common` | `"unsuitable type"` |
| [semantic.py:3171](../src/semantic.py#L3171) | error | `def_var_common` | `"initializer in extern variable definition"` |
| [semantic.py:3174](../src/semantic.py#L3174) | error | `def_var_common` | `"variable of unsized array type requires an initializer"` |
| [semantic.py:3214](../src/semantic.py#L3214) | error | `def_const_global` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic.py:3225](../src/semantic.py#L3225) | error | `def_const_global` | `"expected immediate value"` |
| [semantic.py:3238](../src/semantic.py#L3238) | error | `def_var_global` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic.py:3277](../src/semantic.py#L3277) | error | `def_func1` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic.py:3278](../src/semantic.py#L3278) | info | `def_func1` | `"previous definition was here"` |
| [semantic.py:3323](../src/semantic.py#L3323) | error | `def_func2` | `"expected a function type"` |
| [semantic.py:3397](../src/semantic.py#L3397) | warning | `def_func2` | `"expected return operator at end"` |
| [semantic.py:3449](../src/semantic.py#L3449) | warning | `check_unused_params` | `"parameter '%s' is not used" % p.id.str` |
| [semantic.py:3486](../src/semantic.py#L3486) | error | `do_import` | `"module %s not found" % impline` |
| [semantic.py:3501](../src/semantic.py#L3501) | error | `do_import` | `"recursive import detected"` |
| [semantic.py:3507](../src/semantic.py#L3507) | fatal | `do_import` | `"recursive import detected '%s'" % abspath` |
| [semantic.py:3524](../src/semantic.py#L3524) | fatal | `do_import` | `"cannot import module"` |
| [semantic.py:3613](../src/semantic.py#L3613) | warning | `do_directive_pragma` | `"'pragma unsafe' is deprecated: 'unsafe(...)' no longer needs it"` |
| [semantic.py:3618](../src/semantic.py#L3618) | error | `do_directive_pragma` | `"expected string literal"` |
| [semantic.py:3624](../src/semantic.py#L3624) | error | `do_directive_pragma` | `"unknown pragma '%s'" % id` |
| [semantic.py:3688](../src/semantic.py#L3688) | error | `do_directive_module` | `"bad module name \"%s\": expected identifiers separated by '/'" % name` |
| [semantic.py:3694](../src/semantic.py#L3694) | error | `do_directive_module` | `"module name \"%s\" does not match the file name: expected it to end in \"%s\"" % (name, cmodule.id)` |
| [semantic.py:3765](../src/semantic.py#L3765) | warning | `process_module` | `"unised import"` |
| [semantic.py:3866](../src/semantic.py#L3866) | error | `def_phase2` | `"@extern and @alias cannot be used together"` |
| [semantic.py:3877](../src/semantic.py#L3877) | error | `def_phase2` | `"annotation '%s' not defined\n" % a['kind']` |
| [semantic.py:3932](../src/semantic.py#L3932) | fatal | `getObjAttrByPath` | `"Object %s has not attribute %s" % (str(x), step)` |
| [semantic.py:3942](../src/semantic.py#L3942) | fatal | `setObjAttrByPath` | `"Object %s has not attribute %s" % (str(x), step)` |
| [semantic.py:3984](../src/semantic.py#L3984) | error | `def_set_placement` | `"@section expects the section name as its first argument"` |
| [semantic.py:3989](../src/semantic.py#L3989) | error | `def_set_placement` | `"@section: arguments after the name must be named, like alignment=16"` |
| [semantic.py:3993](../src/semantic.py#L3993) | error | `def_set_placement` | `"unknown argument '%s' in @section" % arg['key']['str']` |
| [semantic.py:4010](../src/semantic.py#L4010) | error | `parse_output_name` | `"@%s expects the symbol name as its first argument" % kind` |
| [semantic.py:4017](../src/semantic.py#L4017) | error | `parse_output_name` | `"@%s: arguments after the name must be named, like backend=\"llvm\"" % kind` |
| [semantic.py:4024](../src/semantic.py#L4024) | error | `parse_output_name` | `"unknown backend in @%s, expected \"c11\" or \"llvm\"" % kind` |
| [semantic.py:4028](../src/semantic.py#L4028) | error | `parse_output_name` | `"unknown argument '%s' in @%s" % (key, kind)` |
| [semantic.py:4046](../src/semantic.py#L4046) | error | `def_set_output_names` | `"duplicate @%s without a backend" % a['kind']` |
| [semantic.py:4048](../src/semantic.py#L4048) | error | `def_set_output_names` | `"duplicate @%s for backend '%s'" % (a['kind'], backend)` |
| [semantic.py:4065](../src/semantic.py#L4065) | error | `def_add_annotation_alias` | `"@alias on a declaration, use @extern for a symbol defined elsewhere"` |
| [semantic.py:4079](../src/semantic.py#L4079) | error | `def_add_annotation_extern` | `"@extern on a definition, use @alias to rename a symbol defined here"` |
| [semantic.py:4088](../src/semantic.py#L4088) | error | `def_add_annotation_extern` | `"bare @extern together with a named one"` |
| [semantic.py:4207](../src/semantic.py#L4207) | error | `deprecated_ast_annos_to_attribute` | `"expected string literal"` |
| [semantic.py:4216](../src/semantic.py#L4216) | warning | `check_deprecated` | `"using a deprecated %s: %s" % (what, msg)` |
| [semantic.py:4218](../src/semantic.py#L4218) | warning | `check_deprecated` | `"using a deprecated %s" % what` |

### src/parser.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [parser.py:299](../src/parser.py#L299) | error | `need_stmt_end` | `"expected newline or ';'"` |
| [parser.py:332](../src/parser.py#L332) | error | `need` | `"expected '%s' token" % token` |
| [parser.py:363](../src/parser.py#L363) | error | `parse_identifier` | `"value identifier must start with a small letter; '%s' names a type" % s` |
| [parser.py:372](../src/parser.py#L372) | error | `parse_Identifier` | `"type identifier must start with a capital letter; '%s' names a value" % s` |
| [parser.py:388](../src/parser.py#L388) | error | `need_sep` | `"expected separator"` |
| [parser.py:434](../src/parser.py#L434) | error | `parse_type_record` | `"expected '}' (unexpected end of file)"` |
| [parser.py:620](../src/parser.py#L620) | error | `parse_type_func` | `"expected ')' (unexpected end of file)"` |
| [parser.py:632](../src/parser.py#L632) | error | `parse_type_func` | `` "unexpected annotation in parameter list (an annotation goes before the type: `x: @%s T`)" % x['kind'] `` |
| [parser.py:634](../src/parser.py#L634) | error | `parse_type_func` | `"unexpected token '%s' in parameter list" % self.ctok()` |
| [parser.py:651](../src/parser.py#L651) | error | `parse_type_func` | `"expected -> return type"` |
| [parser.py:677](../src/parser.py#L677) | error | `_parse_type_atom` | `"expected type expr"` |
| [parser.py:850](../src/parser.py#L850) | error | `expr_value_3` | `"required parentheses"` |
| [parser.py:938](../src/parser.py#L938) | error | `expr_value_4` | `"required parentheses"` |
| [parser.py:1101](../src/parser.py#L1101) | error | `expr_value_6` | `"value construction split across lines: the value must start on the line of its type"` |
| [parser.py:1215](../src/parser.py#L1215) | error | `parse_args` | `"expected ')' token"` |
| [parser.py:1234](../src/parser.py#L1234) | error | `parse_args` | `"expected identifier"` |
| [parser.py:1255](../src/parser.py#L1255) | error | `parse_args` | `"expected ')' token"` |
| [parser.py:1361](../src/parser.py#L1361) | error | `parse_value_array` | `"expected ']' (unexpected end of file)"` |
| [parser.py:1415](../src/parser.py#L1415) | error | `parse_value_record` | `"expected '}' (unexpected end of file)"` |
| [parser.py:1511](../src/parser.py#L1511) | error | `parse_value_string` | `"expected exactly 2 hex digits after \\x"` |
| [parser.py:1520](../src/parser.py#L1520) | error | `parse_value_string` | `"expected '{' after \\u"` |
| [parser.py:1529](../src/parser.py#L1529) | error | `parse_value_string` | `"expected \\u{H...H} with 1-6 hex digits"` |
| [parser.py:1538](../src/parser.py#L1538) | error | `parse_value_string` | `"\\u{%s} is outside the Unicode range (max 10FFFF)" % cod` |
| [parser.py:1844](../src/parser.py#L1844) | error | `expr_value_term` | `"unexpected token '%s'" % tokstr` |
| [parser.py:2079](../src/parser.py#L2079) | error | `stmt_block` | `"expected '}' (unexpected end of file)"` |
| [parser.py:2080](../src/parser.py#L2080) | note | `stmt_block` | `"to match this '{'"` |
| [parser.py:2239](../src/parser.py#L2239) | error | `parse_def_func` | `"expected ':' token"` |
| [parser.py:2241](../src/parser.py#L2241) | warning | `parse_def_func` | `"function signature should be preceded by ':' — write 'func %s: (...) -> ...'" % id['str']` |
| [parser.py:2282](../src/parser.py#L2282) | error | `parse_stmt_field` | `"invalid field definition: expected 'name: Type', got type '%s'" % self.ctok()` |
| [parser.py:2301](../src/parser.py#L2301) | warning | `parse_stmt_field` | `"missing ':' before type"` |
| [parser.py:2383](../src/parser.py#L2383) | error | `parse_def_type` | `"expected type expr"` |
| [parser.py:2592](../src/parser.py#L2592) | error | `parse` | `"unexpected token '%s'" % self.ctok()` |
| [parser.py:2602](../src/parser.py#L2602) | error | `parse` | `"%s cannot have any access level modifier" % x['kind']` |

### src/backend/c11.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [backend/c11.py:673](../src/backend/c11.py#L673) | error | `do_cvalue_from_fixed` | `"FixedX -> FloatX requires floating point (-fnofp)"` |
| [backend/c11.py:746](../src/backend/c11.py#L746) | error | `do_cvalue_literal_with_type` | `"str_value_literal not implemented for %s" % str(t)` |
| [backend/c11.py:1354](../src/backend/c11.py#L1354) | error | `do_cvalue_cons_fixed` | `"FloatX -> FixedX at runtime requires floating point (-fnofp)"` |
| [backend/c11.py:2031](../src/backend/c11.py#L2031) | error | `do_cvalue` | `"value undef in C backend"` |
| [backend/c11.py:2034](../src/backend/c11.py#L2034) | error | `do_cvalue` | `"value bad in C backend"` |
| [backend/c11.py:2456](../src/backend/c11.py#L2456) | warning | `warn_alignment_below_natural` | `"@alignment(%d) is below the natural alignment %d of the type; C ignores it, the variable stays aligned to %d" % (n, natural, natural)` |
| [backend/c11.py:3485](../src/backend/c11.py#L3485) | fatal | `copy_runtime_headers` | `"runtime header not found: %s" % src` |
| [backend/c11.py:3597](../src/backend/c11.py#L3597) | error | `do_cvalue_mem` | `"attempt to load non aggregate"` |

### src/value/cons.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [value/cons.py:71](../src/value/cons.py#L71) | error | `cons_can` | `"cannot construct value of incompleted type"` |
| [value/cons.py:74](../src/value/cons.py#L74) | info | `cons_can` | `str(to)` |
| [value/cons.py:142](../src/value/cons.py#L142) | error | `value_cons_implicit_check` | `"type error2"` |
| [value/cons.py:150](../src/value/cons.py#L150) | error | `value_cons_implicit_check` | `` "cannot implicitly construct `%s` from `%s`\n" % (t.to_str(), v.type.to_str()) `` |
| [value/cons.py:171](../src/value/cons.py#L171) | info | `value_cons_explicit` | `"explicit cons from the same type"` |
| [value/cons.py:175](../src/value/cons.py#L175) | error | `value_cons_explicit` | `"cannot construct '%s' from '%s' value" % (t.to_str(), from_type.to_str())` |
| [value/cons.py:193](../src/value/cons.py#L193) | error | `value_cons_default` | `"cannot select default type for value with generic type"` |

### src/backend/llvm.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [backend/llvm.py:315](../src/backend/llvm.py#L315) | error | `llvm_value_undef` | `"undefined value in llvm backend"` |
| [backend/llvm.py:705](../src/backend/llvm.py#L705) | info | `llvm_print_value` | `"<llvm::unknown_value_kind '%s'>" % k` |
| [backend/llvm.py:2547](../src/backend/llvm.py#L2547) | info | `do_eval_string` | `"do_eval_string??"` |
| [backend/llvm.py:2657](../src/backend/llvm.py#L2657) | error | `do_eval_union` | `"LLVM backend: a global union initialised through a field " "other than its most aligned one is not supported yet"` |
| [backend/llvm.py:2733](../src/backend/llvm.py#L2733) | error | `do_eval_literal` | `"do_eval_literal: unknown literal"` |
| [backend/llvm.py:2899](../src/backend/llvm.py#L2899) | error | `do_eval` | `"llvm do_eval cannot eval (%s) value" % 'k'` |

### src/lexer.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [lexer.py:217](../src/lexer.py#L217) | error | `doId` | `"identifier '%s' contains non-ASCII characters" % s` |
| [lexer.py:272](../src/lexer.py#L272) | error | `doNumber` | `"hexadecimal literal cannot have a fractional part"` |
| [lexer.py:274](../src/lexer.py#L274) | error | `doNumber` | `"number literal has more than one '.'"` |
| [lexer.py:276](../src/lexer.py#L276) | error | `doNumber` | `"expected digit after '.' in number literal"` |
| [lexer.py:354](../src/lexer.py#L354) | error | `doString` | `"unexpected EOF in a string literal"` |
| [lexer.py:440](../src/lexer.py#L440) | error | `doBlockComment` | `"unexpected EOF in a block comment"` |

### src/value/int.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [value/int.py:41](../src/value/int.py#L41) | error | `frac_special_to_int` | `"integer overflow"` |
| [value/int.py:42](../src/value/int.py#L42) | info | `frac_special_to_int` | `` "attempt to construct `%s` from `%s`" % (t.to_str(), v.type.to_str()) `` |
| [value/int.py:45](../src/value/int.py#L45) | error | `frac_special_to_int` | `` "cannot construct `%s` from %s" % (t.to_str(), what) `` |
| [value/int.py:121](../src/value/int.py#L121) | error | `value_int_cons` | `"integer overflow"` |
| [value/int.py:122](../src/value/int.py#L122) | info | `value_int_cons` | `` "attempt to construct `%s` from `%s`" % (t.to_str(), v.type.to_str()) `` |

### src/main.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [main.py:51](../src/main.py#L51) | fatal | `main` | `"no input files\n"` |
| [main.py:62](../src/main.py#L62) | fatal | `main` | `"required path to library"` |
| [main.py:104](../src/main.py#L104) | fatal | `do_file` | `"file \"%s\" not found" % src_name` |
| [main.py:120](../src/main.py#L120) | fatal | `do_file` | `"backend not specified (cfg: backend.default)"` |

### src/value/nat.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [value/nat.py:76](../src/value/nat.py#L76) | error | `value_nat_cons` | `"integer overflow"` |
| [value/nat.py:77](../src/value/nat.py#L77) | info | `value_nat_cons` | `` "attempt to construct `%s` from negative `%s`" % (t.to_str(), v.type.to_str()) `` |
| [value/nat.py:79](../src/value/nat.py#L79) | error | `value_nat_cons` | `"integer overflow"` |
| [value/nat.py:80](../src/value/nat.py#L80) | info | `value_nat_cons` | `` "attempt to construct `%s` from `%s`" % (t.to_str(), v.type.to_str()) `` |

### src/value/integer.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [value/integer.py:43](../src/value/integer.py#L43) | error | `generic_from_const` | `` "cannot construct `%s` from run-time value" % name `` |
| [value/integer.py:44](../src/value/integer.py#L44) | info | `generic_from_const` | `"only a compile-time constant can become generic"` |
| [value/integer.py:49](../src/value/integer.py#L49) | error | `generic_from_const` | `` "cannot construct `%s` from %s" % (name, what) `` |

### src/hlir/types.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [hlir/types.py:2155](../src/hlir/types.py#L2155) | info | `print` | `msg` |
| [hlir/types.py:2646](../src/hlir/types.py#L2646) | error | `__init__` | `"undefined field '%s'" % field_id.str` |

### src/value/char.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [value/char.py:52](../src/value/char.py#L52) | error | `value_char_cons` | `"cannot construct %s value from String with length != 1" % t.to_str()` |
| [value/char.py:59](../src/value/char.py#L59) | error | `value_char_cons` | `"cannot construct %s value from String" % t.to_str()` |

### src/value/float.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [value/float.py:56](../src/value/float.py#L56) | error | `value_float_cons` | `"float overflow"` |
| [value/float.py:57](../src/value/float.py#L57) | info | `value_float_cons` | `` "`%s` holds at most %s" % (t.to_str(), str_fractional(float_max(t.width), 64)) `` |

### src/value/word.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [value/word.py:60](../src/value/word.py#L60) | error | `value_word_cons` | `"word overflow"` |
| [value/word.py:63](../src/value/word.py#L63) | error | `value_word_cons` | `"word overflow"` |

### src/backend/modest.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [backend/modest.py:83](../src/backend/modest.py#L83) | fatal | `style_setting` | `"backend.modest.%s: expected 'same-line' or 'next-line', got '%s'" % (name, v)` |

### src/value/array.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [value/array.py:38](../src/value/array.py#L38) | error | `value_array_create` | `"value with unsuitable type"` |

### src/value/fixed.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [value/fixed.py:94](../src/value/fixed.py#L94) | error | `fixed_cons_immediate` | `"fixed point (%d.%d) overflow" % (t.width - t.fraction, t.fraction)` |

## Повторяющиеся сообщения

Одинаковый текст в нескольких местах — кандидаты на объединение/уточнение.

| Сообщение | Раз | Где |
|---|---|---|
| `"redefinition of '%s'" % x['id']['str']` | 5 | [semantic.py:2443](../src/semantic.py#L2443), [semantic.py:2469](../src/semantic.py#L2469), [semantic.py:3214](../src/semantic.py#L3214), [semantic.py:3238](../src/semantic.py#L3238), [semantic.py:3277](../src/semantic.py#L3277) |
| `"integer overflow"` | 4 | [value/int.py:41](../src/value/int.py#L41), [value/int.py:121](../src/value/int.py#L121), [value/nat.py:76](../src/value/nat.py#L76), [value/nat.py:79](../src/value/nat.py#L79) |
| `"unsuitable type"` | 3 | [semantic.py:493](../src/semantic.py#L493), [semantic.py:3105](../src/semantic.py#L3105), [semantic.py:3163](../src/semantic.py#L3163) |
| `"using of an incompleted type"` | 3 | [semantic.py:496](../src/semantic.py#L496), [semantic.py:639](../src/semantic.py#L639), [semantic.py:774](../src/semantic.py#L774) |
| `"annotation '%s' not defined\n" % a['kind']` | 3 | [semantic.py:875](../src/semantic.py#L875), [semantic.py:2773](../src/semantic.py#L2773), [semantic.py:3877](../src/semantic.py#L3877) |
| `"expected '}' (unexpected end of file)"` | 3 | [parser.py:434](../src/parser.py#L434), [parser.py:1415](../src/parser.py#L1415), [parser.py:2079](../src/parser.py#L2079) |
| `` "attempt to construct `%s` from `%s`" % (t.to_str(), v.type.to_str()) `` | 3 | [value/int.py:42](../src/value/int.py#L42), [value/int.py:122](../src/value/int.py#L122), [value/nat.py:80](../src/value/nat.py#L80) |
| `"unsuitable value type '%s' for '%s' operation" % (l.type.to_str(), op)` | 2 | [semantic.py:1006](../src/semantic.py#L1006), [semantic.py:2643](../src/semantic.py#L2643) |
| `"division by zero"` | 2 | [semantic.py:1031](../src/semantic.py#L1031), [semantic.py:1103](../src/semantic.py#L1103) |
| `"float overflow"` | 2 | [semantic.py:1055](../src/semantic.py#L1055), [value/float.py:56](../src/value/float.py#L56) |
| `` "`%s` holds at most %s" % (t.to_str(), str_fractional(float_max(t.width), 64)) `` | 2 | [semantic.py:1056](../src/semantic.py#L1056), [value/float.py:57](../src/value/float.py#L57) |
| `"expected value with signed type"` | 2 | [semantic.py:1236](../src/semantic.py#L1236), [semantic.py:1283](../src/semantic.py#L1283) |
| `"slice index out of bounds"` | 2 | [semantic.py:1953](../src/semantic.py#L1953), [semantic.py:1956](../src/semantic.py#L1956) |
| `"sizeof of an extern type: its size is unknown"` | 2 | [semantic.py:2239](../src/semantic.py#L2239), [semantic.py:2248](../src/semantic.py#L2248) |
| `"attempt to use an uninitialized value"` | 2 | [semantic.py:2366](../src/semantic.py#L2366), [semantic.py:2638](../src/semantic.py#L2638) |
| `"expected lvalue"` | 2 | [semantic.py:2598](../src/semantic.py#L2598), [semantic.py:2630](../src/semantic.py#L2630) |
| `"expected mutable value"` | 2 | [semantic.py:2602](../src/semantic.py#L2602), [semantic.py:2634](../src/semantic.py#L2634) |
| `"expected string literal"` | 2 | [semantic.py:3618](../src/semantic.py#L3618), [semantic.py:4207](../src/semantic.py#L4207) |
| `"Object %s has not attribute %s" % (str(x), step)` | 2 | [semantic.py:3932](../src/semantic.py#L3932), [semantic.py:3942](../src/semantic.py#L3942) |
| `"expected type expr"` | 2 | [parser.py:677](../src/parser.py#L677), [parser.py:2383](../src/parser.py#L2383) |
| `"required parentheses"` | 2 | [parser.py:850](../src/parser.py#L850), [parser.py:938](../src/parser.py#L938) |
| `"expected ')' token"` | 2 | [parser.py:1215](../src/parser.py#L1215), [parser.py:1255](../src/parser.py#L1255) |
| `"word overflow"` | 2 | [value/word.py:60](../src/value/word.py#L60), [value/word.py:63](../src/value/word.py#L63) |

## Приложение: прочие выводы, не через error.py

Отладочные `print()` (часть — с `exit(1)`) в обход `error()` — пользователь увидит дамп без позиции в исходнике:

- [src/value/cons.py:143](../src/value/cons.py#L143)
- [src/value/cons.py:297](../src/value/cons.py#L297)
- [src/backend/c11.py:732](../src/backend/c11.py#L732)
- [src/backend/c11.py:1953](../src/backend/c11.py#L1953)
- [src/backend/c11.py:1956](../src/backend/c11.py#L1956)
- [src/backend/c11.py:3430](../src/backend/c11.py#L3430)
- [src/backend/llvm.py:1964](../src/backend/llvm.py#L1964)
- [src/backend/llvm.py:2717](../src/backend/llvm.py#L2717)
- [src/backend/llvm.py:2883](../src/backend/llvm.py#L2883)
- [src/hlir/types.py:1131](../src/hlir/types.py#L1131)

<!-- {% endraw %} -->
