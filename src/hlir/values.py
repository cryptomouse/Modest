# src/hlir/values.py
#
# Value nodes: Value, its storage classes and stages, the Value* classes
# and create_default_value.

from __future__ import annotations

import copy
from utils.bits import pack_int
from utils.real import pack_float
from .base import *
from .stmts import StmtImport
from .types import *


HLIR_VALUE_OP_LOGIC_OR = 'logical-or'
HLIR_VALUE_OP_LOGIC_AND = 'logical-and'
HLIR_VALUE_OP_LOGIC_NOT = 'logical-not'

HLIR_VALUE_OP_BITWISE_AND = 'bitwise-and'
HLIR_VALUE_OP_BITWISE_XOR = 'bitwise-xor'
HLIR_VALUE_OP_BITWISE_OR = 'bitwise-or'
HLIR_VALUE_OP_BITWISE_NOT = 'bitwise-not'

HLIR_VALUE_OP_SHL = 'shl'
HLIR_VALUE_OP_SHR = 'shr'

HLIR_VALUE_OP_LT = 'lt'
HLIR_VALUE_OP_GT = 'gt'
HLIR_VALUE_OP_LE = 'le'
HLIR_VALUE_OP_GE = 'ge'
HLIR_VALUE_OP_EQ = 'eq'
HLIR_VALUE_OP_NE = 'ne'

HLIR_VALUE_OP_ADD = 'add'
HLIR_VALUE_OP_SUB = 'sub'
HLIR_VALUE_OP_MUL = 'mul'
HLIR_VALUE_OP_DIV = 'div'
HLIR_VALUE_OP_REM = 'rem'
HLIR_VALUE_OP_NEG = 'neg'
HLIR_VALUE_OP_POS = 'pos'

HLIR_VALUE_OP_STRCAT = 'strcat'
HLIR_VALUE_OP_ARRCAT = 'arrcat'


HLIR_VALUE_STORAGE_CLASS_UNKNOWN = 'HLIR_VALUE_STORAGE_CLASS_UNKNOWN'
HLIR_VALUE_STORAGE_CLASS_EXTERN = 'HLIR_VALUE_STORAGE_CLASS_EXTERN'
HLIR_VALUE_STORAGE_CLASS_GLOBAL = 'HLIR_VALUE_STORAGE_CLASS_GLOBAL'
HLIR_VALUE_STORAGE_CLASS_PARAM = 'HLIR_VALUE_STORAGE_CLASS_PARAM'
HLIR_VALUE_STORAGE_CLASS_LOCAL = 'HLIR_VALUE_STORAGE_CLASS_LOCAL'
HLIR_VALUE_STORAGE_CLASS_REGISTER = 'HLIR_VALUE_STORAGE_CLASS_REGISTER'


HLIR_VALUE_STAGE_UNKNOWN = 'HLIR_VALUE_STAGE_UNKNOWN'
HLIR_VALUE_STAGE_COMPILETIME = 'HLIR_VALUE_STAGE_COMPILETIME'
HLIR_VALUE_STAGE_LINKTIME = 'HLIR_VALUE_STAGE_LINKTIME'
HLIR_VALUE_STAGE_RUNTIME = 'HLIR_VALUE_STAGE_RUNTIME'


class Value(Entity):
	id: Id | None
	definition: StmtDef | None

	def __init__(self, type: Type, ti: TextInfo | None = None):
		super().__init__(ti)
		self.id = None
		self.type = type
		self.storage_class = HLIR_VALUE_STORAGE_CLASS_REGISTER
		self.stage = HLIR_VALUE_STAGE_UNKNOWN
		self.attributes = {}
		self.definition = None  # *StmtDefVar, *StmtDefConst, *StmtDefFunc
		self.is_lvalue = False
		self.is_pure = False
		self.is_initialized = True

		# значение синтезировано компилятором как умолчание для типа:
		# инициализатор не был написан (см. zero_default_value).
		# Само значение при этом настоящее - ноль своего типа
		self.default_value = False

		# in case of scalar value type here is code
		# in case of record value here is list of Initializer objects
		# in case of array value here is list of values
		# (!) Array & Record items can be not only immediate value (!)
		self.asset = None

		self.nl = 0


	# Нормализует и присваивает asset (согласно типу значения)
	def set_asset(self, a):
		t = self.type
		# generic-слово - тоже биты своей ширины:  ~0x0F  ->  0xF0, а не -16
		if not t.is_generic() or t.is_word():
			try:
				if t.is_int():
					a = pack_int(int(a), width=t.width, signed=True)
				elif t.is_nat() or t.is_word():
					a = pack_int(int(a), width=t.width, signed=False)
				elif t.is_fixed():
					# у FixedX asset это сырое хранилище (см. utils/real.py)
					a = pack_int(int(a), width=t.width, signed=True)
				elif t.is_float():
					a = pack_float(a, t.width)
			except (ValueError, TypeError):
				# int() над тем, что числом не является; переполнение
				# диапазона сюда больше не долетает - pack_float насыщает до +/- inf
				pass

		self.asset = a


	def change_type(self, t):
		self.type = t


	def cp_immediate(to, _from):
		if _from.asset != None:
			to.set_asset(_from.asset)

		to.stage = _from.stage
		return


	def isLvalue(self):
		return self.is_lvalue

	def is_immediate(self):
		return self.stage == HLIR_VALUE_STAGE_COMPILETIME

	def is_immutable(self):
		# ONLY lvalue CAN be a mutable value
		return not self.isLvalue()

	def is_linktime(self):
		return self.stage == HLIR_VALUE_STAGE_LINKTIME

	def is_runtime(self):
		return self.stage == HLIR_VALUE_STAGE_RUNTIME

	def is_bad(self):
		return isinstance(self, ValueBad)

	def is_undefined(self):
		return isinstance(self, ValueUndefined)

	def is_default(self):
		return self.default_value

	def is_literal(self):
		return isinstance(self, ValueLiteral)

	def is_array(self):
		return isinstance(self, ValueArray)

	def is_record(self):
		return isinstance(self, ValueRecord)

	def is_const(self):
		return isinstance(self, ValueConst)

	def is_var(self):
		return isinstance(self, ValueVar)

	def is_func(self):
		return isinstance(self, ValueFunc)

	def is_subexpr(self):
		return isinstance(self, ValueSubexpr)

	def is_new(self):
		return isinstance(self, ValueNew)

	def is_va_arg(self):
		return isinstance(self, ValueVaArg)

	def is_va_start(self):
		return isinstance(self, ValueVaStart)

	def is_va_end(self):
		return isinstance(self, ValueVaEnd)

	def is_va_copy(self):
		return isinstance(self, ValueVaCopy)

	def is_bin(self):
		return isinstance(self, ValueBin)

	def is_logic_or(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_LOGIC_OR

	def is_logic_and(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_LOGIC_AND

	def is_logic_not(self):
		return isinstance(self, ValueNot) and self.value.type.is_bool()

	def is_not(self):
		return isinstance(self, ValueNot) #and not self.value.type.is_bool()

	def is_add(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_ADD

	def is_sub(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_SUB

	def is_mul(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_MUL

	def is_div(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_DIV

	def is_rem(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_REM

	def is_neg(self):
		return isinstance(self, ValueNeg)

	def is_pos(self):
		return isinstance(self, ValuePos)

	def is_shl(self):
		return isinstance(self, ValueShl)

	def is_shr(self):
		return isinstance(self, ValueShr)

	def is_lt(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_LT

	def is_gt(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_GT

	def is_le(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_LE

	def is_ge(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_GE

	def is_eq(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_EQ

	def is_ne(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_NE

	def is_cons(self):
		return isinstance(self, ValueCons)

	def is_call(self):
		return isinstance(self, ValueCall)

	def is_ref(self):
		return isinstance(self, ValueRef)

	def is_deref(self):
		return isinstance(self, ValueDeref)

	def is_index(self):
		return isinstance(self, ValueIndex)

	def is_slice(self):
		return isinstance(self, ValueSlice)

	def is_access_record(self):
		return isinstance(self, ValueAccessRecord)

	def is_sizeof_type(self):
		return isinstance(self, ValueSizeofType)

	def is_sizeof_value(self):
		return isinstance(self, ValueSizeofValue)

	def is_alignof_type(self):
		return isinstance(self, ValueAlignofType)

	def is_alignof_value(self):
		return isinstance(self, ValueAlignofValue)

	def is_offsetof(self):
		return isinstance(self, ValueOffsetof)

	def is_lengthof_value(self):
		return isinstance(self, ValueLengthofValue)

	def is_lengthof_type(self):
		return isinstance(self, ValueLengthofType)

	def is_access_module(self):
		return isinstance(self, ValueAccessModule)


	def is_global(self):
		return self.storage_class == HLIR_VALUE_STORAGE_CLASS_GLOBAL
	
	def is_local(self):
		return self.storage_class == HLIR_VALUE_STORAGE_CLASS_LOCAL
	
	def is_param(self):
		return self.storage_class == HLIR_VALUE_STORAGE_CLASS_PARAM
	
	def is_extern(self):
		return self.storage_class == HLIR_VALUE_STORAGE_CLASS_EXTERN
	
	def is_register(self):
		return self.storage_class == HLIR_VALUE_STORAGE_CLASS_REGISTER


	# Нуль здесь - нуль во всех битах (только для immediate): по нему
	# пропускают элементы и заменяют литерал на memset. Поэтому -0.0 - не
	# нуль:
	#   {x = -0.0} -> zeroinitializer  дал бы x = +0.0
	def is_zero_bits(self):
		# и не linktime: адрес известен только линкеру, нуль ли он - нет
		if not self.is_immediate():
			return False

		if self.is_literal():
			return self.asset == 0 or self.asset == []

		if self.type.is_array():
			if self.asset != None:
				for item in self.asset:
					if not item.is_zero_bits():
						return False
			return True

		if self.type.is_record():
			for initializer in self.asset:
				if not initializer.value.is_zero_bits():
					return False
			return True

		return self.asset == 0 and not self.is_negated_zero()


	# Свертка идет в Fraction, а у него нуль без знака: -0.0 сворачивается
	# в тот же 0, что и 0.0 - поэтому знак нуля восстанавливаем по дереву:
	# нечетное число отрицаний над нулем дает -0.0. Идем и сквозь имя
	# константы, и к элементу константного литерала:
	#   const z = -0.0           z, -(0.0), Float64 z  ->  -0.0,  -z  ->  +0.0
	#   const p = P {x = -0.0}   p.x                   ->  -0.0
	def is_negated_zero(self):
		if not self.type.is_fractional() or self.asset != 0:
			return False

		neg = False
		v = self
		while v != None:
			# у целого и у FixedX нуль один:  Float64 (Int32 -0)  ->  +0.0
			if not (v.type.is_fractional() or v.type.is_integer()):
				return False

			if v.is_neg():
				neg = not neg
				v = v.value
			elif v.is_pos() or v.is_subexpr() or v.is_cons() or v.is_access_module():
				v = v.value
			elif v.is_const():
				v = v.init_value
			elif v.is_index() or v.is_access_record():
				v = _folded_item(v)
			else:
				return neg

		# элемента в литерале нет: он по умолчанию, +0.0
		return neg


	def copy(self):
		v = copy.copy(self)
		v.attributes = copy.copy(self.attributes)
		return v


class ValueBad(Value):
	def __init__(self, type: Type | None = None, ti: TextInfo | None = None):
		if type == None:
			type=TypeBad(ti)
		super().__init__(type=type, ti=ti)
		self.id = Id('<value_bad>')


class ValueUndefined(Value):
	def __init__(self, type: Type, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		super().__init__(type=type, ti=ti)
		self.asset = None


class ValueLiteral(Value):
	def __init__(self, type: Type, asset, ti: TextInfo | None):
		assert(isinstance(type, Type))
		super().__init__(type=type, ti=ti)
		self.set_asset(asset)
		self.stage = HLIR_VALUE_STAGE_COMPILETIME


class ValueArray(Value):
	def __init__(self, type: Type, items: list[Value], ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		super().__init__(type=type, ti=ti)
		self.set_asset(items)
		self.stage = HLIR_VALUE_STAGE_COMPILETIME


class ValueRecord(Value):
	def __init__(self, type: Type, initializers: list[Initializer], ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		super().__init__(type=type, ti=ti)
		self.set_asset(initializers)
		self.stage = HLIR_VALUE_STAGE_COMPILETIME


# ищем инициализатор поля id в asset литерала записи
def record_initializer_get(initializers, id):
	for ini in initializers:
		if ini.id.str == id:
			return ini
	return None


# Значение типа t по умолчанию.  Составное - в той же форме, что фронтенд
# строит для написанного руками `T {}` / `T []`: явное конструирование из
# пустого generic-литерала, asset уже заполнен.  По этой форме его узнают
# бэкенды (is_default_literal в backend/llvm/codegen.py)
#	Cell {}     ->  ValueCons(Cell, {}),     asset [n = 7, m = 0]
#	[3]Nat8 []  ->  ValueCons([3]Nat8, []),  asset [0, 0, 0]
# Собираем сами, не правилами конструирования (semantic/cons): HLIR лежит
# ниже semantic, а бэкенды зовут эту функцию, когда semantic уже отработал
def create_default_value(t, ti):
	assert(isinstance(t, Type))
	assert(ti != None)

	if t.is_array():
		from .defs import builtin_ti, value_integer_create
		volume = value_integer_create(0, ti=builtin_ti)
		empty = ValueArray(TypeArray(TypeUndefined(ti), volume=volume, generic=True, ti=ti), items=[], ti=ti)
		nv = ValueCons(t, t, empty, 'explicit', ti=ti)
		items = []
		if t.is_sized_array() and not t.is_runtime_sized():
			items = [create_default_value(t.of, ti) for _ in range(t.volume.asset)]
		nv.set_asset(items)
		return nv

	if t.is_record():
		empty = ValueRecord(TypeRecord([], generic=True, ti=ti), initializers=[], ti=ti)
		nv = ValueCons(t, t, empty, 'explicit', ti=ti)
		# поле generic-записи помечается implicit (см. Initializer)
		implicit = t.is_generic()
		items = []
		for field in t.fields:
			iv = field.init_value
			if iv == None or iv.is_undefined():
				iv = create_default_value(field.type, ti)
			ni = Initializer(field.id, iv, ti=ti, nl=1)
			ni.implicit = implicit
			items.append(ni)
		nv.set_asset(items)
		return nv

	return ValueLiteral(t, asset=0, ti=ti)


class ValueCons(Value):
	def __init__(self, type: Type, oftype: Type, value: Value, method: str, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(value, Value))
		assert(method in ['implicit', 'explicit', 'unsafe', 'default', 'extra_arg'])
		super().__init__(type=type, ti=ti)
		self.value = value
		self.oftype = oftype
		self.method = method
		self.stage = value.stage


class ValueVar(Value):
	def __init__(self, type: Type, id: Id, init_value: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(id, Id))
		assert(isinstance(init_value, Value))
		super().__init__(type=type, ti=ti)
		self.id = id
		self.init_value = init_value
		self.stage = HLIR_VALUE_STAGE_RUNTIME
		self.is_lvalue = True
		self.is_initialized = False


class ValueConst(Value):
	def __init__(self, type: Type, id: Id, init_value: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(id, Id))
		assert(isinstance(init_value, Value))
		super().__init__(type=type, ti=ti)
		self.id = id
		self.init_value = init_value


class ValueFunc(Value):
	def __init__(self, type: Type, id: Id, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(id, Id))
		super().__init__(type=type, ti=ti)
		self.id = id
		self.is_pure = False
		self.pure_retval = None  # выражение под return чистой функции
		self.param_values = []   # ValueConst параметров (см. create_params)
		self.typedefs = []
		self.funcs = []


class ValueNot(Value):
	def __init__(self, type: Type, value: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(value, Value))
		super().__init__(type=type, ti=ti)
		self.value = value


class ValueNeg(Value):
	def __init__(self, type: Type, value: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(value, Value))
		super().__init__(type=type, ti=ti)
		self.value = value


class ValuePos(Value):
	def __init__(self, type: Type, value: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(value, Value))
		super().__init__(type=type, ti=ti)
		self.value = value


class ValueRef(Value):
	def __init__(self, value: Value, ti: TextInfo | None = None):
		assert(isinstance(value, Value))
		type = TypePointer(value.type, ti=ti)
		super().__init__(type=type, ti=ti)
		self.value = value


class ValueDeref(Value):
	def __init__(self, value: Value, ti: TextInfo | None = None):
		assert(isinstance(value, Value))
		super().__init__(type=value.type.to, ti=ti)
		self.value = value
		self.is_lvalue = True


class ValueSubexpr(Value):
	def __init__(self, value: Value, ti: TextInfo | None = None):
		assert(isinstance(value, Value))
		super().__init__(type=value.type, ti=ti)
		self.value = value


class ValueBin(Value):
	def __init__(self, type: Type, op: str, left: Value, right: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(left, Value))
		assert(isinstance(right, Value))
		super().__init__(type=type, ti=ti)
		self.op = op
		self.left = left
		self.right = right


class ValueShl(Value):
	def __init__(self, type: Type, left: Value, right: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(left, Value))
		assert(isinstance(right, Value))
		super().__init__(type=type, ti=ti)
		self.left = left
		self.right = right


class ValueShr(Value):
	def __init__(self, type: Type, left: Value, right: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(left, Value))
		assert(isinstance(right, Value))
		super().__init__(type=type, ti=ti)
		self.left = left
		self.right = right


class ValueCall(Value):
	def __init__(self, type: Type, func: Value, args: list[Initializer], ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(func, Value))
		assert(isinstance(args, list))
		super().__init__(type=type, ti=ti)
		self.func = func
		self.args = args


class ValueAccessRecord(Value):
	def __init__(self, type: Type, left: Value, field: Field, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(left, Value))
		assert(isinstance(field, Field))
		super().__init__(type=type, ti=ti)
		self.left = left
		self.field = field
		self.is_lvalue = True

	# часть неизменяемого неизменяема, если взята не через указатель:
	#   let c: [4]Int32 = ...;  c[0] = 1    // expected mutable value
	#   let p: *[4]Int32 = &a;  p[0] = 1    // можно
	def is_immutable(self):
		if self.left.type.is_pointer():
			return super().is_immutable()
		return self.left.is_immutable()


class ValueAccessModule(Value):
	def __init__(self, type: Type, imp: StmtImport, id: Id, value: Value, ti: TextInfo | None = None):
		super().__init__(type=type, ti=ti)
		assert(isinstance(type, Type))
		assert(isinstance(imp, StmtImport))
		assert(isinstance(id, Id))
		assert(isinstance(value, Value))
		self.imp = imp
		self.id = id
		self.value = value
		self.stage = value.stage
		self.set_asset(value.asset)
		self.is_lvalue = True


class ValueIndex(Value):
	def __init__(self, type: Type, left: Value, index: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(left, Value))
		super().__init__(type=type, ti=ti)
		self.left = left
		self.index = index
		self.is_lvalue = True

	# см. ValueAccessRecord.is_immutable
	def is_immutable(self):
		if self.left.type.is_pointer():
			return super().is_immutable()
		return self.left.is_immutable()


class ValueSlice(Value):
	def __init__(self, type: Type, left: Value, index_from: Value, index_to: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(left, Value))
		assert(isinstance(index_from, Value))
		assert(isinstance(index_to, Value))
		super().__init__(type=type, ti=ti)
		self.left = left
		self.index_from = index_from
		self.index_to = index_to
		self.is_lvalue = True

	# см. ValueAccessRecord.is_immutable
	def is_immutable(self):
		if self.left.type.is_pointer():
			return super().is_immutable()
		return self.left.is_immutable()


class ValueNew(Value):
	def __init__(self, value: Value, ti: TextInfo | None = None):
		assert(isinstance(value, Value))
		type = TypePointer(value.type, ti=ti)
		super().__init__(type=type, ti=ti)
		self.value = value


# Значение (asset), тип и стадию sizeof/lengthof/alignof/offsetof считает
# семантика (semantic/expr.py) - узел только хранит, от чего он взят

class ValueSizeofType(Value):
	def __init__(self, type: Type, of: Type, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(of, Type))
		super().__init__(type=type, ti=ti)
		self.oftype = of


class ValueSizeofValue(Value):
	def __init__(self, type: Type, of: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(of, Value))
		super().__init__(type=type, ti=ti)
		self.ofvalue = of


class ValueLengthofValue(Value):
	def __init__(self, type: Type, of: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(of, Value))
		super().__init__(type=type, ti=ti)
		self.value = of


class ValueLengthofType(Value):
	def __init__(self, type: Type, of: Type, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(of, Type))
		super().__init__(type=type, ti=ti)
		self.oftype = of


class ValueAlignofType(Value):
	def __init__(self, type: Type, of: Type, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(of, Type))
		super().__init__(type=type, ti=ti)
		self.oftype = of


class ValueAlignofValue(Value):
	def __init__(self, type: Type, of: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(of, Value))
		super().__init__(type=type, ti=ti)
		self.value = of


class ValueOffsetof(Value):
	def __init__(self, type: Type, record: Type, field: Field, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(record, Type))
		assert(isinstance(field, Field))
		super().__init__(type=type, ti=ti)
		self.oftype = record
		self.field = field


class ValueVaStart(Value):
	def __init__(self, type: Type, vaList: Value, lastParam: Value, ti: TextInfo | None = None):
		super().__init__(type=type, ti=ti)
		self.va_list = vaList
		self.last_param = lastParam


class ValueVaArg(Value):
	def __init__(self, type: Type, vaList: Value, ti: TextInfo | None = None):
		super().__init__(type=type, ti=ti)
		self.va_list = vaList


class ValueVaEnd(Value):
	def __init__(self, type: Type, vaList: Value, ti: TextInfo | None = None):
		super().__init__(type=type, ti=ti)
		self.va_list = vaList


class ValueVaCopy(Value):
	def __init__(self, type: Type, dst: Value, src: Value, ti: TextInfo | None = None):
		super().__init__(type=type, ti=ti)
		self.dst = dst
		self.src = src


# Ноль типа - значение, а не свойство типа: строится здесь, и types.py
# значений не знает
#   Int32 -> 0,  {x: Int32} -> {},  [3]Int32 -> [],  T opaque -> undefined
def zero_literal(t, ti=None):
	if isinstance(t, TypeBad):
		return ValueBad(t, ti=ti)
	if isinstance(t, (TypeUndefined, TypeOpaque)):
		return ValueUndefined(t, ti=ti)
	if isinstance(t, TypeVaList):
		return ValueUndefined(t)
	if isinstance(t, TypeArray):
		return ValueArray(t, items=[], ti=ti)
	if isinstance(t, TypeRecord):
		return ValueRecord(t, initializers=[], ti=ti)
	return ValueLiteral(t, asset=0, ti=ti)


# Ноль своего типа, помеченный как умолчание: значение обычное, а флаг
# хранит то, чего в нем самом не видно - что его никто не писал
def zero_default_value(t, ti=None):
	v = zero_literal(t, ti)
	v.default_value = True
	return v


# Элемент константного литерала, из которого semantic свернул доступ:
#   p.x, a[1]  ->  то, что написано на их месте в литерале
# None - если его там нет
def _folded_item(v):
	items = v.left.asset
	if v.is_access_record():
		initializer = record_initializer_get(items, v.field.id.str)
		return initializer.value if initializer != None else None

	i = v.index.asset
	return items[i] if i < len(items) else None

