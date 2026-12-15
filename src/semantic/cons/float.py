
from hlir import *
from printer import str_type
from settings import get_setting
from error import info, warning, error
from utils.real import float_max, float_overflows, str_fractional, bits_to_float, fixed_to_number



def value_float_create(val, ti=None):
	#info("value_float_create", ti)
	flt_width = int(get_setting('float_width'))
	typ = type_float_create(width=flt_width, ti=ti)
	typ.generic = True
	return ValueLiteral(typ, val, ti)



def value_float_can(to, from_type, method, ti):
	# hex-литерал - биты, а не число: только явно, как WordX
	if from_type.is_generic() and not from_type.is_word():
		return from_type.is_int() or from_type.is_float() or from_type.is_integer() or from_type.is_rational()

	if method == 'implicit':
		return False

	c0 = from_type.is_rational()
	c1 = from_type.is_int()
	c2 = from_type.is_nat()
	c3 = from_type.is_float()
	c4 = from_type.is_fixed()
	c5 = from_type.is_word()
	return c0 or c1 or c2 or c3 or c4 or c5



def value_float_cons(t, v, method, ti):
	assert(t.is_float())
	nv = ValueCons(t, t, v, method, ti=ti)
	if v.is_immediate():
		a = v.asset
		if v.type.is_fixed():
			# снимаем масштаб: сырое хранилище -> точное значение
			a = fixed_to_number(v.asset, v.type.fraction)

		if v.type.is_word():
			# unsafe(FloatX WordY): биты, а не число - младшие X бит
			# и есть кодировка IEEE 754. Переполнению тут взяться неоткуда
			nv.set_asset(bits_to_float(v.asset, t.width))
			nv.stage = HLIR_VALUE_STAGE_COMPILETIME
			return nv

		# то же правило, что у целых (см. value_int_cons): за диапазон типа
		# константа не выходит. В рантайме переполнение дает бесконечность,
		# как велит IEEE 754, но здесь еще есть кому сказать об этом вслух
		if method != 'unsafe' and float_overflows(a, t.width):
			error("float overflow", ti)
			info("`%s` holds at most %s"
				% (str_type(t), str_fractional(float_max(t.width), 64)), ti)

		nv.set_asset(a)
		nv.stage = HLIR_VALUE_STAGE_COMPILETIME
		return nv
	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	return nv



