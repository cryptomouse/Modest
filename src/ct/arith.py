# Арифметика времени компиляции: операции над голыми asset'ами.
# Целое на целевой машине - в utils/bits.py, вещественное - в utils/real.py.
#
# Ни Type, ни Value здесь нет: тип операнда описывает Num - то, что
# нужно машине (вид, ширина, знак, масштаб FixedX). Семантика свертывает
# через этот модуль константы; так же через него будет считать и VM для
# ct-вызовов. Поэтому ошибки здесь - исключения, а не error(): место
# ошибки знает только вызывающий.

from dataclasses import dataclass
from hlir.values import (
	HLIR_VALUE_OP_LOGIC_OR, HLIR_VALUE_OP_LOGIC_AND, HLIR_VALUE_OP_LOGIC_NOT,
	HLIR_VALUE_OP_BITWISE_OR, HLIR_VALUE_OP_BITWISE_AND, HLIR_VALUE_OP_BITWISE_XOR,
	HLIR_VALUE_OP_BITWISE_NOT, HLIR_VALUE_OP_SHL, HLIR_VALUE_OP_SHR,
	HLIR_VALUE_OP_LT, HLIR_VALUE_OP_GT, HLIR_VALUE_OP_LE, HLIR_VALUE_OP_GE,
	HLIR_VALUE_OP_EQ, HLIR_VALUE_OP_NE,
	HLIR_VALUE_OP_ADD, HLIR_VALUE_OP_SUB, HLIR_VALUE_OP_MUL, HLIR_VALUE_OP_DIV,
	HLIR_VALUE_OP_REM, HLIR_VALUE_OP_NEG, HLIR_VALUE_OP_POS,
)
from utils.bits import nbits_for_num
from utils.real import float_overflows, fixed_from_number, fixed_to_number


# Num.kind
NUM_INTEGER = 'integer'    # generic-литерал: ширина - это ширина записи
NUM_RATIONAL = 'rational'  # точная дробь (Fraction), ширины нет
NUM_INT = 'int'
NUM_NAT = 'nat'
NUM_WORD = 'word'
NUM_FIXED = 'fixed'        # asset - сырое хранилище: значение * 2^fraction
NUM_FLOAT = 'float'
NUM_BOOL = 'bool'
NUM_CHAR = 'char'
NUM_OTHER = 'other'        # указатель, строка и прочее: только == и !=

NUM_INTEGRAL = (NUM_INTEGER, NUM_INT, NUM_NAT)


@dataclass(frozen=True)
class Num:
	kind: str
	width: int
	signed: bool
	fraction: int = 0


class ArithError(Exception):
	pass


class DivByZero(ArithError):
	def __init__(self):
		super().__init__("division by zero")


_bin_ops = {
	HLIR_VALUE_OP_LOGIC_OR: lambda a, b: a or b,
	HLIR_VALUE_OP_LOGIC_AND: lambda a, b: a and b,
	HLIR_VALUE_OP_BITWISE_OR: lambda a, b: a | b,
	HLIR_VALUE_OP_BITWISE_AND: lambda a, b: a & b,
	HLIR_VALUE_OP_BITWISE_XOR: lambda a, b: a ^ b,
	HLIR_VALUE_OP_LT: lambda a, b: a < b,
	HLIR_VALUE_OP_GT: lambda a, b: a > b,
	HLIR_VALUE_OP_LE: lambda a, b: a <= b,
	HLIR_VALUE_OP_GE: lambda a, b: a >= b,
	HLIR_VALUE_OP_EQ: lambda a, b: a == b,
	HLIR_VALUE_OP_NE: lambda a, b: a != b,
	HLIR_VALUE_OP_ADD: lambda a, b: a + b,
	HLIR_VALUE_OP_SUB: lambda a, b: a - b,
	HLIR_VALUE_OP_MUL: lambda a, b: a * b,
	HLIR_VALUE_OP_DIV: lambda a, b: a / b,
	HLIR_VALUE_OP_REM: lambda a, b: a % b,
}


# a op b: оба операнда уже одного типа num
def binary(op, num, a, b):
	if op in (HLIR_VALUE_OP_DIV, HLIR_VALUE_OP_REM) and b == 0:
		raise DivByZero()

	# Для +, -, унарного минуса и сравнений масштаб FixedX сокращается
	# сам, а при умножении он возводится в квадрат и при делении исчезает:
	#   1.5 * 2.0   // fraction 8: raw 384 * 512 = 196608, а 3.0 это 768
	# эти две операции считаем через точное значение
	if num.kind == NUM_FIXED and op in (HLIR_VALUE_OP_MUL, HLIR_VALUE_OP_DIV):
		return _fixed_mul_div(op, num.fraction, a, b)

	# У целых '/' усекает к нулю, а '%' это остаток от такого деления
	# (docs/lang/value/binary.md) - так считают оба backend'а в run time.
	# В Python и то и другое по полу:
	#   -10 / 3    // modest: -3, Python -10 // 3: -4
	#   -10 % 3    // modest: -1, Python -10 % 3: 2
	if num.kind in NUM_INTEGRAL:
		if op == HLIR_VALUE_OP_DIV: return div_trunc(a, b)
		if op == HLIR_VALUE_OP_REM: return rem_trunc(a, b)

	return _bin_ops[op](a, b)


def _fixed_mul_div(op, fraction, a, b):
	x = fixed_to_number(a, fraction)
	y = fixed_to_number(b, fraction)
	if op == HLIR_VALUE_OP_MUL:
		q = x * y
	else:
		q = x / y
	# считаем точно и округляем один раз, в конце
	return fixed_from_number(q, fraction)


# a << n, a >> n
# Литерал сдвигается в ширине своей записи: 0x01 << 4 это 0x10,
# а 0x01 << 8 - уже 0. WordX до своей ширины обрезает Value.set_asset
def shift(op, num, a, n):
	if op == HLIR_VALUE_OP_SHL:
		x = a << n
		if num.kind == NUM_INTEGER:
			x &= _mask(num.width)
		return x
	return a >> n


def unary(op, num, a):
	if op == HLIR_VALUE_OP_NEG:
		return -a
	if op == HLIR_VALUE_OP_POS:
		return +a
	if op == HLIR_VALUE_OP_LOGIC_NOT:
		return not a

	assert(op == HLIR_VALUE_OP_BITWISE_NOT)
	# Литерал инвертируется в ширине своей записи:
	#   ~0x0F    // 0xF0, а не -16
	if num.kind == NUM_INTEGER:
		return ~a & _mask(num.width)
	return ~a


# Помещается ли x в num. У литерала и Rational ширины нет - им
# помещается все; у FloatX предел задает экспонента, а не ширина
def fits(num, x):
	if num.kind in (NUM_INTEGER, NUM_RATIONAL):
		return True
	if num.kind == NUM_FLOAT:
		return not float_overflows(x, num.width)
	if nbits_for_num(x, signed=num.signed) > num.width:
		return False
	return num.signed or x >= 0


def div_trunc(a, b):
	if (a < 0) != (b < 0):
		return -(-a // b)
	return a // b


def rem_trunc(a, b):
	return a - div_trunc(a, b) * b


def _mask(width):
	return (1 << width) - 1
