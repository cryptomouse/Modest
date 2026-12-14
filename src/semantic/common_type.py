# src/semantic/common_type.py
#
# Common type of two operands or two items of a literal: what both are
# constructed to before an operation.  Imports nothing of the package, so
# its names may be imported by name (see semantic/__init__.py).

from hlir import *


# Общий тип двух операндов (или двух элементов литерала), к которому
# конструируются оба.  None - общего типа нет:
#   Int32 & Integer  ->  Int32
#   Int32 & Int64    ->  None
def select_common_type(a, b, ti):
	if a.is_bad(): return b
	if b.is_bad(): return a

	# Undefined - тип элементов пустого литерала [], взять его неоткуда;
	# он уступает любому, и раньше проверки на generic (сам он не generic):
	#   [[1], []]: Integer, Undefined -> Integer, а не Undefined
	# Два Undefined не равны друг другу, общего типа у них нет
	if a.is_undefined() != b.is_undefined():
		if a.is_undefined(): return b
		if b.is_undefined(): return a
	if a.is_undefined() and b.is_undefined():
		return None

	if Type.eq(a, b):
		return a

	if a.is_string() and b.is_string():
		if a.length > b.length:
			return a
		else:
			return b

	if a.is_generic() != b.is_generic():
		if a.is_generic(): return b
		if b.is_generic(): return a

	# 22.0 / 7 - Rational поглощает Integer
	if a.is_generic() and b.is_generic():
		if a.is_rational() and b.is_integer(): return a
		if b.is_rational() and a.is_integer(): return b

	if a.__class__.__name__ == b.__class__.__name__:
		# разные конкретные типы одного вида (Int32 & Int64) - общего нет
		if not (a.is_generic() and b.is_generic()):
			return None

		if a.is_record(): return select_common_type_record(a, b, ti)
		elif a.is_array(): return select_common_type_array(a, b, ti)

		if a.width > b.width:
			return a
		else:
			return b

	return select_common_type_simple(a, b, ti)


def select_common_type_simple(a, b, ti):
	# вид типа обычно должен совпадать, но есть и исключения!

	if a.is_char() and b.is_string(): return a
	if b.is_char() and a.is_string(): return b

	if a.is_word():
		if b.generic and (b.is_int() or b.is_nat()):
			return a


	if b.is_word():
		if a.generic and (a.is_int() or a.is_nat()):
			return b

	# array && string | string && array
	if a.is_array():
		if b.is_string():
			return a

	if b.is_array():
		if a.is_string():
			return b


	# array && string | string && array
	if a.is_pointer():
		if b.is_string():
			return a

	if b.is_pointer():
		if a.is_string():
			return b


	if a.is_unit():
		return b

	if b.is_unit():
		return a

	if a.is_float():
		if b.is_int() or b.is_nat():
			return a

	if b.is_float():
		if a.is_int() or a.is_nat():
			return b

	if a.is_fixed():
		if b.is_int() or b.is_nat():
			return a

	if b.is_fixed():
		if a.is_int() or a.is_nat():
			return b

	if a.is_integer() or a.is_rational():
		if b.is_int() or b.is_nat() or b.is_word() or b.is_float() or b.is_fixed():
			return b

	if a.is_int() or a.is_nat() or a.is_word() or a.is_float() or a.is_fixed():
		if b.is_integer() or b.is_rational():
			return a

	return None


# получает на вход два типа GenericRecord
# и создает третий тип который является общим для двух входных
# (тк в случае записей ни один из двух может не подходить как общий)
def select_common_type_record(a, b, ti):
	# `{}` приводится к любой записи - он и уступает (docs/lang/type/generic.md);
	# иначе zip ниже обрезал бы поля: [{m = 5}, {}] - элементы {}, а не {m}
	if a.is_unit(): return b
	if b.is_unit(): return a
	# у generic-записи и цели должны совпадать имена полей: {a, b} и {a} несовместимы
	if len(a.fields) != len(b.fields):
		return None

	fields = []
	for fieldA, fieldB in zip(a.fields, b.fields):
		if fieldA.id.str != fieldB.id.str:
			return None

		fieldId = fieldA.id
		fieldType = select_common_type(fieldA.type, fieldB.type, ti)
		if fieldType == None:
			return TypeBad(ti=ti)

		newField = Field(fieldId, fieldType, init_value=ValueUndefined(fieldType), ti=fieldId.ti)
		fields.append(newField)

	newRecord = TypeRecord(fields, ti=a.ti)
	newRecord.generic = True
	return newRecord


def select_common_type_array(a, b, ti):
	# общий тип элементов, а не тип одной из строк, длина - большая
	# (короткая строка дополнится хвостом по умолчанию):
	#   [[{m = 1}], [{}, {}]] -> [2]{m}, а не [2]{} (тогда {m = 1} не влез бы)
	# Оба пустые - тип элементов так и остается неизвестным:
	#   [[], []] -> [2][0]Undefined
	if a.of.is_undefined() and b.of.is_undefined():
		return b if a.volume.asset < b.volume.asset else a
	of = select_common_type(a.of, b.of, ti)
	if of == None or of.is_bad():
		return of
	longer = b if a.volume.asset < b.volume.asset else a
	if of is longer.of:
		return longer
	return TypeArray(of, volume=longer.volume, generic=True, ti=longer.ti)
