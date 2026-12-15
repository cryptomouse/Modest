<!-- {% raw %} -->
# Raw errors — обзор сообщений компилятора

Автоматически собранный список всех вызовов `error()`, `fatal()`, `warning()`, `note()`, `info()` из `src/` (кроме самого `src/error.py`). Сообщение приведено как Python-выражение из исходника (f-строки / `%`-форматирование как есть). Закомментированные вызовы не включены. Обновляется скриптом `misc/raw_errors.py`.

## Сводка

| Уровень | Кол-во |
|---|---|
| fatal | 10 |
| error | 194 |
| warning | 10 |
| note | 1 |
| info | 16 |
| **всего** | **231** |

| Файл | Кол-во |
|---|---|
| [src/semantic/expr.py](../src/semantic/expr.py) | 40 |
| [src/parser.py](../src/parser.py) | 34 |
| [src/semantic/define.py](../src/semantic/define.py) | 25 |
| [src/semantic/ops.py](../src/semantic/ops.py) | 18 |
| [src/semantic/statement.py](../src/semantic/statement.py) | 13 |
| [src/semantic/typeexpr.py](../src/semantic/typeexpr.py) | 13 |
| [src/semantic/toplevel.py](../src/semantic/toplevel.py) | 10 |
| [src/backend/c11.py](../src/backend/c11.py) | 8 |
| [src/semantic/call.py](../src/semantic/call.py) | 8 |
| [src/semantic/cons/cons.py](../src/semantic/cons/cons.py) | 8 |
| [src/semantic/attributes.py](../src/semantic/attributes.py) | 7 |
| [src/lexer.py](../src/lexer.py) | 6 |
| [src/backend/llvm.py](../src/backend/llvm.py) | 5 |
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
| [semantic/expr.py:62](../src/semantic/expr.py#L62) | error | `do_value_ref` | `"expected mutable value or function"` |
| [semantic/expr.py:91](../src/semantic/expr.py#L91) | error | `do_value_new` | `"operation new requires value with aggregate type"` |
| [semantic/expr.py:107](../src/semantic/expr.py#L107) | error | `do_value_deref` | `"expected pointer value"` |
| [semantic/expr.py:120](../src/semantic/expr.py#L120) | error | `do_value_deref` | `"cannot dereference a pointer to an extern type"` |
| [semantic/expr.py:123](../src/semantic/expr.py#L123) | error | `do_value_deref` | `"cannot dereference the pointer"` |
| [semantic/expr.py:139](../src/semantic/expr.py#L139) | error | `do_value_lengthof_value` | `"expected value with array type"` |
| [semantic/expr.py:156](../src/semantic/expr.py#L156) | error | `do_value_lengthof_type` | `"expected array type"` |
| [semantic/expr.py:215](../src/semantic/expr.py#L215) | error | `do_rvalue_integral` | `"expected integral value"` |
| [semantic/expr.py:225](../src/semantic/expr.py#L225) | error | `do_rvalue_bool` | `"expected value with Bool type"` |
| [semantic/expr.py:254](../src/semantic/expr.py#L254) | error | `do_value_index` | `"array index must be non-negative"` |
| [semantic/expr.py:259](../src/semantic/expr.py#L259) | error | `do_value_index` | `"cannot index string in runtime"` |
| [semantic/expr.py:266](../src/semantic/expr.py#L266) | error | `do_value_index` | `"string index out of bounds"` |
| [semantic/expr.py:283](../src/semantic/expr.py#L283) | error | `do_value_index` | `"expected array, pointer to array, or string"` |
| [semantic/expr.py:289](../src/semantic/expr.py#L289) | error | `do_value_index` | `"cannot index an array of unsized array"` |
| [semantic/expr.py:293](../src/semantic/expr.py#L293) | error | `do_value_index` | `"cannot index array with generic type in runtime"` |
| [semantic/expr.py:300](../src/semantic/expr.py#L300) | error | `do_value_index` | `"array index out of bounds"` |
| [semantic/expr.py:359](../src/semantic/expr.py#L359) | error | `do_value_slice` | `"expected array or pointer to array"` |
| [semantic/expr.py:366](../src/semantic/expr.py#L366) | error | `do_value_slice` | `"cannot slice array of an unsized array"` |
| [semantic/expr.py:379](../src/semantic/expr.py#L379) | error | `do_value_slice` | `"slice index must be non-negative"` |
| [semantic/expr.py:384](../src/semantic/expr.py#L384) | error | `do_value_slice` | `"empty slice"` |
| [semantic/expr.py:387](../src/semantic/expr.py#L387) | error | `do_value_slice` | `"wrong slice direction"` |
| [semantic/expr.py:395](../src/semantic/expr.py#L395) | error | `do_value_slice` | `"slice index out of bounds"` |
| [semantic/expr.py:398](../src/semantic/expr.py#L398) | error | `do_value_slice` | `"slice index out of bounds"` |
| [semantic/expr.py:431](../src/semantic/expr.py#L431) | error | `do_value_access` | `"unknown value"` |
| [semantic/expr.py:453](../src/semantic/expr.py#L453) | error | `acc` | `"expected record or pointer to record"` |
| [semantic/expr.py:460](../src/semantic/expr.py#L460) | error | `acc` | `"undefined field '%s'" % field_id['str']` |
| [semantic/expr.py:471](../src/semantic/expr.py#L471) | error | `acc` | `"access to private field of record"` |
| [semantic/expr.py:509](../src/semantic/expr.py#L509) | error | `do_value_named` | `"undefined value '%s'" % id_str` |
| [semantic/expr.py:528](../src/semantic/expr.py#L528) | error | `do_value_named` | `"use of incomplete value"` |
| [semantic/expr.py:685](../src/semantic/expr.py#L685) | error | `do_value_sizeof_type` | `"sizeof(<#type_function#>) are forbidden"` |
| [semantic/expr.py:687](../src/semantic/expr.py#L687) | error | `do_value_sizeof_type` | `"sizeof of an extern type: its size is unknown"` |
| [semantic/expr.py:699](../src/semantic/expr.py#L699) | error | `do_value_sizeof_value` | `"sizeof(<#value_function#>) are forbidden"` |
| [semantic/expr.py:701](../src/semantic/expr.py#L701) | error | `do_value_sizeof_value` | `"sizeof of an extern type: its size is unknown"` |
| [semantic/expr.py:713](../src/semantic/expr.py#L713) | error | `do_value_alignof_type` | `"alignof of an extern type: its alignment is unknown"` |
| [semantic/expr.py:738](../src/semantic/expr.py#L738) | error | `do_value_offsetof` | `"expected record type"` |
| [semantic/expr.py:743](../src/semantic/expr.py#L743) | error | `do_value_offsetof` | `"undefined field '%s'" % field_id.str` |
| [semantic/expr.py:804](../src/semantic/expr.py#L804) | error | `do_value_immediate` | `"expected immediate value2"` |
| [semantic/expr.py:817](../src/semantic/expr.py#L817) | error | `do_value_immediate_string` | `"expected string value"` |
| [semantic/expr.py:876](../src/semantic/expr.py#L876) | error | `do_rvalue` | `"attempt to use an uninitialized value"` |
| [semantic/expr.py:935](../src/semantic/expr.py#L935) | error | `do_value` | `"unknown value kind '%s'" % k` |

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
| [semantic/define.py:123](../src/semantic/define.py#L123) | error | `def_type_global` | `"type redefinition"` |
| [semantic/define.py:133](../src/semantic/define.py#L133) | error | `error_extern_type_value` | `"value of extern type '%s', use a pointer" % str_type(t)` |
| [semantic/define.py:140](../src/semantic/define.py#L140) | error | `def_type_extern` | `"type declaration without @extern, expected '='"` |
| [semantic/define.py:149](../src/semantic/define.py#L149) | error | `def_type_extern` | `"@extern on a type takes a typedef name, like \"FILE\""` |
| [semantic/define.py:188](../src/semantic/define.py#L188) | error | `process_field_common` | `"type mismatch %s & %s" % (str_type(var_type), str_type(init_value.type))` |
| [semantic/define.py:199](../src/semantic/define.py#L199) | error | `error_not_exported` | `` "access to private %s `%s.%s`" % (kind, ns, name) `` |
| [semantic/define.py:201](../src/semantic/define.py#L201) | error | `error_not_exported` | `` "%s `%s.%s` is not exported: `%s` includes it without `public`" % (kind, ns, name, ns) `` |
| [semantic/define.py:208](../src/semantic/define.py#L208) | error | `error_private_in_public` | `` "public %s `%s` exposes private type `%s`" % (kind, name, str_type(pt)) `` |
| [semantic/define.py:294](../src/semantic/define.py#L294) | error | `def_const_common` | `"unsuitable type"` |
| [semantic/define.py:347](../src/semantic/define.py#L347) | error | `def_var_common` | `"public variables are forbidden"` |
| [semantic/define.py:356](../src/semantic/define.py#L356) | error | `def_var_common` | `"unsuitable type"` |
| [semantic/define.py:364](../src/semantic/define.py#L364) | error | `def_var_common` | `"initializer in extern variable definition"` |
| [semantic/define.py:369](../src/semantic/define.py#L369) | error | `def_var_common` | `"extern variable of array of unsized arrays type"` |
| [semantic/define.py:373](../src/semantic/define.py#L373) | error | `def_var_common` | `"variable of unsized array type requires an initializer"` |
| [semantic/define.py:427](../src/semantic/define.py#L427) | error | `def_const_global` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic/define.py:438](../src/semantic/define.py#L438) | error | `def_const_global` | `"expected immediate value"` |
| [semantic/define.py:447](../src/semantic/define.py#L447) | error | `def_const_global` | `` "@%s needs a constant of a concrete type, like `const k: Int32 = 4`" % a['kind'] `` |
| [semantic/define.py:459](../src/semantic/define.py#L459) | error | `def_var_global` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic/define.py:473](../src/semantic/define.py#L473) | error | `def_var_global` | `"a global initializer must be a compile-time expression"` |
| [semantic/define.py:500](../src/semantic/define.py#L500) | error | `def_func1` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic/define.py:501](../src/semantic/define.py#L501) | info | `def_func1` | `"previous definition was here"` |
| [semantic/define.py:608](../src/semantic/define.py#L608) | warning | `def_func2` | `"expected return operator at end"` |
| [semantic/define.py:641](../src/semantic/define.py#L641) | error | `build_func_type` | `"expected a function type"` |
| [semantic/define.py:657](../src/semantic/define.py#L657) | warning | `check_unused_params` | `"parameter '%s' is not used" % p.id.str` |

### src/semantic/ops.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/ops.py:29](../src/semantic/ops.py#L29) | error | `do_value_shift_op` | `"expected natural or non-negative integer value"` |
| [semantic/ops.py:35](../src/semantic/ops.py#L35) | error | `do_value_shift_op` | `"a literal can only be shifted by a compile-time count"` |
| [semantic/ops.py:36](../src/semantic/ops.py#L36) | info | `do_value_shift_op` | `` "give the literal a type first, e.g. `Word32 0x01 << n`" `` |
| [semantic/ops.py:57](../src/semantic/ops.py#L57) | error | `expected_word_error` | `"expected word value"` |
| [semantic/ops.py:59](../src/semantic/ops.py#L59) | info | `expected_word_error` | `` "a decimal number is not a bit pattern: write it in hex (`0x1`) or construct a word (`Word32 n`)" `` |
| [semantic/ops.py:131](../src/semantic/ops.py#L131) | error | `do_value_bin_op` | `"cannot concat arrays"` |
| [semantic/ops.py:146](../src/semantic/ops.py#L146) | error | `do_value_bin_op` | `"different types '%s' & '%s' in operation" % (str_type(l.type), str_type(r.type))` |
| [semantic/ops.py:162](../src/semantic/ops.py#L162) | error | `do_value_bin_op` | `"unsuitable value type '%s' for '%s' operation" % (str_type(l.type), op)` |
| [semantic/ops.py:166](../src/semantic/ops.py#L166) | error | `do_value_bin_op` | `"unsuitable value type '%s' for '%s' operation" % (str_type(r.type), op)` |
| [semantic/ops.py:170](../src/semantic/ops.py#L170) | error | `do_value_bin_op` | `"cannot implicitly cons to common type '%s' & '%s'" % (str_type(l.type), str_type(r.type))` |
| [semantic/ops.py:187](../src/semantic/ops.py#L187) | error | `do_value_bin_op` | `"division by zero"` |
| [semantic/ops.py:217](../src/semantic/ops.py#L217) | error | `check_fold_fits` | `"float overflow"` |
| [semantic/ops.py:218](../src/semantic/ops.py#L218) | info | `check_fold_fits` | `` "`%s` holds at most %s" % (str_type(t), str_fractional(float_max(t.width), 64)) `` |
| [semantic/ops.py:223](../src/semantic/ops.py#L223) | error | `check_fold_fits` | `"fixed point overflow" if t.is_fixed() else "integer overflow"` |
| [semantic/ops.py:279](../src/semantic/ops.py#L279) | error | `do_bin_immediate` | `str(e)` |
| [semantic/ops.py:285](../src/semantic/ops.py#L285) | error | `do_value_unary_check` | `"unsuitable value type '%s' for '%s' operation" % (str_type(v.type), op)` |
| [semantic/ops.py:342](../src/semantic/ops.py#L342) | error | `do_value_neg_op` | `"expected value with signed type"` |
| [semantic/ops.py:386](../src/semantic/ops.py#L386) | error | `do_value_pos_op` | `"expected value with signed type"` |

### src/semantic/statement.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/statement.py:14](../src/semantic/statement.py#L14) | error | `do_stmt_let` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic/statement.py:39](../src/semantic/statement.py#L39) | error | `do_stmt_var` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic/statement.py:102](../src/semantic/statement.py#L102) | error | `do_stmt_return` | `"expected return value"` |
| [semantic/statement.py:110](../src/semantic/statement.py#L110) | error | `do_stmt_type` | `"type declaration is allowed only at the top level, with @extern"` |
| [semantic/statement.py:140](../src/semantic/statement.py#L140) | error | `do_stmt_again` | `` "`again` outside of a loop" `` |
| [semantic/statement.py:147](../src/semantic/statement.py#L147) | error | `do_stmt_break` | `` "`break` outside of a loop" `` |
| [semantic/statement.py:160](../src/semantic/statement.py#L160) | error | `do_stmt_assign` | `"expected lvalue"` |
| [semantic/statement.py:164](../src/semantic/statement.py#L164) | error | `do_stmt_assign` | `"expected mutable value"` |
| [semantic/statement.py:191](../src/semantic/statement.py#L191) | error | `do_stmt_assign_op` | `"expected lvalue"` |
| [semantic/statement.py:195](../src/semantic/statement.py#L195) | error | `do_stmt_assign_op` | `"expected mutable value"` |
| [semantic/statement.py:199](../src/semantic/statement.py#L199) | error | `do_stmt_assign_op` | `"attempt to use an uninitialized value"` |
| [semantic/statement.py:204](../src/semantic/statement.py#L204) | error | `do_stmt_assign_op` | `"unsuitable value type '%s' for '%s' operation" % (str_type(l.type), op)` |
| [semantic/statement.py:218](../src/semantic/statement.py#L218) | error | `do_stmt_assign_op` | `"cannot assign '%s' to '%s'" % (str_type(v.type), str_type(l.type))` |

### src/semantic/typeexpr.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/typeexpr.py:21](../src/semantic/typeexpr.py#L21) | error | `do_field` | `"unsuitable type"` |
| [semantic/typeexpr.py:70](../src/semantic/typeexpr.py#L70) | error | `do_type_named` | `"via import is forbidden"` |
| [semantic/typeexpr.py:76](../src/semantic/typeexpr.py#L76) | error | `do_type_named` | `"module '%s' not found" % left_id_str` |
| [semantic/typeexpr.py:82](../src/semantic/typeexpr.py#L82) | error | `do_type_named` | `"unknown namespace"` |
| [semantic/typeexpr.py:92](../src/semantic/typeexpr.py#L92) | error | `do_type_named` | `"undefined type2"` |
| [semantic/typeexpr.py:103](../src/semantic/typeexpr.py#L103) | error | `do_type_named` | `"undefined type"` |
| [semantic/typeexpr.py:122](../src/semantic/typeexpr.py#L122) | error | `change_type_layout` | `"unsupported layout"` |
| [semantic/typeexpr.py:156](../src/semantic/typeexpr.py#L156) | error | `do_type_array` | `"array of an extern type, use a pointer"` |
| [semantic/typeexpr.py:172](../src/semantic/typeexpr.py#L172) | error | `do_type_array` | `"non local VLA are forbidden"` |
| [semantic/typeexpr.py:228](../src/semantic/typeexpr.py#L228) | error | `do_type_record` | `"redefinition of '%s' field" % field_id_str` |
| [semantic/typeexpr.py:256](../src/semantic/typeexpr.py#L256) | error | `check_no_vla` | `"VLA in %s is forbidden" % where` |
| [semantic/typeexpr.py:276](../src/semantic/typeexpr.py#L276) | error | `do_type_func` | `"forbidden param type"` |
| [semantic/typeexpr.py:290](../src/semantic/typeexpr.py#L290) | error | `do_type_func` | `"forbidden retval type"` |

### src/semantic/toplevel.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/toplevel.py:46](../src/semantic/toplevel.py#L46) | error | `do_import` | `"module %s not found" % impline` |
| [semantic/toplevel.py:61](../src/semantic/toplevel.py#L61) | error | `do_import` | `"recursive import detected"` |
| [semantic/toplevel.py:67](../src/semantic/toplevel.py#L67) | fatal | `do_import` | `"recursive import detected '%s'" % abspath` |
| [semantic/toplevel.py:84](../src/semantic/toplevel.py#L84) | fatal | `do_import` | `"cannot import module"` |
| [semantic/toplevel.py:161](../src/semantic/toplevel.py#L161) | warning | `do_directive_pragma` | `"'pragma unsafe' is deprecated: 'unsafe(...)' no longer needs it"` |
| [semantic/toplevel.py:165](../src/semantic/toplevel.py#L165) | error | `do_directive_pragma` | `"expected string literal"` |
| [semantic/toplevel.py:171](../src/semantic/toplevel.py#L171) | error | `do_directive_pragma` | `"unknown pragma '%s'" % id` |
| [semantic/toplevel.py:250](../src/semantic/toplevel.py#L250) | error | `do_directive_module` | `"bad module name \"%s\": expected identifiers separated by '/'" % name` |
| [semantic/toplevel.py:256](../src/semantic/toplevel.py#L256) | error | `do_directive_module` | `"module name \"%s\" does not match the file name: expected it to end in \"%s\"" % (name, state.csem.hlir.id)` |
| [semantic/toplevel.py:307](../src/semantic/toplevel.py#L307) | warning | `process_module` | `"unused import"` |

### src/backend/c11.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [backend/c11.py:867](../src/backend/c11.py#L867) | error | `do_cvalue_from_fixed` | `"FixedX -> FloatX requires floating point (-fnofp)"` |
| [backend/c11.py:950](../src/backend/c11.py#L950) | error | `do_cvalue_literal_with_type` | `"str_value_literal not implemented for %s" % str(t)` |
| [backend/c11.py:1576](../src/backend/c11.py#L1576) | error | `do_cvalue_cons_fixed` | `"FloatX -> FixedX at runtime requires floating point (-fnofp)"` |
| [backend/c11.py:2261](../src/backend/c11.py#L2261) | error | `do_cvalue` | `"value undef in C backend"` |
| [backend/c11.py:2264](../src/backend/c11.py#L2264) | error | `do_cvalue` | `"value bad in C backend"` |
| [backend/c11.py:2690](../src/backend/c11.py#L2690) | warning | `warn_alignment_below_natural` | `"@alignment(%d) is below the natural alignment %d of the type; C ignores it, the variable stays aligned to %d" % (n, natural, natural)` |
| [backend/c11.py:3869](../src/backend/c11.py#L3869) | fatal | `copy_runtime_headers` | `"runtime header not found: %s" % src` |
| [backend/c11.py:3985](../src/backend/c11.py#L3985) | error | `do_cvalue_mem` | `"attempt to load non aggregate"` |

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

### src/semantic/cons/cons.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/cons.py:72](../src/semantic/cons/cons.py#L72) | error | `cons_can` | `"cannot construct value of incompleted type"` |
| [semantic/cons/cons.py:75](../src/semantic/cons/cons.py#L75) | info | `cons_can` | `str(to)` |
| [semantic/cons/cons.py:140](../src/semantic/cons/cons.py#L140) | info | `info_number_into_word` | `` "a decimal number is not bits: write it in hex (`0x0`) or construct the word (`%s n`)" % str_type(to) `` |
| [semantic/cons/cons.py:150](../src/semantic/cons/cons.py#L150) | error | `value_cons_implicit_check` | `"type error2"` |
| [semantic/cons/cons.py:158](../src/semantic/cons/cons.py#L158) | error | `value_cons_implicit_check` | `` "cannot implicitly construct `%s` from `%s`" % (str_type(t), str_type(v.type)) `` |
| [semantic/cons/cons.py:180](../src/semantic/cons/cons.py#L180) | info | `value_cons_explicit` | `"explicit cons from the same type"` |
| [semantic/cons/cons.py:184](../src/semantic/cons/cons.py#L184) | error | `value_cons_explicit` | `"cannot construct '%s' from '%s' value" % (str_type(t), str_type(from_type))` |
| [semantic/cons/cons.py:202](../src/semantic/cons/cons.py#L202) | error | `value_cons_default` | `"cannot select default type for value with generic type"` |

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

### src/lexer.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [lexer.py:217](../src/lexer.py#L217) | error | `doId` | `"identifier '%s' contains non-ASCII characters" % s` |
| [lexer.py:272](../src/lexer.py#L272) | error | `doNumber` | `"hexadecimal literal cannot have a fractional part"` |
| [lexer.py:274](../src/lexer.py#L274) | error | `doNumber` | `"number literal has more than one '.'"` |
| [lexer.py:276](../src/lexer.py#L276) | error | `doNumber` | `"expected digit after '.' in number literal"` |
| [lexer.py:354](../src/lexer.py#L354) | error | `doString` | `"unexpected EOF in a string literal"` |
| [lexer.py:440](../src/lexer.py#L440) | error | `doBlockComment` | `"unexpected EOF in a block comment"` |

### src/backend/llvm.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [backend/llvm.py:412](../src/backend/llvm.py#L412) | error | `value_undef` | `"undefined value in llvm backend"` |
| [backend/llvm.py:520](../src/backend/llvm.py#L520) | info | `lval` | `"<llvm::unknown_value_kind '%s'>" % k` |
| [backend/llvm.py:2482](../src/backend/llvm.py#L2482) | error | `do_eval_union` | `"LLVM backend: a global union initialised through a field " "other than its most aligned one is not supported yet"` |
| [backend/llvm.py:2557](../src/backend/llvm.py#L2557) | error | `do_eval_literal` | `"do_eval_literal: unknown literal"` |
| [backend/llvm.py:2725](../src/backend/llvm.py#L2725) | error | `do_eval` | `"llvm do_eval cannot eval (%s) value" % 'k'` |

### src/semantic/cons/int.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/int.py:41](../src/semantic/cons/int.py#L41) | error | `frac_special_to_int` | `"integer overflow"` |
| [semantic/cons/int.py:42](../src/semantic/cons/int.py#L42) | info | `frac_special_to_int` | `` "attempt to construct `%s` from `%s`" % (str_type(t), str_type(v.type)) `` |
| [semantic/cons/int.py:45](../src/semantic/cons/int.py#L45) | error | `frac_special_to_int` | `` "cannot construct `%s` from %s" % (str_type(t), what) `` |
| [semantic/cons/int.py:124](../src/semantic/cons/int.py#L124) | error | `value_int_cons` | `"integer overflow"` |
| [semantic/cons/int.py:125](../src/semantic/cons/int.py#L125) | info | `value_int_cons` | `` "attempt to construct `%s` from `%s`" % (str_type(t), str_type(v.type)) `` |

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
| [semantic/cons/nat.py:76](../src/semantic/cons/nat.py#L76) | error | `value_nat_cons` | `"integer overflow"` |
| [semantic/cons/nat.py:77](../src/semantic/cons/nat.py#L77) | info | `value_nat_cons` | `` "attempt to construct `%s` from negative `%s`" % (str_type(t), str_type(v.type)) `` |
| [semantic/cons/nat.py:79](../src/semantic/cons/nat.py#L79) | error | `value_nat_cons` | `"integer overflow"` |
| [semantic/cons/nat.py:80](../src/semantic/cons/nat.py#L80) | info | `value_nat_cons` | `` "attempt to construct `%s` from `%s`" % (str_type(t), str_type(v.type)) `` |

### src/semantic/cons/integer.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/integer.py:37](../src/semantic/cons/integer.py#L37) | error | `generic_from_const` | `` "cannot construct `%s` from run-time value" % name `` |
| [semantic/cons/integer.py:38](../src/semantic/cons/integer.py#L38) | info | `generic_from_const` | `"only a compile-time constant can become generic"` |
| [semantic/cons/integer.py:43](../src/semantic/cons/integer.py#L43) | error | `generic_from_const` | `` "cannot construct `%s` from %s" % (name, what) `` |

### src/semantic/cons/char.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/char.py:42](../src/semantic/cons/char.py#L42) | error | `value_char_cons` | `"cannot construct %s value from String with length != 1" % str_type(t)` |
| [semantic/cons/char.py:49](../src/semantic/cons/char.py#L49) | error | `value_char_cons` | `"cannot construct %s value from String" % str_type(t)` |

### src/semantic/cons/float.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/float.py:57](../src/semantic/cons/float.py#L57) | error | `value_float_cons` | `"float overflow"` |
| [semantic/cons/float.py:58](../src/semantic/cons/float.py#L58) | info | `value_float_cons` | `` "`%s` holds at most %s" % (str_type(t), str_fractional(float_max(t.width), 64)) `` |

### src/semantic/cons/word.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/word.py:59](../src/semantic/cons/word.py#L59) | error | `value_word_cons` | `"word overflow"` |
| [semantic/cons/word.py:62](../src/semantic/cons/word.py#L62) | error | `value_word_cons` | `"word overflow"` |

### src/semantic/resolver.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/resolver.py:223](../src/semantic/resolver.py#L223) | error | `error_incompleted_type` | `"using of an incompleted type"` |
| [semantic/resolver.py:281](../src/semantic/resolver.py#L281) | error | `error_cycle` | `"'%s' depends on itself: %s" % (entity.name, " -> ".join(cycle_chain(entity)))` |

### src/semantic/util.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/util.py:86](../src/semantic/util.py#L86) | warning | `check_deprecated` | `"using a deprecated %s: %s" % (what, msg)` |
| [semantic/util.py:88](../src/semantic/util.py#L88) | warning | `check_deprecated` | `"using a deprecated %s" % what` |

### src/backend/modest.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [backend/modest.py:68](../src/backend/modest.py#L68) | fatal | `style_setting` | `"backend.modest.%s: expected 'same-line' or 'next-line', got '%s'" % (name, v)` |

### src/printer.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [printer.py:734](../src/printer.py#L734) | info | `value_dump` | `msg` |

### src/semantic/builtin.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/builtin.py:183](../src/semantic/builtin.py#L183) | fatal | `add_choices` | `"config: unknown %s = \"%s\" (expected one of %s)" % (cfg_key, cfg_value, known)` |

### src/semantic/cons/array.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/array.py:27](../src/semantic/cons/array.py#L27) | error | `value_array_create` | `"value with unsuitable type"` |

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
| `"redefinition of '%s'" % x['id']['str']` | 5 | [semantic/define.py:427](../src/semantic/define.py#L427), [semantic/define.py:459](../src/semantic/define.py#L459), [semantic/define.py:500](../src/semantic/define.py#L500), [semantic/statement.py:14](../src/semantic/statement.py#L14), [semantic/statement.py:39](../src/semantic/statement.py#L39) |
| `"integer overflow"` | 4 | [semantic/cons/int.py:41](../src/semantic/cons/int.py#L41), [semantic/cons/int.py:124](../src/semantic/cons/int.py#L124), [semantic/cons/nat.py:76](../src/semantic/cons/nat.py#L76), [semantic/cons/nat.py:79](../src/semantic/cons/nat.py#L79) |
| `"expected '}' (unexpected end of file)"` | 3 | [parser.py:434](../src/parser.py#L434), [parser.py:1414](../src/parser.py#L1414), [parser.py:2078](../src/parser.py#L2078) |
| `"unsuitable type"` | 3 | [semantic/define.py:294](../src/semantic/define.py#L294), [semantic/define.py:356](../src/semantic/define.py#L356), [semantic/typeexpr.py:21](../src/semantic/typeexpr.py#L21) |
| `` "attempt to construct `%s` from `%s`" % (str_type(t), str_type(v.type)) `` | 3 | [semantic/cons/int.py:42](../src/semantic/cons/int.py#L42), [semantic/cons/int.py:125](../src/semantic/cons/int.py#L125), [semantic/cons/nat.py:80](../src/semantic/cons/nat.py#L80) |
| `"slice index out of bounds"` | 2 | [semantic/expr.py:395](../src/semantic/expr.py#L395), [semantic/expr.py:398](../src/semantic/expr.py#L398) |
| `"sizeof of an extern type: its size is unknown"` | 2 | [semantic/expr.py:687](../src/semantic/expr.py#L687), [semantic/expr.py:701](../src/semantic/expr.py#L701) |
| `"attempt to use an uninitialized value"` | 2 | [semantic/expr.py:876](../src/semantic/expr.py#L876), [semantic/statement.py:199](../src/semantic/statement.py#L199) |
| `"expected type expr"` | 2 | [parser.py:677](../src/parser.py#L677), [parser.py:2382](../src/parser.py#L2382) |
| `"required parentheses"` | 2 | [parser.py:850](../src/parser.py#L850), [parser.py:938](../src/parser.py#L938) |
| `"expected ')' token"` | 2 | [parser.py:1214](../src/parser.py#L1214), [parser.py:1254](../src/parser.py#L1254) |
| `"unsuitable value type '%s' for '%s' operation" % (str_type(l.type), op)` | 2 | [semantic/ops.py:162](../src/semantic/ops.py#L162), [semantic/statement.py:204](../src/semantic/statement.py#L204) |
| `"float overflow"` | 2 | [semantic/ops.py:217](../src/semantic/ops.py#L217), [semantic/cons/float.py:57](../src/semantic/cons/float.py#L57) |
| `` "`%s` holds at most %s" % (str_type(t), str_fractional(float_max(t.width), 64)) `` | 2 | [semantic/ops.py:218](../src/semantic/ops.py#L218), [semantic/cons/float.py:58](../src/semantic/cons/float.py#L58) |
| `"expected value with signed type"` | 2 | [semantic/ops.py:342](../src/semantic/ops.py#L342), [semantic/ops.py:386](../src/semantic/ops.py#L386) |
| `"expected lvalue"` | 2 | [semantic/statement.py:160](../src/semantic/statement.py#L160), [semantic/statement.py:191](../src/semantic/statement.py#L191) |
| `"expected mutable value"` | 2 | [semantic/statement.py:164](../src/semantic/statement.py#L164), [semantic/statement.py:195](../src/semantic/statement.py#L195) |
| `msg` | 2 | [semantic/annotations.py:37](../src/semantic/annotations.py#L37), [printer.py:734](../src/printer.py#L734) |
| `"word overflow"` | 2 | [semantic/cons/word.py:59](../src/semantic/cons/word.py#L59), [semantic/cons/word.py:62](../src/semantic/cons/word.py#L62) |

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
