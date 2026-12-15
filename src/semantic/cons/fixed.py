
import numbers

from hlir import *
from error import info, warning, error
from utils.bits import nbits_for_num
from utils.real import fixed_from_number, fixed_to_number



def value_fixed_can(to, from_type, method, ti):
	# hex-литерал - биты, а не число: только явно, как WordX
	if from_type.is_generic() and not from_type.is_word():
		return from_type.is_int() or from_type.is_fixed() or from_type.is_integer() or from_type.is_rational()

	if method == 'implicit':
		return False

	c0 = from_type.is_rational()
	c1 = from_type.is_integer()
	c2 = from_type.is_int()
	c3 = from_type.is_nat()
	c4 = from_type.is_fixed()
	c5 = from_type.is_word()
	c6 = from_type.is_float()
	return c0 or c1 or c2 or c3 or c4 or c5 or c6



# Значение уже известно на этапе компиляции - считаем хранилище сразу
def fixed_cons_immediate(t, v, ti):
	from_type = v.type

	if from_type.is_word():
		# unsafe WordX: сырое хранилище как есть, масштаб не трогаем
		return v.asset

	if from_type.is_fixed():
		# перенос двоичной точки между разными @fraction
		a = fixed_from_number(fixed_to_number(v.asset, from_type.fraction), t.fraction)
	else:
		a = fixed_from_number(v.asset, t.fraction)

	if nbits_for_num(a, signed=True) > t.width:
		error("fixed point (%d.%d) overflow" % (t.width - t.fraction, t.fraction), ti)

	return a



def value_fixed_cons(t, v, method, ti):
	#info("value_fixed_cons", ti)
	nv = ValueCons(t, t, v, method, ti=ti)

	# numbers.Real покрывает int / Fraction / float разом,
	# и отсекает asset агрегатов (list)
	if v.is_immediate() and isinstance(v.asset, numbers.Real):
		nv.set_asset(fixed_cons_immediate(t, v, ti))
		nv.stage = HLIR_VALUE_STAGE_COMPILETIME
		return nv

	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	return nv
