# src/backend/common.py
#
# What the backends decide alike from HLIR: zero literals (memset,
# zeroinitializer), memcmp or field by field, the shapes of array
# construction they lower themselves.  HLIR describes the program; these
# are code generation choices, so they live here and not on the nodes.

from hlir import *
import layout


# Равенство значений этого типа - то же, что равенство их байтов, и `==`
# можно делать через memcmp. Запись сравнивается по полям (BUG#26), и
# байты подводят в двух случаях:
#   - добивка между полями и в хвосте записи: она не принадлежит ни
#     одному полю, и в ней лежит что угодно;
#   - плавающая точка: NaN != NaN, хотя байты совпадают, и
#     +0.0 == -0.0, хотя байты разные.
# Массив дыр между элементами не имеет (размер элемента кратен его
# выравниванию), так что он побайтовый ровно тогда, когда побайтовый его
# элемент. Union по полям не сравнить - какое из них живое, неизвестно, -
# у него сравнение побайтовое по определению. Вариант - так же, как было.
def is_compared_bytewise(t):
	if t.is_float():
		return False

	if t.is_array():
		return is_compared_bytewise(t.of)

	if t.is_record():
		if t.layout == TYPE_RECORD_LAYOUT_UNION:
			return True
		fields_size = 0
		for field in t.fields:
			if not is_compared_bytewise(field.type):
				return False
			fields_size += layout.size_of(field.type)
		return fields_size == layout.size_of(t)

	return True


# Свертка идет в Fraction, а у него нуль без знака: -0.0 сворачивается
# в тот же 0, что и 0.0 - поэтому знак нуля восстанавливаем по дереву:
# нечетное число отрицаний над нулем дает -0.0. Идем и сквозь имя
# константы, и к элементу константного литерала:
#   const z = -0.0           z, -(0.0), Float64 z  ->  -0.0,  -z  ->  +0.0
#   const p = P {x = -0.0}   p.x                   ->  -0.0
def is_negated_zero(v):
	if v == None or v.asset != 0:
		return False

	neg = False
	while v != None:
		# у целого и у FixedX нуль один:  Float64 (Int32 -0)  ->  +0.0
		if not (v.type.is_fractional() or v.type.is_integer()):
			return False

		if v.is_neg():
			neg = not neg
			v = v.value
		elif v.is_pos() or v.is_subexpr() or v.is_cons() or v.is_access_module():
			v = v.value
		elif v.is_const():
			v = v.init_value
		elif v.is_index() or v.is_access_record():
			v = _folded_item(v)
		else:
			return neg

	# элемента в литерале нет: он по умолчанию, +0.0
	return neg


# Only for immediate value (!)
# Нуль здесь - нуль во всех битах: по нему пропускают элементы и
# заменяют литерал на memset. Поэтому -0.0 - не нуль:
#   {x = -0.0} -> zeroinitializer  дал бы x = +0.0
def is_zero(v):
	if v.is_runtime():
		return False

	if v.is_literal():
		return v.asset == 0 or v.asset == []

	if v.type.is_array():
		if v.asset != None:
			for item in v.asset:
				if not is_zero(item):
					return False
		return True

	if v.type.is_record():
		for initializer in v.asset:
			if not is_zero(initializer.value):
				return False
		return True

	if v.type.is_fractional() and is_negated_zero(v):
		return False

	return v.asset == 0


# `[N]T a`, где `a` - более короткий массив, известный только во время
# исполнения: в хвост результата идут значения по умолчанию.  Известный
# при компиляции источник фронтенд раскладывает сам (value_array_cons),
# бэкендам остается только этот случай
def is_array_widening(x):
	if not x.is_cons() or x.asset != None:
		return False

	t = x.type
	from_type = x.value.type
	if from_type.is_string():
		return False
	if not (t.is_sized_array() and from_type.is_sized_array()):
		return False
	if t.is_runtime_sized() or from_type.is_runtime_sized():
		return False
	if not Type.eq(t.of, from_type.of):
		return False

	return from_type.volume.asset < t.volume.asset


# Литерал в массив с длиной времени исполнения (`[n]T`, `[2][n]T`): длина
# литерала L известна при компиляции, длина массива n - лишь при
# исполнении.  Бэкенд строит литерал своей длины, приемник обнуляет и на
# каждом уровне копирует min(L, n) элементов: за конец ни того, ни другого
# не выходим.  Что программа должна делать при L != n - пока не решено
# (QUESTION#7).  BUG#112, BUG#115
#
# Возвращает тип литерала его собственной длины: на уровне с длиной
# времени исполнения внутри - длина самой длинной из его строк (короткие
# дополняются нулями), ниже - тип элемента массива как есть.  None - если
# это не литерал (или строка в нем - не литерал) либо длина массива
# известна при компиляции
def vla_literal_type(t, v):
	if not t.is_array() or not t.is_runtime_sized():
		return None
	if not (v.is_cons() and v.value.is_array()) or is_zero(v.value):
		return None
	return _vla_literal_type(t, [v])


def _vla_literal_type(t, rows):
	length = 0
	for row in rows:
		if row.asset == None:
			return None
		length = max(length, len(row.asset))

	of = t.of
	if of.is_runtime_sized():
		of = _vla_literal_type(of, [item for row in rows for item in row.asset])
		if of == None:
			return None

	return TypeArray(of, volume=value_integer_create(length, ti=t.ti), ti=t.ti)


# Элемент константного литерала, из которого semantic свернул доступ:
#   p.x, a[1]  ->  то, что написано на их месте в литерале
# None - если его там нет
def _folded_item(v):
	items = v.left.asset
	if v.is_access_record():
		initializer = record_initializer_get(items, v.field.id.str)
		return initializer.value if initializer != None else None

	i = v.index.asset
	return items[i] if i < len(items) else None

