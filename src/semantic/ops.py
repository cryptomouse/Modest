# src/semantic/ops.py
#
# Operators: binary, shift and unary, with constant folding.

from hlir import *
from printer import str_type
from error import *
from ct import arith
from utils.bits import nbits_for_num
from utils.real import float_max, str_fractional
from .common_type import common_type
from .cons import value_cons_implicit, value_array_concat, value_string_concat, info_number_into_word


def do_value_shift_op(op, left, right, ti):
	def value_shift_create(op, left, right, ti):
		if op == HLIR_VALUE_OP_SHL:
			return ValueShl(left.type, left, right, ti=ti)
		return ValueShr(left.type, left, right, ti=ti)

	# Слева только слово: hex-литерал сдвигается в ширине своей записи
	# (0x01 << 4 это 0x10, а 0x01 << 8 - уже 0), а десятичный - число,
	# ширины бит у него нет.  Справа - число, и десятичное тоже
	if not left.type.is_word():
		expected_word_error(left)
		return ValueBad(ti=ti)

	if not (right.type.is_nat() or (right.type.is_integer() and right.asset >= 0)):
		error("expected natural or non-negative integer value", right.ti)
		return ValueBad(ti=ti)

	# у литерала нет типа времени исполнения - на сколько сдвигать,
	# надо знать уже сейчас
	if left.type.is_generic() and not right.is_immediate():
		error("a literal can only be shifted by a compile-time count", right.ti)
		info("give the literal a type first, e.g. `Word32 0x01 << n`", left.ti)
		return ValueBad(ti=ti)

	asset = None
	stage = HLIR_VALUE_STAGE_RUNTIME
	if left.is_immediate() and right.is_immediate():
		stage = HLIR_VALUE_STAGE_COMPILETIME
		if left.asset != None and right.asset != None:
			asset = arith.shift(op, num_of_type(left.type), left.asset, right.asset)

	nv = value_shift_create(op, left, right, ti)
	nv.set_asset(asset)
	nv.stage = stage
	return nv


# Побитовые операции - только над словами.  Десятичный литерал - число, а
# не биты, даже рядом с WordX:
#   w & 1      // ошибка: w & 0x1
#   ~0         // ошибка: ~Word32 0
def expected_word_error(v):
	error("expected word value", v.ti)
	if v.type.is_integer():
		info("a decimal number is not a bit pattern: write it in hex (`0x1`) or construct a word (`Word32 n`)", v.ti)


BINARY_BITWISE_OPS = (HLIR_VALUE_OP_BITWISE_AND, HLIR_VALUE_OP_BITWISE_OR, HLIR_VALUE_OP_BITWISE_XOR)


# Какие операторы есть у типа.  Спрашивают об этом только операторы этого
# модуля, поэтому в таблицах лишь бинарные и унарные `not`, `~`, `-`, `+`:
# разыменование, индекс и доступ к полю проверяют каждый у себя (expr.py)
EQ_OPS = (HLIR_VALUE_OP_EQ, HLIR_VALUE_OP_NE)
RELATIONAL_OPS = (HLIR_VALUE_OP_LT, HLIR_VALUE_OP_GT, HLIR_VALUE_OP_LE, HLIR_VALUE_OP_GE)
ARITHMETICAL_OPS = (HLIR_VALUE_OP_ADD, HLIR_VALUE_OP_SUB, HLIR_VALUE_OP_MUL, HLIR_VALUE_OP_DIV, HLIR_VALUE_OP_NEG, HLIR_VALUE_OP_POS)
REM_OP = (HLIR_VALUE_OP_REM,)
LOGICAL_OPS = (HLIR_VALUE_OP_LOGIC_OR, HLIR_VALUE_OP_LOGIC_AND, HLIR_VALUE_OP_LOGIC_NOT)
BITWISE_OPS = (HLIR_VALUE_OP_BITWISE_OR, HLIR_VALUE_OP_BITWISE_XOR, HLIR_VALUE_OP_BITWISE_AND, HLIR_VALUE_OP_BITWISE_NOT)

WORD_OPS = EQ_OPS + BITWISE_OPS
INT_OPS = EQ_OPS + RELATIONAL_OPS + ARITHMETICAL_OPS + REM_OP
FLOAT_OPS = EQ_OPS + RELATIONAL_OPS + ARITHMETICAL_OPS
BOOL_OPS = EQ_OPS + LOGICAL_OPS
STRING_OPS = EQ_OPS + (HLIR_VALUE_OP_ADD,)
ARRAY_OPS = EQ_OPS + (HLIR_VALUE_OP_ADD,)
INTEGER_OPS = EQ_OPS + RELATIONAL_OPS + ARITHMETICAL_OPS + REM_OP
RATIONAL_OPS = EQ_OPS + RELATIONAL_OPS + ARITHMETICAL_OPS


# String, Integer и Rational проверяются раньше IntX и прочих: у них
# свой класс, а вид (kind) - нет, у Rational он такой же, как у Integer
def type_ops(t):
	if t.is_string(): return STRING_OPS
	if t.is_integer(): return INTEGER_OPS
	if t.is_rational(): return RATIONAL_OPS
	if t.is_word(): return WORD_OPS
	if t.is_int() or t.is_nat(): return INT_OPS
	if t.is_float() or t.is_fixed(): return FLOAT_OPS
	if t.is_bool(): return BOOL_OPS
	if t.is_char(): return EQ_OPS
	if t.is_array(): return ARRAY_OPS
	if t.is_record() or t.is_pointer() or t.is_func() or t.is_variant(): return EQ_OPS
	return ()


def type_supports(t, op):
	if t.is_bad():
		# у плохого типа есть любая операция - иначе ошибки посыпятся каскадом
		return True
	return op in type_ops(t)


# Type -> Num: то, что нужно от типа свертке (ct/arith.py)
def num_of_type(t):
	if t.is_integer(): kind = arith.NUM_INTEGER
	elif t.is_rational(): kind = arith.NUM_RATIONAL
	elif t.is_int(): kind = arith.NUM_INT
	elif t.is_nat(): kind = arith.NUM_NAT
	elif t.is_word(): kind = arith.NUM_WORD
	elif t.is_fixed(): kind = arith.NUM_FIXED
	elif t.is_float(): kind = arith.NUM_FLOAT
	elif t.is_bool(): kind = arith.NUM_BOOL
	elif t.is_char(): kind = arith.NUM_CHAR
	else: kind = arith.NUM_OTHER
	return arith.Num(kind, t.width, t.is_signed(), t.fraction)


def do_value_bin_op(op, l, r, ti, ctx):
	if l.is_bad() or r.is_bad():
		t = common_type(l.type, r.type, ti)
		return ValueBad(type=t, ti=ti)

	# Ops with different types
	if op == HLIR_VALUE_OP_ADD:
		if l.type.is_array() and r.type.is_array():
			error("cannot concat arrays", ti)
			return value_array_concat(l, r, ti)
		if l.type.is_string() and r.type.is_string():
			return value_string_concat(l, r, ti)

	# до общего типа: в нем десятичное число уже стало бы словом.  Рядом
	# с IntX ошибка в самом IntX, о нем и скажет type_supports
	if op in BINARY_BITWISE_OPS:
		for v, other in ((l, r), (r, l)):
			if v.type.is_integer() and (other.type.is_word() or other.type.is_integer()):
				expected_word_error(v)
				return ValueBad(ti=ti)

	ct = common_type(l.type, r.type, ti)
	if ct == None:
		error("different types '%s' & '%s' in operation" % (str_type(l.type), str_type(r.type)), ti)
		info_number_into_word(l.type, r.type, r.ti)
		info_number_into_word(r.type, l.type, l.ti)
		return ValueBad(ti=ti)

	if l.is_undefined() or r.is_undefined():
		return ValueBad(type=ct, ti=ti)

	l = value_cons_implicit(ct, l)
	r = value_cons_implicit(ct, r)

	if l.is_bad() or r.is_bad():
		return ValueBad(type=ct, ti=ti)

	# Check if arguments are valid for the operation
	if not type_supports(l.type, op):
		error("unsuitable value type '%s' for '%s' operation" % (str_type(l.type), op), l.ti)
		return ValueBad(type=ct, ti=ti)

	if not type_supports(r.type, op):
		error("unsuitable value type '%s' for '%s' operation" % (str_type(r.type), op), r.ti)
		return ValueBad(type=ct, ti=ti)

	if not Type.eq(l.type, r.type, []):
		error("cannot implicitly cons to common type '%s' & '%s'" % (str_type(l.type), str_type(r.type)), ti)
		return ValueBad(type=ct, ti=ti)

	# Now and further types must be equal (!)

	t = ct
	if (op in EQ_OPS) or (op in RELATIONAL_OPS):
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

			# ширина по значению - только для Integer; дробному она не нужна,
			# а у nan/inf ее и не посчитать:  builtin.nan + 1  ->  int(nan)
			if t.is_integer():
				t = type_integer_create(width=nbits_for_num(asset, signed=t.is_signed()), ti=ti)
			else:
				check_fold_fits(t, asset, ti)

	nv = ValueBin(t, op, l, r, ti=ti)
	nv.set_asset(asset)
	nv.stage = stage
	return nv


# Свернутое значение должно поместиться в тип - как при бинарной
# операции, так и при унарном минусе:
#   Int8 100 + Int8 100    // integer overflow
#   -(Int8 -128)           // integer overflow
def check_fold_fits(t, asset, ti):
	if arith.fits(num_of_type(t), asset):
		return

	if t.is_float():
		error("float overflow", ti)
		info("`%s` holds at most %s"
			% (str_type(t), str_fractional(float_max(t.width), 64)), ti)
	else:
		# у FixedX разрядность съедает масштаб, и "integer overflow"
		# на дробном типе читается странно
		error("fixed point overflow" if t.is_fixed() else "integer overflow", ti)


# Равенство двух констант при свертке `==`/`!=`. У массива asset - список
# Value, у записи - список Initializer, их сравниваем поэлементно:
#   [1, 2] == [1, 2]                  ->  true
#   {a = 1, b = 2} == {a = 1, b = 3}  ->  false
def value_eq(l, r):
	if l.type.is_array():
		return value_array_eq(l, r)
	if l.type.is_record():
		return value_record_eq(l, r)
	return l.asset == r.asset


def value_array_eq(l, r):
	if not (l.is_immediate() and r.is_immediate()):
		return False

	lvolume = l.type.volume
	rvolume = r.type.volume
	if not (lvolume.is_immediate() and rvolume.is_immediate()):
		return False

	if lvolume.asset != rvolume.asset:
		return False

	for lx, rx in zip(l.asset, r.asset):
		if not value_eq(lx, rx):
			return False

	return True


def value_record_eq(l, r):
	if not (l.is_immediate() and r.is_immediate()):
		return False

	if len(l.asset) != len(r.asset):
		return False

	for lx, rx in zip(l.asset, r.asset):
		if not value_eq(lx.value, rx.value):
			return False

	return True


def do_bin_immediate(op, l, r, ti):
	if op in EQ_OPS and l.type.is_aggregate():
		eq = value_eq(l, r)
		return eq if op == HLIR_VALUE_OP_EQ else not eq

	try:
		return arith.binary(op, num_of_type(l.type), l.asset, r.asset)
	except arith.ArithError as e:
		error(str(e), ti)
		return None


def do_value_unary_check(v, op, ctx):
	if not type_supports(v.type, op):
		error("unsuitable value type '%s' for '%s' operation" % (str_type(v.type), op), v.ti)
		return False
	return True


# `not` - только Bool, `~` - только WordX: две разные операции (docs/lang/value/unary.md)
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
			nv.set_asset(arith.unary(HLIR_VALUE_OP_LOGIC_NOT, num_of_type(v.type), v.asset))

	return nv


def do_value_bitwise_not_op(v, ti, ctx):
	if v.is_bad() or v.is_undefined():
		return v

	if v.type.is_integer():
		expected_word_error(v)
		return ValueBad(ti=ti)

	if not do_value_unary_check(v, HLIR_VALUE_OP_BITWISE_NOT, ctx=ctx):
		return ValueBad(ti=ti)

	nv = ValueNot(v.type, v, ti=ti)

	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	if v.is_immediate():
		nv.stage = HLIR_VALUE_STAGE_COMPILETIME
		if v.asset != None:  # for ValueUndefined
			nv.set_asset(arith.unary(HLIR_VALUE_OP_BITWISE_NOT, num_of_type(v.type), v.asset))

	return nv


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
			asset = arith.unary(HLIR_VALUE_OP_NEG, num_of_type(v.type), v.asset)
			check_fold_fits(nv.type, asset, ti)
			nv.set_asset(asset)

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
			nv.set_asset(arith.unary(HLIR_VALUE_OP_POS, num_of_type(v.type), v.asset))

	if nv.type.is_generic():
		if isinstance(v.asset, int):
			nt = type_integer_for(v.asset, ti=v.ti)
		else:
			nt = type_rational_create(ti=v.ti)
		nv.change_type(nt)

	return nv

