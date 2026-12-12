# src/semantic/ops.py
#
# Operators: binary, shift and unary, with constant folding.

from hlir import *
from error import *
from value.integer import value_integer_create
from value.string import value_string_concat
from value.array import value_array_concat
from value.fixed import fixed_from_number, fixed_to_number
from value.cons import value_cons_implicit
from bits import nbits_for_num
from real import float_max, float_overflows, str_fractional


def do_value_shift(x, ctx):
	op = hlir_op_of_ast[x['kind']]  # HLIR_VALUE_OP_SHL | HLIR_VALUE_OP_SHR
	left = do_rvalue(x['left'], ctx=ctx)
	right = do_rvalue(x['right'], ctx=ctx)
	return do_value_shift_op(op, left, right, x['ti'])


def do_value_shift_op(op, left, right, ti):
	# Слева может быть только word (!) - или hex-литерал: у него есть
	# ширина записи, и в ней он и сдвигается (0x01 << 4 это 0x10, а
	# 0x01 << 8 - уже 0). Десятичный литерал такой ширины не имеет,
	# ему сперва нужен тип: Word32 1 << n
	if not (left.type.is_word() or is_spelled(left.type)):
		error("expected word value", left.ti)
		return ValueBad(ti=ti)

	if not (right.type.is_nat() or (right.type.is_integer() and right.asset >= 0)):
		error("expected natural or non-negative integer value", right.ti)
		return ValueBad(ti=ti)

	if left.type.is_integer():
		# у литерала нет типа времени исполнения, так что и сдвиг
		# свертывается сразу - на сколько, надо знать уже сейчас
		if not right.is_immediate():
			error("a literal can only be shifted by a compile-time count", right.ti)
			info("give the literal a type first, e.g. `Word32 0x01 << n`", left.ti)
			return ValueBad(ti=ti)
		if left.asset == None or right.asset == None:  # ValueUndefined
			return ValueBad(type=left.type, ti=ti)
		mask = (1 << left.type.width) - 1
		if op == HLIR_VALUE_OP_SHL:
			num = (left.asset << right.asset) & mask
			nv = ValueShl(left.type, left, right, ti=ti)
		else:
			num = left.asset >> right.asset
			nv = ValueShr(left.type, left, right, ti=ti)
		return value_integer_bits(nv, num, left)

	nv = None
	asset = None
	stage = HLIR_VALUE_STAGE_RUNTIME

	type = left.type

	if op == HLIR_VALUE_OP_SHL:
		if left.is_immediate() and right.is_immediate():
			stage = HLIR_VALUE_STAGE_COMPILETIME
			if left.asset != None and right.asset != None:
				asset = int(left.asset << right.asset)

		nv = ValueShl(type, left, right, ti=ti)
		nv.set_asset(asset)
		nv.stage = stage
		return nv


	else: #if op == HLIR_VALUE_OP_SHR:
		if left.is_immediate() and right.is_immediate():
			stage = HLIR_VALUE_STAGE_COMPILETIME
			if left.asset != None and right.asset != None:
				asset = int(left.asset >> right.asset)

		nv = ValueShr(type, left, right, ti=ti)

		nv.set_asset(asset)
		nv.stage = stage
		return nv

	assert(False)
	return None


BINARY_BITWISE_OPS = (HLIR_VALUE_OP_BITWISE_AND, HLIR_VALUE_OP_BITWISE_OR, HLIR_VALUE_OP_BITWISE_XOR)


def is_spelled(t):
	return t.is_integer() and t.spelled


def do_value_bin(x, ctx):
	op = hlir_op_of_ast[x['kind']]
	l = do_rvalue(x['left'], ctx=ctx)
	r = do_rvalue(x['right'], ctx=ctx)
	return do_value_bin_op(op, l, r, x['ti'], ctx=ctx)


def do_value_bin_op(op, l, r, ti, ctx):
	if l.is_bad() or r.is_bad():
		t = Type.select_common_type(l.type, r.type, ti)
		return ValueBad(type=t, ti=ti)

	# Ops with different types
	if op == HLIR_VALUE_OP_ADD:
		if l.type.is_array() and r.type.is_array():
			error("cannot concat arrays", ti)
			return value_array_concat(l, r, ti)
		if l.type.is_string() and r.type.is_string():
			return value_string_concat(l, r, ti)


	# Now and further types must be equal (!)

	# ширина и происхождение литералов - до того, как их сконструируют
	# в общий тип и оба станут одинаковыми
	spelled = is_spelled(l.type) or is_spelled(r.type)
	operand_width = max(l.type.width, r.type.width)

	t = Type.select_common_type(l.type, r.type, ti)
	if t == None:
		error("different types '%s' & '%s' in operation" % (l.type.to_str(), r.type.to_str()), ti)
		return ValueBad(ti=ti)


	if l.is_undefined() or r.is_undefined():
		return ValueBad(type=t, ti=ti)

	l = value_cons_implicit(t, l)
	r = value_cons_implicit(t, r)

	if l.is_bad() or r.is_bad():
		return ValueBad(type=t, ti=ti)

	# Check if arguments are valid for the operation
	if not l.type.supports(op):
		error("unsuitable value type '%s' for '%s' operation" % (l.type.to_str(), op), l.ti)
		return ValueBad(type=t, ti=ti)

	if not r.type.supports(op):
		error("unsuitable value type '%s' for '%s' operation" % (r.type.to_str(), op), r.ti)
		return ValueBad(type=t, ti=ti)

	if not Type.eq(l.type, r.type, []):
		error("cannot implicitly cons to common type '%s' & '%s'" % (l.type.to_str(), r.type.to_str()), ti)
		return ValueBad(type=t, ti=ti)

	if (op in EQ_OPS) or (op in RELATIONAL_OPS):
		if t.is_aggregate():
			cmodule_use('use_memcmp')
		t = typeBool


	asset = None
	stage = HLIR_VALUE_STAGE_RUNTIME
	# if left & right are immediate, we can fold const
	# and append field .asset to bin_value

	if r.is_immediate():
		# firstly check division by zero
		if op in [HLIR_VALUE_OP_DIV, HLIR_VALUE_OP_REM] and r.asset == 0:
			error("division by zero", ti)
			return ValueBad(type=t, ti=ti)

		if l.is_immediate():
			stage = HLIR_VALUE_STAGE_COMPILETIME
			if l.asset != None and r.asset != None:  # protection from ValueUndefined
				asset = do_bin_immediate(op, l, r, ti)

			need_width = nbits_for_num(asset, signed=t.is_signed())

			if t.is_integer():
				if op in BINARY_BITWISE_OPS:
					# `&`, `|`, `^` не меняют ширину битового шаблона: результат
					# так же широк, как самый широкий операнд (0x0F | 0x00 - 8 бит)
					t = type_integer_create(width=max(operand_width, need_width), ti=ti)
					t.spelled = spelled
				else:
					t = type_integer_create(width=need_width, ti=ti)
			elif t.is_rational():
				pass  # Rational is arbitrary precision (Fraction), no fixed width to overflow
			elif t.is_float():
				# разрядность целой части у FloatX ничего не говорит - диапазон
				# задает экспонента, поэтому переполнение здесь свое
				if float_overflows(asset, t.width):
					error("float overflow", ti)
					info("`%s` holds at most %s"
						% (t.to_str(), str_fractional(float_max(t.width), 64)), ti)
			else:
				if need_width > t.width or (not t.is_signed() and asset < 0):
					# у FixedX разрядность съедает масштаб, и "integer overflow"
					# на дробном типе читается странно
					error("fixed point overflow" if t.is_fixed() else "integer overflow", ti)


	nv = ValueBin(t, op, l, r, ti=ti)
	nv.set_asset(asset)
	nv.stage = stage
	return nv


def do_bin_immediate_fixed(op, l, r):
	fraction = l.type.fraction
	a = fixed_to_number(l.asset, fraction)
	b = fixed_to_number(r.asset, fraction)
	if op == HLIR_VALUE_OP_MUL:
		q = a * b
	elif op == HLIR_VALUE_OP_DIV:
		q = a / b
	# считаем точно и округляем один раз, в конце
	return fixed_from_number(q, fraction)


def do_bin_immediate(op, l, r, ti):
	ops = {
		HLIR_VALUE_OP_LOGIC_OR: lambda a, b: a or b,
		HLIR_VALUE_OP_LOGIC_AND: lambda a, b: a and b,
		HLIR_VALUE_OP_BITWISE_OR: lambda a, b: a | b,
		HLIR_VALUE_OP_BITWISE_AND: lambda a, b: a & b,
		HLIR_VALUE_OP_BITWISE_XOR: lambda a, b: a ^ b,
		HLIR_VALUE_OP_LT: lambda a, b: a < b,
		HLIR_VALUE_OP_GT: lambda a, b: a > b,
		HLIR_VALUE_OP_LE: lambda a, b: a <= b,
		HLIR_VALUE_OP_GE: lambda a, b: a >= b,
		HLIR_VALUE_OP_ADD: lambda a, b: a + b,
		HLIR_VALUE_OP_SUB: lambda a, b: a - b,
		HLIR_VALUE_OP_MUL: lambda a, b: a * b,
		HLIR_VALUE_OP_DIV: lambda a, b: a / b,
		HLIR_VALUE_OP_REM: lambda a, b: a % b,
	}

	if (op == HLIR_VALUE_OP_DIV) and l.type.is_rational() and (r.asset == 0):
		error("division by zero", ti)
		return ValueBad(ti=ti)

	# У FixedX asset это сырое хранилище (значение * 2^fraction).
	# Для +, -, унарного минуса и сравнений масштаб сокращается сам,
	# а вот при умножении он возводится в квадрат и при делении исчезает -
	# эти две операции сворачиваем через точное значение
	if l.type.is_fixed() and (op in [HLIR_VALUE_OP_MUL, HLIR_VALUE_OP_DIV]):
		return do_bin_immediate_fixed(op, l, r)

	# У целых '/' усекает к нулю, а '%' это остаток от такого деления
	# (docs/lang/value/binary.md) - так считают оба backend'а в run time.
	# В Python и то и другое по полу, и на операндах разных знаков
	# свертка расходится с run time: -10 / 3 это -3, а не -4, и
	# -10 % 3 это -1, а не 2
	if l.type.is_integral():
		if op == HLIR_VALUE_OP_DIV: return python_div(l.asset, r.asset)
		if op == HLIR_VALUE_OP_REM: return python_rem(op, l.asset, r.asset)


	asset = None
	if op in [HLIR_VALUE_OP_EQ, HLIR_VALUE_OP_NE]:
		asset = Value.eq(l, r, ti)
		if op == HLIR_VALUE_OP_NE:
			asset = not asset
	else:
		asset = ops[op](l.asset, r.asset)

	return asset


def do_value_unary_check(v, op, ctx):
	if not v.type.supports(op):
		error("unsuitable value type '%s' for '%s' operation" % (v.type.to_str(), op), v.ti)
		return False
	return True


# `not` - только Bool, `~` - только WordX: две разные операции (docs/lang/value/unary.md)
def do_value_not(x, ctx):
	v = do_rvalue(x['value'], ctx=ctx)
	return do_value_not_op(v, x['ti'], ctx=ctx)


def do_value_not_op(v, ti, ctx):
	if v.is_bad() or v.is_undefined():
		return v

	if not do_value_unary_check(v, HLIR_VALUE_OP_LOGIC_NOT, ctx=ctx):
		return ValueBad(ti=ti)

	nv = ValueNot(v.type, v, ti=ti)

	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	if v.is_immediate():
		nv.stage = HLIR_VALUE_STAGE_COMPILETIME
		if v.asset != None:  # for ValueUndefined
			nv.set_asset(not v.asset)

	return nv


def do_value_bitwise_not(x, ctx):
	v = do_rvalue(x['value'], ctx=ctx)
	return do_value_bitwise_not_op(v, x['ti'], ctx=ctx)


def do_value_bitwise_not_op(v, ti, ctx):
	if v.is_bad() or v.is_undefined():
		return v

	if not do_value_unary_check(v, HLIR_VALUE_OP_BITWISE_NOT, ctx=ctx):
		return ValueBad(ti=ti)

	# `~` на литерале инвертирует его в его же ширине: у hex-литерала это
	# ширина записи (~0x0F это 0xF0, ~0xF это 0), у десятичного - по
	# значению (~0 это 1). Результат - снова литерал, и шире исходного он
	# не становится (Word32 ~0x0F это 0x000000F0). Hex-литерал ширину
	# сохраняет, десятичный может сузиться. У отрицательного литерала
	# такой ширины нет - его сперва надо сконструировать в WordX
	if v.type.is_integer():
		if v.asset < 0:
			error("expected non-negative integer value", v.ti)
			return ValueBad(ti=ti)
		mask = (1 << v.type.width) - 1
		return value_integer_bits(ValueNot(v.type, v, ti=ti), ~v.asset & mask, v)

	nv = ValueNot(v.type, v, ti=ti)

	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	if v.is_immediate():
		nv.stage = HLIR_VALUE_STAGE_COMPILETIME
		if v.asset != None:  # for ValueUndefined
			nv.set_asset(~v.asset)

	return nv


# `~` или сдвиг `nv` над литералом `v`: у литерала нет типа времени
# исполнения, так что значение `num` сворачивается сразу - в asset, а
# узел остается, как у любой другой свертки (бэкенд выбирает, что
# печатать: modest - запись, C - asset, ведь у C свои ширина и знак:
#   ~0x0F      // modest: ~0x0F    C: 0xF0, не ~0x0F (это -16)
# Тип результата - снова литерал: hex-литерал сохраняет ширину записи
# (Word32 ~0x0F это 0x000000F0), десятичный получает ширину по значению
def value_integer_bits(nv, num, v):
	if is_spelled(v.type):
		nv.change_type(type_integer_spelled(v.type.width, ti=nv.ti))
	else:
		nv.change_type(value_integer_create(num, ti=nv.ti).type)
	nv.set_asset(num)
	nv.stage = HLIR_VALUE_STAGE_COMPILETIME
	return nv


def do_value_neg(x, ctx):
	v = do_rvalue(x['value'], ctx=ctx)
	return do_value_neg_op(v, x['ti'], ctx=ctx)


def do_value_neg_op(v, ti, ctx):
	if v.is_bad() or v.is_undefined():
		return v

	vtype = v.type

	if not do_value_unary_check(v, HLIR_VALUE_OP_NEG, ctx=ctx):
		return ValueBad(ti=ti)

	if not vtype.is_generic():
		if vtype.is_unsigned():
			error("expected value with signed type", v.ti)
	else:
		# is generic type
		# отрицание делает generic-число знаковым
		# (!) знаковость правим на копии: объект generic-типа бывает общим -
		# напр. typeInteger стоит типом у всех встроенных констант target.*,
		# и пометка на нём разъехалась бы по всему модулю
		vtype = vtype.copy()
		vtype.signed = True
		vtype.unsigned = False

	nv = ValueNeg(vtype, v, ti=ti)

	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	if v.is_immediate():
		nv.stage = HLIR_VALUE_STAGE_COMPILETIME
		if v.asset != None:  # for ValueUndefined
			nv.set_asset(-v.asset)

		# generic Float (builtin.inf) так и остается generic Float:
		# у Rational бесконечности не бывает
		if nv.type.is_generic() and not nv.type.is_float():
			if isinstance(v.asset, int):
				nt = type_integer_for(v.asset, ti=v.ti)
			else:
				nt = type_rational_create(ti=v.ti)
			nv.change_type(nt)
		return nv

	return nv


def do_value_pos(x, ctx):
	v = do_rvalue(x['value'], ctx=ctx)
	return do_value_pos_op(v, x['ti'], ctx=ctx)


def do_value_pos_op(v, ti, ctx):
	if v.is_bad() or v.is_undefined():
		return v

	vtype = v.type

	if not do_value_unary_check(v, HLIR_VALUE_OP_POS, ctx=ctx):
		return ValueBad(ti=ti)

	if vtype.is_unsigned():
		error("expected value with signed type", v.ti)

	nv = ValuePos(vtype, v, ti=ti)

	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	if v.is_immediate():
		nv.stage = HLIR_VALUE_STAGE_COMPILETIME
		if v.asset != None:  # for ValueUndefined
			nv.set_asset(+v.asset)

	if nv.type.is_generic():
		if isinstance(v.asset, int):
			nt = type_integer_for(v.asset, ti=v.ti)
		else:
			nt = type_rational_create(ti=v.ti)
		nv.change_type(nt)

	return nv


# sibling modules last: see __init__.py
from .util import cmodule_use, python_div, python_rem
from .expr import do_rvalue, hlir_op_of_ast, type_integer_spelled
