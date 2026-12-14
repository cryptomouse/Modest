# src/hlir/types.py
#
# Type nodes: Type, its kinds (HLIR_TYPE_KIND_*) and the Type* classes.
# Widths in bits only: bytes, alignment, padding and offsets are the
# target's ABI, src/layout.py.

from __future__ import annotations

import copy
from utils.bits import align_bits_up
from .base import *


# Ширина указателя в битах.  Ее задает цель, а не язык, и приходит она в
# hlir_init() при старте; TypePointer читает ее при обращении, а не
# пишет в узел при создании - так typeNil и Ptr создаются при импорте
# defs.py, раньше, чем прочитан конфиг
_pointer_width = None


def hlir_init(pointer_width):
	global _pointer_width
	_pointer_width = pointer_width


######################################################################
#                            HLIR TYPE                               #
######################################################################


HLIR_TYPE_KIND_UNKNOWN = 0
HLIR_TYPE_KIND_INTEGER = 1
HLIR_TYPE_KIND_RATIONAL = 2
HLIR_TYPE_KIND_STRING = 3
HLIR_TYPE_KIND_WORD = 10
HLIR_TYPE_KIND_INT = 11
HLIR_TYPE_KIND_NAT = 12
HLIR_TYPE_KIND_CHAR = 13
HLIR_TYPE_KIND_BOOL = 14
HLIR_TYPE_KIND_FLOAT = 15
HLIR_TYPE_KIND_FIXED = 16


class Type(Entity):
	definition: StmtDefType | None

	def __init__(self, generic: bool = False, width: int = 0, ti: TextInfo | None = None):
		super().__init__(ti)
		self.kind = HLIR_TYPE_KIND_UNKNOWN
		self.generic = generic
		self.width = width

		# Знаковость - собственное свойство типа, а не производная от его вида.
		# У Int*/Nat* она задаётся видом (см. TypeSimple), а generic Integer
		# несёт её в себе: sizeof/lengthof/alignof/offsetof дают беззнаковый
		# Integer, а числовой литерал - Integer без знаковости вообще
		# (он одинаково пригоден и для Int*, и для Nat*)
		self.signed = False
		self.unsigned = False

		self.attributes = {}
		# аннотации из AST как они написаны в исходнике (список ast_annotation);
		# нужны бекенду modest чтобы напечатать тип как он был написан -
		# часть аннотаций (@layout, @branded, @fraction) семантика съедает,
		# меняя сам тип, и в attributes их уже нет
		self.ast_annotations = []
		self.incomplete = True
		self.definition = None
		self.uid = 0
		self.fraction = 0  # for Fixed types (here for faster Type.eq(!))
		#self.id = id

		#self.parent_type = None
		# особое поле - если оно ненулевое значит это brand тип
		# такие типы будут признаны неравными если их поля dictinct отличны
		# 0 - зарезервирован для не brand типов (см. @branded аттрибут)
		self.brand = 0


	def is_bad(self):
		return isinstance(self, TypeBad)


	# TypeFunc бывает incomplete
	# то есть все что известно - что это функция,
	# а больше никакой конкретики
	def is_incompleted(self):
		return self.incomplete


	def is_generic(self):
		return self.generic


	def is_concretic(self):
		return not self.is_generic()


	def is_branded(self):
		return self.brand != 0


	def is_empty_record(self):
		return isinstance(self, TypeRecord) and (len(self.fields) == 0)


	def is_undefined(self):
		return isinstance(self, TypeUndefined)


	def is_unit(self):
		return self.is_empty_record()


	def is_bool(self):
		return self.kind == HLIR_TYPE_KIND_BOOL


	def is_string(self):
		return isinstance(self, TypeString)


	def is_record(self):
		return isinstance(self, TypeRecord)


	def is_array(self):
		return isinstance(self, TypeArray)


	def is_word(self):
		return self.kind == HLIR_TYPE_KIND_WORD


	def is_int(self):
		return self.kind == HLIR_TYPE_KIND_INT


	def is_nat(self):
		return self.kind == HLIR_TYPE_KIND_NAT


	def is_float(self):
		return self.kind == HLIR_TYPE_KIND_FLOAT


	def is_fixed(self):
		return self.kind == HLIR_TYPE_KIND_FIXED


	def is_char(self):
		return self.kind == HLIR_TYPE_KIND_CHAR


	def is_integer(self):
		return isinstance(self, TypeInteger)


	def is_integral(self):
		return self.is_integer() or self.is_int() or self.is_nat()

	def is_fractional(self):
		return self.is_rational() or self.is_float()

	def is_rational(self):
		return isinstance(self, TypeRational)


	def is_func(self):
		return isinstance(self, TypeFunc)


	# (this) type is VLA - variable langth array
	# [n]Int32 -> True, [][n]Int32 -> False
	def is_vla(self):
		if not self.is_array():
			return False
		if self.volume.is_undefined():
			return False
		return self.volume.is_runtime()


	# *[10]*[3]*[n] -> True
	# размер массива известен только при выполнении: VLA на любом его
	# уровне. [n]T и [3][n]T -> True, *[n]T и [n]*T -> False
	# (is_vla смотрит только на внешний уровень, ему хватает для lengthof)
	def is_runtime_sized(self):
		if not self.is_array() or self.of == None:
			return False
		return self.is_vla() or self.of.is_runtime_sized()


	def contains_vla(self):
		if self.is_vla():
			return True
		elif self.is_array():
			return self.of.contains_vla()
		elif self.is_pointer():
			return self.to.contains_vla()
		return False


	def is_scalar(t):
		return t.is_word() or t.is_int() or t.is_nat() or t.is_char() or t.is_integer() or t.is_rational()


	def is_aggregate(self):
		return self.is_array() or self.is_record()


	def is_simple_type(self):
		return isinstance(self, TypeSimple)


	def is_pointer(self):
		return isinstance(self, TypePointer)

	def is_variant(self):
		return isinstance(self, TypeVariant)

	def is_va_list(self):
		return isinstance(self, TypeVaList)

	def is_opaque(self):
		return isinstance(self, TypeOpaque)


	def is_generic_int(self):
		return self.is_int() and self.is_generic()


	def is_generic_nat(self):
		return self.is_nat() and self.is_generic()


	def is_generic_word(self):
		return self.is_word() and self.is_generic()


	def is_generic_char(self):
		return self.is_char() and self.is_generic()


	def is_generic_record(self):
		return self.is_record() and self.is_generic()


	def is_generic_array(self):
		return self.is_array() and self.is_generic()


	def is_generic_array_of_char(self):
		if self.is_generic_array():
			if t.of != None: # in case of empty array field #of can be None
				return self.of.is_char()

		return False


	def is_sized_array(self):
		if self.is_array():
			return not self.volume.is_undefined()
		return False


	def is_unsized_array(self):
		if self.is_array():
			return self.volume.is_undefined()
		return False


	# the array chain have an unsized array
	# [2][]Int32
	def is_holed(t):
		if t.is_array():
			if t.is_unsized_array():
				return True
			return t.of.is_holed()
		return False
	

	def is_empty_array(self):
		if self.is_array():
			return self.volume.is_immediate() and self.volume.asset == 0
		return False


	# the array chain have an empty array
	# [0]Int32, [2][0]Int32
	def has_empty_level(t):
		if t.is_array():
			if t.is_empty_array():
				return True
			return t.of.has_empty_level()
		return False


	def is_array_of_char(self):
		if self.is_array():
			return self.of.is_char()
		return False


	def is_array_of_array(self):
		if self.is_array():
			return self.of.is_array()
		return False


	# [10][]Int32, [][]Int32, [][][]Int64, etc..
	def is_array_of_unsized_array(self):
		if self.is_array():
			return self.of.is_unsized_array()
		return False


	# [][]Int32, [][][]Int64, etc..
	def is_unsized_array_of_unsized_array(self):
		if self.is_unsized_array():
			return self.of.is_unsized_array()
		return False


	def is_generic_pointer(self):
		if self.is_generic():
			return self.is_pointer()
		return False


	def is_free_pointer(self):
		if self.is_pointer():
			return self.to.is_unit()
		return False


	def is_pointer_to_record(self):
		if self.is_pointer():
			return self.to.is_record()
		return False


	def is_pointer_to_array(self):
		if self.is_pointer():
			return self.to.is_array()
		return False


	def is_pointer_to_array_of_char(self):
		if self.is_pointer_to_array():
			return self.to.of.is_char()
		return False


	# array of char not always is Str (!) see zarray attribute
	def is_pointer_to_str(self):
		if self.is_pointer():
			return self.to.is_array_of_char()
		return False


	# Str8, Str16, Str32
	def is_str(self):
		if self.is_array_of_char():
			return self.hasAttribute('zarray')
		return False


	def is_pointer_to_func(self):
		if self.is_pointer():
			return self.to.is_func()
		return False


	def is_pointer_to_unsized_array(self):
		if self.is_pointer():
			return self.to.is_unsized_array()
		return False


	def is_pointer_to_sized_array(self):
		if self.is_pointer():
			return self.to.is_sized_array()
		return False


	def is_signed(self):
		return self.signed


	def is_unsigned(self):
		return self.unsigned


	# returns root type of any array
	# ex: *[n][m][10]Int32  -> Int32
	def get_array_root(self):
		if self.is_array():
			return self.of.get_array_root()
		return self


	def is_anonymous(self):
		return not hasattr(self, "id")


	@staticmethod
	def eq_simple(a, b, opt):
		if a.kind == HLIR_TYPE_KIND_STRING and a.kind == b.kind:
			return True
		return (a.kind == b.kind) and (a.width == b.width) and (a.generic == b.generic) and (a.fraction == b.fraction)


	@staticmethod
	def eq_pointer(a, b, opt):
		return Type.eq(a.to, b.to, opt)


	@staticmethod
	def eq_array(a, b, opt):
		if a.volume.is_undefined() or b.volume.is_undefined():
			if a.volume.is_undefined() and b.volume.is_undefined():
				return Type.eq(a.of, b.of, opt)
			return False

		# a.volume & b.volume defined

		if a.volume.is_immediate() and b.volume.is_immediate():
			if a.volume.asset != b.volume.asset:
				return False

		# VLA и массив с длиной, известной при компиляции, - разные типы:
		# совпадут ли длины, известно только при выполнении, а их не
		# сравнивает никто (QUESTION#7). Срез - не VLA, см. TypeArray.slice
		if a.volume.is_immediate() != b.volume.is_immediate():
			if not (a.slice or b.slice):
				return False

		if a.of == None and b.of == None:
			return True

		return Type.eq(a.of, b.of, opt)

	@staticmethod
	def eq_func(a, b, opt):
		if not Type.eq(a.to, b.to, opt):
			return False
		return Type.eq_fields(a.params, b.params, opt)

	@staticmethod
	def eq_fields(a, b, opt):
		if len(a) != len(b):
			return False

		for ax, bx in zip(a, b):
			if ax.id.str != bx.id.str:
				return False

			# (infinity recursion protection)
			if id(ax.type) == id(bx.type):
				continue

			if not Type.eq(ax.type, bx.type, opt):
				return False

		return True

	@staticmethod
	def eq_record(a, b, opt):
		if a.layout != b.layout:
			if a.layout != TYPE_RECORD_LAYOUT_UNKNOWN and b.layout != TYPE_RECORD_LAYOUT_UNKNOWN:
				return False
		if len(a.fields) != len(b.fields):
			return False
		return Type.eq_fields(a.fields, b.fields, opt)


	def eq_variant(a, b, opt):
		if len(a.variants) != len(b.variants):
			return False
		for a, b in zip(a.variants, b.variants):
			if not Type.eq(a, b):
				return False
		return True


	@staticmethod
	def eq(a, b, opt=[]):
		assert (a != None) and isinstance(a, Type)
		assert (b != None) and isinstance(b, Type)

		if a.brand != b.brand:
			return False

		if a.is_string() and b.is_string():
			return True

		if id(a) == id(b):
			return True

		if a.is_bad() or b.is_bad():
			return True

		if a.__class__.__name__ != b.__class__.__name__:
			return False

		# проверять аттрибуты (volatile, const)
		# использую для C чтобы можно было более строго проверить типы
		# напр для явного приведения в беканде C *volatile uint32_t -> uint32_t
		if 'att_checking' in opt:
			if a.attributes != b.attributes:
				print("Type.EQ: attributes are different: '%s' != '%s'" % (a.attributes, b.attributes))
				return False

		# дженерик и не дженерик типы не равны
		# это важно для конструирования записей из джененрков
		# (в противном случае конструирование будет скипнуто тк они типа уже равны)
		# (кроме Ptr: он дженерик только ради неявного приведения к *X,
		# а как тип это тот же *Unit)
		if a.is_generic() != b.is_generic():
			if not (a.is_free_pointer() and b.is_free_pointer()):
				return False

		# usual checking
		if a.is_simple_type(): return Type.eq_simple(a, b, opt)
		elif a.is_func(): return Type.eq_func(a, b, opt)
		elif a.is_record(): return Type.eq_record(a, b, opt)
		elif a.is_array(): return Type.eq_array(a, b, opt)
		elif a.is_pointer(): return Type.eq_pointer(a, b, opt)
		elif a.is_variant(): return Type.eq_variant(a, b, opt)
		elif a.is_string(): return True
		elif a.is_va_list(): return True
		elif a.is_opaque(): return a.origin is b.origin
		# тип элементов двух разных пустых литералов неизвестен - и не один и тот же:
		#   [[], []]: [0]Undefined != [0]Undefined
		elif a.is_undefined(): return False
		else: assert(False)
		return False


	def copy(self):
		y = copy.copy(self)
		y.attributes = copy.copy(self.attributes)
		return y


	def update(self, src):
		# Это даже как то работает, ок, пока сойдет
		orig_id = None
		if hasattr(self, 'id'):
			orig_id = self.id
		orig_atts = self.attributes.copy()
		self.__dict__.clear()
		self.__dict__.update(src.__dict__)
		if hasattr(src, 'id'):
			self.id = copy.copy(src.id)

		self.__class__ = src.__class__

		orig_atts.update(src.attributes)
		self.attributes = orig_atts
		if orig_id:
			self.id = orig_id

				


class TypeBad(Type):
	def __init__(self, ti: TextInfo | None = None):
		super().__init__(ti=ti)
		self.incomplete = False


class TypeUndefined(Type):
	def __init__(self, ti: TextInfo | None = None):
		super().__init__(ti=ti)
		self.incomplete = False


class TypeSimple(Type):
	def __init__(self, width: int, kind: int, id: Id, ti: TextInfo | None = None):
		super().__init__(width=width, ti=ti)
		self.kind = kind
		self.incomplete = False
		self.id = id
		# FloatX и FixedX знаковые наравне с IntX: без этого свертка
		# отрицательной константы упирается в проверку переполнения
		# (см. do_value_bin_op) и дает ложный "integer overflow"
		self.signed = kind in (HLIR_TYPE_KIND_INT, HLIR_TYPE_KIND_FLOAT, HLIR_TYPE_KIND_FIXED)
		self.unsigned = (kind == HLIR_TYPE_KIND_NAT)


class TypeString(TypeSimple):
	def __init__(self, width: int = 0, length: int = 0, ti: TextInfo | None = None):
		string_id = Id(None)
		string_id.c = None
		string_id.llvm = None

		if width > 0:
			string_id.c_alias = 'char%d_t' % align_bits_up(width)
		else:
			string_id.c_alias = 'char'

		super().__init__(width=width, kind=HLIR_TYPE_KIND_STRING, id=string_id, ti=ti)
		self.length = length
		self.generic = True


class TypeInteger(TypeSimple):
	def __init__(self, width: int = 0, unsigned: bool = False, ti: TextInfo | None = None):
		integer_id = Id(None)
		integer_id.c = None
		integer_id.llvm = None

		if width > 0:
			integer_id.c_alias = '%sint%d_t' % ('u' if unsigned else '', align_bits_up(width))
		else:
			integer_id.c_alias = 'unsigned int' if unsigned else 'int'

		super().__init__(width=width, kind=HLIR_TYPE_KIND_INTEGER, id=integer_id, ti=ti)
		self.generic = True

		# Знаковость generic-числа: беззнаковым его делают только величины,
		# которые не бывают отрицательными (sizeof и родня). Литерал остаётся
		# без знаковости - её выберет тип, в который его сконструируют
		self.signed = False
		self.unsigned = unsigned

		# Ширину задала запись hex-литерала (0x0F - 8 бит), а не его значение:
		# такой литерал - битовый шаблон, и `~` и сдвиги работают в этой
		# ширине.  Десятичный литерал и арифметика дают ширину по значению
		self.spelled = False


class TypeRational(TypeSimple):
	def __init__(self, ti: TextInfo | None = None):
		rational_id = Id("Rational")
		rational_id.c = None
		rational_id.llvm = None
		super().__init__(width=0, kind=HLIR_TYPE_KIND_INTEGER, id=rational_id, ti=ti)
		self.generic = True


class TypeFunc(Type):
	def __init__(self, params: list[Field], to: Type, va_args: bool = False, ti: TextInfo | None = None):
		super().__init__(width=0, ti=ti)
		self.incomplete = False
		self.params = params
		self.to = to
		self.extra_args = va_args


class TypeArray(Type):
	def __init__(self, of: Type, volume: Value, generic: bool = False, ti: TextInfo | None = None):
		super().__init__(generic=generic, ti=ti)
		self.incomplete = False
		self.of = of
		self.volume = volume
		# Заполняет backend: значение volume, снятое там, где выполняется
		# объявление VLA-типа, - дальше размер берется из него (BUG#110)
		self.frozen_volume = None
		# тип среза `a[i:j]`: его длина `j - i` тоже бывает известна лишь
		# при выполнении, но копировать его в массив и обратно можно (UB#1)
		self.slice = False


	def get_root(self):
		if self.of.is_array():
			return self.of.get_root()
		return self.of


class TypeRecord(Type):
	def __init__(self, fields: list[Field], generic: bool = False, ti: TextInfo | None = None):
		# размер, выравнивание и смещения полей считает layout.py: это
		# ABI цели, в узле их нет
		super().__init__(generic=generic, ti=ti)
		self.incomplete = False
		self.fields = fields
		for i, field in enumerate(fields):
			field.field_no = i
		self.layout = TYPE_RECORD_LAYOUT_UNKNOWN

		# это структура с открытыми полями -> она идет через typedef в C backend
		self.is_open_record = False
		self.is_open_access = False


	# ищем поле с таким id в типе record
	def record_field_get(t, id):
		return get_item_by_id(t.fields, id)


class TypePointer(Type):
	def __init__(self, to: Type, generic: bool = False, ti: TextInfo | None = None):
		super().__init__(generic=generic, ti=ti)
		self.incomplete = False
		self.to = to

	# одна на всех, см. hlir_init()
	@property
	def width(self):
		assert _pointer_width != None, "hlir_init() was not called"
		return _pointer_width

	@width.setter
	def width(self, value):
		# пишет только Type.__init__, нулем: своей ширины у указателя нет
		assert value == 0


class TypeVaList(Type):
	def __init__(self):
		super().__init__(width=0, ti=None)
		self.incomplete = False
		self.id = Id('va_list')
		self.id.c = 'va_list'
		self.id.llvm = '__VA_List'


# Тип, определенный снаружи (`@extern type T`): известно только имя,
# ни размера, ни полей - доступен лишь через указатель.
# origin - сам исходный тип: псевдоним (type A = T) копирует его через
# update(), и по origin они узнают друг друга в Type.eq
class TypeOpaque(Type):
	def __init__(self, ti: TextInfo | None = None):
		super().__init__(width=0, ti=ti)
		self.incomplete = False
		self.origin = self


class TypeVariant(Type):
	def __init__(self, variants: list[Type], generic: bool = False, ti: TextInfo | None = None):
		super().__init__(generic=generic, ti=ti)
		self.incomplete = False
		self.variants = variants
		self.uid = None
		self.c_anon_id = None


	def getVariantId(self, t):
		i = 0
		for variant in self.variants:
			if Type.eq(t, variant):
				return i
			i += 1
		return None
