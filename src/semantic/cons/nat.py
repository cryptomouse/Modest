
from hlir import *
from printer import str_type
from error import info, warning, error
from utils.bits import nbits_for_num
from .int import is_fractional, frac_to_int, frac_special_to_int
from .. import util




def value_nat_can(to, from_type, method, ti):
	if from_type.is_integer():
		return True
#		return from_type.width <= to.width

	if method == 'implicit':
		return False

	#if from_type.is_float():
	#	return True

	# explicit or unsafe cons method
	c0 = from_type.is_integer()
	c1 = from_type.is_nat()
	c2 = from_type.is_word()
	c3 = from_type.is_int()
	c4 = from_type.is_float()
	c5 = from_type.is_rational()
	c6 = from_type.is_fixed()

	if c0 or c1 or c2 or c3 or c4 or c5 or c6:
		if method == 'unsafe':
			return True
		return True
		return to.width >= from_type.width

	if method != 'unsafe':
		return False

	if from_type.is_pointer():
		from settings import get_setting
		return to.width >= int(get_setting('pointer_width'))

	return False



def value_nat_cons(t, v, method, ti):
	#info("value_nat_cons()", ti)

	from_width = v.type.width
	to_width = t.width

	# hex-литерал - битовый шаблон только для WordX, в NatX он число:
	# проверяем значение, а не ширину записи (Nat8 0x00FF влезает)
	if v.is_immediate() and v.type.is_integer():
		from_width = nbits_for_num(v.asset)

	special = frac_special_to_int(t, v, method, ti)
	if special is not None:
		return special

	if is_fractional(v.type):
		# как в value_int_cons: значение, а не ширина; abs() - как ниже
		from_width = 0
		if v.is_immediate():
			from_width = nbits_for_num(abs(frac_to_int(v)))

	# abs() - это IntY/FloatY/FixedY -> NatX, и свернутая константа такого
	# типа дает то же, что рантайм.  У generic-значения типа со знаком нет:
	# отрицательное в NatX просто не влезает - даже явно и под unsafe
	#   var a: Nat8 = -1        // ошибка, а не 1 (и не 255, как печатал C)
	#   Nat8 (Fixed32 -2.75)    // 2, как и в рантайме
	# дробь отбрасываем к нулю до проверки: Nat8 -0.5 - это 0
	# Граница generic/typed - временная, см. QUESTION#8
	if v.is_immediate() and v.type.is_generic() and frac_to_int(v) < 0:
		error("integer overflow", ti)
		info("attempt to construct `%s` from negative `%s`" % (str_type(t), str_type(v.type)), ti)
	elif method != 'unsafe' and from_width > to_width:
		error("integer overflow", ti)
		info("attempt to construct `%s` from `%s`" % (str_type(t), str_type(v.type)), ti)

	if v.type.is_signed():
		util.cmodule_use('use_abs')

	nv = ValueCons(t, t, v, method, ti=ti)

	if v.is_immediate():
		# FixedX: сперва снимаем масштаб (дробь - к нулю), потом abs(),
		# как у знакового IntY -> NatX
		a = abs(frac_to_int(v))
		nv.set_asset(a)
		nv.stage = HLIR_VALUE_STAGE_COMPILETIME
		return nv

	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	return nv


