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
	# cons/ сам импортирует common_type - импорт здесь, а не наверху
	from .cons.cons import cons_can

	if a.is_generic() != b.is_generic():
		g, c = (a, b) if a.is_generic() else (b, a)
		if cons_can(c, g, 'implicit', ti):
			return c
		return None

	if a.is_generic() and b.is_generic():
		# записи и массивы сливаются: общим может не подойти ни один из двух
		#   [{m = 1}] & [{}, {}]  ->  [2]{m}
		if a.is_record() and b.is_record():
			return _common_generic_record(a, b, ti)
		if a.is_array() and b.is_array():
			return _common_generic_array(a, b, ti)

		# остальные - общий тот, в который конструируется другой:
		#   Float & Rational  ->  Float      (builtin.nan < 1.0)
		#   Rational & Nat    ->  None       (1.5 не Nat)
		# оба направления - один вид разной ширины, берем более широкий:
		#   Integer(8) & Integer(16)  ->  Integer(16)
		to_a = cons_can(a, b, 'implicit', ti)
		to_b = cons_can(b, a, 'implicit', ti)
		if to_a and to_b:
			return a if a.width > b.width else b
		if to_a: return a
		if to_b: return b
		return None

	# оба конкретные: разные типы одного вида (Int32 & Int64, две разные
	# записи, даже с одинаковыми полями: Exact & Packed) - общего нет
	if a.__class__.__name__ == b.__class__.__name__:
		return None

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
	if a.is_empty_record(): return b
	if b.is_empty_record(): return a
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

