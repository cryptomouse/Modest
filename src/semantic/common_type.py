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
def common_type(a, b, ti):
	if a.is_bad(): return b
	if b.is_bad(): return a

	if Type.eq(a, b):
		return a

	# Undefined - тип элементов пустого литерала [], взять его неоткуда;
	# он уступает любому, и раньше проверки на generic (сам он не generic):
	#   [[1], []]: Integer, Undefined -> Integer, а не Undefined
	# Два Undefined не равны друг другу, общего типа у них нет
	if a.is_undefined() or b.is_undefined():
		if a.is_undefined() and b.is_undefined():
			return None
		if a.is_undefined():
			return b
		else:
			return a

	# generic и конкретный: общий - конкретный, если generic в него
	# конструируется, иначе общего нет:
	#   Int32 & Integer  ->  Int32
	#   Int32 & "abc"    ->  None
	if a.is_generic() != b.is_generic():
		# cons/ сам импортирует common_type - импорт здесь, а не наверху
		from .cons.cons import cons_can
		g, c = (a, b) if a.is_generic() else (b, a)
		if cons_can(c, g, 'implicit', ti):
			return c
		return None

	if a.is_generic() and b.is_generic():
		if a.is_string() and b.is_string():
			if a.length < b.length:
				return b
			return a

		# числовой литерал уступает generic-числу другого вида:
		#   builtin.nan < 1.0:  Float & Rational  ->  Float
		if a.is_integer() or a.is_rational():
			if b.is_int() or b.is_nat() or b.is_word() or b.is_float() or b.is_fixed():
				return b

		if b.is_integer() or b.is_rational():
			if a.is_int() or a.is_nat() or a.is_word() or a.is_float() or a.is_fixed():
				return a

		# Rational поглощает Integer
		if a.is_rational() and b.is_integer(): return a
		if b.is_rational() and a.is_integer(): return b

		# сливаются только generic-записи и массивы; две разные конкретные
		# записи - разные типы, даже с одинаковыми полями:
		#   Exact == Packed  ->  None, а не новая {tag, len}
		if a.is_record() and b.is_record():
			return _common_generic_record(a, b, ti)
		if a.is_array() and b.is_array():
			return _common_generic_array(a, b, ti)

	if a.__class__.__name__ == b.__class__.__name__:
		# разные конкретные типы одного вида (Int32 & Int64) - общего нет
		if not (a.is_generic() and b.is_generic()):
			return None

		if a.width > b.width:
			return a
		else:
			return b

	return _common_simple(a, b, ti)


def _common_simple(a, b, ti):
	# вид типа обычно должен совпадать, но есть и исключения!

	if a.is_float() or a.is_fixed():
		if b.is_int() or b.is_nat():
			return a

	if b.is_float() or b.is_fixed():
		if a.is_int() or a.is_nat():
			return b

	return None


# получает на вход два типа GenericRecord
# и создает третий тип который является общим для двух входных
# (тк в случае записей ни один из двух может не подходить как общий)
def _common_generic_record(a, b, ti):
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
		fieldType = common_type(fieldA.type, fieldB.type, ti)
		if fieldType == None:
			return TypeBad(ti=ti)

		newField = Field(fieldId, fieldType, init_value=ValueUndefined(fieldType), ti=fieldId.ti)
		fields.append(newField)

	newRecord = TypeRecord(fields, ti=a.ti)
	newRecord.generic = True
	return newRecord


def _common_generic_array(a, b, ti):
	# общий тип элементов, а не тип одной из строк, длина - большая
	# (короткая строка дополнится хвостом по умолчанию):
	#   [[{m = 1}], [{}, {}]] -> [2]{m}, а не [2]{} (тогда {m = 1} не влез бы)
	# Оба пустые - тип элементов так и остается неизвестным:
	#   [[], []] -> [2][0]Undefined
	if a.of.is_undefined() and b.of.is_undefined():
		return b if a.volume.asset < b.volume.asset else a
	of = common_type(a.of, b.of, ti)
	if of == None or of.is_bad():
		return of
	longer = b if a.volume.asset < b.volume.asset else a
	if of is longer.of:
		return longer
	return TypeArray(of, volume=longer.volume, generic=True, ti=longer.ti)
