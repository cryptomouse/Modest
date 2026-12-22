# src/semantic/expr.py
#
# Value expressions: AST value -> HLIR Value (do_value and its cases).

from hlir import *
import layout
from error import *
from parser import (
	AST_VALUE_ID, AST_VALUE_NUMBER, AST_VALUE_STRING, AST_VALUE_RECORD,
	AST_VALUE_ARRAY, AST_VALUE_UNDEFINED, AST_VALUE_BAD, AST_VALUE_OP_LOGIC_OR,
	AST_VALUE_OP_LOGIC_AND, AST_VALUE_OP_LOGIC_NOT, AST_VALUE_OP_BITWISE_AND,
	AST_VALUE_OP_BITWISE_XOR, AST_VALUE_OP_BITWISE_OR, AST_VALUE_OP_BITWISE_NOT,
	AST_VALUE_OP_SHL, AST_VALUE_OP_SHR, AST_VALUE_OP_LT, AST_VALUE_OP_GT,
	AST_VALUE_OP_LE, AST_VALUE_OP_GE, AST_VALUE_OP_EQ, AST_VALUE_OP_NE,
	AST_VALUE_OP_ADD, AST_VALUE_OP_SUB, AST_VALUE_OP_MUL, AST_VALUE_OP_DIV,
	AST_VALUE_OP_REM, AST_VALUE_OP_NEG, AST_VALUE_OP_POS, AST_VALUE_OP_CONS,
	AST_VALUE_OP_DEREF, AST_VALUE_OP_INDEX, AST_VALUE_OP_ACCESS,
	AST_VALUE_OP_CALL, AST_VALUE_OP_REF, AST_VALUE_OP_SLICE,
	AST_VALUE_OP_SUBEXPR, AST_VALUE_OP_NEW, AST_VALUE_OP_UNSAFE,
	AST_VALUE_OP_SIZEOF_TYPE, AST_VALUE_OP_SIZEOF_VALUE,
	AST_VALUE_OP_ALIGNOF_TYPE, AST_VALUE_OP_ALIGNOF_VALUE,
	AST_VALUE_OP_LENGTHOF_TYPE, AST_VALUE_OP_LENGTHOF_VALUE,
	AST_VALUE_OP_OFFSETOF, AST_VALUE_OP_DEFINED_TYPE,
	AST_VALUE_OP_DEFINED_VALUE, AST_VALUE_OP_VA_START, AST_VALUE_OP_VA_ARG,
	AST_VALUE_OP_VA_COPY, AST_VALUE_OP_VA_END,
)
from utils.bits import nbits_for_num
from . import annotations, call, define, ops, resolver, state, systypes, typeexpr, util
from .module import sem_of
from .cons import (
	value_cons_implicit_check, value_cons_explicit, value_array_create,
	value_record_create,
)


def is_good_value_for_ref(v):
	if v.is_access_module():
		return is_good_value_for_ref(v.value)

	if v.is_var() or v.is_func() or v.is_access_record() or v.is_index() or v.is_slice() or v.is_deref():
		return True

	return False


def do_value_ref(x, ctx):
	v = do_value(x['value'], ctx=ctx)

	# FIXIT: Сейчас сам факт того что взяли указатель на переменную считается тем что она инициализирована,
	# что конечно неверно, но пока так. Однажды нужно придумать как проверить судьбу этого указателя.
	util.value_lvalue_root(v).is_initialized = True

	if v.is_bad() or v.is_undefined():
		return v

	ti = x['ti']
	op = x['kind']
	vtype = v.type

	if not is_good_value_for_ref(v):
		if not vtype.is_func() or vtype.is_incompleted():
			error("expected mutable value or function", v.ti)
			return ValueBad(ti=ti)

	nv = ValueRef(v, ti=ti)

	# the address of a part of a global is a link-time constant too, unless
	# the path reads a value: a runtime index or a pointer stepped through
	#   &table[1], &rec.y   ->   linktime
	#   &table[i], &gp[1]   ->   runtime (reads i, gp)
	root = v
	while root.is_access_record() or (root.is_index() and not root.index.is_runtime()):
		if root.left.type.is_pointer():
			break
		root = root.left

	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	if root.is_global():
		nv.stage = HLIR_VALUE_STAGE_LINKTIME

	return nv


def do_value_new(x, ctx):
	v = do_value(x['value'], ctx=ctx)

	if v.is_bad() or v.is_undefined():
		return ValueBad(ti=x['ti'])

	if not v.type.is_aggregate():
		error("operation new requires value with aggregate type", v.ti)
		return ValueBad(ti=x['ti'])

	nv = ValueNew(v)
	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	return nv


def do_value_deref(x, ctx):
	v = do_rvalue(x['value'], ctx=ctx)

	if v.is_bad() or v.is_undefined():
		return v

	vtype = v.type
	if not vtype.is_pointer():
		error("expected pointer value", v.ti)
		return ValueBad(ti=x['ti'])

	# you can't deref:
	#   - pointer to Unit
	#   - pointer to function
	#   - pointer to unsized array
	to = vtype.to
	is_func_ptr = to.is_func()
	is_free_ptr = to.is_free_pointer()
	is_unsized_array_ptr = to.is_unsized_array()
	is_vla = to.is_vla()
	if to.is_opaque():
		error("cannot dereference a pointer to an extern type", v.ti)
		return ValueBad(ti=x['ti'])
	if is_func_ptr or is_free_ptr or is_unsized_array_ptr:# or is_vla:
		error("cannot dereference the pointer", v.ti)
		return ValueBad(ti=x['ti'])

	nv = ValueDeref(v, ti=x['ti'])
	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	return nv


def do_value_lengthof_value(x, ctx):
	ti = x['ti']
	arg = do_value(x['value'], ctx=ctx)

	if arg.is_bad() or arg.is_undefined():
		return arg

	if not (arg.type.is_array() or arg.type.is_string()):
		error("expected value with array type", x['value']['ti'])
		return ValueBad(ti=ti)

	is_vla = arg.type.is_vla()
	length = 0 if is_vla else array_length_of(arg.type, arg)
	nv = ValueLengthofValue(type_for_size(length, is_vla, ti=ti), arg, ti=ti)
	return size_value_fold(nv, length, is_vla)


def do_value_lengthof_type(x, ctx):
	ti = x['ti']
	t = typeexpr.do_type(x['type'], ctx=ctx)

	if t.is_bad(): #or arg.is_undefined():
		return ValueBad(ti=ti)

	if not t.is_array():
		error("expected array type", x['type']['ti'])
		return ValueBad(ti=ti)

	is_vla = t.is_vla()
	length = 0 if is_vla else array_length_of(t)
	nv = ValueLengthofType(type_for_size(length, is_vla, ti=ti), t, ti=ti)
	return size_value_fold(nv, length, is_vla)


def do_value_va_start(x, ctx):
	args = x['values']
	va_list = do_value(args[0], ctx=ctx)
	va_list.is_initialized = True
	last_param = do_rvalue(args[1], ctx=ctx)
	nv = ValueVaStart(typeUnit, va_list, last_param, x['ti'])
	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	return nv


def do_value_va_arg(x, ctx):
	va_list = do_value(x['va_list'], ctx=ctx)
	type = typeexpr.do_type(x['type'], ctx=ctx)
	nv = ValueVaArg(type, va_list, x['ti'])
	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	return nv


def do_value_va_end(x, ctx):
	va_list = do_value(x['value'], ctx=ctx)
	nv = ValueVaEnd(typeUnit, va_list, x['ti'])
	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	return nv


def do_value_va_copy(x, ctx):
	args = x['values']
	va_list0 = do_value(args[0], ctx=ctx)
	va_list1 = do_value(args[1], ctx=ctx)
	va_list0.is_initialized = True
	nv = ValueVaCopy(typeUnit, va_list0, va_list1, x['ti'])
	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	return nv


def do_value_defined_type(x, ctx):
	t = state.csymtab.type_get(x['type']['id'].str)
	return t != None


def do_value_defined_value(x, ctx):
	v = state.csymtab.value_get(x['value']['id'].str)
	return v != None


def do_rvalue_integral(x, ctx):
	rv = do_rvalue(x, ctx=ctx)
	if rv.is_bad() or rv.is_undefined():
		return rv
	if not rv.type.is_integral():
		error("expected integral value", rv.ti)
		return ValueBad(ti=rv.ti)
	return rv


def do_rvalue_bool(x, ctx):
	rv = do_rvalue(x, ctx=ctx)
	if rv.is_bad():
		return rv
	if not rv.type.is_bool():
		error("expected value with Bool type", rv.ti)
		return ValueBad(ti=rv.ti)
	return rv


def do_value_index(x, ctx):
	left = do_value(x['left'], ctx=ctx)
	ti=x['ti']

	if left.is_bad():
		return ValueBad(ti=x['ti'])

	if left.is_undefined():
		return ValueUndefined(Type(x['ti']), x['ti'])

	left_type = left.type
	via_pointer = left_type.is_pointer()

	array_type = left_type
	if via_pointer:
		array_type = left_type.to

	index = do_rvalue_integral(x['index'], ctx=ctx)

	if index.type.is_bad():
		return ValueBad(ti=ti)

	if index.is_immediate():
		if index.asset < 0:
			error("array index must be non-negative", index.ti)
			return ValueBad(ti=ti)

	if array_type.is_string():
		if index.is_runtime():
			error("cannot index string in runtime", ti)
			return ValueBad(ti=ti)

		char_code = 0
		if len(left.asset) > index.asset:
			char_code = ord(left.asset[index.asset])
		else:
			error("string index out of bounds", ti)
			return ValueBad(ti=ti)

		char_width = nbits_for_num(char_code)
		from hlir.defs import type_char_create
		_type = type_char_create(width=char_width, ti=ti)
		nv = ValueIndex(_type, left, index, ti=ti)
		nv.is_initialized = left.is_initialized
		nv.set_asset(char_code)
		nv.stage = HLIR_VALUE_STAGE_COMPILETIME
		return nv

	
	if index.type.is_generic():
		index = value_cons_implicit_check(systypes.Int, index)

	if not (array_type.is_array() or array_type.is_string()):
		error("expected array, pointer to array, or string", left.ti)
		return ValueBad(ti=ti)

	# Can index *[]AnyNonArrayType
	# Can't index *[][]AnyType
	if array_type.is_array_of_unsized_array():
		error("cannot index an array of unsized array", ti)
		return ValueBad(ti=ti)

	if array_type.is_generic() and index.is_runtime():
		error("cannot index array with generic type in runtime", ti)

	# индекс не выходит за массив, если длина массива известна
	# (у *[]T длины нет)
	volume = array_type.volume
	if index.is_immediate() and volume != None and volume.is_immediate():
		if index.asset >= volume.asset:
			error("array index out of bounds", index.ti)
			return ValueBad(ti=ti)


	item_type = array_type.of

	nv = ValueIndex(item_type, left, index, ti=ti)
	nv.is_initialized = left.is_initialized

	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	if not left.type.is_pointer():
		array_type = left.type

		if left.is_immediate() and index.is_immediate():
			index_imm = index.asset

			if index_imm < len(left.asset):
				item = left.asset[index_imm]
			else:
				item = create_default_value(array_type.of, ti=ti)

			Value.cp_immediate(nv, item)
			nv.stage = HLIR_VALUE_STAGE_COMPILETIME
			return nv

	return nv


def do_value_slice(x, ctx):
	ti = x['ti']

	left = do_value(x['left'], ctx=ctx)
	if left.is_bad():
		return ValueBad(ti=x['ti'])

	stage = HLIR_VALUE_STAGE_RUNTIME

	index_from = None
	index_to = None

	if x['index_from'] != None:
		index_from = do_rvalue_integral(x['index_from'], ctx=ctx)
		if index_from.is_bad():
			return ValueBad(ti=ti)
	else:
		index_from = value_integer_create(0, ti=x['ti'])

	if x['index_to'] != None:
		index_to = do_rvalue_integral(x['index_to'], ctx=ctx)
		if index_to.is_bad():
			return ValueBad(ti=ti)


	via_pointer = left.type.is_pointer()
	array_type = left.type
	if via_pointer:
		array_type = left.type.to

	if not array_type.is_array():
		error("expected array or pointer to array", left.ti)
		return ValueBad(ti=x['ti'])


	# Can slice *[]AnyNonArrayType
	# Can't slice *[][]AnyType
	if array_type.is_array_of_unsized_array():
		error("cannot slice array of an unsized array", x['ti'])
		return ValueBad(ti=x['ti'])


	# открытая правая граница ([i:], [:]) — это длина массива (если она известна)
	if index_to == None:
		if array_type.volume != None and not array_type.volume.is_undefined():
			index_to = array_type.volume
		else:
			index_to = ValueUndefined(type_integer_create(ti=x['ti']))

	for index in (index_from, index_to):
		if index.is_immediate() and index.asset < 0:
			error("slice index must be non-negative", index.ti)
			return ValueBad(ti=x['ti'])

	if index_from.is_immediate() and index_to.is_immediate():
		if index_from.asset == index_to.asset:
			error("empty slice", x['ti'])
			return ValueBad(ti=x['ti'])
		if index_from.asset > index_to.asset:
			error("wrong slice direction", x['ti'])
			return ValueBad(ti=x['ti'])

	# границы не выходят за массив (если его длина известна);
	# пустой слайс в самом конце (a[8:i] при i == 8) допустим
	volume = array_type.volume
	if volume != None and volume.is_immediate():
		if index_to.is_immediate() and index_to.asset > volume.asset:
			error("slice index out of bounds", index_to.ti)
			return ValueBad(ti=x['ti'])
		if index_from.is_immediate() and index_from.asset > volume.asset:
			error("slice index out of bounds", index_from.ti)
			return ValueBad(ti=x['ti'])

	# получаем размер слайса
	# строим выражения для C бекенда в частности
	# тк volume of array должен быть выражением
	# а для слайса [a:b] это (b - a)
	slice_volume = ops.do_value_bin_op(HLIR_VALUE_OP_SUB, index_to, index_from, x['ti'], ctx=ctx)
	type = TypeArray(array_type.of, slice_volume, generic=False, ti=x['ti'])
	type.slice = True
	nv = ValueSlice(type, left, index_from, index_to, x['ti'])
	nv.is_initialized = left.is_initialized
	nv.stage = stage
	return nv


def is_import_name(module, id_str):
	return id_str in module.imports


def do_value_access(x, ctx):

	#info("do_value_access", x['ti'])
	left = x['left']
	if left['kind'] == AST_VALUE_ID and state.csymtab.value_get(left['str']) == None and is_import_name(state.csem.hlir, left['str']):
		# left is id of import
		imp = state.csem.get_import(left['str'])
		xv = sem_of(imp.module).public_value_get(x['right']['str'])
		if xv == None:
			pv = sem_of(imp.module).private_value_get(x['right']['str'])
			if pv != None:
				define.error_not_exported("value", imp.module, left['str'], x['right']['str'], pv, x['ti'])
			else:
				error("unknown value", x['ti'])
			return ValueBad(ti=x['right']['ti'])
		nv = ValueAccessModule(xv.type, imp, util.do_id(x['right']), xv, ti=x['ti'])
		return nv

	left = do_value(x['left'], ctx=ctx)
	if left.is_bad():
		return ValueBad(ti=x['right']['ti'])
	return acc(left, x['right'], ti=x['ti'])


def acc(left, field_id, ti):

	# доступ через переменную-указатель
	via_pointer = left.type.is_pointer()

	record_type = left.type
	if via_pointer:
		record_type = left.type.to

	# check if is record
	if not record_type.is_record():
		error("expected record or pointer to record", left.ti)
		return ValueBad(ti=ti)

	field = TypeRecord.record_field_get(record_type, field_id['str'])

	# if field not found
	if field == None:
		error("undefined field '%s'" % field_id['str'], field_id['ti'])
		return ValueBad(ti=ti)

	if field.type.is_bad():
		return ValueBad(ti=ti)

	# Check access permissions

	# не у всех типов есть 'definition' (его нет у анонимных записей например)
	if not util.is_local_entity(record_type):
		if field.access_level == HLIR_ACCESS_LEVEL_PRIVATE:
			error("access to private field of record", ti)

	nv = ValueAccessRecord(field.type, left, field, ti=ti)
	nv.is_initialized = left.is_initialized

	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	# поле union не сворачиваем: у литерала есть значение только названного
	# поля, остальные - те же байты под другим типом, а не их инициализаторы
	is_union = record_type.layout == TYPE_RECORD_LAYOUT_UNION
	if left.is_immediate() and not via_pointer and not is_union:
		initializer = record_initializer_get(left.asset, field_id['str'])
		Value.cp_immediate(nv, initializer.value)
		nv.stage = HLIR_VALUE_STAGE_COMPILETIME

	return nv


def do_value_cons(x, ctx):
	v = do_rvalue(x['value'], ctx=ctx)
	if v.is_bad():
		return ValueBad(ti=x['ti'])

	t = typeexpr.do_type(x['type'], ctx=ctx)
	if t.is_bad():
		return ValueBad(ti=x['ti'])

	return value_cons_explicit(t, v, x['ti'])


def do_value_named(x, ctx):

	id_str = x['str']
	v = state.csymtab.value_get(id_str)

	if v == None or resolver.is_unresolved_value(state.csem.resolver, v):
		v = resolver.value_on_demand(state.csem.resolver, id_str, x['ti'])

	if v == None:
		error("undefined value '%s'" % id_str, x['ti'])
		# ERROR:
		# Но чтобы не генерил ошибки дальше
		# создадим bad value и пропишем его глобально (wrong!)
		v = ValueBad(ti=x['ti'])
		state.csymtab.value_add(id_str, v, is_public=False)
		return v


	if v.is_bad():
		return v

	util.check_deprecated(v.definition, "value", x['ti'])

	# a function whose signature is not built yet: build it in its own
	# context, not in the caller's (BUG#152)
	if not resolver.func_signature_on_demand(state.csem.resolver, v, x['ti']):
		return ValueBad(ti=x['ti'])
	if v.type.is_incompleted():
		error("use of incomplete value", x['ti'])
		return ValueBad(ti=x['ti'])

	# the C backend prints the definitions in source order, and declares
	# before its use one that comes below it:
	#   func f () -> Int32 { return g() }   ->   static int32_t g(void);
	#   func g () -> Int32 { ... }               static int32_t f(void) {...
	if resolver.defined_below(state.csem.resolver, v) and state.cdef != None:
		state.cdef.deps.append(v)
		if state.cfunc != None:
			state.cfunc.definition.deps.append(v)
		return v

	if isinstance(v, ValueConst) and v.is_param():
		state.used_params.add(id(v))

	# no cdef: an argument of @deprecated, read before any definition
	if v.is_const() and v.is_global() and state.cdef != None:
		state.cdef.deps.append(v)

	return v


def do_value_string(x, ctx):
	return value_string_create(x['str'], ti=x['ti'])



# было решено не пытаться приводить generic элементы массива
# к общему знаменателю, а оставить как есть;
# потом, когда массив будет приводиться к конкретному типу
# всплывут ошибки типизации если они есть.
# Сейчас не знаю правильно ли, но вроде так хоть работает


def do_value_array(x, ctx):
	#info("do_value_array", x['ti'])
	is_bad = False
	items = []
	for item in x['items']:
		# skip comments
		#if item['isa'] == 'ast_comment':
		#	continue
		if item['isa'] == 'ast_kv':
			item_value = do_rvalue(item['value'], ctx=ctx)
			item_value.nl = item['nl']
			items.append(item_value)
			if item_value.is_bad():
				is_bad = True

	# Плохой элемент отравляет весь литерал, иначе ошибка
	# в нем всплывет повторно при конструировании (BUG#80)
	if is_bad:
		return ValueBad(ti=x['ti'])

	v = value_array_create(t=None, items=items, ti=x['ti'])
	return v


# Создает value с типом GenericRecord
# которое далее уже можно привести к конкретной записи
def do_value_record(x, ctx):
	#info("do_value_record", x['ti'])
	is_bad = False
	initializers = []
	for item in x['items']:
		# skip comments
		if item['isa'] == 'ast_comment':
			continue

		if item['isa'] == 'ast_kv':
			item_value = do_rvalue(item['value'], ctx=ctx)
			p = Initializer(
				util.do_id(item['key']),
				item_value,
				ti=item['ti'],
				nl=item['nl']
			)
			initializers.append(p)
			if item_value.is_bad():
				is_bad = True

	# Плохое поле отравляет весь литерал (см. do_value_array)
	if is_bad:
		return ValueBad(ti=x['ti'])

	v = value_record_create(t=None, initializers=initializers, ti=x['ti'])
	return v


def do_value_number(x, ctx):
	if '.' in x['str']:
		return do_value_rational(x, ctx=ctx)

	return do_value_integer(x, ctx=ctx)


def do_value_integer(x, ctx):
	s = x['str']
	if len(s) > 2 and s[0:2] == '0x':
		digits = s[2:]
		num = int(digits, 16)
		return value_generic_word_create(num, hex_literal_width(digits, num), ti=x['ti'])

	return value_integer_create(int(s), ti=x['ti'])


# Ширина hex-литерала - по его записи: каждая цифра после первой значащей
# дает 4 бита, а сама первая - столько, сколько ей нужно; ведущий ноль
# это тоже цифра.  0x7 - 3 бита, 0xF - 4, 0x0F - 8, 0x0 - 4.
# Без ведущих нулей это то же, что ширина по значению
def hex_literal_width(digits, num):
	if digits[0] == '0':
		return 4 * len(digits)
	return nbits_for_num(num)


def do_value_rational(x, ctx):
	return value_rational_create(x['str'], ti=x['ti'])


# Тип величины размера: пока она известна на этапе компиляции - это generic
# Integer ровно той ширины, которой хватает самому значению (тогда
# `var x: Nat16 = sizeof(T)` не требует приведения). У VLA размер известен
# только в рантайме, нести в типе нечего - остаётся Size
def type_for_size(size, is_runtime, ti=None):
	if is_runtime:
		return systypes.Size
	return type_size_for(size, ti=ti)


# sizeof/lengthof/alignof/offsetof сворачиваются в число, кроме VLA:
#   sizeof([4]Int32)  ->  16
#   sizeof(buf)       ->  runtime, если buf: [n]Int32
def size_value_fold(nv, n, is_runtime):
	if is_runtime:
		nv.stage = HLIR_VALUE_STAGE_RUNTIME
	else:
		nv.stage = HLIR_VALUE_STAGE_COMPILETIME
		nv.set_asset(n)
	return nv


# длина массива - такой же Size, как и у sizeof: величина одной природы
# (счёт элементов) и не бывает отрицательной
def array_length_of(t, value=None):
	if t.is_array() and t.volume.is_immediate():
		return t.volume.asset
	if t.is_string() and value != None:
		return len(value.asset)
	return 0


def do_value_sizeof_type(x, ctx):
	ti = x['ti']
	t = typeexpr.do_type(x['type'], ctx=ctx)
	if t.is_func():
		error("sizeof(<#type_function#>) are forbidden", x['type']['ti'])
	elif t.is_opaque():
		error("sizeof of an extern type: its size is unknown", x['type']['ti'])

	is_vla = t.is_runtime_sized()
	size = 0 if is_vla else layout.size_of(t)
	if size == None:
		error("sizeof of a generic type: it has no size in memory", x['type']['ti'])
		return ValueBad(ti=ti)
	nv = ValueSizeofType(type_for_size(size, is_vla, ti=ti), t, ti=ti)
	return size_value_fold(nv, size, is_vla)


def do_value_sizeof_value(x, ctx):
	ti = x['ti']
	v = do_value(x['value'], ctx=ctx)
	if v.type.is_func():
		error("sizeof(<#value_function#>) are forbidden", v.ti)
	elif v.type.is_opaque():
		error("sizeof of an extern type: its size is unknown", v.ti)

	is_vla = v.type.is_runtime_sized()
	size = 0 if is_vla else layout.size_of(v.type)
	if size == None:
		error("sizeof of an untyped value: it has no size in memory, give it a type", v.ti)
		return ValueBad(ti=ti)
	nv = ValueSizeofValue(type_for_size(size, is_vla, ti=ti), v, ti=ti)
	return size_value_fold(nv, size, is_vla)


def do_value_alignof_type(x, ctx):
	ti = x['ti']
	of = typeexpr.do_type(x['type'], ctx=ctx)
	if of.is_opaque():
		error("alignof of an extern type: its alignment is unknown", x['type']['ti'])

	align = layout.align_of(of)
	if align == None:
		error("alignof of a generic type: it has no alignment in memory", x['type']['ti'])
		return ValueBad(ti=ti)
	nv = ValueAlignofType(type_for_size(align, False, ti=ti), of, ti=ti)
	return size_value_fold(nv, align, False)


def do_value_alignof_value(x, ctx):
	ti = x['ti']
	of = do_value(x['value'], ctx=ctx)

	align = layout.align_of(of.type)
	if align == None:
		error("alignof of an untyped value: it has no alignment in memory, give it a type", of.ti)
		return ValueBad(ti=ti)
	nv = ValueAlignofValue(type_for_size(align, False, ti=ti), of, ti=ti)
	return size_value_fold(nv, align, False)


def do_value_offsetof(x, ctx):
	ti = x['ti']
	of = typeexpr.do_type(x['type'], ctx=ctx)
	field_id = util.do_id(x['field'])

	if of.is_bad():
		return ValueBad(ti=ti)

	if not of.is_record():
		error("expected record type", x['type']['ti'])
		return ValueBad(ti=ti)

	field = TypeRecord.record_field_get(of, field_id.str)
	if field == None:
		error("undefined field '%s'" % field_id.str, field_id.ti)
		return ValueBad(ti=ti)

	nv = ValueOffsetof(type_for_size(layout.offset_of(of, field), False, ti=ti), of, field, ti=ti)
	return size_value_fold(nv, layout.offset_of(of, field), False)


# AST operator -> HLIR operator, for the ones that become `ValueBin.op`,
# `ValueShl`/`ValueShr` or `StmtAssignOp.op`
hlir_op_of_ast = {
	AST_VALUE_OP_LOGIC_OR: HLIR_VALUE_OP_LOGIC_OR,
	AST_VALUE_OP_LOGIC_AND: HLIR_VALUE_OP_LOGIC_AND,
	AST_VALUE_OP_BITWISE_AND: HLIR_VALUE_OP_BITWISE_AND,
	AST_VALUE_OP_BITWISE_XOR: HLIR_VALUE_OP_BITWISE_XOR,
	AST_VALUE_OP_BITWISE_OR: HLIR_VALUE_OP_BITWISE_OR,
	AST_VALUE_OP_LT: HLIR_VALUE_OP_LT,
	AST_VALUE_OP_GT: HLIR_VALUE_OP_GT,
	AST_VALUE_OP_LE: HLIR_VALUE_OP_LE,
	AST_VALUE_OP_GE: HLIR_VALUE_OP_GE,
	AST_VALUE_OP_EQ: HLIR_VALUE_OP_EQ,
	AST_VALUE_OP_NE: HLIR_VALUE_OP_NE,
	AST_VALUE_OP_ADD: HLIR_VALUE_OP_ADD,
	AST_VALUE_OP_SUB: HLIR_VALUE_OP_SUB,
	AST_VALUE_OP_MUL: HLIR_VALUE_OP_MUL,
	AST_VALUE_OP_DIV: HLIR_VALUE_OP_DIV,
	AST_VALUE_OP_REM: HLIR_VALUE_OP_REM,
	AST_VALUE_OP_SHL: HLIR_VALUE_OP_SHL,
	AST_VALUE_OP_SHR: HLIR_VALUE_OP_SHR,
}


bin_ops = [
	AST_VALUE_OP_LOGIC_OR,
	AST_VALUE_OP_LOGIC_AND,
	AST_VALUE_OP_BITWISE_AND,
	AST_VALUE_OP_BITWISE_XOR,
	AST_VALUE_OP_BITWISE_OR,
	AST_VALUE_OP_LT,
	AST_VALUE_OP_GT,
	AST_VALUE_OP_LE,
	AST_VALUE_OP_GE,
	AST_VALUE_OP_EQ,
	AST_VALUE_OP_NE,
	AST_VALUE_OP_ADD,
	AST_VALUE_OP_SUB,
	AST_VALUE_OP_MUL,
	AST_VALUE_OP_DIV,
	AST_VALUE_OP_REM,
]


def do_value_immediate(x, allow_ptr_to_str=False, *, ctx):
	v = do_value(x, ctx=ctx)

	if v.is_bad():
		return v

	if not v.is_immediate():
		if allow_ptr_to_str:
			if v.type.is_pointer_to_str():
				return v
		error("expected immediate value2", x['ti'])
		return ValueBad(ti=x['ti'])

	return v


def do_value_immediate_string(x, ctx):
	v = do_value_immediate(x, ctx=ctx)

	if v.is_bad():
		return v

	if not v.type.is_string():
		error("expected string value", x['ti'])

	return v


def do_value_unsafe(x, ctx):
	prev_unsafe_mode = state.unsafe_mode
	state.unsafe_mode = True
	rv = do_rvalue(x['value'], ctx=ctx)
	state.unsafe_mode = prev_unsafe_mode
	return rv


def do_value_bad(x, ctx):
	return ValueBad(ti=x['ti'])


def do_value_undefined(x, ctx):
	t = TypeUndefined(x['ti'])
	return ValueUndefined(t, x['ti'])


def do_value_bin(x, ctx):
	op = hlir_op_of_ast[x['kind']]
	l = do_rvalue(x['left'], ctx=ctx)
	r = do_rvalue(x['right'], ctx=ctx)
	return ops.do_value_bin_op(op, l, r, x['ti'], ctx=ctx)


def do_value_shift(x, ctx):
	op = hlir_op_of_ast[x['kind']]  # HLIR_VALUE_OP_SHL | HLIR_VALUE_OP_SHR
	left = do_rvalue(x['left'], ctx=ctx)
	right = do_rvalue(x['right'], ctx=ctx)
	return ops.do_value_shift_op(op, left, right, x['ti'])


def do_value_not(x, ctx):
	v = do_rvalue(x['value'], ctx=ctx)
	return ops.do_value_not_op(v, x['ti'], ctx=ctx)


def do_value_bitwise_not(x, ctx):
	v = do_rvalue(x['value'], ctx=ctx)
	return ops.do_value_bitwise_not_op(v, x['ti'], ctx=ctx)


def do_value_neg(x, ctx):
	v = do_rvalue(x['value'], ctx=ctx)
	return ops.do_value_neg_op(v, x['ti'], ctx=ctx)


def do_value_pos(x, ctx):
	v = do_rvalue(x['value'], ctx=ctx)
	return ops.do_value_pos_op(v, x['ti'], ctx=ctx)


def do_rvalue(x, ctx):
	v = do_value(x, ctx=ctx)
	if not v.is_initialized:
		error("attempt to use an uninitialized value", x['ti'])
	return v


def do_value_subexpr(x, ctx):
	v = do_rvalue(x['value'], ctx=ctx)
	if v.is_bad():
		return ValueBad(ti=x['ti'])
	nv = ValueSubexpr(v, ti=x['ti'])
	nv.stage = v.stage
	nv.is_initialized = v.is_initialized
	Value.cp_immediate(nv, v)
	return nv


def do_value(x, ctx):
	assert(x['isa'] == 'ast_value')
	v = None

	k = x['kind']
	if k == AST_VALUE_ID: v = do_value_named(x, ctx=ctx)
	elif k == AST_VALUE_NUMBER: v = do_value_number(x, ctx=ctx)
	elif k == AST_VALUE_STRING: v = do_value_string(x, ctx=ctx)
	elif k == AST_VALUE_RECORD: v = do_value_record(x, ctx=ctx)
	elif k == AST_VALUE_ARRAY: v = do_value_array(x, ctx=ctx)
	elif k == AST_VALUE_OP_CONS: v = do_value_cons(x, ctx=ctx)
	elif k == AST_VALUE_OP_CALL: v = call.do_value_call(x, ctx=ctx)
	elif k in bin_ops: v = do_value_bin(x, ctx=ctx)
	elif k == AST_VALUE_OP_REF: v = do_value_ref(x, ctx=ctx)
	elif k == AST_VALUE_OP_LOGIC_NOT: v = do_value_not(x, ctx=ctx)
	elif k == AST_VALUE_OP_BITWISE_NOT: v = do_value_bitwise_not(x, ctx=ctx)
	elif k == AST_VALUE_OP_DEREF: v = do_value_deref(x, ctx=ctx)
	elif k == AST_VALUE_OP_INDEX: v = do_value_index(x, ctx=ctx)
	elif k == AST_VALUE_OP_SLICE: v = do_value_slice(x, ctx=ctx)
	elif k == AST_VALUE_OP_ACCESS: v = do_value_access(x, ctx=ctx)
	elif k == AST_VALUE_OP_NEG: v = do_value_neg(x, ctx=ctx)
	elif k == AST_VALUE_OP_POS: v = do_value_pos(x, ctx=ctx)
	elif k == AST_VALUE_OP_SHL: v = do_value_shift(x, ctx=ctx)
	elif k == AST_VALUE_OP_SHR: v = do_value_shift(x, ctx=ctx)
	elif k == AST_VALUE_OP_NEW: v = do_value_new(x, ctx=ctx)  # just experimental
	elif k == AST_VALUE_OP_UNSAFE: v = do_value_unsafe(x, ctx=ctx)
	elif k == AST_VALUE_OP_SUBEXPR: v = do_value_subexpr(x, ctx=ctx)
	elif k == AST_VALUE_OP_SIZEOF_TYPE: v = do_value_sizeof_type(x, ctx=ctx)
	elif k == AST_VALUE_OP_SIZEOF_VALUE: v = do_value_sizeof_value(x, ctx=ctx)
	elif k == AST_VALUE_OP_ALIGNOF_TYPE: v = do_value_alignof_type(x, ctx=ctx)
	elif k == AST_VALUE_OP_ALIGNOF_VALUE: v = do_value_alignof_value(x, ctx=ctx)
	elif k == AST_VALUE_OP_OFFSETOF: v = do_value_offsetof(x, ctx=ctx)
	elif k == AST_VALUE_OP_LENGTHOF_VALUE: v = do_value_lengthof_value(x, ctx=ctx)
	elif k == AST_VALUE_OP_LENGTHOF_TYPE: v = do_value_lengthof_type(x, ctx=ctx)
	elif k == AST_VALUE_OP_VA_ARG: v = do_value_va_arg(x, ctx=ctx)
	elif k == AST_VALUE_OP_VA_START: v = do_value_va_start(x, ctx=ctx)
	elif k == AST_VALUE_OP_VA_END: v = do_value_va_end(x, ctx=ctx)
	elif k == AST_VALUE_OP_VA_COPY: v = do_value_va_copy(x, ctx=ctx)
	elif k == AST_VALUE_OP_DEFINED_TYPE: v = do_value_defined_type(x, ctx=ctx)
	elif k == AST_VALUE_OP_DEFINED_VALUE: v = do_value_defined_value(x, ctx=ctx)
	elif k == AST_VALUE_UNDEFINED: v = do_value_undefined(x, ctx=ctx)
	elif k == AST_VALUE_BAD: v = do_value_bad(x, ctx=ctx)

	if v == None:
		error("unknown value kind '%s'" % k, x['ti'])
		return ValueBad(ti=x['ti'])

	assert(v != None)
	v.ti = x['ti']
	# у значения аннотаций нет, но парсер их держит в каждом узле
	annotations.do_annotations(x['annos'], (), 'value')
	return v

