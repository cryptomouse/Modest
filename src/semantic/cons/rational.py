
from hlir import *
from error import info, error
from utils.bits import nbits_for_num
from fractions import Fraction
from .integer import generic_from_const



# Из конкретного типа - только явно и только константу (см. value_integer_can).
# CharX и WordX - не числа: `Rational Integer w`, если очень надо
def value_rational_can(to, from_type, method, ti):
	if from_type.is_integer() or from_type.is_rational():
		return True
	if method == 'implicit':
		return False
	return (from_type.is_int() or from_type.is_nat()
		or from_type.is_float() or from_type.is_fixed())


def value_rational_cons(t, v, method, ti):
	#info("value_rational_cons", ti)
	x = generic_from_const(t, v, ti)
	if x is None:
		return ValueBad(ti=ti)
	nv = ValueCons(t, t, v, method, ti=ti)
	nv.set_asset(Fraction(x))
	nv.stage = HLIR_VALUE_STAGE_COMPILETIME
	return nv

