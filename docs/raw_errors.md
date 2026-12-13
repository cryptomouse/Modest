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
| [src/semantic/expr.py](../src/semantic/expr.py) | 38 |
| [src/parser.py](../src/parser.py) | 34 |
| [src/semantic/define.py](../src/semantic/define.py) | 26 |
| [src/semantic/ops.py](../src/semantic/ops.py) | 18 |
| [src/semantic/statement.py](../src/semantic/statement.py) | 13 |
| [src/semantic/typeexpr.py](../src/semantic/typeexpr.py) | 13 |
| [src/semantic/toplevel.py](../src/semantic/toplevel.py) | 11 |
| [src/backend/c11.py](../src/backend/c11.py) | 8 |
| [src/semantic/call.py](../src/semantic/call.py) | 8 |
| [src/semantic/attrs.py](../src/semantic/attrs.py) | 7 |
| [src/semantic/cons/cons.py](../src/semantic/cons/cons.py) | 7 |
| [src/backend/llvm.py](../src/backend/llvm.py) | 6 |
| [src/lexer.py](../src/lexer.py) | 6 |
| [src/semantic/annotations.py](../src/semantic/annotations.py) | 6 |
| [src/semantic/cons/int.py](../src/semantic/cons/int.py) | 5 |
| [src/main.py](../src/main.py) | 4 |
| [src/semantic/cons/nat.py](../src/semantic/cons/nat.py) | 4 |
| [src/semantic/cons/integer.py](../src/semantic/cons/integer.py) | 3 |
| [src/hlir/types.py](../src/hlir/types.py) | 2 |
| [src/semantic/cons/char.py](../src/semantic/cons/char.py) | 2 |
| [src/semantic/cons/float.py](../src/semantic/cons/float.py) | 2 |
| [src/semantic/cons/word.py](../src/semantic/cons/word.py) | 2 |
| [src/semantic/resolver.py](../src/semantic/resolver.py) | 2 |
| [src/semantic/util.py](../src/semantic/util.py) | 2 |
| [src/backend/modest.py](../src/backend/modest.py) | 1 |
| [src/semantic/builtin.py](../src/semantic/builtin.py) | 1 |
| [src/semantic/cons/array.py](../src/semantic/cons/array.py) | 1 |
| [src/semantic/cons/fixed.py](../src/semantic/cons/fixed.py) | 1 |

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
| [semantic/expr.py:157](../src/semantic/expr.py#L157) | error | `do_value_lengthof_type` | `"expected array type"` |
| [semantic/expr.py:216](../src/semantic/expr.py#L216) | error | `do_rvalue_integral` | `"expected integral value"` |
| [semantic/expr.py:226](../src/semantic/expr.py#L226) | error | `do_rvalue_bool` | `"expected value with Bool type"` |
| [semantic/expr.py:255](../src/semantic/expr.py#L255) | error | `do_value_index` | `"array index must be non-negative"` |
| [semantic/expr.py:260](../src/semantic/expr.py#L260) | error | `do_value_index` | `"cannot index string in runtime"` |
| [semantic/expr.py:267](../src/semantic/expr.py#L267) | error | `do_value_index` | `"string index out of bounds"` |
| [semantic/expr.py:284](../src/semantic/expr.py#L284) | error | `do_value_index` | `"expected array, pointer to array, or string"` |
| [semantic/expr.py:290](../src/semantic/expr.py#L290) | error | `do_value_index` | `"cannot index an array of unsized array"` |
| [semantic/expr.py:294](../src/semantic/expr.py#L294) | error | `do_value_index` | `"cannot index array with generic type in runtime"` |
| [semantic/expr.py:301](../src/semantic/expr.py#L301) | error | `do_value_index` | `"array index out of bounds"` |
| [semantic/expr.py:360](../src/semantic/expr.py#L360) | error | `do_value_slice` | `"expected array or pointer to array"` |
| [semantic/expr.py:367](../src/semantic/expr.py#L367) | error | `do_value_slice` | `"cannot slice array of an unsized array"` |
| [semantic/expr.py:380](../src/semantic/expr.py#L380) | error | `do_value_slice` | `"slice index must be non-negative"` |
| [semantic/expr.py:385](../src/semantic/expr.py#L385) | error | `do_value_slice` | `"empty slice"` |
| [semantic/expr.py:388](../src/semantic/expr.py#L388) | error | `do_value_slice` | `"wrong slice direction"` |
| [semantic/expr.py:396](../src/semantic/expr.py#L396) | error | `do_value_slice` | `"slice index out of bounds"` |
| [semantic/expr.py:399](../src/semantic/expr.py#L399) | error | `do_value_slice` | `"slice index out of bounds"` |
| [semantic/expr.py:432](../src/semantic/expr.py#L432) | error | `do_value_access` | `"unknown value"` |
| [semantic/expr.py:454](../src/semantic/expr.py#L454) | error | `acc` | `"expected record or pointer to record"` |
| [semantic/expr.py:461](../src/semantic/expr.py#L461) | error | `acc` | `"undefined field '%s'" % field_id['str']` |
| [semantic/expr.py:472](../src/semantic/expr.py#L472) | error | `acc` | `"access to private field of record"` |
| [semantic/expr.py:510](../src/semantic/expr.py#L510) | error | `do_value_named` | `"undefined value '%s'" % id_str` |
| [semantic/expr.py:529](../src/semantic/expr.py#L529) | error | `do_value_named` | `"use of incomplete value"` |
| [semantic/expr.py:676](../src/semantic/expr.py#L676) | error | `do_value_sizeof_type` | `"sizeof(<#type_function#>) are forbidden"` |
| [semantic/expr.py:678](../src/semantic/expr.py#L678) | error | `do_value_sizeof_type` | `"sizeof of an extern type: its size is unknown"` |
| [semantic/expr.py:685](../src/semantic/expr.py#L685) | error | `do_value_sizeof_value` | `"sizeof(<#value_function#>) are forbidden"` |
| [semantic/expr.py:687](../src/semantic/expr.py#L687) | error | `do_value_sizeof_value` | `"sizeof of an extern type: its size is unknown"` |
| [semantic/expr.py:694](../src/semantic/expr.py#L694) | error | `do_value_alignof_type` | `"alignof of an extern type: its alignment is unknown"` |
| [semantic/expr.py:763](../src/semantic/expr.py#L763) | error | `do_value_immediate` | `"expected immediate value2"` |
| [semantic/expr.py:776](../src/semantic/expr.py#L776) | error | `do_value_immediate_string` | `"expected string value"` |
| [semantic/expr.py:802](../src/semantic/expr.py#L802) | error | `do_rvalue` | `"attempt to use an uninitialized value"` |
| [semantic/expr.py:861](../src/semantic/expr.py#L861) | error | `do_value` | `"unknown value kind '%s'" % k` |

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
| [semantic/define.py:25](../src/semantic/define.py#L25) | error | `def_type1` | `` "redefinition of builtin type `%s`" % id_str `` |
| [semantic/define.py:123](../src/semantic/define.py#L123) | error | `def_type_common` | `"rec dep!"` |
| [semantic/define.py:127](../src/semantic/define.py#L127) | error | `def_type_common` | `"is_incompleted"` |
| [semantic/define.py:141](../src/semantic/define.py#L141) | error | `def_type_global` | `"type redefinition"` |
| [semantic/define.py:151](../src/semantic/define.py#L151) | error | `error_extern_type_value` | `"value of extern type '%s', use a pointer" % t.to_str()` |
| [semantic/define.py:158](../src/semantic/define.py#L158) | error | `def_type_extern` | `"type declaration without @extern, expected '='"` |
| [semantic/define.py:167](../src/semantic/define.py#L167) | error | `def_type_extern` | `"@extern on a type takes a typedef name, like \"FILE\""` |
| [semantic/define.py:206](../src/semantic/define.py#L206) | error | `process_field_common` | `"type mismatch %s & %s" % (var_type.to_str(), init_value.type.to_str())` |
| [semantic/define.py:216](../src/semantic/define.py#L216) | error | `error_not_exported` | `` "access to private %s `%s.%s`" % (kind, ns, name) `` |
| [semantic/define.py:218](../src/semantic/define.py#L218) | error | `error_not_exported` | `` "%s `%s.%s` is not exported: `%s` includes it without `public`" % (kind, ns, name, ns) `` |
| [semantic/define.py:225](../src/semantic/define.py#L225) | error | `error_private_in_public` | `` "public %s `%s` exposes private type `%s`" % (kind, name, pt.to_str()) `` |
| [semantic/define.py:311](../src/semantic/define.py#L311) | error | `def_const_common` | `"unsuitable type"` |
| [semantic/define.py:364](../src/semantic/define.py#L364) | error | `def_var_common` | `"public variables are forbidden"` |
| [semantic/define.py:373](../src/semantic/define.py#L373) | error | `def_var_common` | `"unsuitable type"` |
| [semantic/define.py:381](../src/semantic/define.py#L381) | error | `def_var_common` | `"initializer in extern variable definition"` |
| [semantic/define.py:384](../src/semantic/define.py#L384) | error | `def_var_common` | `"variable of unsized array type requires an initializer"` |
| [semantic/define.py:424](../src/semantic/define.py#L424) | error | `def_const_global` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic/define.py:435](../src/semantic/define.py#L435) | error | `def_const_global` | `"expected immediate value"` |
| [semantic/define.py:444](../src/semantic/define.py#L444) | error | `def_const_global` | `` "@%s needs a constant of a concrete type, like `const k: Int32 = 4`" % a['kind'] `` |
| [semantic/define.py:456](../src/semantic/define.py#L456) | error | `def_var_global` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic/define.py:470](../src/semantic/define.py#L470) | error | `def_var_global` | `"a global initializer must be a compile-time expression"` |
| [semantic/define.py:498](../src/semantic/define.py#L498) | error | `def_func1` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic/define.py:499](../src/semantic/define.py#L499) | info | `def_func1` | `"previous definition was here"` |
| [semantic/define.py:610](../src/semantic/define.py#L610) | warning | `def_func2` | `"expected return operator at end"` |
| [semantic/define.py:643](../src/semantic/define.py#L643) | error | `build_func_type` | `"expected a function type"` |
| [semantic/define.py:682](../src/semantic/define.py#L682) | warning | `check_unused_params` | `"parameter '%s' is not used" % p.id.str` |

### src/semantic/ops.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/ops.py:26](../src/semantic/ops.py#L26) | error | `do_value_shift_op` | `"expected word value"` |
| [semantic/ops.py:30](../src/semantic/ops.py#L30) | error | `do_value_shift_op` | `"expected natural or non-negative integer value"` |
| [semantic/ops.py:37](../src/semantic/ops.py#L37) | error | `do_value_shift_op` | `"a literal can only be shifted by a compile-time count"` |
| [semantic/ops.py:38](../src/semantic/ops.py#L38) | info | `do_value_shift_op` | `` "give the literal a type first, e.g. `Word32 0x01 << n`" `` |
| [semantic/ops.py:107](../src/semantic/ops.py#L107) | error | `do_value_bin_op` | `"cannot concat arrays"` |
| [semantic/ops.py:122](../src/semantic/ops.py#L122) | error | `do_value_bin_op` | `"different types '%s' & '%s' in operation" % (l.type.to_str(), r.type.to_str())` |
| [semantic/ops.py:137](../src/semantic/ops.py#L137) | error | `do_value_bin_op` | `"unsuitable value type '%s' for '%s' operation" % (l.type.to_str(), op)` |
| [semantic/ops.py:141](../src/semantic/ops.py#L141) | error | `do_value_bin_op` | `"unsuitable value type '%s' for '%s' operation" % (r.type.to_str(), op)` |
| [semantic/ops.py:145](../src/semantic/ops.py#L145) | error | `do_value_bin_op` | `"cannot implicitly cons to common type '%s' & '%s'" % (l.type.to_str(), r.type.to_str())` |
| [semantic/ops.py:162](../src/semantic/ops.py#L162) | error | `do_value_bin_op` | `"division by zero"` |
| [semantic/ops.py:186](../src/semantic/ops.py#L186) | error | `do_value_bin_op` | `"float overflow"` |
| [semantic/ops.py:187](../src/semantic/ops.py#L187) | info | `do_value_bin_op` | `` "`%s` holds at most %s" % (t.to_str(), str_fractional(float_max(t.width), 64)) `` |
| [semantic/ops.py:193](../src/semantic/ops.py#L193) | error | `do_value_bin_op` | `"fixed point overflow" if t.is_fixed() else "integer overflow"` |
| [semantic/ops.py:233](../src/semantic/ops.py#L233) | error | `do_bin_immediate` | `"division by zero"` |
| [semantic/ops.py:266](../src/semantic/ops.py#L266) | error | `do_value_unary_check` | `"unsuitable value type '%s' for '%s' operation" % (v.type.to_str(), op)` |
| [semantic/ops.py:315](../src/semantic/ops.py#L315) | error | `do_value_bitwise_not_op` | `"expected non-negative integer value"` |
| [semantic/ops.py:364](../src/semantic/ops.py#L364) | error | `do_value_neg_op` | `"expected value with signed type"` |
| [semantic/ops.py:411](../src/semantic/ops.py#L411) | error | `do_value_pos_op` | `"expected value with signed type"` |

### src/semantic/statement.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/statement.py:13](../src/semantic/statement.py#L13) | error | `do_stmt_let` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic/statement.py:38](../src/semantic/statement.py#L38) | error | `do_stmt_var` | `"redefinition of '%s'" % x['id']['str']` |
| [semantic/statement.py:101](../src/semantic/statement.py#L101) | error | `do_stmt_return` | `"expected return value"` |
| [semantic/statement.py:109](../src/semantic/statement.py#L109) | error | `do_stmt_type` | `"type declaration is allowed only at the top level, with @extern"` |
| [semantic/statement.py:140](../src/semantic/statement.py#L140) | error | `do_stmt_again` | `` "`again` outside of a loop" `` |
| [semantic/statement.py:147](../src/semantic/statement.py#L147) | error | `do_stmt_break` | `` "`break` outside of a loop" `` |
| [semantic/statement.py:160](../src/semantic/statement.py#L160) | error | `do_stmt_assign` | `"expected lvalue"` |
| [semantic/statement.py:164](../src/semantic/statement.py#L164) | error | `do_stmt_assign` | `"expected mutable value"` |
| [semantic/statement.py:191](../src/semantic/statement.py#L191) | error | `do_stmt_assign_op` | `"expected lvalue"` |
| [semantic/statement.py:195](../src/semantic/statement.py#L195) | error | `do_stmt_assign_op` | `"expected mutable value"` |
| [semantic/statement.py:199](../src/semantic/statement.py#L199) | error | `do_stmt_assign_op` | `"attempt to use an uninitialized value"` |
| [semantic/statement.py:204](../src/semantic/statement.py#L204) | error | `do_stmt_assign_op` | `"unsuitable value type '%s' for '%s' operation" % (l.type.to_str(), op)` |
| [semantic/statement.py:218](../src/semantic/statement.py#L218) | error | `do_stmt_assign_op` | `"cannot assign '%s' to '%s'" % (v.type.to_str(), l.type.to_str())` |

### src/semantic/typeexpr.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/typeexpr.py:21](../src/semantic/typeexpr.py#L21) | error | `do_field` | `"unsuitable type"` |
| [semantic/typeexpr.py:71](../src/semantic/typeexpr.py#L71) | error | `do_type_named` | `"via import is forbidden"` |
| [semantic/typeexpr.py:77](../src/semantic/typeexpr.py#L77) | error | `do_type_named` | `"module '%s' not found" % left_id_str` |
| [semantic/typeexpr.py:83](../src/semantic/typeexpr.py#L83) | error | `do_type_named` | `"unknown namespace"` |
| [semantic/typeexpr.py:93](../src/semantic/typeexpr.py#L93) | error | `do_type_named` | `"undefined type2"` |
| [semantic/typeexpr.py:113](../src/semantic/typeexpr.py#L113) | error | `do_type_named` | `"undefined type"` |
| [semantic/typeexpr.py:132](../src/semantic/typeexpr.py#L132) | error | `change_type_layout` | `"unsupported layout"` |
| [semantic/typeexpr.py:174](../src/semantic/typeexpr.py#L174) | error | `do_type_array` | `"array of an extern type, use a pointer"` |
| [semantic/typeexpr.py:190](../src/semantic/typeexpr.py#L190) | error | `do_type_array` | `"non local VLA are forbidden"` |
| [semantic/typeexpr.py:234](../src/semantic/typeexpr.py#L234) | error | `do_type_record` | `"redefinition of '%s' field" % field_id_str` |
| [semantic/typeexpr.py:262](../src/semantic/typeexpr.py#L262) | error | `check_no_vla` | `"VLA in %s is forbidden" % where` |
| [semantic/typeexpr.py:282](../src/semantic/typeexpr.py#L282) | error | `do_type_func` | `"forbidden param type"` |
| [semantic/typeexpr.py:296](../src/semantic/typeexpr.py#L296) | error | `do_type_func` | `"forbidden retval type"` |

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
| [semantic/toplevel.py:419](../src/semantic/toplevel.py#L419) | error | `def_global` | `"@extern and @alias cannot be used together"` |

### src/backend/c11.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [backend/c11.py:673](../src/backend/c11.py#L673) | error | `do_cvalue_from_fixed` | `"FixedX -> FloatX requires floating point (-fnofp)"` |
| [backend/c11.py:746](../src/backend/c11.py#L746) | error | `do_cvalue_literal_with_type` | `"str_value_literal not implemented for %s" % str(t)` |
| [backend/c11.py:1354](../src/backend/c11.py#L1354) | error | `do_cvalue_cons_fixed` | `"FloatX -> FixedX at runtime requires floating point (-fnofp)"` |
| [backend/c11.py:2052](../src/backend/c11.py#L2052) | error | `do_cvalue` | `"value undef in C backend"` |
| [backend/c11.py:2055](../src/backend/c11.py#L2055) | error | `do_cvalue` | `"value bad in C backend"` |
| [backend/c11.py:2477](../src/backend/c11.py#L2477) | warning | `warn_alignment_below_natural` | `"@alignment(%d) is below the natural alignment %d of the type; C ignores it, the variable stays aligned to %d" % (n, natural, natural)` |
| [backend/c11.py:3608](../src/backend/c11.py#L3608) | fatal | `copy_runtime_headers` | `"runtime header not found: %s" % src` |
| [backend/c11.py:3720](../src/backend/c11.py#L3720) | error | `do_cvalue_mem` | `"attempt to load non aggregate"` |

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

### src/semantic/attrs.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/attrs.py:16](../src/semantic/attrs.py#L16) | fatal | `getObjAttrByPath` | `"Object %s has not attribute %s" % (str(x), step)` |
| [semantic/attrs.py:26](../src/semantic/attrs.py#L26) | fatal | `setObjAttrByPath` | `"Object %s has not attribute %s" % (str(x), step)` |
| [semantic/attrs.py:62](../src/semantic/attrs.py#L62) | error | `def_set_placement` | `"duplicate @%s" % kind` |
| [semantic/attrs.py:90](../src/semantic/attrs.py#L90) | error | `do_alignment` | `"expected integer constant"` |
| [semantic/attrs.py:100](../src/semantic/attrs.py#L100) | error | `def_add_annotation_alias` | `"@alias on a declaration, use @extern for a symbol defined elsewhere"` |
| [semantic/attrs.py:114](../src/semantic/attrs.py#L114) | error | `def_add_annotation_extern` | `"@extern on a definition, use @alias to rename a symbol defined here"` |
| [semantic/attrs.py:123](../src/semantic/attrs.py#L123) | error | `def_add_annotation_extern` | `"bare @extern together with a named one"` |

### src/semantic/cons/cons.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/cons.py:69](../src/semantic/cons/cons.py#L69) | error | `cons_can` | `"cannot construct value of incompleted type"` |
| [semantic/cons/cons.py:72](../src/semantic/cons/cons.py#L72) | info | `cons_can` | `str(to)` |
| [semantic/cons/cons.py:140](../src/semantic/cons/cons.py#L140) | error | `value_cons_implicit_check` | `"type error2"` |
| [semantic/cons/cons.py:148](../src/semantic/cons/cons.py#L148) | error | `value_cons_implicit_check` | `` "cannot implicitly construct `%s` from `%s`\n" % (t.to_str(), v.type.to_str()) `` |
| [semantic/cons/cons.py:169](../src/semantic/cons/cons.py#L169) | info | `value_cons_explicit` | `"explicit cons from the same type"` |
| [semantic/cons/cons.py:173](../src/semantic/cons/cons.py#L173) | error | `value_cons_explicit` | `"cannot construct '%s' from '%s' value" % (t.to_str(), from_type.to_str())` |
| [semantic/cons/cons.py:191](../src/semantic/cons/cons.py#L191) | error | `value_cons_default` | `"cannot select default type for value with generic type"` |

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

### src/semantic/annotations.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/annotations.py:43](../src/semantic/annotations.py#L43) | error | `error` | `msg` |
| [semantic/annotations.py:183](../src/semantic/annotations.py#L183) | error | `ast_annos_not_allowed` | `"@%s is not allowed on a %s" % (kind, for_what)` |
| [semantic/annotations.py:189](../src/semantic/annotations.py#L189) | error | `reject_unknown_annos` | `"annotation '%s' not defined\n" % a['kind']` |
| [semantic/annotations.py:210](../src/semantic/annotations.py#L210) | error | `parse_output_name` | `"unknown backend in @%s, expected \"c11\" or \"llvm\"" % args.kind` |
| [semantic/annotations.py:228](../src/semantic/annotations.py#L228) | error | `def_set_output_names` | `"duplicate @%s without a backend" % a.kind` |
| [semantic/annotations.py:230](../src/semantic/annotations.py#L230) | error | `def_set_output_names` | `"duplicate @%s for backend '%s'" % (a.kind, backend)` |

### src/semantic/cons/int.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/int.py:40](../src/semantic/cons/int.py#L40) | error | `frac_special_to_int` | `"integer overflow"` |
| [semantic/cons/int.py:41](../src/semantic/cons/int.py#L41) | info | `frac_special_to_int` | `` "attempt to construct `%s` from `%s`" % (t.to_str(), v.type.to_str()) `` |
| [semantic/cons/int.py:44](../src/semantic/cons/int.py#L44) | error | `frac_special_to_int` | `` "cannot construct `%s` from %s" % (t.to_str(), what) `` |
| [semantic/cons/int.py:120](../src/semantic/cons/int.py#L120) | error | `value_int_cons` | `"integer overflow"` |
| [semantic/cons/int.py:121](../src/semantic/cons/int.py#L121) | info | `value_int_cons` | `` "attempt to construct `%s` from `%s`" % (t.to_str(), v.type.to_str()) `` |

### src/main.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [main.py:51](../src/main.py#L51) | fatal | `main` | `"no input files\n"` |
| [main.py:62](../src/main.py#L62) | fatal | `main` | `"required path to library"` |
| [main.py:104](../src/main.py#L104) | fatal | `do_file` | `"file \"%s\" not found" % src_name` |
| [main.py:120](../src/main.py#L120) | fatal | `do_file` | `"backend not specified (cfg: backend.default)"` |

### src/semantic/cons/nat.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/nat.py:77](../src/semantic/cons/nat.py#L77) | error | `value_nat_cons` | `"integer overflow"` |
| [semantic/cons/nat.py:78](../src/semantic/cons/nat.py#L78) | info | `value_nat_cons` | `` "attempt to construct `%s` from negative `%s`" % (t.to_str(), v.type.to_str()) `` |
| [semantic/cons/nat.py:80](../src/semantic/cons/nat.py#L80) | error | `value_nat_cons` | `"integer overflow"` |
| [semantic/cons/nat.py:81](../src/semantic/cons/nat.py#L81) | info | `value_nat_cons` | `` "attempt to construct `%s` from `%s`" % (t.to_str(), v.type.to_str()) `` |

### src/semantic/cons/integer.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/integer.py:35](../src/semantic/cons/integer.py#L35) | error | `generic_from_const` | `` "cannot construct `%s` from run-time value" % name `` |
| [semantic/cons/integer.py:36](../src/semantic/cons/integer.py#L36) | info | `generic_from_const` | `"only a compile-time constant can become generic"` |
| [semantic/cons/integer.py:41](../src/semantic/cons/integer.py#L41) | error | `generic_from_const` | `` "cannot construct `%s` from %s" % (name, what) `` |

### src/hlir/types.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [hlir/types.py:2197](../src/hlir/types.py#L2197) | info | `print` | `msg` |
| [hlir/types.py:2728](../src/hlir/types.py#L2728) | error | `__init__` | `"undefined field '%s'" % field_id.str` |

### src/semantic/cons/char.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/char.py:41](../src/semantic/cons/char.py#L41) | error | `value_char_cons` | `"cannot construct %s value from String with length != 1" % t.to_str()` |
| [semantic/cons/char.py:48](../src/semantic/cons/char.py#L48) | error | `value_char_cons` | `"cannot construct %s value from String" % t.to_str()` |

### src/semantic/cons/float.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/float.py:55](../src/semantic/cons/float.py#L55) | error | `value_float_cons` | `"float overflow"` |
| [semantic/cons/float.py:56](../src/semantic/cons/float.py#L56) | info | `value_float_cons` | `` "`%s` holds at most %s" % (t.to_str(), str_fractional(float_max(t.width), 64)) `` |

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
| [semantic/util.py:116](../src/semantic/util.py#L116) | warning | `check_deprecated` | `"using a deprecated %s: %s" % (what, msg)` |
| [semantic/util.py:118](../src/semantic/util.py#L118) | warning | `check_deprecated` | `"using a deprecated %s" % what` |

### src/backend/modest.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [backend/modest.py:83](../src/backend/modest.py#L83) | fatal | `style_setting` | `"backend.modest.%s: expected 'same-line' or 'next-line', got '%s'" % (name, v)` |

### src/semantic/builtin.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/builtin.py:200](../src/semantic/builtin.py#L200) | fatal | `add_choices` | `"config: unknown %s = \"%s\" (expected one of %s)" % (cfg_key, cfg_value, known)` |

### src/semantic/cons/array.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/array.py:39](../src/semantic/cons/array.py#L39) | error | `value_array_create` | `"value with unsuitable type"` |

### src/semantic/cons/fixed.py

| Где | Уровень | Функция | Сообщение |
|---|---|---|---|
| [semantic/cons/fixed.py:45](../src/semantic/cons/fixed.py#L45) | error | `fixed_cons_immediate` | `"fixed point (%d.%d) overflow" % (t.width - t.fraction, t.fraction)` |

## Повторяющиеся сообщения

Одинаковый текст в нескольких местах — кандидаты на объединение/уточнение.

| Сообщение | Раз | Где |
|---|---|---|
| `"redefinition of '%s'" % x['id']['str']` | 5 | [semantic/define.py:424](../src/semantic/define.py#L424), [semantic/define.py:456](../src/semantic/define.py#L456), [semantic/define.py:498](../src/semantic/define.py#L498), [semantic/statement.py:13](../src/semantic/statement.py#L13), [semantic/statement.py:38](../src/semantic/statement.py#L38) |
| `"integer overflow"` | 4 | [semantic/cons/int.py:40](../src/semantic/cons/int.py#L40), [semantic/cons/int.py:120](../src/semantic/cons/int.py#L120), [semantic/cons/nat.py:77](../src/semantic/cons/nat.py#L77), [semantic/cons/nat.py:80](../src/semantic/cons/nat.py#L80) |
| `"expected '}' (unexpected end of file)"` | 3 | [parser.py:434](../src/parser.py#L434), [parser.py:1414](../src/parser.py#L1414), [parser.py:2078](../src/parser.py#L2078) |
| `"unsuitable type"` | 3 | [semantic/define.py:311](../src/semantic/define.py#L311), [semantic/define.py:373](../src/semantic/define.py#L373), [semantic/typeexpr.py:21](../src/semantic/typeexpr.py#L21) |
| `` "attempt to construct `%s` from `%s`" % (t.to_str(), v.type.to_str()) `` | 3 | [semantic/cons/int.py:41](../src/semantic/cons/int.py#L41), [semantic/cons/int.py:121](../src/semantic/cons/int.py#L121), [semantic/cons/nat.py:81](../src/semantic/cons/nat.py#L81) |
| `"slice index out of bounds"` | 2 | [semantic/expr.py:396](../src/semantic/expr.py#L396), [semantic/expr.py:399](../src/semantic/expr.py#L399) |
| `"sizeof of an extern type: its size is unknown"` | 2 | [semantic/expr.py:678](../src/semantic/expr.py#L678), [semantic/expr.py:687](../src/semantic/expr.py#L687) |
| `"attempt to use an uninitialized value"` | 2 | [semantic/expr.py:802](../src/semantic/expr.py#L802), [semantic/statement.py:199](../src/semantic/statement.py#L199) |
| `"expected type expr"` | 2 | [parser.py:677](../src/parser.py#L677), [parser.py:2382](../src/parser.py#L2382) |
| `"required parentheses"` | 2 | [parser.py:850](../src/parser.py#L850), [parser.py:938](../src/parser.py#L938) |
| `"expected ')' token"` | 2 | [parser.py:1214](../src/parser.py#L1214), [parser.py:1254](../src/parser.py#L1254) |
| `"unsuitable value type '%s' for '%s' operation" % (l.type.to_str(), op)` | 2 | [semantic/ops.py:137](../src/semantic/ops.py#L137), [semantic/statement.py:204](../src/semantic/statement.py#L204) |
| `"division by zero"` | 2 | [semantic/ops.py:162](../src/semantic/ops.py#L162), [semantic/ops.py:233](../src/semantic/ops.py#L233) |
| `"float overflow"` | 2 | [semantic/ops.py:186](../src/semantic/ops.py#L186), [semantic/cons/float.py:55](../src/semantic/cons/float.py#L55) |
| `` "`%s` holds at most %s" % (t.to_str(), str_fractional(float_max(t.width), 64)) `` | 2 | [semantic/ops.py:187](../src/semantic/ops.py#L187), [semantic/cons/float.py:56](../src/semantic/cons/float.py#L56) |
| `"expected value with signed type"` | 2 | [semantic/ops.py:364](../src/semantic/ops.py#L364), [semantic/ops.py:411](../src/semantic/ops.py#L411) |
| `"expected lvalue"` | 2 | [semantic/statement.py:160](../src/semantic/statement.py#L160), [semantic/statement.py:191](../src/semantic/statement.py#L191) |
| `"expected mutable value"` | 2 | [semantic/statement.py:164](../src/semantic/statement.py#L164), [semantic/statement.py:195](../src/semantic/statement.py#L195) |
| `"Object %s has not attribute %s" % (str(x), step)` | 2 | [semantic/attrs.py:16](../src/semantic/attrs.py#L16), [semantic/attrs.py:26](../src/semantic/attrs.py#L26) |
| `msg` | 2 | [semantic/annotations.py:43](../src/semantic/annotations.py#L43), [hlir/types.py:2197](../src/hlir/types.py#L2197) |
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
