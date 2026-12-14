<!-- {% raw %} -->
# Raw errors — обзор сообщений компилятора

Автоматически собранный список всех вызовов `error()`, `fatal()`, `warning()`, `note()`, `info()` из `src/` (кроме самого `src/error.py`). Сообщение приведено как Python-выражение из исходника (f-строки / `%`-форматирование как есть). Закомментированные вызовы не включены. Обновляется скриптом `misc/raw_errors.py`.

## Сводка

| Уровень | Кол-во |
|---|---|
| fatal | 10 |
| error | 197 |
| warning | 10 |
| note | 1 |
| info | 15 |
| **всего** | **233** |

| Файл | Кол-во |
|---|---|
| [src/semantic/expr.py](../src/semantic/expr.py) | 40 |
| [src/parser.py](../src/parser.py) | 34 |
| [src/semantic/define.py](../src/semantic/define.py) | 27 |
| [src/semantic/ops.py](../src/semantic/ops.py) | 18 |
| [src/semantic/statement.py](../src/semantic/statement.py) | 13 |
| [src/semantic/typeexpr.py](../src/semantic/typeexpr.py) | 13 |
| [src/semantic/toplevel.py](../src/semantic/toplevel.py) | 10 |
| [src/backend/c11.py](../src/backend/c11.py) | 8 |
| [src/semantic/call.py](../src/semantic/call.py) | 8 |
| [src/semantic/attributes.py](../src/semantic/attributes.py) | 7 |
| [src/semantic/cons/cons.py](../src/semantic/cons/cons.py) | 7 |
| [src/backend/llvm.py](../src/backend/llvm.py) | 6 |
| [src/lexer.py](../src/lexer.py) | 6 |
| [src/semantic/cons/int.py](../src/semantic/cons/int.py) | 5 |
| [src/main.py](../src/main.py) | 4 |
| [src/semantic/annotations.py](../src/semantic/annotations.py) | 4 |
| [src/semantic/cons/nat.py](../src/semantic/cons/nat.py) | 4 |
| [src/semantic/cons/integer.py](../src/semantic/cons/integer.py) | 3 |
| [src/semantic/cons/char.py](../src/semantic/cons/char.py) | 2 |
| [src/semantic/cons/float.py](../src/semantic/cons/float.py) | 2 |
| [src/semantic/cons/word.py](../src/semantic/cons/word.py) | 2 |
| [src/semantic/resolver.py](../src/semantic/resolver.py) | 2 |
| [src/semantic/util.py](../src/semantic/util.py) | 2 |
| [src/backend/modest.py](../src/backend/modest.py) | 1 |
| [src/printer.py](../src/printer.py) | 1 |
| [src/semantic/builtin.py](../src/semantic/builtin.py) | 1 |
| [src/semantic/cons/array.py](../src/semantic/cons/array.py) | 1 |
| [src/semantic/cons/fixed.py](../src/semantic/cons/fixed.py) | 1 |
| [src/settings.py](../src/settings.py) | 1 |

## По файлам

### src/semantic/expr.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/expr.py:60](../src/semantic/expr.py#L60) | error | `do_value_ref` | `"expected mutable value or function"` |
| [semantic/expr.py:89](../src/semantic/expr.py#L89) | error | `do_value_new` | `"operation new requires value with aggregate type"` |
| [semantic/expr.py:108](../src/semantic/expr.py#L108) | error | `do_value_deref` | `"expected pointer value"` |
| [semantic/expr.py:121](../src/semantic/expr.py#L121) | error | `do_value_deref` | `"cannot dereference a pointer to an extern type"` |
| [semantic/expr.py:124](../src/semantic/expr.py#L124) | error | `do_value_deref` | `"cannot dereference the pointer"` |
| [semantic/expr.py:140](../src/semantic/expr.py#L140) | error | `do_value_lengthof_value` | `"expected value with array type"` |
| [semantic/expr.py:160](../src/semantic/expr.py#L160) | error | `do_value_lengthof_type` | `"expected array type"` |
| [semantic/expr.py:222](../src/semantic/expr.py#L222) | error | `do_rvalue_integral` | `"expected integral value"` |
| [semantic/expr.py:232](../src/semantic/expr.py#L232) | error | `do_rvalue_bool` | `"expected value with Bool type"` |
| [semantic/expr.py:261](../src/semantic/expr.py#L261) | error | `do_value_index` | `"array index must be non-negative"` |
| [semantic/expr.py:266](../src/semantic/expr.py#L266) | error | `do_value_index` | `"cannot index string in runtime"` |
| [semantic/expr.py:273](../src/semantic/expr.py#L273) | error | `do_value_index` | `"string index out of bounds"` |
| [semantic/expr.py:290](../src/semantic/expr.py#L290) | error | `do_value_index` | `"expected array, pointer to array, or string"` |
| [semantic/expr.py:296](../src/semantic/expr.py#L296) | error | `do_value_index` | `"cannot index an array of unsized array"` |
| [semantic/expr.py:300](../src/semantic/expr.py#L300) | error | `do_value_index` | `"cannot index array with generic type in runtime"` |
| [semantic/expr.py:307](../src/semantic/expr.py#L307) | error | `do_value_index` | `"array index out of bounds"` |
| [semantic/expr.py:366](../src/semantic/expr.py#L366) | error | `do_value_slice` | `"expected array or pointer to array"` |
| [semantic/expr.py:373](../src/semantic/expr.py#L373) | error | `do_value_slice` | `"cannot slice array of an unsized array"` |
| [semantic/expr.py:386](../src/semantic/expr.py#L386) | error | `do_value_slice` | `"slice index must be non-negative"` |
| [semantic/expr.py:391](../src/semantic/expr.py#L391) | error | `do_value_slice` | `"empty slice"` |
| [semantic/expr.py:394](../src/semantic/expr.py#L394) | error | `do_value_slice` | `"wrong slice direction"` |
| [semantic/expr.py:402](../src/semantic/expr.py#L402) | error | `do_value_slice` | `"slice index out of bounds"` |
| [semantic/expr.py:405](../src/semantic/expr.py#L405) | error | `do_value_slice` | `"slice index out of bounds"` |
| [semantic/expr.py:438](../src/semantic/expr.py#L438) | error | `do_value_access` | `"unknown value"` |
| [semantic/expr.py:460](../src/semantic/expr.py#L460) | error | `acc` | `"expected record or pointer to record"` |
| [semantic/expr.py:467](../src/semantic/expr.py#L467) | error | `acc` | `"undefined field '%s'" % field_id['str']` |
| [semantic/expr.py:478](../src/semantic/expr.py#L478) | error | `acc` | `"access to private field of record"` |
| [semantic/expr.py:516](../src/semantic/expr.py#L516) | error | `do_value_named` | `"undefined value '%s'" % id_str` |
| [semantic/expr.py:535](../src/semantic/expr.py#L535) | error | `do_value_named` | `"use of incomplete value"` |
| [semantic/expr.py:715](../src/semantic/expr.py#L715) | error | `do_value_sizeof_type` | `"sizeof(<#type_function#>) are forbidden"` |
| [semantic/expr.py:717](../src/semantic/expr.py#L717) | error | `do_value_sizeof_type` | `"sizeof of an extern type: its size is unknown"` |
| [semantic/expr.py:729](../src/semantic/expr.py#L729) | error | `do_value_sizeof_value` | `"sizeof(<#value_function#>) are forbidden"` |
| [semantic/expr.py:731](../src/semantic/expr.py#L731) | error | `do_value_sizeof_value` | `"sizeof of an extern type: its size is unknown"` |
| [semantic/expr.py:743](../src/semantic/expr.py#L743) | error | `do_value_alignof_type` | `"alignof of an extern type: its alignment is unknown"` |
| [semantic/expr.py:768](../src/semantic/expr.py#L768) | error | `do_value_offsetof` | `"expected record type"` |
| [semantic/expr.py:773](../src/semantic/expr.py#L773) | error | `do_value_offsetof` | `"undefined field '%s'" % field_id.str` |
| [semantic/expr.py:834](../src/semantic/expr.py#L834) | error | `do_value_immediate` | `"expected immediate value2"` |
| [semantic/expr.py:847](../src/semantic/expr.py#L847) | error | `do_value_immediate_string` | `"expected string value"` |
| [semantic/expr.py:873](../src/semantic/expr.py#L873) | error | `do_rvalue` | `"attempt to use an uninitialized value"` |
| [semantic/expr.py:932](../src/semantic/expr.py#L932) | error | `do_value` | `"unknown value kind '%s'" % k` |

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

### src/semantic/define.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/define.py:27](../src/semantic/define.py#L27) | error | `def_type1` | `` "redefinition of builtin type `%s`" % id_str `` |
| [semantic/define.py:125](../src/semantic/define.py#L125) | error | `def_type_common` | `"rec dep!"` |
| [semantic/define.py:129](../src/semantic/define.py#L129) | error | `def_type_common` | `"is_incompleted"` |
| [semantic/define.py:143](../src/semantic/define.py#L143) | error | `def_type_global` | `"type redefinition"` |
| [semantic/define.py:153](../src/semantic/define.py#L153) | error | `error_extern_type_value` | `"value of extern type '%s', use a pointer" % str_type(t)` |
| [semantic/define.py:160](../src/semantic/define.py#L160) | error | `def_type_extern` | `"type declaration without @extern, expected '='"` |
| [semantic/define.py:169](../src/semantic/define.py#L169) | error | `def_type_extern` | `"@extern on a type takes a typedef name, like \"FILE\""` |
| [semantic/define.py:208](../src/semantic/define.py#L208) | error | `process_field_common` | `"type mismatch %s & %s" % (str_type(var_type), str_type(init_value.type))` |
| [semantic/define.py:218](../src/semantic/define.py#L218) | error | `error_not_exported` | `` "access to private %s `%s.%s`" % (kind, ns, name) `` |
| [semantic/define.py:220](../src/semantic/define.py#L220) | error | `error_not_exported` | `` "%s `%s.%s` is not exported: `%s` includes it without `public`" % (kind, ns, name, ns) `` |
| [semantic/define.py:227](../src/semantic/define.py#L227) | error | `error_private_in_public` | `` "public %s `%s` exposes private type `%s`" % (kind, name, str_type(pt)) `` |
| [semantic/define.py:313](../src/semantic/define.py#L313) | error | `def_const_common` | `"unsuitable type"` |
| [semantic/define.py:366](../src/semantic/define.py#L366) | error | `def_var_common` | `"public variables are forbidden"` |
| [semantic/define.py:375](../src/semantic/define.py#L375) | error | `def_var_common` | `"unsuitable type"` |
| [semantic/define.py:383](../src/semantic/define.py#L383) | error | `def_var_common` | `"initializer in extern variable definition"` |
| [semantic/define.py:388](../src/semantic/define.py#L388) | error | `def_var_common` | `"extern variable of array of unsized arrays type"` |
| [semantic/define.py:392](../src/semantic/define.py#L392) | error | `def_var_common` | `"variable of unsized array type requires an initializer"` |
| [semantic/define.py:432](../src/semantic/define.py#L432) | error | `def_const_global` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic/define.py:443](../src/semantic/define.py#L443) | error | `def_const_global` | `"expected immediate value"` |
| [semantic/define.py:452](../src/semantic/define.py#L452) | error | `def_const_global` | `` "@%s needs a constant of a concrete type, like `const k: Int32 = 4`" % a['kind'] `` |
| [semantic/define.py:464](../src/semantic/define.py#L464) | error | `def_var_global` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic/define.py:478](../src/semantic/define.py#L478) | error | `def_var_global` | `"a global initializer must be a compile-time expression"` |
| [semantic/define.py:506](../src/semantic/define.py#L506) | error | `def_func1` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic/define.py:507](../src/semantic/define.py#L507) | info | `def_func1` | `"previous definition was here"` |
| [semantic/define.py:618](../src/semantic/define.py#L618) | warning | `def_func2` | `"expected return operator at end"` |
| [semantic/define.py:651](../src/semantic/define.py#L651) | error | `build_func_type` | `"expected a function type"` |
| [semantic/define.py:667](../src/semantic/define.py#L667) | warning | `check_unused_params` | `"parameter '%s' is not used" % p.id.str` |

### src/semantic/ops.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/ops.py:29](../src/semantic/ops.py#L29) | error | `do_value_shift_op` | `"expected word value"` |
| [semantic/ops.py:33](../src/semantic/ops.py#L33) | error | `do_value_shift_op` | `"expected natural or non-negative integer value"` |
| [semantic/ops.py:40](../src/semantic/ops.py#L40) | error | `do_value_shift_op` | `"a literal can only be shifted by a compile-time count"` |
| [semantic/ops.py:41](../src/semantic/ops.py#L41) | info | `do_value_shift_op` | `` "give the literal a type first, e.g. `Word32 0x01 << n`" `` |
| [semantic/ops.py:150](../src/semantic/ops.py#L150) | error | `do_value_bin_op` | `"cannot concat arrays"` |
| [semantic/ops.py:165](../src/semantic/ops.py#L165) | error | `do_value_bin_op` | `"different types '%s' & '%s' in operation" % (str_type(l.type), str_type(r.type))` |
| [semantic/ops.py:180](../src/semantic/ops.py#L180) | error | `do_value_bin_op` | `"unsuitable value type '%s' for '%s' operation" % (str_type(l.type), op)` |
| [semantic/ops.py:184](../src/semantic/ops.py#L184) | error | `do_value_bin_op` | `"unsuitable value type '%s' for '%s' operation" % (str_type(r.type), op)` |
| [semantic/ops.py:188](../src/semantic/ops.py#L188) | error | `do_value_bin_op` | `"cannot implicitly cons to common type '%s' & '%s'" % (str_type(l.type), str_type(r.type))` |
| [semantic/ops.py:205](../src/semantic/ops.py#L205) | error | `do_value_bin_op` | `"division by zero"` |
| [semantic/ops.py:225](../src/semantic/ops.py#L225) | error | `do_value_bin_op` | `"float overflow"` |
| [semantic/ops.py:226](../src/semantic/ops.py#L226) | info | `do_value_bin_op` | `` "`%s` holds at most %s" % (str_type(t), str_fractional(float_max(t.width), 64)) `` |
| [semantic/ops.py:231](../src/semantic/ops.py#L231) | error | `do_value_bin_op` | `"fixed point overflow" if t.is_fixed() else "integer overflow"` |
| [semantic/ops.py:293](../src/semantic/ops.py#L293) | error | `do_bin_immediate` | `str(e)` |
| [semantic/ops.py:299](../src/semantic/ops.py#L299) | error | `do_value_unary_check` | `"unsuitable value type '%s' for '%s' operation" % (str_type(v.type), op)` |
| [semantic/ops.py:348](../src/semantic/ops.py#L348) | error | `do_value_bitwise_not_op` | `"expected non-negative integer value"` |
| [semantic/ops.py:397](../src/semantic/ops.py#L397) | error | `do_value_neg_op` | `"expected value with signed type"` |
| [semantic/ops.py:444](../src/semantic/ops.py#L444) | error | `do_value_pos_op` | `"expected value with signed type"` |

### src/semantic/statement.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/statement.py:14](../src/semantic/statement.py#L14) | error | `do_stmt_let` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic/statement.py:39](../src/semantic/statement.py#L39) | error | `do_stmt_var` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic/statement.py:102](../src/semantic/statement.py#L102) | error | `do_stmt_return` | `"expected return value"` |
| [semantic/statement.py:110](../src/semantic/statement.py#L110) | error | `do_stmt_type` | `"type declaration is allowed only at the top level, with @extern"` |
| [semantic/statement.py:141](../src/semantic/statement.py#L141) | error | `do_stmt_again` | `` "`again` outside of a loop" `` |
| [semantic/statement.py:148](../src/semantic/statement.py#L148) | error | `do_stmt_break` | `` "`break` outside of a loop" `` |
| [semantic/statement.py:161](../src/semantic/statement.py#L161) | error | `do_stmt_assign` | `"expected lvalue"` |
| [semantic/statement.py:165](../src/semantic/statement.py#L165) | error | `do_stmt_assign` | `"expected mutable value"` |
| [semantic/statement.py:192](../src/semantic/statement.py#L192) | error | `do_stmt_assign_op` | `"expected lvalue"` |
| [semantic/statement.py:196](../src/semantic/statement.py#L196) | error | `do_stmt_assign_op` | `"expected mutable value"` |
| [semantic/statement.py:200](../src/semantic/statement.py#L200) | error | `do_stmt_assign_op` | `"attempt to use an uninitialized value"` |
| [semantic/statement.py:205](../src/semantic/statement.py#L205) | error | `do_stmt_assign_op` | `"unsuitable value type '%s' for '%s' operation" % (str_type(l.type), op)` |
| [semantic/statement.py:219](../src/semantic/statement.py#L219) | error | `do_stmt_assign_op` | `"cannot assign '%s' to '%s'" % (str_type(v.type), str_type(l.type))` |

### src/semantic/typeexpr.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/typeexpr.py:20](../src/semantic/typeexpr.py#L20) | error | `do_field` | `"unsuitable type"` |
| [semantic/typeexpr.py:69](../src/semantic/typeexpr.py#L69) | error | `do_type_named` | `"via import is forbidden"` |
| [semantic/typeexpr.py:75](../src/semantic/typeexpr.py#L75) | error | `do_type_named` | `"module '%s' not found" % left_id_str` |
| [semantic/typeexpr.py:81](../src/semantic/typeexpr.py#L81) | error | `do_type_named` | `"unknown namespace"` |
| [semantic/typeexpr.py:91](../src/semantic/typeexpr.py#L91) | error | `do_type_named` | `"undefined type2"` |
| [semantic/typeexpr.py:111](../src/semantic/typeexpr.py#L111) | error | `do_type_named` | `"undefined type"` |
| [semantic/typeexpr.py:130](../src/semantic/typeexpr.py#L130) | error | `change_type_layout` | `"unsupported layout"` |
| [semantic/typeexpr.py:172](../src/semantic/typeexpr.py#L172) | error | `do_type_array` | `"array of an extern type, use a pointer"` |
| [semantic/typeexpr.py:188](../src/semantic/typeexpr.py#L188) | error | `do_type_array` | `"non local VLA are forbidden"` |
| [semantic/typeexpr.py:243](../src/semantic/typeexpr.py#L243) | error | `do_type_record` | `"redefinition of '%s' field" % field_id_str` |
| [semantic/typeexpr.py:271](../src/semantic/typeexpr.py#L271) | error | `check_no_vla` | `"VLA in %s is forbidden" % where` |
| [semantic/typeexpr.py:291](../src/semantic/typeexpr.py#L291) | error | `do_type_func` | `"forbidden param type"` |
| [semantic/typeexpr.py:305](../src/semantic/typeexpr.py#L305) | error | `do_type_func` | `"forbidden retval type"` |

### src/semantic/toplevel.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/toplevel.py:47](../src/semantic/toplevel.py#L47) | error | `do_import` | `"module %s not found" % impline` |
| [semantic/toplevel.py:62](../src/semantic/toplevel.py#L62) | error | `do_import` | `"recursive import detected"` |
| [semantic/toplevel.py:68](../src/semantic/toplevel.py#L68) | fatal | `do_import` | `"recursive import detected '%s'" % abspath` |
| [semantic/toplevel.py:85](../src/semantic/toplevel.py#L85) | fatal | `do_import` | `"cannot import module"` |
| [semantic/toplevel.py:162](../src/semantic/toplevel.py#L162) | warning | `do_directive_pragma` | `"'pragma unsafe' is deprecated: 'unsafe(...)' no longer needs it"` |
| [semantic/toplevel.py:166](../src/semantic/toplevel.py#L166) | error | `do_directive_pragma` | `"expected string literal"` |
| [semantic/toplevel.py:172](../src/semantic/toplevel.py#L172) | error | `do_directive_pragma` | `"unknown pragma '%s'" % id` |
| [semantic/toplevel.py:252](../src/semantic/toplevel.py#L252) | error | `do_directive_module` | `"bad module name \"%s\": expected identifiers separated by '/'" % name` |
| [semantic/toplevel.py:258](../src/semantic/toplevel.py#L258) | error | `do_directive_module` | `"module name \"%s\" does not match the file name: expected it to end in \"%s\"" % (name, state.cmodule.id)` |
| [semantic/toplevel.py:313](../src/semantic/toplevel.py#L313) | warning | `process_module` | `"unised import"` |

### src/backend/c11.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [backend/c11.py:673](../src/backend/c11.py#L673) | error | `do_cvalue_from_fixed` | `"FixedX -> FloatX requires floating point (-fnofp)"` |
| [backend/c11.py:746](../src/backend/c11.py#L746) | error | `do_cvalue_literal_with_type` | `"str_value_literal not implemented for %s" % str(t)` |
| [backend/c11.py:1354](../src/backend/c11.py#L1354) | error | `do_cvalue_cons_fixed` | `"FloatX -> FixedX at runtime requires floating point (-fnofp)"` |
| [backend/c11.py:2047](../src/backend/c11.py#L2047) | error | `do_cvalue` | `"value undef in C backend"` |
| [backend/c11.py:2050](../src/backend/c11.py#L2050) | error | `do_cvalue` | `"value bad in C backend"` |
| [backend/c11.py:2472](../src/backend/c11.py#L2472) | warning | `warn_alignment_below_natural` | `"@alignment(%d) is below the natural alignment %d of the type; C ignores it, the variable stays aligned to %d" % (n, natural, natural)` |
| [backend/c11.py:3603](../src/backend/c11.py#L3603) | fatal | `copy_runtime_headers` | `"runtime header not found: %s" % src` |
| [backend/c11.py:3715](../src/backend/c11.py#L3715) | error | `do_cvalue_mem` | `"attempt to load non aggregate"` |

### src/semantic/call.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/call.py:40](../src/semantic/call.py#L40) | error | `do_value_call` | `"expected function or pointer to function"` |
| [semantic/call.py:50](../src/semantic/call.py#L50) | error | `do_value_call` | `"too many arguments"` |
| [semantic/call.py:91](../src/semantic/call.py#L91) | error | `do_value_call` | `"unknown argument '%s'" % a['key']['str']` |
| [semantic/call.py:111](../src/semantic/call.py#L111) | error | `do_value_call` | `"positional argument follows keyword argument"` |
| [semantic/call.py:126](../src/semantic/call.py#L126) | error | `do_value_call` | `"unspecified parameter '%s'" % p_id_str` |
| [semantic/call.py:133](../src/semantic/call.py#L133) | error | `do_value_call` | `"not enough arguments"` |
| [semantic/call.py:155](../src/semantic/call.py#L155) | warning | `do_value_call` | `"extra argument with generic type"` |
| [semantic/call.py:240](../src/semantic/call.py#L240) | info | `ct_call` | `"in compile-time call of '%s'" % fn.id.str` |

### src/semantic/attributes.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/attributes.py:59](../src/semantic/attributes.py#L59) | error | `def_set_linkage` | `"@extern and @alias cannot be used together"` |
| [semantic/attributes.py:71](../src/semantic/attributes.py#L71) | error | `def_set_alias` | `"@alias on a declaration, use @extern for a symbol defined elsewhere"` |
| [semantic/attributes.py:85](../src/semantic/attributes.py#L85) | error | `def_set_extern` | `"@extern on a definition, use @alias to rename a symbol defined here"` |
| [semantic/attributes.py:94](../src/semantic/attributes.py#L94) | error | `def_set_extern` | `"bare @extern together with a named one"` |
| [semantic/attributes.py:115](../src/semantic/attributes.py#L115) | error | `def_set_output_names` | `"duplicate @%s without a backend" % a.kind` |
| [semantic/attributes.py:117](../src/semantic/attributes.py#L117) | error | `def_set_output_names` | `"duplicate @%s for backend '%s'" % (a.kind, backend)` |
| [semantic/attributes.py:138](../src/semantic/attributes.py#L138) | error | `parse_output_name` | `"unknown backend in @%s, expected \"c11\" or \"llvm\"" % args.kind` |

### src/semantic/cons/cons.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/cons.py:70](../src/semantic/cons/cons.py#L70) | error | `cons_can` | `"cannot construct value of incompleted type"` |
| [semantic/cons/cons.py:73](../src/semantic/cons/cons.py#L73) | info | `cons_can` | `str(to)` |
| [semantic/cons/cons.py:141](../src/semantic/cons/cons.py#L141) | error | `value_cons_implicit_check` | `"type error2"` |
| [semantic/cons/cons.py:149](../src/semantic/cons/cons.py#L149) | error | `value_cons_implicit_check` | `` "cannot implicitly construct `%s` from `%s`" % (str_type(t), str_type(v.type)) `` |
| [semantic/cons/cons.py:170](../src/semantic/cons/cons.py#L170) | info | `value_cons_explicit` | `"explicit cons from the same type"` |
| [semantic/cons/cons.py:174](../src/semantic/cons/cons.py#L174) | error | `value_cons_explicit` | `"cannot construct '%s' from '%s' value" % (str_type(t), str_type(from_type))` |
| [semantic/cons/cons.py:192](../src/semantic/cons/cons.py#L192) | error | `value_cons_default` | `"cannot select default type for value with generic type"` |

### src/backend/llvm.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [backend/llvm.py:373](../src/backend/llvm.py#L373) | error | `value_undef` | `"undefined value in llvm backend"` |
| [backend/llvm.py:481](../src/backend/llvm.py#L481) | info | `lval` | `"<llvm::unknown_value_kind '%s'>" % k` |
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

### src/semantic/cons/int.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/int.py:41](../src/semantic/cons/int.py#L41) | error | `frac_special_to_int` | `"integer overflow"` |
| [semantic/cons/int.py:42](../src/semantic/cons/int.py#L42) | info | `frac_special_to_int` | `` "attempt to construct `%s` from `%s`" % (str_type(t), str_type(v.type)) `` |
| [semantic/cons/int.py:45](../src/semantic/cons/int.py#L45) | error | `frac_special_to_int` | `` "cannot construct `%s` from %s" % (str_type(t), what) `` |
| [semantic/cons/int.py:121](../src/semantic/cons/int.py#L121) | error | `value_int_cons` | `"integer overflow"` |
| [semantic/cons/int.py:122](../src/semantic/cons/int.py#L122) | info | `value_int_cons` | `` "attempt to construct `%s` from `%s`" % (str_type(t), str_type(v.type)) `` |

### src/main.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [main.py:51](../src/main.py#L51) | fatal | `main` | `"no input files"` |
| [main.py:62](../src/main.py#L62) | fatal | `main` | `"required path to library"` |
| [main.py:104](../src/main.py#L104) | fatal | `do_file` | `"file \"%s\" not found" % src_name` |
| [main.py:120](../src/main.py#L120) | fatal | `do_file` | `"backend not specified (cfg: backend.default)"` |

### src/semantic/annotations.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/annotations.py:37](../src/semantic/annotations.py#L37) | error | `error` | `msg` |
| [semantic/annotations.py:162](../src/semantic/annotations.py#L162) | error | `pop_anno` | `"duplicate @%s" % kind` |
| [semantic/annotations.py:183](../src/semantic/annotations.py#L183) | error | `ast_annos_not_allowed` | `"@%s is not allowed on a %s" % (kind, for_what)` |
| [semantic/annotations.py:189](../src/semantic/annotations.py#L189) | error | `reject_unknown_annos` | `"annotation '%s' not defined\n" % a['kind']` |

### src/semantic/cons/nat.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/nat.py:78](../src/semantic/cons/nat.py#L78) | error | `value_nat_cons` | `"integer overflow"` |
| [semantic/cons/nat.py:79](../src/semantic/cons/nat.py#L79) | info | `value_nat_cons` | `` "attempt to construct `%s` from negative `%s`" % (str_type(t), str_type(v.type)) `` |
| [semantic/cons/nat.py:81](../src/semantic/cons/nat.py#L81) | error | `value_nat_cons` | `"integer overflow"` |
| [semantic/cons/nat.py:82](../src/semantic/cons/nat.py#L82) | info | `value_nat_cons` | `` "attempt to construct `%s` from `%s`" % (str_type(t), str_type(v.type)) `` |

### src/semantic/cons/integer.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/integer.py:36](../src/semantic/cons/integer.py#L36) | error | `generic_from_const` | `` "cannot construct `%s` from run-time value" % name `` |
| [semantic/cons/integer.py:37](../src/semantic/cons/integer.py#L37) | info | `generic_from_const` | `"only a compile-time constant can become generic"` |
| [semantic/cons/integer.py:42](../src/semantic/cons/integer.py#L42) | error | `generic_from_const` | `` "cannot construct `%s` from %s" % (name, what) `` |

### src/semantic/cons/char.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/char.py:42](../src/semantic/cons/char.py#L42) | error | `value_char_cons` | `"cannot construct %s value from String with length != 1" % str_type(t)` |
| [semantic/cons/char.py:49](../src/semantic/cons/char.py#L49) | error | `value_char_cons` | `"cannot construct %s value from String" % str_type(t)` |

### src/semantic/cons/float.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/float.py:56](../src/semantic/cons/float.py#L56) | error | `value_float_cons` | `"float overflow"` |
| [semantic/cons/float.py:57](../src/semantic/cons/float.py#L57) | info | `value_float_cons` | `` "`%s` holds at most %s" % (str_type(t), str_fractional(float_max(t.width), 64)) `` |

### src/semantic/cons/word.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/word.py:52](../src/semantic/cons/word.py#L52) | error | `value_word_cons` | `"word overflow"` |
| [semantic/cons/word.py:55](../src/semantic/cons/word.py#L55) | error | `value_word_cons` | `"word overflow"` |

### src/semantic/resolver.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/resolver.py:223](../src/semantic/resolver.py#L223) | error | `error_incompleted_type` | `"using of an incompleted type"` |
| [semantic/resolver.py:284](../src/semantic/resolver.py#L284) | error | `error_cycle` | `"'%s' depends on itself: %s" % (entity.name, " -> ".join(cycle_chain(entity)))` |

### src/semantic/util.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/util.py:101](../src/semantic/util.py#L101) | warning | `check_deprecated` | `"using a deprecated %s: %s" % (what, msg)` |
| [semantic/util.py:103](../src/semantic/util.py#L103) | warning | `check_deprecated` | `"using a deprecated %s" % what` |

### src/backend/modest.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [backend/modest.py:68](../src/backend/modest.py#L68) | fatal | `style_setting` | `"backend.modest.%s: expected 'same-line' or 'next-line', got '%s'" % (name, v)` |

### src/printer.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [printer.py:743](../src/printer.py#L743) | info | `value_dump` | `msg` |

### src/semantic/builtin.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/builtin.py:181](../src/semantic/builtin.py#L181) | fatal | `add_choices` | `"config: unknown %s = \"%s\" (expected one of %s)" % (cfg_key, cfg_value, known)` |

### src/semantic/cons/array.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/array.py:40](../src/semantic/cons/array.py#L40) | error | `value_array_create` | `"value with unsuitable type"` |

### src/semantic/cons/fixed.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/fixed.py:45](../src/semantic/cons/fixed.py#L45) | error | `fixed_cons_immediate` | `"fixed point (%d.%d) overflow" % (t.width - t.fraction, t.fraction)` |

### src/settings.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [settings.py:69](../src/settings.py#L69) | fatal | `get_setting` | `"config: setting \"%s\" is not set" % path` |

## Повторяющиеся сообщения

Одинаковый текст в нескольких местах — кандидаты на объединение/уточнение.

| Сообщение | Раз | Где |
|---|---|---|
| `"redefinition of '%s'" % x['id']['str']` | 5 | [semantic/define.py:432](../src/semantic/define.py#L432), [semantic/define.py:464](../src/semantic/define.py#L464), [semantic/define.py:506](../src/semantic/define.py#L506), [semantic/statement.py:14](../src/semantic/statement.py#L14), [semantic/statement.py:39](../src/semantic/statement.py#L39) |
| `"integer overflow"` | 4 | [semantic/cons/int.py:41](../src/semantic/cons/int.py#L41), [semantic/cons/int.py:121](../src/semantic/cons/int.py#L121), [semantic/cons/nat.py:78](../src/semantic/cons/nat.py#L78), [semantic/cons/nat.py:81](../src/semantic/cons/nat.py#L81) |
| `"expected '}' (unexpected end of file)"` | 3 | [parser.py:434](../src/parser.py#L434), [parser.py:1414](../src/parser.py#L1414), [parser.py:2078](../src/parser.py#L2078) |
| `"unsuitable type"` | 3 | [semantic/define.py:313](../src/semantic/define.py#L313), [semantic/define.py:375](../src/semantic/define.py#L375), [semantic/typeexpr.py:20](../src/semantic/typeexpr.py#L20) |
| `` "attempt to construct `%s` from `%s`" % (str_type(t), str_type(v.type)) `` | 3 | [semantic/cons/int.py:42](../src/semantic/cons/int.py#L42), [semantic/cons/int.py:122](../src/semantic/cons/int.py#L122), [semantic/cons/nat.py:82](../src/semantic/cons/nat.py#L82) |
| `"slice index out of bounds"` | 2 | [semantic/expr.py:402](../src/semantic/expr.py#L402), [semantic/expr.py:405](../src/semantic/expr.py#L405) |
| `"sizeof of an extern type: its size is unknown"` | 2 | [semantic/expr.py:717](../src/semantic/expr.py#L717), [semantic/expr.py:731](../src/semantic/expr.py#L731) |
| `"attempt to use an uninitialized value"` | 2 | [semantic/expr.py:873](../src/semantic/expr.py#L873), [semantic/statement.py:200](../src/semantic/statement.py#L200) |
| `"expected type expr"` | 2 | [parser.py:677](../src/parser.py#L677), [parser.py:2382](../src/parser.py#L2382) |
| `"required parentheses"` | 2 | [parser.py:850](../src/parser.py#L850), [parser.py:938](../src/parser.py#L938) |
| `"expected ')' token"` | 2 | [parser.py:1214](../src/parser.py#L1214), [parser.py:1254](../src/parser.py#L1254) |
| `"unsuitable value type '%s' for '%s' operation" % (str_type(l.type), op)` | 2 | [semantic/ops.py:180](../src/semantic/ops.py#L180), [semantic/statement.py:205](../src/semantic/statement.py#L205) |
| `"float overflow"` | 2 | [semantic/ops.py:225](../src/semantic/ops.py#L225), [semantic/cons/float.py:56](../src/semantic/cons/float.py#L56) |
| `` "`%s` holds at most %s" % (str_type(t), str_fractional(float_max(t.width), 64)) `` | 2 | [semantic/ops.py:226](../src/semantic/ops.py#L226), [semantic/cons/float.py:57](../src/semantic/cons/float.py#L57) |
| `"expected value with signed type"` | 2 | [semantic/ops.py:397](../src/semantic/ops.py#L397), [semantic/ops.py:444](../src/semantic/ops.py#L444) |
| `"expected lvalue"` | 2 | [semantic/statement.py:161](../src/semantic/statement.py#L161), [semantic/statement.py:192](../src/semantic/statement.py#L192) |
| `"expected mutable value"` | 2 | [semantic/statement.py:165](../src/semantic/statement.py#L165), [semantic/statement.py:196](../src/semantic/statement.py#L196) |
| `msg` | 2 | [semantic/annotations.py:37](../src/semantic/annotations.py#L37), [printer.py:743](../src/printer.py#L743) |
| `"word overflow"` | 2 | [semantic/cons/word.py:52](../src/semantic/cons/word.py#L52), [semantic/cons/word.py:55](../src/semantic/cons/word.py#L55) |

## Приложение: прочие выводы, не через error.py

Отладочные `print()` (часть — с `exit(1)`) в обход `error()` — пользователь увидит дамп без позиции в исходнике:

- [src/semantic/cons/cons.py:141](../src/semantic/cons/cons.py#L141)
- [src/semantic/cons/cons.py:292](../src/semantic/cons/cons.py#L292)
- [src/backend/c11.py:732](../src/backend/c11.py#L732)
- [src/backend/c11.py:1953](../src/backend/c11.py#L1953)
- [src/backend/c11.py:1956](../src/backend/c11.py#L1956)
- [src/backend/c11.py:3430](../src/backend/c11.py#L3430)
- [src/backend/llvm.py:1964](../src/backend/llvm.py#L1964)
- [src/backend/llvm.py:2717](../src/backend/llvm.py#L2717)
- [src/backend/llvm.py:2883](../src/backend/llvm.py#L2883)
- [src/hlir/types.py:1131](../src/hlir/types.py#L1131)

<!-- {% endraw %} -->
