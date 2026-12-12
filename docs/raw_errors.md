<!-- {% raw %} -->
# Raw errors — обзор сообщений компилятора

Автоматически собранный список всех вызовов `error()`, `fatal()`, `warning()`, `note()`, `info()` из `src/` (кроме самого `src/error.py`). Сообщение приведено как Python-выражение из исходника (f-строки / `%`-форматирование как есть). Закомментированные вызовы не включены. Обновляется скриптом `misc/raw_errors.py`.

## Сводка

| Уровень | Кол-во |
|---|---|
| fatal | 11 |
| error | 196 |
| warning | 10 |
| note | 1 |
| info | 15 |
| **всего** | **233** |

| Файл | Кол-во |
|---|---|
| [src/semantic.py](../src/semantic.py) | 137 |
| [src/parser.py](../src/parser.py) | 34 |
| [src/backend/c11.py](../src/backend/c11.py) | 8 |
| [src/value/cons.py](../src/value/cons.py) | 7 |
| [src/annotations.py](../src/annotations.py) | 6 |
| [src/backend/llvm.py](../src/backend/llvm.py) | 6 |
| [src/lexer.py](../src/lexer.py) | 6 |
| [src/value/int.py](../src/value/int.py) | 5 |
| [src/main.py](../src/main.py) | 4 |
| [src/value/nat.py](../src/value/nat.py) | 4 |
| [src/value/integer.py](../src/value/integer.py) | 3 |
| [src/hlir/types.py](../src/hlir/types.py) | 2 |
| [src/resolver.py](../src/resolver.py) | 2 |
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
| [semantic.py:406](../src/semantic.py#L406) | fatal | `add_choices` | `"config: unknown %s = \"%s\" (expected one of %s)" % (cfg_key, cfg_value, known)` |
| [semantic.py:494](../src/semantic.py#L494) | error | `do_field` | `"unsuitable type"` |
| [semantic.py:547](../src/semantic.py#L547) | error | `do_type_named` | `"via import is forbidden"` |
| [semantic.py:553](../src/semantic.py#L553) | error | `do_type_named` | `"module '%s' not found" % left_id_str` |
| [semantic.py:559](../src/semantic.py#L559) | error | `do_type_named` | `"unknown namespace"` |
| [semantic.py:569](../src/semantic.py#L569) | error | `do_type_named` | `"undefined type2"` |
| [semantic.py:590](../src/semantic.py#L590) | error | `do_type_named` | `"undefined type"` |
| [semantic.py:609](../src/semantic.py#L609) | error | `change_type_layout` | `"unsupported layout"` |
| [semantic.py:651](../src/semantic.py#L651) | error | `do_type_array` | `"array of an extern type, use a pointer"` |
| [semantic.py:668](../src/semantic.py#L668) | error | `do_type_array` | `"non local VLA are forbidden"` |
| [semantic.py:709](../src/semantic.py#L709) | error | `do_type_record` | `"redefinition of '%s' field" % field_id_str` |
| [semantic.py:737](../src/semantic.py#L737) | error | `check_no_vla` | `"VLA in %s is forbidden" % where` |
| [semantic.py:758](../src/semantic.py#L758) | error | `do_type_func` | `"forbidden param type"` |
| [semantic.py:772](../src/semantic.py#L772) | error | `do_type_func` | `"forbidden retval type"` |
| [semantic.py:878](../src/semantic.py#L878) | error | `do_value_shift_op` | `"expected word value"` |
| [semantic.py:882](../src/semantic.py#L882) | error | `do_value_shift_op` | `"expected natural or non-negative integer value"` |
| [semantic.py:889](../src/semantic.py#L889) | error | `do_value_shift_op` | `"a literal can only be shifted by a compile-time count"` |
| [semantic.py:890](../src/semantic.py#L890) | info | `do_value_shift_op` | `` "give the literal a type first, e.g. `Word32 0x01 << n`" `` |
| [semantic.py:960](../src/semantic.py#L960) | error | `do_value_bin_op` | `"cannot concat arrays"` |
| [semantic.py:975](../src/semantic.py#L975) | error | `do_value_bin_op` | `"different types '%s' & '%s' in operation" % (l.type.to_str(), r.type.to_str())` |
| [semantic.py:990](../src/semantic.py#L990) | error | `do_value_bin_op` | `"unsuitable value type '%s' for '%s' operation" % (l.type.to_str(), op)` |
| [semantic.py:994](../src/semantic.py#L994) | error | `do_value_bin_op` | `"unsuitable value type '%s' for '%s' operation" % (r.type.to_str(), op)` |
| [semantic.py:998](../src/semantic.py#L998) | error | `do_value_bin_op` | `"cannot implicitly cons to common type '%s' & '%s'" % (l.type.to_str(), r.type.to_str())` |
| [semantic.py:1015](../src/semantic.py#L1015) | error | `do_value_bin_op` | `"division by zero"` |
| [semantic.py:1039](../src/semantic.py#L1039) | error | `do_value_bin_op` | `"float overflow"` |
| [semantic.py:1040](../src/semantic.py#L1040) | info | `do_value_bin_op` | `` "`%s` holds at most %s" % (t.to_str(), str_fractional(float_max(t.width), 64)) `` |
| [semantic.py:1046](../src/semantic.py#L1046) | error | `do_value_bin_op` | `"fixed point overflow" if t.is_fixed() else "integer overflow"` |
| [semantic.py:1087](../src/semantic.py#L1087) | error | `do_bin_immediate` | `"division by zero"` |
| [semantic.py:1121](../src/semantic.py#L1121) | error | `do_value_unary_check` | `"unsuitable value type '%s' for '%s' operation" % (v.type.to_str(), op)` |
| [semantic.py:1170](../src/semantic.py#L1170) | error | `do_value_bitwise_not_op` | `"expected non-negative integer value"` |
| [semantic.py:1220](../src/semantic.py#L1220) | error | `do_value_neg_op` | `"expected value with signed type"` |
| [semantic.py:1267](../src/semantic.py#L1267) | error | `do_value_pos_op` | `"expected value with signed type"` |
| [semantic.py:1313](../src/semantic.py#L1313) | error | `do_value_ref` | `"expected mutable value or function"` |
| [semantic.py:1342](../src/semantic.py#L1342) | error | `do_value_new` | `"operation new requires value with aggregate type"` |
| [semantic.py:1361](../src/semantic.py#L1361) | error | `do_value_deref` | `"expected pointer value"` |
| [semantic.py:1374](../src/semantic.py#L1374) | error | `do_value_deref` | `"cannot dereference a pointer to an extern type"` |
| [semantic.py:1377](../src/semantic.py#L1377) | error | `do_value_deref` | `"cannot dereference the pointer"` |
| [semantic.py:1395](../src/semantic.py#L1395) | error | `do_value_lengthof_value` | `"expected value with array type"` |
| [semantic.py:1412](../src/semantic.py#L1412) | error | `do_value_lengthof_type` | `"expected array type"` |
| [semantic.py:1496](../src/semantic.py#L1496) | error | `do_value_call` | `"expected function or pointer to function"` |
| [semantic.py:1506](../src/semantic.py#L1506) | error | `do_value_call` | `"too many arguments"` |
| [semantic.py:1547](../src/semantic.py#L1547) | error | `do_value_call` | `"unknown argument '%s'" % a['key']['str']` |
| [semantic.py:1567](../src/semantic.py#L1567) | error | `do_value_call` | `"positional argument follows keyword argument"` |
| [semantic.py:1582](../src/semantic.py#L1582) | error | `do_value_call` | `"unspecified parameter '%s'" % p_id_str` |
| [semantic.py:1589](../src/semantic.py#L1589) | error | `do_value_call` | `"not enough arguments"` |
| [semantic.py:1611](../src/semantic.py#L1611) | warning | `do_value_call` | `"extra argument with generic type"` |
| [semantic.py:1694](../src/semantic.py#L1694) | info | `ct_call` | `"in compile-time call of '%s'" % fn.id.str` |
| [semantic.py:1777](../src/semantic.py#L1777) | error | `do_rvalue_integral` | `"expected integral value"` |
| [semantic.py:1787](../src/semantic.py#L1787) | error | `do_rvalue_bool` | `"expected value with Bool type"` |
| [semantic.py:1817](../src/semantic.py#L1817) | error | `do_value_index` | `"array index must be non-negative"` |
| [semantic.py:1822](../src/semantic.py#L1822) | error | `do_value_index` | `"cannot index string in runtime"` |
| [semantic.py:1829](../src/semantic.py#L1829) | error | `do_value_index` | `"string index out of bounds"` |
| [semantic.py:1846](../src/semantic.py#L1846) | error | `do_value_index` | `"expected array, pointer to array, or string"` |
| [semantic.py:1852](../src/semantic.py#L1852) | error | `do_value_index` | `"cannot index an array of unsized array"` |
| [semantic.py:1856](../src/semantic.py#L1856) | error | `do_value_index` | `"cannot index array with generic type in runtime"` |
| [semantic.py:1863](../src/semantic.py#L1863) | error | `do_value_index` | `"array index out of bounds"` |
| [semantic.py:1922](../src/semantic.py#L1922) | error | `do_value_slice` | `"expected array or pointer to array"` |
| [semantic.py:1929](../src/semantic.py#L1929) | error | `do_value_slice` | `"cannot slice array of an unsized array"` |
| [semantic.py:1942](../src/semantic.py#L1942) | error | `do_value_slice` | `"slice index must be non-negative"` |
| [semantic.py:1947](../src/semantic.py#L1947) | error | `do_value_slice` | `"empty slice"` |
| [semantic.py:1950](../src/semantic.py#L1950) | error | `do_value_slice` | `"wrong slice direction"` |
| [semantic.py:1958](../src/semantic.py#L1958) | error | `do_value_slice` | `"slice index out of bounds"` |
| [semantic.py:1961](../src/semantic.py#L1961) | error | `do_value_slice` | `"slice index out of bounds"` |
| [semantic.py:1997](../src/semantic.py#L1997) | error | `do_value_access` | `"unknown value"` |
| [semantic.py:2019](../src/semantic.py#L2019) | error | `acc` | `"expected record or pointer to record"` |
| [semantic.py:2026](../src/semantic.py#L2026) | error | `acc` | `"undefined field '%s'" % field_id['str']` |
| [semantic.py:2037](../src/semantic.py#L2037) | error | `acc` | `"access to private field of record"` |
| [semantic.py:2077](../src/semantic.py#L2077) | error | `do_value_named` | `"undefined value '%s'" % id_str` |
| [semantic.py:2097](../src/semantic.py#L2097) | error | `do_value_named` | `"use of incomplete value"` |
| [semantic.py:2247](../src/semantic.py#L2247) | error | `do_value_sizeof_type` | `"sizeof(<#type_function#>) are forbidden"` |
| [semantic.py:2249](../src/semantic.py#L2249) | error | `do_value_sizeof_type` | `"sizeof of an extern type: its size is unknown"` |
| [semantic.py:2256](../src/semantic.py#L2256) | error | `do_value_sizeof_value` | `"sizeof(<#value_function#>) are forbidden"` |
| [semantic.py:2258](../src/semantic.py#L2258) | error | `do_value_sizeof_value` | `"sizeof of an extern type: its size is unknown"` |
| [semantic.py:2266](../src/semantic.py#L2266) | error | `do_value_alignof_type` | `"alignof of an extern type: its alignment is unknown"` |
| [semantic.py:2335](../src/semantic.py#L2335) | error | `do_value_immediate` | `"expected immediate value2"` |
| [semantic.py:2348](../src/semantic.py#L2348) | error | `do_value_immediate_string` | `"expected string value"` |
| [semantic.py:2376](../src/semantic.py#L2376) | error | `do_rvalue` | `"attempt to use an uninitialized value"` |
| [semantic.py:2437](../src/semantic.py#L2437) | error | `do_value` | `"unknown value kind '%s'" % k` |
| [semantic.py:2453](../src/semantic.py#L2453) | error | `do_stmt_let` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic.py:2479](../src/semantic.py#L2479) | error | `do_stmt_var` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic.py:2547](../src/semantic.py#L2547) | error | `do_stmt_return` | `"expected return value"` |
| [semantic.py:2556](../src/semantic.py#L2556) | error | `do_stmt_type` | `"type declaration is allowed only at the top level, with @extern"` |
| [semantic.py:2588](../src/semantic.py#L2588) | error | `do_stmt_again` | `` "`again` outside of a loop" `` |
| [semantic.py:2595](../src/semantic.py#L2595) | error | `do_stmt_break` | `` "`break` outside of a loop" `` |
| [semantic.py:2608](../src/semantic.py#L2608) | error | `do_stmt_assign` | `"expected lvalue"` |
| [semantic.py:2612](../src/semantic.py#L2612) | error | `do_stmt_assign` | `"expected mutable value"` |
| [semantic.py:2640](../src/semantic.py#L2640) | error | `do_stmt_assign_op` | `"expected lvalue"` |
| [semantic.py:2644](../src/semantic.py#L2644) | error | `do_stmt_assign_op` | `"expected mutable value"` |
| [semantic.py:2648](../src/semantic.py#L2648) | error | `do_stmt_assign_op` | `"attempt to use an uninitialized value"` |
| [semantic.py:2653](../src/semantic.py#L2653) | error | `do_stmt_assign_op` | `"unsuitable value type '%s' for '%s' operation" % (l.type.to_str(), op)` |
| [semantic.py:2667](../src/semantic.py#L2667) | error | `do_stmt_assign_op` | `"cannot assign '%s' to '%s'" % (v.type.to_str(), l.type.to_str())` |
| [semantic.py:2833](../src/semantic.py#L2833) | error | `def_type1` | `` "redefinition of builtin type `%s`" % id_str `` |
| [semantic.py:2933](../src/semantic.py#L2933) | error | `def_type_common` | `"rec dep!"` |
| [semantic.py:2937](../src/semantic.py#L2937) | error | `def_type_common` | `"is_incompleted"` |
| [semantic.py:2953](../src/semantic.py#L2953) | error | `def_type_global` | `"type redefinition"` |
| [semantic.py:2963](../src/semantic.py#L2963) | error | `error_extern_type_value` | `"value of extern type '%s', use a pointer" % t.to_str()` |
| [semantic.py:2970](../src/semantic.py#L2970) | error | `def_type_extern` | `"type declaration without @extern, expected '='"` |
| [semantic.py:2979](../src/semantic.py#L2979) | error | `def_type_extern` | `"@extern on a type takes a typedef name, like \"FILE\""` |
| [semantic.py:3019](../src/semantic.py#L3019) | error | `process_field_common` | `"type mismatch %s & %s" % (var_type.to_str(), init_value.type.to_str())` |
| [semantic.py:3029](../src/semantic.py#L3029) | error | `error_not_exported` | `` "access to private %s `%s.%s`" % (kind, ns, name) `` |
| [semantic.py:3031](../src/semantic.py#L3031) | error | `error_not_exported` | `` "%s `%s.%s` is not exported: `%s` includes it without `public`" % (kind, ns, name, ns) `` |
| [semantic.py:3038](../src/semantic.py#L3038) | error | `error_private_in_public` | `` "public %s `%s` exposes private type `%s`" % (kind, name, pt.to_str()) `` |
| [semantic.py:3127](../src/semantic.py#L3127) | error | `def_const_common` | `"unsuitable type"` |
| [semantic.py:3181](../src/semantic.py#L3181) | error | `def_var_common` | `"public variables are forbidden"` |
| [semantic.py:3190](../src/semantic.py#L3190) | error | `def_var_common` | `"unsuitable type"` |
| [semantic.py:3198](../src/semantic.py#L3198) | error | `def_var_common` | `"initializer in extern variable definition"` |
| [semantic.py:3201](../src/semantic.py#L3201) | error | `def_var_common` | `"variable of unsized array type requires an initializer"` |
| [semantic.py:3241](../src/semantic.py#L3241) | error | `def_const_global` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic.py:3252](../src/semantic.py#L3252) | error | `def_const_global` | `"expected immediate value"` |
| [semantic.py:3261](../src/semantic.py#L3261) | error | `def_const_global` | `` "@%s needs a constant of a concrete type, like `const k: Int32 = 4`" % a['kind'] `` |
| [semantic.py:3275](../src/semantic.py#L3275) | error | `def_var_global` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic.py:3289](../src/semantic.py#L3289) | error | `def_var_global` | `"a global initializer must be a compile-time expression"` |
| [semantic.py:3322](../src/semantic.py#L3322) | error | `def_func1` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic.py:3323](../src/semantic.py#L3323) | info | `def_func1` | `"previous definition was here"` |
| [semantic.py:3435](../src/semantic.py#L3435) | warning | `def_func2` | `"expected return operator at end"` |
| [semantic.py:3469](../src/semantic.py#L3469) | error | `build_func_type` | `"expected a function type"` |
| [semantic.py:3510](../src/semantic.py#L3510) | warning | `check_unused_params` | `"parameter '%s' is not used" % p.id.str` |
| [semantic.py:3547](../src/semantic.py#L3547) | error | `do_import` | `"module %s not found" % impline` |
| [semantic.py:3562](../src/semantic.py#L3562) | error | `do_import` | `"recursive import detected"` |
| [semantic.py:3568](../src/semantic.py#L3568) | fatal | `do_import` | `"recursive import detected '%s'" % abspath` |
| [semantic.py:3585](../src/semantic.py#L3585) | fatal | `do_import` | `"cannot import module"` |
| [semantic.py:3665](../src/semantic.py#L3665) | warning | `do_directive_pragma` | `"'pragma unsafe' is deprecated: 'unsafe(...)' no longer needs it"` |
| [semantic.py:3669](../src/semantic.py#L3669) | error | `do_directive_pragma` | `"expected string literal"` |
| [semantic.py:3675](../src/semantic.py#L3675) | error | `do_directive_pragma` | `"unknown pragma '%s'" % id` |
| [semantic.py:3758](../src/semantic.py#L3758) | error | `do_directive_module` | `"bad module name \"%s\": expected identifiers separated by '/'" % name` |
| [semantic.py:3764](../src/semantic.py#L3764) | error | `do_directive_module` | `"module name \"%s\" does not match the file name: expected it to end in \"%s\"" % (name, cmodule.id)` |
| [semantic.py:3820](../src/semantic.py#L3820) | warning | `process_module` | `"unised import"` |
| [semantic.py:3952](../src/semantic.py#L3952) | error | `def_global` | `"@extern and @alias cannot be used together"` |
| [semantic.py:4003](../src/semantic.py#L4003) | fatal | `getObjAttrByPath` | `"Object %s has not attribute %s" % (str(x), step)` |
| [semantic.py:4013](../src/semantic.py#L4013) | fatal | `setObjAttrByPath` | `"Object %s has not attribute %s" % (str(x), step)` |
| [semantic.py:4051](../src/semantic.py#L4051) | error | `def_set_placement` | `"duplicate @%s" % kind` |
| [semantic.py:4079](../src/semantic.py#L4079) | error | `do_alignment` | `"expected integer constant"` |
| [semantic.py:4089](../src/semantic.py#L4089) | error | `def_add_annotation_alias` | `"@alias on a declaration, use @extern for a symbol defined elsewhere"` |
| [semantic.py:4103](../src/semantic.py#L4103) | error | `def_add_annotation_extern` | `"@extern on a definition, use @alias to rename a symbol defined here"` |
| [semantic.py:4112](../src/semantic.py#L4112) | error | `def_add_annotation_extern` | `"bare @extern together with a named one"` |
| [semantic.py:4225](../src/semantic.py#L4225) | warning | `check_deprecated` | `"using a deprecated %s: %s" % (what, msg)` |
| [semantic.py:4227](../src/semantic.py#L4227) | warning | `check_deprecated` | `"using a deprecated %s" % what` |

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
| [parser.py:1214](../src/parser.py#L1214) | error | `parse_args` | `"expected ')' token"` |
| [parser.py:1233](../src/parser.py#L1233) | error | `parse_args` | `"expected identifier"` |
| [parser.py:1254](../src/parser.py#L1254) | error | `parse_args` | `"expected ')' token"` |
| [parser.py:1360](../src/parser.py#L1360) | error | `parse_value_array` | `"expected ']' (unexpected end of file)"` |
| [parser.py:1414](../src/parser.py#L1414) | error | `parse_value_record` | `"expected '}' (unexpected end of file)"` |
| [parser.py:1510](../src/parser.py#L1510) | error | `parse_value_string` | `"expected exactly 2 hex digits after \\x"` |
| [parser.py:1519](../src/parser.py#L1519) | error | `parse_value_string` | `"expected '{' after \\u"` |
| [parser.py:1528](../src/parser.py#L1528) | error | `parse_value_string` | `"expected \\u{H...H} with 1-6 hex digits"` |
| [parser.py:1537](../src/parser.py#L1537) | error | `parse_value_string` | `"\\u{%s} is outside the Unicode range (max 10FFFF)" % cod` |
| [parser.py:1843](../src/parser.py#L1843) | error | `expr_value_term` | `"unexpected token '%s'" % tokstr` |
| [parser.py:2078](../src/parser.py#L2078) | error | `stmt_block` | `"expected '}' (unexpected end of file)"` |
| [parser.py:2079](../src/parser.py#L2079) | note | `stmt_block` | `"to match this '{'"` |
| [parser.py:2238](../src/parser.py#L2238) | error | `parse_def_func` | `"expected ':' token"` |
| [parser.py:2240](../src/parser.py#L2240) | warning | `parse_def_func` | `"function signature should be preceded by ':' — write 'func %s: (...) -> ...'" % id['str']` |
| [parser.py:2281](../src/parser.py#L2281) | error | `parse_stmt_field` | `"invalid field definition: expected 'name: Type', got type '%s'" % self.ctok()` |
| [parser.py:2300](../src/parser.py#L2300) | warning | `parse_stmt_field` | `"missing ':' before type"` |
| [parser.py:2382](../src/parser.py#L2382) | error | `parse_def_type` | `"expected type expr"` |
| [parser.py:2592](../src/parser.py#L2592) | error | `parse` | `"unexpected token '%s'" % self.ctok()` |
| [parser.py:2605](../src/parser.py#L2605) | error | `parse` | `"%s must come before the first definition" % x['kind']` |
| [parser.py:2614](../src/parser.py#L2614) | error | `parse` | `"%s cannot have any access level modifier" % x['kind']` |

### src/backend/c11.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [backend/c11.py:673](../src/backend/c11.py#L673) | error | `do_cvalue_from_fixed` | `"FixedX -> FloatX requires floating point (-fnofp)"` |
| [backend/c11.py:746](../src/backend/c11.py#L746) | error | `do_cvalue_literal_with_type` | `"str_value_literal not implemented for %s" % str(t)` |
| [backend/c11.py:1354](../src/backend/c11.py#L1354) | error | `do_cvalue_cons_fixed` | `"FloatX -> FixedX at runtime requires floating point (-fnofp)"` |
| [backend/c11.py:2045](../src/backend/c11.py#L2045) | error | `do_cvalue` | `"value undef in C backend"` |
| [backend/c11.py:2048](../src/backend/c11.py#L2048) | error | `do_cvalue` | `"value bad in C backend"` |
| [backend/c11.py:2470](../src/backend/c11.py#L2470) | warning | `warn_alignment_below_natural` | `"@alignment(%d) is below the natural alignment %d of the type; C ignores it, the variable stays aligned to %d" % (n, natural, natural)` |
| [backend/c11.py:3601](../src/backend/c11.py#L3601) | fatal | `copy_runtime_headers` | `"runtime header not found: %s" % src` |
| [backend/c11.py:3713](../src/backend/c11.py#L3713) | error | `do_cvalue_mem` | `"attempt to load non aggregate"` |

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

### src/annotations.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [annotations.py:49](../src/annotations.py#L49) | error | `error` | `msg` |
| [annotations.py:186](../src/annotations.py#L186) | error | `ast_annos_not_allowed` | `"@%s is not allowed on a %s" % (kind, for_what)` |
| [annotations.py:192](../src/annotations.py#L192) | error | `reject_unknown_annos` | `"annotation '%s' not defined\n" % a['kind']` |
| [annotations.py:213](../src/annotations.py#L213) | error | `parse_output_name` | `"unknown backend in @%s, expected \"c11\" or \"llvm\"" % args.kind` |
| [annotations.py:231](../src/annotations.py#L231) | error | `def_set_output_names` | `"duplicate @%s without a backend" % a.kind` |
| [annotations.py:233](../src/annotations.py#L233) | error | `def_set_output_names` | `"duplicate @%s for backend '%s'" % (a.kind, backend)` |

### src/backend/llvm.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [backend/llvm.py:372](../src/backend/llvm.py#L372) | error | `value_undef` | `"undefined value in llvm backend"` |
| [backend/llvm.py:480](../src/backend/llvm.py#L480) | info | `lval` | `"<llvm::unknown_value_kind '%s'>" % k` |
| [backend/llvm.py:2303](../src/backend/llvm.py#L2303) | info | `do_eval_string` | `"do_eval_string??"` |
| [backend/llvm.py:2413](../src/backend/llvm.py#L2413) | error | `do_eval_union` | `"LLVM backend: a global union initialised through a field " "other than its most aligned one is not supported yet"` |
| [backend/llvm.py:2488](../src/backend/llvm.py#L2488) | error | `do_eval_literal` | `"do_eval_literal: unknown literal"` |
| [backend/llvm.py:2652](../src/backend/llvm.py#L2652) | error | `do_eval` | `"llvm do_eval cannot eval (%s) value" % 'k'` |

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
| [hlir/types.py:2197](../src/hlir/types.py#L2197) | info | `print` | `msg` |
| [hlir/types.py:2708](../src/hlir/types.py#L2708) | error | `__init__` | `"undefined field '%s'" % field_id.str` |

### src/resolver.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [resolver.py:228](../src/resolver.py#L228) | error | `error_incompleted_type` | `"using of an incompleted type"` |
| [resolver.py:289](../src/resolver.py#L289) | error | `error_cycle` | `"'%s' depends on itself: %s" % (entity.name, " -> ".join(cycle_chain(entity)))` |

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
| `"redefinition of '%s'" % x['id']['str']` | 5 | [semantic.py:2453](../src/semantic.py#L2453), [semantic.py:2479](../src/semantic.py#L2479), [semantic.py:3241](../src/semantic.py#L3241), [semantic.py:3275](../src/semantic.py#L3275), [semantic.py:3322](../src/semantic.py#L3322) |
| `"integer overflow"` | 4 | [value/int.py:41](../src/value/int.py#L41), [value/int.py:121](../src/value/int.py#L121), [value/nat.py:76](../src/value/nat.py#L76), [value/nat.py:79](../src/value/nat.py#L79) |
| `"unsuitable type"` | 3 | [semantic.py:494](../src/semantic.py#L494), [semantic.py:3127](../src/semantic.py#L3127), [semantic.py:3190](../src/semantic.py#L3190) |
| `"expected '}' (unexpected end of file)"` | 3 | [parser.py:434](../src/parser.py#L434), [parser.py:1414](../src/parser.py#L1414), [parser.py:2078](../src/parser.py#L2078) |
| `` "attempt to construct `%s` from `%s`" % (t.to_str(), v.type.to_str()) `` | 3 | [value/int.py:42](../src/value/int.py#L42), [value/int.py:122](../src/value/int.py#L122), [value/nat.py:80](../src/value/nat.py#L80) |
| `"unsuitable value type '%s' for '%s' operation" % (l.type.to_str(), op)` | 2 | [semantic.py:990](../src/semantic.py#L990), [semantic.py:2653](../src/semantic.py#L2653) |
| `"division by zero"` | 2 | [semantic.py:1015](../src/semantic.py#L1015), [semantic.py:1087](../src/semantic.py#L1087) |
| `"float overflow"` | 2 | [semantic.py:1039](../src/semantic.py#L1039), [value/float.py:56](../src/value/float.py#L56) |
| `` "`%s` holds at most %s" % (t.to_str(), str_fractional(float_max(t.width), 64)) `` | 2 | [semantic.py:1040](../src/semantic.py#L1040), [value/float.py:57](../src/value/float.py#L57) |
| `"expected value with signed type"` | 2 | [semantic.py:1220](../src/semantic.py#L1220), [semantic.py:1267](../src/semantic.py#L1267) |
| `"slice index out of bounds"` | 2 | [semantic.py:1958](../src/semantic.py#L1958), [semantic.py:1961](../src/semantic.py#L1961) |
| `"sizeof of an extern type: its size is unknown"` | 2 | [semantic.py:2249](../src/semantic.py#L2249), [semantic.py:2258](../src/semantic.py#L2258) |
| `"attempt to use an uninitialized value"` | 2 | [semantic.py:2376](../src/semantic.py#L2376), [semantic.py:2648](../src/semantic.py#L2648) |
| `"expected lvalue"` | 2 | [semantic.py:2608](../src/semantic.py#L2608), [semantic.py:2640](../src/semantic.py#L2640) |
| `"expected mutable value"` | 2 | [semantic.py:2612](../src/semantic.py#L2612), [semantic.py:2644](../src/semantic.py#L2644) |
| `"Object %s has not attribute %s" % (str(x), step)` | 2 | [semantic.py:4003](../src/semantic.py#L4003), [semantic.py:4013](../src/semantic.py#L4013) |
| `"expected type expr"` | 2 | [parser.py:677](../src/parser.py#L677), [parser.py:2382](../src/parser.py#L2382) |
| `"required parentheses"` | 2 | [parser.py:850](../src/parser.py#L850), [parser.py:938](../src/parser.py#L938) |
| `"expected ')' token"` | 2 | [parser.py:1214](../src/parser.py#L1214), [parser.py:1254](../src/parser.py#L1254) |
| `msg` | 2 | [annotations.py:49](../src/annotations.py#L49), [hlir/types.py:2197](../src/hlir/types.py#L2197) |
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
