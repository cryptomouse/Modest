
from hlir import *
from error import info, warning, error
from .char import utf32_chars_to_utfx_char_values


# def select_common_type(values, ti):
# 	if len(values) == 0:
# 		return typeUnit

# 	item_type = values[0].type
# 	for item in values:
# 		item_type = Type.select_common_type(item_type, item.type, ti)
# 		if item_type == None or item_type.is_bad():
# 			error("value with unsuitable type", item.ti)
# 			return ValueBad(ti=ti)

# 	return item_type


def value_array_create(t, items, ti):
	#info("value_array_create()", ti)

	if t != None:
		empty_array = ValueArray(t, items=items, ti=ti)
		return value_array_cons(t, empty_array, 'implicit', ti)

	length = len(items)
	item_type = None
	stage = HLIR_VALUE_STAGE_COMPILETIME

	if length > 0:
		# Получаем наиболее подходящий общий тип элементов массива
		item_type = items[0].type
		for item in items:
			item_type = Type.select_common_type(item_type, item.type, item.ti)
			if item_type == None or item_type.is_bad():
				error("value with unsuitable type", item.ti)
				return ValueBad(ti=ti)
			if item.is_runtime():
				stage = HLIR_VALUE_STAGE_RUNTIME
			if item.is_linktime() and stage == HLIR_VALUE_STAGE_COMPILETIME:
				stage = HLIR_VALUE_STAGE_LINKTIME
	else:
		# If the array is empty, we cannot determine the type of its elements, so we use TypeUndefined as a placeholder.
		item_type = TypeUndefined(ti)

	items = implicit_cons_list(items, item_type)

	from .integer import value_integer_create
	array_volume = value_integer_create(length, ti=builtin_ti)
	array_type = TypeArray(item_type, volume=array_volume, ti=ti)
	array_type.generic = True
	nv = ValueArray(array_type, items, ti)
	nv.stage = stage
	return nv


# TODO: see select_common_type!
def value_array_can(to, from_type, method, ti):
	# String -> []CharX
	if from_type.is_string():
		return to.of.is_char() or to.of.is_word()

	if not from_type.is_array():
		return False

	if not from_type.is_generic():
		return _array_widening_can(to, from_type, method)

	if from_type.is_empty_array():
		return True

	# Check item type
	# проверяем может ли тип элемента из v
	# быть приведен к типу элемента t
	# (это обязательное требование к типу v)
	ct = Type.select_common_type(to.of, from_type.of, ti)

	if ct == None:
		return False

	if not Type.eq(to.of, ct):
		return False

	if from_type.is_generic():
		# GenericArray -> Array
		if to.volume.is_undefined():
			return True

		if not to.volume.is_immediate():
			return True

		# Check array length
		n_from = from_type.volume.asset
		n_to = to.volume.asset

		# (нельзя неявно построить меньший массив из большего)
		return n_from <= n_to

	if method == 'implicit':
		return False

	return True


# `[N]T a` из `[M]T a` при M <= N: хвост заполняется значениями по умолчанию.
# Только явной записью и только при том же типе элемента - поэлементное
# конструирование (`[N]Nat32` из `[M]Nat8`) это отдельная история.
# Укорачивать массив нельзя: для этого есть срез `a[0:n]`
def _array_widening_can(to, from_type, method):
	if method == 'implicit':
		return False

	if not (to.is_sized_array() and from_type.is_sized_array()):
		return False

	if to.is_runtime_sized() or from_type.is_runtime_sized():
		return False

	if not Type.eq(to.of, from_type.of):
		return False

	return from_type.volume.asset <= to.volume.asset



# type   : [2][ ][ ][3]Int32
# v.type : [2][2][2][3]Integer
# result : [2][2][2][3]Int32
def _resolve(t1, t2):
	if t1.is_array():

		if t2.is_string():
			from .integer import value_integer_create
			volume = value_integer_create(t2.length, ti=builtin_ti)
			t2 = TypeArray(t1.of, volume=volume, ti=None)

		nt = t1
		if t1.is_unsized_array():
			nt = t2.copy()
			nt.generic = False
		else:
			pass
			nt = t1.copy()
			#nt.attributes = t1.attributes

		nt.of = _resolve(t1.of, t2.of)
		return nt

	return t1


def value_array_cons(t, v, method, ti):
	result_type = t

	if t.is_holed():
		result_type = _resolve(t, v.type)
		#warning("holed, RT = %s" % result_type.to_str(), ti)

	# if t.hasAttribute('zarray'):
	# 	# конструируем zarray а это значит что он должен быть на 1 длиннее
	# 	from semantic import do_value_bin_op
	# 	result_type.volume = do_value_bin_op(HLIR_VALUE_OP_ADD, result_type.volume, value_integer_create(1, ti=ti), ti)

	if method == 'implicit':
		n_to = result_type.volume.asset
		n_from = 0
		if v.type.is_string():
			# Пока Разрешаем конструировать массив из более короткой строки
			n_from = n_to #v.type.length
		else:
			n_from = v.type.volume.asset

		if n_to != None and n_from > 0 and n_from < n_to:
			pass
			#warning("implicit cons biggest array from smaller", ti)

	nv = ValueCons(result_type, t, v, method, ti=ti)

	if v.type.is_string():
		char_type = result_type.of
		items = utf32_chars_to_utfx_char_values(v.asset, char_type, ti)
		nv.set_asset(items)
		return nv

	# литерал массива всегда имеет тип Generic(Array)
	# это позволяет конструировать из него разные массивы
	# ex:
	#	var int100: Int = 100
	#	var int200: Int = 200
	#	var int300: Int = 300
	#	// immutable, non immediate value (array)
	#	// with type GenericArray(Int)
	#	let init_array = [int100, int200, int300]
	#
	#	// Create non-generic array from GenericArray
	#	var a = [100]Int init_array
	#

	# элементы приводим к типу элемента массива и тогда, когда литерал не
	# immediate (ex: `[{tag = 1, p = &n}]` - адрес известен лишь при линковке):
	# иначе бэкенду достается generic-массив, а его элементы - generic-записи
	# со своей раскладкой (BUG#49); так же делает value_record_cons
	v_asset = v.asset
	if v_asset == None and v.type.is_generic_array() and not t.is_generic():
		# элементы того же типа (`[w, 1]`, w: Int64) копируются как есть
		if not Type.eq(result_type.of, v.type.of):
			v_asset = generic_array_items_as_asset(v, ti)

	size = 0
	if v_asset != None:
		items = []

		for item in v_asset:
			from .cons import value_cons_implicit_check
			casted_item = value_cons_implicit_check(result_type.of, item)
			casted_item.nl = item.nl
			size += casted_item.type.get_size()
			items.append(casted_item)

		if t.is_sized_array() and not t.is_runtime_sized():
			# add zero-tail for rest of sized array
			i = len(items)
			while i < t.volume.asset:
				default_value = create_default_value(t.of, ti=ti)
				items.append(default_value)
				i += 1

		nv.set_asset(items)

	nv.type.size = size
	return nv


# run-time generic-массив (`let r = [{m = k}, {m = 1}]`) asset-а не имеет,
# но длина его известна при компиляции: берем элементы по одному, и каждый
# конструируется как элемент литерала
#   [2]Cell r  ->  [2]Cell [r[0], r[1]]  ->  [{n = 7, m = r[0].m}, ...]
# иначе бэкенд скопировал бы `r` как есть, в чужой раскладке (BUG#142)
def generic_array_items_as_asset(v, ti):
	# новый способ получить run-time generic-значение - сюда, а не молча
	# в побайтовое копирование
	from .record import is_side_effect_free
	assert is_side_effect_free(v), "generic array source with side effects"

	# длина generic-массива - длина его литерала
	volume = v.type.volume
	assert volume != None and volume.is_immediate()

	from .integer import value_integer_create
	from .cons import value_cons_implicit_check
	import semantic
	items = []
	i = 0
	while i < volume.asset:
		index = value_cons_implicit_check(semantic.state.typeSysInt, value_integer_create(i, ti=ti))
		item = ValueIndex(v.type.of, v, index, ti=ti)
		item.is_initialized = v.is_initialized
		item.stage = HLIR_VALUE_STAGE_RUNTIME
		items.append(item)
		i += 1
	return items


# Concat two immediate arrays
def value_array_concat(l, r, ti):
	items = l.asset + r.asset
	length = len(items)
	from .integer import value_integer_create
	str_array_volume = value_integer_create(length, ti=builtin_ti)
	item_type = Type.select_common_type(l.type.of, r.type.of, ti)

	# неявно приводим все элементы к общему типу
	items = implicit_cons_list(items, item_type)

	assert(item_type != None)
	type_result = TypeArray(item_type, volume=str_array_volume, ti=ti)
	type_result.generic = True  # FIXIT!

	nv = ValueBin(type_result, HLIR_VALUE_OP_ARRCAT, l, r, ti=ti)
	nv.set_asset(items)
	nv.stage = HLIR_VALUE_STAGE_COMPILETIME
	return nv



def implicit_cons_list(items, to_type):
	new_items = []
	from .cons import value_cons_implicit
	for item in items:
		new_item = value_cons_implicit(to_type, item)
		new_item.nl = item.nl
		new_items.append(new_item)
	return new_items


