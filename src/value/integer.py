
from hlir import *
from error import info, error
from bits import nbits_for_num
from hlir.defs import type_integer_for, type_integer_create
from fractions import Fraction
from real import float_special
from .fixed import fixed_to_number



def value_integer_create(num, ti=None):
	t = type_integer_for(Fraction(num), ti=ti)
	v = ValueLiteral(t, asset=num, ti=ti)
	return v


# Из конкретного типа - только явно и только константу (проверка значения -
# в value_integer_cons): `Integer n` возвращает типизированной константе
# поведение литерала, приведения рантайм-значения к generic не бывает
def value_integer_can(to, from_type, method, ti):
	if from_type.is_integer() or from_type.is_rational():
		return True
	if method == 'implicit':
		return False
	return (from_type.is_int() or from_type.is_nat() or from_type.is_word()
		or from_type.is_char() or from_type.is_float() or from_type.is_fixed())


# точное значение константы любого числового типа (для FloatX - то, что
# реально лежит в переменной: asset уже округлен до ширины, см. set_asset)
def const_to_number(v):
	if v.type.is_fixed():
		return fixed_to_number(v.asset, v.type.fraction)
	return Fraction(v.asset)


# Только значение, известное при компиляции; иначе - ошибка и None
def generic_from_const(t, v, ti):
	# голое `Integer` без ширины печатается как Integer(0)
	name = 'Integer' if t.is_integer() else t.to_str()
	if not v.is_immediate():
		error("cannot construct `%s` from run-time value" % name, ti)
		info("only a compile-time constant can become generic", ti)
		return None
	special = float_special(v.asset)
	if special is not None:
		what = "NaN" if special == 'nan' else "infinity"
		error("cannot construct `%s` from %s" % (name, what), ti)
		return None
	if v.type.is_generic():
		return v.asset
	return const_to_number(v)


def value_integer_cons(t, v, method, ti):
	#info("value_integer_cons", ti)
	x = generic_from_const(t, v, ti)
	if x is None:
		return ValueBad(ti=ti)

	# дробь отбрасываем к нулю: Integer 3.7 -> 3, Integer -3.7 -> -3
	a = int(x)

	from_type = v.type
	if t.width > 0:
		# цель с шириной: общий тип в бинарной операции, Integer(3) -> Integer(30)
		nt = t
	elif from_type.is_integer():
		# Integer 0x000F остается Integer(16)
		nt = from_type
	elif from_type.is_word():
		# Word - это биты, ширина - часть значения:
		# m: Word8 = 0x0F  ->  ~Integer m == 0xF0, а не 0x0
		nt = type_integer_create(width=from_type.width, ti=ti)
	else:
		# Integer 100000 -> Integer(18): не влезет в Int8 неявно
		nt = type_integer_for(Fraction(a), ti=ti)

	# oftype - как написано (`Integer`), его печатает modest-бэкенд
	nv = ValueCons(nt, t, v, method, ti=ti)
	nv.set_asset(a)
	nv.stage = HLIR_VALUE_STAGE_COMPILETIME
	return nv

