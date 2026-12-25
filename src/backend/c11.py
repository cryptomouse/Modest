# Есть проблема с массивом generic int когда индексируешь и приводишь к инту
# но индексируешь переменной (в цикле например)

import copy
import os
import re
import shutil

from hlir import *
import layout
from backend.common import is_compared_bytewise, is_array_widening, vla_literal_type
from error import info, warning, error, fatal, trace
from utils.unicode import chars_to_utf32, utf32_chars_to_utfx_cc
from utils.bits import align_bits_up
from utils.real import str_fractional, float_special, pack_float
from settings import has_feature, get_setting
from cshape import *


PTR_TO_ARR_AS_PTR_TO_ITEM = True

# Заголовки рантайма: исходники лежат в ${MODEST_DIR}/rt/c, а копия -
# рядом с выхлопом, поэтому включаются они локально, в кавычках
RUNTIME_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'rt', 'c')
FIXED_HEADER = 'fixed.h'

# -fnofp: цель без плавающей точки (ни FPU, ни soft-float). FixedX тогда
# обходится без double: литералы печатаются свернутым хранилищем, а не
# макросом FIXEDX(), и из rt/c/fixed.h вырезается все, что требует FP
def nofp():
	return has_feature('nofp')


# какой хелпер какой заголовок притягивает
runtime_headers = {
	'use_fixed_point': FIXED_HEADER,
}


def camel_to_lower_snake(name: str) -> str:
    # Вставляем подчёркивание перед заглавной буквой, если перед ней — строчная или цифра
    s = re.sub(r'(?<=[a-z0-9])([A-Z])', r'_\1', name)
    return s.lower()

def camel_to_upper_snake(name: str) -> str:
    # Вставляем подчёркивание перед заглавной буквой, если перед ней — строчная или цифра
    s = re.sub(r'(?<=[a-z0-9])([A-Z])', r'_\1', name)
    return s.upper()


intWidth = 32

# идетнифиаторы декларированных (или определенных) сущностей
declared = []
defined = []


func_undef_list = []
module_undef_list = []


# Что из пролога (заголовки, макросы, хелперы) понадобилось модулю:
# метку ставит то место, что печатает имя из пролога, а сам пролог
# встает на свое место в начале файла, когда файл уже собран
#   abs(x)  ->  use('use_abs')  ->  #include <stdlib.h>
# Список, а не множество: пролог выходит в порядке первого обращения
uses = []


def use(x):
	if not x in uses:
		uses.append(x)


csettings = {}
cfunc = None

# Имена, занятые в теле текущей функции: ее параметры, локальные
# объявления и временные переменные, заведенные самим backend'ом.
# Заполняется в do_def_func, см. unique_local_name
local_names = set()


# print pointer to array as a pointer to array item (C array decay)
POINTER_TO_ARRAY_RELAX = True




def init(settings):
	global csettings
	csettings = settings



def is_global_context():
	global cfunc
	return cfunc == None


def collect_local_names(x, acc):
	if x == None:
		return
	if x.is_stmt_block():
		for stmt in x.stmts:
			collect_local_names(stmt, acc)
	elif x.is_stmt_if():
		collect_local_names(x.then, acc)
		collect_local_names(x.els, acc)
	elif x.is_stmt_while():
		collect_local_names(x.stmt, acc)
	elif x.is_stmt_def_var() or x.is_stmt_def_const():
		acc.add(get_id_str(x.value))
	elif x.is_stmt_def_type():
		acc.add(get_id_str(x.type))


# Имя для временной переменной в теле текущей функции: `__base`, а если
# оно занято - `__base_2`, `__base_3`, ... Пользователь тоже может назвать
# переменную `__base`, поэтому сверяемся с local_names
def unique_local_name(base):
	name = '__' + base
	n = 1
	while name in local_names:
		n = n + 1
		name = '__%s_%d' % (base, n)
	local_names.add(name)
	return name


def is_local_context():
	return not is_global_context()


# > 0 - печатаем размер массива (см. cvalue_volume): C требует там
# константу даже в теле функции. Счетчик, а не флаг - печать размера
# бывает вложенной
in_array_size_context = 0


def value_is_generic_immediate(v):
	return v.is_immediate() and v.type.is_generic()


# такое значение определено как макрос
def value_is_generic_immediate_const(v):
	return v.is_const() and value_is_generic_immediate(v)


def is_global_public(x):
	if hasattr(x, 'definition'):
		if x.definition != None:
			if x.definition.access_level == HLIR_ACCESS_LEVEL_PUBLIC:
				return True
	#warning("no glob prefix", x.ti)
	return False


def need_ptr_to_item_instead_of_ptr_to_array(t):
	if t.is_array_of_char():
		# Если это указатель на массив символов (строку) - печатаем как указатель на элемент
		# Поскольку в си строки печатаются как указатели на char, а не как массивы char[n]
		return True

	if t.is_array():
		return PTR_TO_ARR_AS_PTR_TO_ITEM

	return False




# Имена встроенных типов в C.  Встроенный тип узнается по Id.is_builtin,
# а не по имени: локальный `type Size` (builtin_name_allowed) - свой тип,
# а аннотированная копия (`@branded Word32`) делит Id с оригиналом
C_BUILTIN_NAMES = {
	'Unit': 'void',
	'Bool': 'bool',
	'Byte': 'uint8_t',
	'Size': 'size_t',
	'va_list': 'va_list',
}

BUILTIN_SIZED = re.compile(r'(Word|Int|Nat|Char|Float|Fixed)(\d+)$')


#   Word32 -> uint32_t   Int128 -> __int128   Char8 -> char   Float16 -> _Float16
def c_sized_builtin_name(kind, width):
	if kind in ('Word', 'Nat'):
		return 'uint%d_t' % width if width <= 64 else 'unsigned __int%d' % width
	if kind == 'Int':
		return 'int%d_t' % width if width <= 64 else '__int%d' % width
	if kind == 'Char':
		return 'char' if width == 8 else 'char%d_t' % width
	if kind == 'Float':
		# _Float16 - C23; clang/gcc знают его и до C23, но не на всякой
		# машине (нет на ppc64le, wasm, msp430).  То же допущение, что и
		# у __int128 в Word128/Int128
		return {16: '_Float16', 32: 'float', 64: 'double'}[width]
	# (!) не int32_t/int64_t: FixedX это не целое, и в C оно должно быть
	# видно как отдельное имя - иначе объявления теряют тип (хелпер
	# use_fixed_point)
	return '__fixed%d' % width


# Имя встроенного типа в C или None, если t не встроенный.  Обобщенные
# Integer и String (у литералов) - по ширине:
#   Integer(8) -> int8_t   Integer(0) -> int   String(16) -> char16_t
def c_builtin_name(t):
	if not isinstance(t, Type) or getattr(t, 'id', None) == None or not t.id.is_builtin:
		return None
	if isinstance(t, TypeInteger):
		if t.width > 0:
			return '%sint%d_t' % ('u' if t.unsigned else '', align_bits_up(t.width))
		return 'unsigned int' if t.unsigned else 'int'
	if isinstance(t, TypeString):
		return 'char%d_t' % align_bits_up(t.width) if t.width > 0 else 'char'
	s = t.id.str
	if s in C_BUILTIN_NAMES:
		return C_BUILTIN_NAMES[s]
	m = BUILTIN_SIZED.match(s or '')
	if m:
		return c_sized_builtin_name(m.group(1), int(m.group(2)))
	return None


# Строки и Rational имени в C не имеют: их печатают по устройству
NO_C_NAME = ('Str8', 'Str16', 'Str32', 'Rational')


# Имя x в C без префикса: у встроенного типа свое, у прочего - имя из
# исходника.  None - имени нет (обобщенный тип, строка)
def c_name(x):
	if isinstance(x, Type) and x.id.is_builtin:
		if isinstance(x, (TypeInteger, TypeGenericWord, TypeString)) or x.id.str in NO_C_NAME:
			return None
		b = c_builtin_name(x)
		if b != None:
			return b
	return x.id.str


def get_record_tag(x):
	if getattr(x, 'id', None) != None:
		c = c_name(x)
		if c != None:
			id_str = x.id.prefix + c
			return camel_to_lower_snake(id_str)

	if (x.is_record() or x.is_variant()) and anon_key(x) in anon_names:
		return anon_names[anon_key(x)]

	return None


# У записи с открытыми полями есть typedef, и в C ее зовут по имени
# (`m_Point p`), у закрытой - только тег (`struct m_point *p`)
def has_public_fields(t):
	return any(f.access_level == HLIR_ACCESS_LEVEL_PUBLIC for f in t.fields)


# typedef получает именованная запись с открытыми полями, а также
# псевдоним другой записи: у `type Packed = @layout("packed") Record`
# поля закрыты, но имя Packed в C все равно нужно
def has_typedef(t):
	d = type_definition(t)
	if d == None:
		return False
	return has_public_fields(t) or hasattr(d.original_type, 'id')


# Определение именованного типа - и у его копии.  Аннотированная копия
# definition теряет, но Id у нее общий с оригиналом (`t.id = definition.id`,
# копия неглубокая), и по нему определение находится:
#   type Alias = Rec;  var q: @branded Alias  ->  m_Alias q, а не struct m_alias
definitions_by_id = {}  # id(Id) -> StmtDefType


def type_definition(t):
	d = getattr(t, 'definition', None)
	if d != None:
		definitions_by_id[id(d.id)] = d
		return d
	if getattr(t, 'id', None) != None:
		return definitions_by_id.get(id(t.id))
	return None


def collect_type_definitions(module):
	seen = []

	def walk(m):
		if m == None or m in seen:
			return
		seen.append(m)
		for x in m.defs:
			if x.is_stmt_def_type():
				definitions_by_id[id(x.id)] = x
		for imp in m.imports.values():
			walk(imp.module)
		for im in m.included_modules:
			walk(im)

	definitions_by_id.clear()
	walk(module)


def get_type_id_str(t):
	use_for_type(t)
	if hasattr(t, 'id') and t.id != None:
		if t.id.c_alias != None:
			return t.id.c_alias

		if t.id.common != None:
			return t.id.common

		b = c_builtin_name(t)
		if b != None:
			return b

	if isinstance(t, TypeRecord):
		if has_typedef(t):
			if hasattr(t, 'id'):
				return t.id.prefix + c_name(t)

		tag = get_record_tag(t)
		if tag != None:
			isa = 'struct' if not t.layout == TYPE_RECORD_LAYOUT_UNION else 'union'
			kisa = isa + ' ' + tag
			return kisa

	if hasattr(t, 'id') and t.id != None:
		c = c_name(t)
		if c != None:
			return t.id.prefix + c

	return None


# Само имя типа тоже из пролога: __fixed32 - typedef из fixed.h,
# char16_t - из блока __STR_UNICODE__, va_list - из stdarg.h
def use_for_type(t):
	if t.is_fixed():
		use('use_fixed_point')
	elif t.is_char() and t.width > 8:
		use('use_unicode')
	elif t.is_va_list():
		use('use_va_arg')


def get_id_str(x):
	if hasattr(x, 'id') and x.id != None:
		if x.id.c_alias != None:
			return x.id.c_alias

		if x.id.common != None:
			return x.id.common

		b = c_builtin_name(x)
		if b != None:
			return b

		c = c_name(x)
		if c != None:
			return x.id.prefix + c

	return None



def is_named(t):
	return get_type_id_str(t) != None


# преобразуем Modest TypePointer -> CIR TypePointer
def do_ctype_pointer(t, specs=[]):
	to = t.to

	# IMPORTANT:
	# *[][]...([])T -> *[]T
	# В си нельзя создать указатель на массив вида *[][]
	# Но Modest это позволяет ⚠️ НО при этом нельзя индексировать по такому указателю
	# Для работы нужно его сперва привести к типу *[n][m]...([k]) и тогда уже можно индексировать
	# Реализуется это в си через void * - (это лучший вариант)
	if to.is_unsized_array_of_unsized_array():
		return CTypePointer(to=CTypeIdentifier("void"), specifiers=specs)

	if need_ptr_to_item_instead_of_ptr_to_array(to):
		return CTypePointer(to=do_ctype_item(to), specifiers=specs)

	return CTypePointer(to=do_ctype(to), specifiers=specs)


# Тип элемента массива - с квалификаторами самого массива (BUG#129):
#
#   *@volatile [4]Word32   ->  volatile uint32_t *    (а не uint32_t *)
#
# Квалификатор массива в C и есть квалификатор его элементов, так что когда
# указатель на массив печатается указателем на элемент (или параметр-массив -
# массивом без него), квалификатор переезжает на элемент. restrict - нет:
# к не-указателю он в C неприменим
def do_ctype_item(t):
	item = do_ctype(t.of)
	quals = [q for q in ctype_qualifiers(t) if q != 'restrict']
	item.specifiers = item.specifiers + [q for q in quals if q not in item.specifiers]
	return item


# преобразуем Modest TypeFunc -> CIR TypeFunc
def do_ctype_func(t, specs=[]):
	params = []
	for p in t.params:
		id_str = get_id_str(p)
		arg_ctype=do_ctype(p.type, is_param=True)
		if p.type.is_array():
			id_str = '_' + id_str
			arg_ctype = do_ctype(TypePointer(p.type), is_param=True)
			#arg_ctype.to.of.specs = ['const']
		params.append(CField(id=id_str, type=arg_ctype, specifiers=[]))


	if not t.to.is_array():
		if t.to.is_unit():
			to=CTypeIdentifier('void')
		else:
			to=do_ctype(t.to)
	else:
		# Если f возвращает массив по значению, добавим __out - pointer to array,
		# и его же вернем как результат: тогда вызов остается ВЫРАЖЕНИЕМ и годится
		# всюду, где нужно значение - в аргумент, в индексацию, в сравнение
		sret_ctype = do_ctype(TypePointer(t.to), is_param=True)
		params.append(CField(id='__out', type=sret_ctype, specifiers=[]))
		to=do_ctype(TypePointer(t.to), is_param=True)

	return CTypeFunction(to=to, params=params, specifiers=specs, extra_args=t.extra_args)


# CIR TypeArray хранит volume уже как CValue (или None) — приведение HLIR-значения
# к CIR откладывать до печати незачем и не нужно самому CIR
def do_ctype_array_volume(t):
	if t.volume == None or t.volume.is_undefined():
		return None
	return cvalue_volume(t)


# Границы VLA, снятые на месте объявления (freeze_vla_volumes):
# id(TypeArray) -> CValueIdentifier константы.  По объекту типа: у
# `type A = [n]Int32` и у `var a: A` уровень один и тот же
frozen_vla_volumes = {}


# Объем массива; у VLA - значение, снятое при объявлении типа, если оно
# было (см. freeze_vla_volumes)
def cvalue_volume(t):
	if id(t) in frozen_vla_volumes:
		return frozen_vla_volumes[id(t)]
	global in_array_size_context
	in_array_size_context += 1
	try:
		return do_cvalue(t.volume)
	finally:
		in_array_size_context -= 1


# преобразуем Modest TypeArray -> CIR TypeArray
def do_ctype_array(t, specs=[]):
	# сливаем *[][] в *[]
	# такой укзаатель на массив массивов можно будет использовать только после приведения к *[n][m] ⚠️
	return CTypeArray(item_type=do_ctype(t.of), size=do_ctype_array_volume(t), specifiers=specs)



# Атрибуты записи для C: 'layout' - наш ключ, в C-атрибуты он не переводится,
# зато packed раскладка - это ровно __attribute__((packed)) (union у C свой).
# 'alignment' до типа доезжает без своего N (BUG#71), а голое aligned - не
# "как без него", а максимальное выравнивание платформы: печатать его - хуже,
# чем не печатать вовсе
def record_c_attributes(t):
	atts = dict(t.attributes)
	atts.pop('layout', None)
	atts.pop('alignment', None)
	if t.layout == TYPE_RECORD_LAYOUT_PACKED:
		atts[TYPE_RECORD_LAYOUT_PACKED] = {}
	return atts


# преобразуем Modest TypeRecord -> CIR TypeStruct
def do_ctype_struct(t, tag='', specs=[]):
	assert(isinstance(t, Type))
	fields = []
	for f in t.fields:
		fields.append(CField(id=get_id_str(f), type=do_ctype(f.type), specifiers=[], nl=f.nl))
	tag = camel_to_lower_snake(tag)
	isa = 'struct' if not t.layout == TYPE_RECORD_LAYOUT_UNION else 'union'
	kisa = isa
	if tag:
		kisa = kisa + ' ' + tag
	return CTypeStruct(fields, specifiers=specs, tag=kisa, attributes=record_c_attributes(t))


def do_ctype_named(t, specs):
	id_str = get_type_id_str(t)
	return CTypeIdentifier(id_str, specifiers=specs)


def do_ctype_variant(t, specs):
	return CTypeIdentifier('struct ' + anon_name(t), specifiers=specs)


def do_def_type_variant(t, tag=None):
	# Подтипы union'а должны быть полными - но порядок обеспечивает
	# flush_anons: вариант не выйдет раньше того, что он держит по значению
	result = []

	union_fields = []
	for i, vtype in enumerate(t.variants):
		union_fields.append(CField(id='_%d' % i, type=do_ctype(vtype), specifiers=[], nl=1))
	union_type = CTypeStruct(union_fields, specifiers=[], tag='union')

	outer_fields = [
		CField(id='tag', type=CTypeIdentifier('uint8_t'), specifiers=[], nl=1),
		CField(id='value', type=union_type, specifiers=[], nl=1),
	]
	struct_type = CTypeStruct(outer_fields, specifiers=[], tag='struct ' + (tag or anon_name(t)))
	result.append(CStmtDefVar('', struct_type, storage_class='', attributes={}))
	return result


def ctype_qualifiers(t):
	return [q for q in ('const', 'volatile', 'restrict') if t.hasAttribute(q)]


# преобразуем Modest Type -> CIR Type
def do_ctype(t, is_param=False):
	assert(isinstance(t, Type))

	if POINTER_TO_ARRAY_RELAX:
		if is_param:
			# Только для параметров функции!
			if t.is_pointer_to_array():
				if not need_ptr_to_item_instead_of_ptr_to_array(t.to):
					return CTypeArray(item_type=do_ctype_item(t.to), size=do_ctype_array_volume(t.to))

	specs = ctype_qualifiers(t)

	# generic-строка в памяти (элемент константы-массива) - указатель на
	# символы, во что и распадается литерал, которым она напечатана:
	#   ["ab", "x"][i]  ->  ((char *[2]){"ab", "x"})[i], а не (char8_t [2])
	if t.is_string():
		return CTypePointer(to=CTypeIdentifier(c_string_char_name(t)), specifiers=specs)

	if is_named(t): return do_ctype_named(t, specs=specs)
	if t.is_pointer(): return do_ctype_pointer(t, specs=specs)
	if t.is_func(): return do_ctype_func(t, specs=specs)
	if t.is_array(): return do_ctype_array(t, specs=specs)
	if t.is_record(): return do_ctype_struct(t, specs=specs)
	if t.is_variant(): return do_ctype_variant(t, specs=specs)
	return None


# Символ generic-строки - той же ширины, что у ее литерала
# (string_literal_prefix):  "ab" -> char,  u"я" -> char16_t,  U"😀" -> char32_t
def c_string_char_name(t):
	width = c_string_char_width(t)
	if width > 8:
		use('use_unicode')
	return c_sized_builtin_name('Char', width)


def c_string_char_width(t):
	return c_string_char_width_of(t.width)


def c_string_char_width_of(width):
	if width > 16:
		return 32
	if width > 8:
		return 16
	return 8


# Переводим представление о типе в Modest в представление о типе C backend
def str_type(t, ctx=None):
	return do_ctype(t).to_str()



def str_field(t, id_str, ctx=[]):
	return do_ctype(t).to_str(text=id_str)




def needd(x):
	rv = get_root_value(x)
	return (x.type.is_int() or x.type.is_nat()) and (x.type.width < 32) and rv.is_bin()



def is_the_same_in_c(t0, t1):
	if t0.is_pointer_to_array() and t1.is_pointer_to_array():
		if t0.to.is_array_of_char() and t1.to.is_array_of_char():
			#info("the same?", t0.ti)
			return True
		if Type.eq(t0.to.of, t1.to.of):
			if t0.to.volume.asset == t1.to.volume.asset:
				# *[x]T <- *[x]T
				return True
			if t0.to.volume.asset == None and t1.to.volume.asset != None:
				# *[]T <- *[x]T
				return True
	return False







def is_zero_tail(values, i, n):
	# если это значание - zero, проверим все остальные справа
	# и если они тоже zero - их можно не печатать (zero tail)
	# ex: {'a', 'b', '\0', '\0', '\0'} -> {'a', 'b', '\0'}
	while i < n:
		v = values[i]
		if not v.is_zero_bits():
			return False
		i = i + 1
	return True






def code_to_char(cc):
	if cc < 0x20:
		if cc == 0x07: return "\\a"    # bell
		elif cc == 0x08: return "\\b"  # backspace
		elif cc == 0x09: return "\\t"  # horizontal tab
		elif cc == 0x0A: return "\\n"  # line feed
		elif cc == 0x0B: return "\\v"  # vertical tab
		elif cc == 0x0C: return "\\f"  # form feed
		elif cc == 0x0D: return "\\r"  # carriage return
		#elif cc == 0x1B: return "\\e" # escape
		# три восьмеричные цифры, а не \x: тот съел бы и hex-цифры за ним
		#   {0x01, 'A'}  ->  "\001A", а не "\x1A" (один символ 0x1A)
		else: return "\\%03o" % cc

	elif cc <= 0x7E:
		sym = chr(cc)
		if sym == '\\': return '\\\\'
		elif sym == '"': return '\\"'
		else: return sym

	elif cc != 0:
		return chr(cc)


def string_literal_prefix(width):
	if width > 16: return "U"
	if width > 8: return "u"
	return ""


def str_utf32codes_as_string(utf32_codes, width, quote):
	sstr = ""
	sstr += string_literal_prefix(width)
	sstr += quote
	for cc in utf32_codes:
		sstr += code_to_char(cc)
	sstr += quote
	return sstr



def str_value_literal_bool2(num):
	return csettings['true_literal'] if num else csettings['false_literal']


def str_value_literal_bool(v, ctx):
	num = v.asset
	return str_value_literal_bool2(num)



def str_value(x, ctx=[]):
	cv = do_cvalue(x, ctx)
	return str_cvalue(cv)


def do_cvalue_literal_bool(v, ctx):
	if v.asset:
		return CValueIdentifier('true')
	return CValueIdentifier('false')


# "??" перед одним из =/()!<>'- - триграф (в -std=c11 он включен):
#   "a??=b"  ->  "a?\?=b", иначе C прочтет "a#b"
def do_cvalue_literal_string(chars, width):
	utf32_codes = chars_to_utf32(chars)
	sstr = ""
	for cc in utf32_codes:
		if cc == 0x3F and sstr.endswith('?'):
			sstr += '\\?'
		else:
			sstr += code_to_char(cc)
	return CValueString(sstr, width=width)


# У бесконечности и NaN десятичного литерала в C нет. __builtin_* - это
# константные выражения, они годятся и в статическом инициализаторе, и не
# тянут за собой <math.h> ради одного INFINITY.
C_SPECIAL = {
	'inf': '__builtin_inf()',
	'-inf': '(-__builtin_inf())',
	'nan': '__builtin_nan("")',
}


def do_cvalue_literal_rational(v, ctx):
	# у Rational нет своего представления в C - литерал читается как double,
	# поэтому и печатаем его в ширине double
	width = v.type.width if v.type.is_float() else 64
	val = pack_float(v.asset, width)
	if v.is_negated_zero():
		val = -0.0

	# бесконечность могла и родиться при этом округлении, а не прийти
	# готовой, поэтому смотрим на результат, а не на исходный asset
	special = float_special(val)
	if special is not None:
		return CValueIdentifier(C_SPECIAL[special])

	# минус - отдельным узлом, а не частью имени: иначе скобок вокруг
	# него не будет
	#   -p.x  при p.x = -5.0   ->   -(-5.0), а не --5.0
	literal = str_fractional(val, width)
	if literal.startswith('-'):
		return CValueUnaryMinus(CValueIdentifier(literal[1:]))
	return CValueIdentifier(literal)


# Свернутое значение FloatX. do_cvalue_literal_rational печатает его в
# ширине типа, но без суффикса, и C читает такой литерал как double:
# `0.33333334 != f` сравнивал бы в double, где это уже не то же число,
# что float 0.33333334 (BUG#125). Уже округленное значение приводим
# обратно к типу - тогда и выражение вокруг считается в его ширине
def do_cvalue_literal_float(v, t, ctx):
	cv = do_cvalue_literal_rational(v, ctx)
	if t.width == 64:
		return cv
	return CValueCast(do_ctype(t), cv)


def do_cvalue_literal_char(t, v, ctx):
	return CValueChar(v.asset, width=t.width)



def do_array_literal_from_citems(items, ctx):
	initializers = []
	for item in items:
		ini = do_cvalue_initializer(item.type, item, ctx=ctx)
		ini.nl = item.nl
		initializers.append(ini)
	return CValueArray(initializers)


def do_cvalue_literal_array(v, ctx):
	return do_array_literal_from_citems(v.asset, ctx=ctx)


def do_cvalue_literal_record(v, ctx):
	return do_cvalue_literal_record_from_asset_list(v.asset, ctx)


def do_cvalue_literal_record_from_asset_list(asset, ctx, ctype=None):
	assert(isinstance(asset, list))
	citems = []
	for kv in asset:
		if not kv.value.is_undefined():
			inititlizer = do_cvalue_initializer(kv.value.type, kv.value, ctx=ctx)
			kv = KV(get_id_str(kv), inititlizer, nl=kv.nl)
			citems.append(kv)
	return do_cvalue_literal_struct_from_citems(citems=citems, cast_to_ctype=ctype)



def do_cvalue_literal_pointer(v, ctx):
	if v.asset == 0:
		return CValueIdentifier("NULL")
	1/0



# Суффикс - самый узкий из int / unsigned / long long / unsigned long long,
# в который значение влезает, со знаком из типа (is_unsigned - для NatX и
# WordX). Литерал шире или беззнаковее своего операнда меняет арифметику
# вокруг него:
#   n + 3000000000UL   // Nat32: на LP64 считается в 64 битах, не заворачивается
#   x < 3000000000UL   // Int64 x = -1: x уходит в unsigned, дает false
# поэтому L (32 или 64 бита - от платформы) не используем вовсе, а U ставим
# только беззнаковому типу - или значению, которому без U нет места (> INT64_MAX).
def cvalue_literal_integer(asset, is_unsigned=False, as_hex=False, nsigns=0, ctx=None):

	# модуль минимума не влезает в знаковый тип своей ширины:
	# `-2147483648` - это минус над 2147483648, а он уже long
	if asset == -(1 << 31):
		return CValueIdentifier("INT32_MIN")
	if asset == -(1 << 63):
		return CValueIdentifier("INT64_MIN")

	if asset < -(1 << 63) or asset > 0xFFFFFFFFFFFFFFFF:
		return cvalue_literal_int128(asset, is_unsigned, ctx)

	if asset > 0x7FFFFFFFFFFFFFFF:
		is_unsigned = True

	if is_unsigned:
		suffix = "U" if asset > 0x7FFFFFFF else ""
		if asset > 0xFFFFFFFF:
			suffix += "LL"
	else:
		suffix = "LL" if abs(asset) > 0x7FFFFFFF else ""

	return CValueInteger(asset, as_hex=as_hex, nsigns=nsigns, suffix=suffix)


# У C нет литералов шире 64 бит: собираем значение из двух половин его
# 128-битного дополнительного кода. BIG_INT128 дает unsigned __int128 -
# знаковому значению возвращаем знак, иначе арифметика рядом беззнаковая:
#   b / BIG_INT128(0x152D, ...)  // Int128 b < 0: деление беззнаковое
def cvalue_literal_int128(asset, is_unsigned, ctx):
	bits = asset & ((1 << 128) - 1)
	high = cvalue_literal_integer(bits >> 64, is_unsigned=True, as_hex=True, ctx=ctx)
	low = cvalue_literal_integer(bits & 0xFFFFFFFFFFFFFFFF, is_unsigned=True, as_hex=True, ctx=ctx)
	use('use_bigint')
	cv = CValueCall(CValueIdentifier("BIG_INT128"), [high, low])
	if is_unsigned:
		return cv
	return CValueCast(CTypeIdentifier("__int128"), cv)



# FixedX печатается сырым хранилищем (значение * 2^fraction);
# отдельно от do_cvalue_literal_number, тк сюда приходят не только
# литералы, но и свернутые cons/bin - а у них нет поля nsigns
def do_cvalue_fixed(t, v, ctx):
	return cvalue_literal_integer(int(v.asset), ctx=ctx)



# Обратная сторона do_cvalue_fixed для WordX: масштаб не снимается,
# печатаем готовое хранилище. (Rational - только generic-литералы.)
def do_cvalue_from_fixed_folded(t, x, ctx):
	if t.is_float() or t.is_rational():
		return do_cvalue_literal_rational(x, ctx)

	return cvalue_literal_integer(int(x.asset),
		is_unsigned=t.is_nat() or t.is_word(), as_hex=t.is_word(), ctx=ctx)



# Снятие масштаба у FixedX. Известное на этапе компиляции выражение
# печатаем макросом: оно попадает в статические инициализаторы, где
# вызов функции недопустим. Тот же split, что и у do_cvalue_fixed_bin -
# но без его оговорки про литералы: макросы __FIXEDX_TO_* вычисляют
# операнд один раз, побочный эффект им не страшен.
# (!) Считать надо от того, что НАПЕЧАТАНО в C, а не от asset: у const
# с типом FixedX хранилище задает макрос FIXED64(), считающий в double,
# и на Fixed64 оно расходится с точной сверткой на 1 LSB.
# Свернешь здесь - и `c` с `Float64 c` в одной программе разойдутся.
# (!) fraction берется у ИСХОДНОГО типа, а не у целевого - зеркально
# ветке type.is_fixed() в do_cvalue_cons2
def do_cvalue_from_fixed(t, x, ctx):
	value = x.value
	from_type = value.type

	if t.is_float():
		if nofp():
			error("FixedX -> FloatX requires floating point (-fnofp)", x.ti)
		# у хелперов пивот всегда float64, FloatX уже поверх результата
		op = "to_float64"
		natural_width = 64
	else:
		# int такой же ширины, как у источника: масштаб снимается без
		# потери целой части, а сужение - отдельным приведением
		op = "to_int%d" % from_type.width
		natural_width = from_type.width

	use('use_fixed_point')
	if x.is_immediate():
		fn = "__FIXED%d_%s" % (from_type.width, op.upper())
	else:
		fn = "__fixed%d_%s" % (from_type.width, op)

	cv = CValueCall(CValueIdentifier(fn),
		[do_cvalue(value, ctx=ctx), CValueInteger(from_type.fraction)])

	if t.width != natural_width:
		cv = CValueCast(do_ctype(t), cv)

	return cv



# FixedX -> NatX: снимаем масштаб в int ширины источника, дальше abs(),
# как у знакового IntY -> NatX (do_cvalue_cons_nat). Только рантайм:
# abs() не константное выражение, известное заранее сворачивается
def do_cvalue_from_fixed_nat(t, x, ctx):
	from_type = x.value.type
	use('use_fixed_point')
	use('use_abs')
	fn = "__fixed%d_to_int%d" % (from_type.width, from_type.width)
	cv = CValueCall(CValueIdentifier(fn),
		[do_cvalue(x.value, ctx=ctx), CValueInteger(from_type.fraction)])
	absfn = "abs" if from_type.width <= 32 else "llabs"
	return CValueCast(do_ctype(t), CValueCall(CValueIdentifier(absfn), [cv]))



def is_generic_number(t):
	return t.is_integer() or t.is_generic_word()


# сам заботится о том чтобы литерал соответствовал типу (int/longlong)
def do_cvalue_literal_number(t, v, ctx):
	#if not (t.is_generic()):
	#	info("??", v.ti)
	# Integer - точное значение со знаком, как у литерала без суффикса в C
	is_unsigned = t.is_nat() or t.is_word()
	# hex-литерал пишем, как он записан:  var w: Word16 = 0x0F  ->  0x0F
	nsigns = 0
	if v.type.is_generic_word():
		nsigns = (v.type.width + 3) // 4
	as_hex = v.type.is_generic_word() or t.is_word()
	cv = cvalue_literal_integer(int(v.asset), is_unsigned=is_unsigned, as_hex=as_hex, nsigns=nsigns, ctx=ctx)
	return cv




def do_cvalue_literal_with_type(v, t, ctx):
	asset = v.asset

	if t.is_integer() or t.is_int() or t.is_nat() or t.is_word():
		return do_cvalue_literal_number(t, v, ctx)

	elif t.is_string():
		if t.is_concretic():
			width = t.of.width
		else:
			width = t.width
		return do_cvalue_literal_string(v.asset, width=width)

	elif t.is_bool(): return do_cvalue_literal_bool(v, ctx)
	elif t.is_rational(): return do_cvalue_literal_rational(v, ctx)
	elif t.is_float(): return do_cvalue_literal_float(v, t, ctx)
	elif t.is_fixed(): return do_cvalue_fixed(t, v, ctx)
	elif t.is_char(): return do_cvalue_literal_char(t, v, ctx)
	elif t.is_array(): return do_cvalue_literal_array(v, ctx)
	elif t.is_record(): return do_cvalue_literal_record(v, ctx)
	elif t.is_pointer(): return do_cvalue_literal_pointer(v, ctx)
	else: error("str_value_literal not implemented for %s" % str(t), v.ti)

	print(t)
	1/0

	return None


def do_cvalue_cons_array(x, ctx):
	to_type = x.type
	value = x.value
	from_type = value.type

	if is_c_array_widening(x):
		return do_cvalue_array_widening(x, ctx)

	# `[N]T a` из более короткого `a: [M]T`, известного при компиляции:
	# фронтенд уже разложил результат с хвостом по умолчанию в asset
	if x.asset != None and from_type.is_sized_array() and not from_type.is_generic():
		if from_type.volume.asset < to_type.volume.asset:
			citems = do_array_literal_from_citems(x.asset, ctx=ctx).items
			return do_cvalue_literal_array_from_citems(citems, cast_to_ctype=do_ctype(to_type))

	# литерал с run-time элементом не свернут в immediate, но семантика уже
	# привела его элементы к типу элемента в x.asset; сам x.value - generic:
	#   [{m = k}, {}] -> {(struct cell){.n = 7, .m = k}, (struct cell){.n = 7}}
	#   а не          -> {{.m = k}, (void){0}}
	if x.asset != None and from_type.is_generic_array():
		return do_array_literal_from_citems(x.asset, ctx=ctx)

	if from_type.is_generic_array() or from_type.is_string():
		if from_type.is_string() and value.is_bin() and value.op == HLIR_VALUE_OP_STRCAT:
			return do_cvalue(x.value)

		if from_type.is_string():
			width = 0
			if to_type.is_concretic():
				width = to_type.of.width
			cv = do_cvalue_literal_string(x.value.asset, width)
		else:
			cv = do_cvalue(value, ctx=ctx)

		return cv

	# for:
	#    var x: [10]Word8 = "0123456789"
	# if from_type.is_string():
	# 	width = 0
	# 	if type.is_concretic():
	#  		width = type.to.of.width
	# 	return do_cvalue_literal_string(value, width=width)

#	cv = None
#	if x.is_literal():
#		cv = do_cvalue_literal_with_type(x, to_type, ctx=ctx)
#	else:
	cv = do_cvalue_cast(to_type, x.value, ctx)
	return cv



# Литерал `[x, y]` C достраивает до полной длины сам: `(T [N]){x, y}`
def is_c_array_widening(x):
	return is_array_widening(x) and not x.value.is_array()


# `[N]T a` из более короткого `a: [M]T`: копируем `a` в голову составного
# литерала со значениями по умолчанию.  memcpy отдает dst, так что выражение
# - указатель на результат, ровно как у вызова, возвращающего массив
# (do_cvalue_call): годится в аргумент, в индексацию, в return
def do_cvalue_array_widening(x, ctx):
	default = create_default_value(x.type, x.ti)
	citems = []
	if not default.is_zero_bits():
		citems = do_array_literal_from_citems(default.asset, ctx=ctx).items
	dst = CValueReference(do_cvalue_literal_array_from_citems(citems, cast_to_ctype=do_ctype(x.type)))
	cv = cvalue_memcpy(dst, do_cvalue_addr_of(x.value), cvalue_sizeof_type(x.value.type))
	return CValueCast(do_ctype(TypePointer(x.type), is_param=True), cv)


def do_cvalue_cons_record(x, ctx):
	to_type = x.type
	value = x.value
	from_type = value.type

	if to_type.is_generic_record() and from_type.is_generic_record():
		cv = do_cvalue(value, ctx=ctx)
		return cv

	# RecordA -> RecordB
	#if to_type.is_record():
	if from_type.is_record() and from_type.is_concretic():
		if from_type.layout != to_type.layout and from_type.layout != TYPE_RECORD_LAYOUT_UNKNOWN:
			return do_cvalue_cast_layout(to_type, value, ctx, ti=x.ti)

		if to_type.uid == from_type.uid and to_type.brand == from_type.brand:
			# это одна и та же структура и приведение не требуется
			cv = do_cvalue(value, ctx=ctx)
			return cv

		# C cannot just cast struct to struct ⚠️
		vv = do_cvalue_cast_raw(to_type, x.value, ctx)
		return vv

	# литерал записи с run-time полем тоже берет поля по умолчанию из cons:
	#   Cell {m = k} -> (struct cell){.m = k, .n = 7}, а не (struct cell){.m = k}
	# value - сам литерал или generic->generic cons над ним (так элемент
	# приводится к общему типу литерала массива: [{m = k}]); у обоих в
	# asset - инициализаторы из литерала
	is_generic_literal = x.value.type.is_generic_record() and x.value.asset != None
	if x.value.is_immediate() or (is_generic_literal and x.asset != None):
		return do_cvalue_cons_record_literal_from_cons_asset(x, ctx)

	# run-time generic-запись: поля семантика уже прочла по одному
	#   Cell x  ->  (struct cell){.n = 7, .m = x.m}, а не (struct cell)x
	if is_cons_from_generic_runtime(x):
		return do_cvalue_literal_record_from_asset_list(x.asset, ctx, ctype=do_ctype(to_type))

	cv = do_cvalue(value, ctx=ctx)
	cv = CValueCast(do_ctype(to_type), cv)
	return cv


# Принимает cons с типом Record
# Печатает его как литерал, но с полями из cons, а не из литерала
# Но сам список полей берется из value, а не из cons, чтобы не печатать лишние поля с zero
def do_cvalue_cons_record_literal_from_cons_asset(x, ctx):
	value = x.value
	tt = do_ctype(x.type)

	asset = []

	# сперва добавим в asset те поля что указаны в литерале из которого конструируем
	# (⚠️ но сами поля берем свои а не из литерала ⚠️)
	for value_ini in value.asset:
		cons_ini = get_initializer_by_id_str(x.asset, value_ini.id.str)
		assert(cons_ini != None)
		asset.append(cons_ini)

	if x.type.layout != TYPE_RECORD_LAYOUT_UNION:
		# затем добавим поля, которые имеют default value отличное от zero
		# add extra non-zero items ⚠️
		for cons_ini in x.asset:
			if get_initializer_by_id_str(asset, cons_ini.id.str) != None:
				continue
			if not cons_ini.value.is_zero_bits():
				asset.append(cons_ini)

	cv = do_cvalue_literal_record_from_asset_list(asset, ctx, ctype=tt)
	return cv


# FIXED32(x, f) накладывает масштаб средствами C. Это читается куда лучше
# готового числа, но применимо не всегда:
#
# - под приведением должно лежать НЕмасштабированное значение. Если операнд
#   сам FixedX, масштаб в нем уже есть, и макрос наложил бы его второй раз
#   (когда-то так и было: `#define K (HALF * FIXED32(3.0, 16))`)
# - макрос считает в double, а свертка - в точных Fraction. Для Fixed32 это
#   неразличимо (хранилище <= 32 бит против 53 бит мантиссы), а вот на
#   Fixed64 результаты расходятся на младший бит
# - произвольное выражение под макрос не отдаем: его пересчитал бы уже
#   компилятор C, со своей семантикой и своим округлением, а свертка у
#   нас точная. Только литерал и константа, т.е. ровно то, что человек
#   и написал в исходнике
# - и только то, что известно на этапе компиляции: is_const() в этом
#   бэкенде верен и для параметров функции, а они значения рантаймовые
def fixed_cons_via_macro(value, x):
	if not x.is_immediate():
		return False

	# FIXEDX() считает в double
	if nofp():
		return False

	if value.type.is_fixed():
		return False

	# константа из другого модуля ('ext.w') приходит сюда обернутой в
	# ValueAccessModule: stage и asset он берет из нее, а вот is_const()
	# на самой обертке уже False. Без этого 'Fixed32 ext.w' сваливалось
	# в печать свернутого хранилища, хотя EXT_W в ext.h есть
	while value.is_access_module():
		value = value.value

	# унарный знак и скобки над литералом - это все еще то, что человек
	# написал в исходнике: 'Fixed32 +25.0' и 'Fixed32 (25.0)' печатались
	# свернутым хранилищем (1638400), а 'Fixed32 25.0' - макросом.
	# Под макрос уходит исходное выражение целиком, со знаком и скобками
	while value.is_pos() or value.is_neg() or value.is_subexpr():
		value = value.value

	return value.is_literal() or value.is_const()



def do_cvalue_cons(x, ctx):
	t = x.type

	# Integer/Rational из конкретной константы печатаем свернутым значением:
	# источник в C несет свой тип, и арифметика пошла бы в нем
	#   const b = Integer i16;  b * 1000000000  ->  int16_t * int: переполнение
	#   const d = Integer f64;  d * 2           ->  -2.75 * 2 в double
	if (t.is_integer() or t.is_rational()) and not x.value.type.is_generic():
		return do_cvalue_literal_with_type(x, t, ctx)

	# hex-литерал без типа цели (extra-аргумент) - системное слово: без
	# приведения C передал бы int, а LLVM передает i64
	#   printf("%llx", 0x1)  ->  printf("%llx", (uint64_t)0x1)
	if x.method == 'default' and x.value.type.is_generic_word():
		return CValueCast(do_ctype(t), do_cvalue(x.value, ctx))

	if x.value.type.is_fixed() and not t.is_fixed():
		# (!) WordX сюда не попадает намеренно: он забирает сырое
		# хранилище как есть, без снятия масштаба (docs/CHEATSHEET.md)
		if t.is_float() or t.is_int():
			return do_cvalue_from_fixed(t, x, ctx)

		if x.is_immediate():
			return do_cvalue_from_fixed_folded(t, x, ctx)

		if t.is_nat():
			return do_cvalue_from_fixed_nat(t, x, ctx)

	if (x.value.type.is_float() and t.is_word()) or (x.value.type.is_word() and t.is_float()):
		return do_cvalue_float_bits(x, ctx)

	# целый литерал пишем по типу цели (суффикс - см. cvalue_literal_integer);
	# явное конструирование оставляет приведение - оно задает тип выражения
	#   Nat64 4000000000  ->  (uint64_t)4000000000U
	if x.value.is_literal() and is_generic_number(x.value.type) and (t.is_int() or t.is_nat() or t.is_word()):
		cv = do_cvalue_literal_number(t, x.value, ctx)
		if x.method == 'explicit':
			cv = CValueCast(do_ctype(t), cv)
		return cv

	cv = None
	if t.is_unit(): cv = do_cvalue_discarded(x.value)
	elif t.is_int(): cv = do_cvalue_cons_int(x, ctx)
	elif t.is_nat(): cv = do_cvalue_cons_nat(x, ctx)
	elif t.is_array(): cv = do_cvalue_cons_array(x, ctx)
	elif t.is_record(): cv = do_cvalue_cons_record(x, ctx)
	elif t.is_char(): cv = do_cvalue_cons_char(x, ctx)
	elif t.is_word(): cv = do_cvalue_cons_word(x, ctx)
	elif t.is_float(): cv = do_cvalue_cons_float(x, ctx)
	elif t.is_pointer(): cv = do_cvalue_cons_pointer(x, ctx)
	elif t.is_variant(): cv = do_cvalue_cons_variant(x, ctx)
	elif t.is_fixed(): cv = do_cvalue_cons_fixed(x, ctx)
	# у Integer и Rational нет своего представления в C: печатаем то,
	# из чего конструируем, а ширину и точность задаст объемлющий cons
	elif t.is_integer(): cv = do_cvalue(x.value, ctx)
	elif t.is_rational(): cv = do_cvalue(x.value, ctx)
	else:
		1/0
	#elif type.is_branded(): return do_cvalue_cast(x.type, x.value, ctx)
	assert(cv != None)
	return cv


# FloatY <-> WordX: биты, а не число (docs/lang/value/cons.md). Приведение
# в C числовое, поэтому биты переносит union - в C11 это законный type
# punning, и он остается выражением: ((union {float f; uint32_t w;}){.f = x}).w
# Union ходит только между равными ширинами, ширину меняем на стороне
# WordX - приведением беззнакового, то есть zext или усечением
def do_cvalue_float_bits(x, ctx):
	t = x.type
	from_type = x.value.type

	if x.is_immediate():
		if t.is_word():
			return cvalue_literal_integer(x.asset, is_unsigned=True, as_hex=True, ctx=ctx)
		return do_cvalue_literal_float(x, t, ctx)

	float_type = from_type if from_type.is_float() else t
	word_ctype = do_ctype(type_word_create(float_type.width))
	fields = [CField('f', do_ctype(float_type)), CField('w', word_ctype)]
	union_ctype = CTypeStruct(fields, specifiers=[], tag='union')

	cv = do_cvalue(x.value, ctx)
	if t.is_word():
		pun = CValueCast(union_ctype, CValueStruct([KV('f', cv, nl=0)]))
		cv = CValueFieldAccess(CValueParen(pun), 'w')
		if t.width != from_type.width:
			cv = CValueCast(do_ctype(t), cv)
		return cv

	if t.width != from_type.width:
		cv = CValueCast(word_ctype, cv)
	pun = CValueCast(union_ctype, CValueStruct([KV('w', cv, nl=0)]))
	return CValueFieldAccess(CValueParen(pun), 'f')



def do_cvalue_cons_word(x, ctx):
	type = x.type
	value = x.value
	from_type = value.type


#	if from_type.is_generic():
#		if value.is_immediate():
#			if value.is_literal():
#				cv = do_cvalue_literal_number(type, value, ctx)
#				cv = CValueCast(do_ctype(type), cv)
#				return cv

	#if value.is_immediate() and value.is_literal():
	#	#if from_type.is_nat() and type.width == from_type.width:
	#	cv = do_cvalue_literal_with_type(value, type, ctx=ctx)
	#	return cv

	if x.method in ['implicit', 'default']:
		return do_cvalue(value, ctx=ctx)


	if from_type.is_int():
		if from_type.width < type.width:
			cv = do_cvalue(value, ctx=ctx)
			nat_same_sz = do_ctype(type_select_nat(from_type.width))
			cv = CValueCast(nat_same_sz, cv)
			cv = CValueCast(do_ctype(type), cv)
			return cv

	cv = do_cvalue_cast(type, value, ctx=ctx)
	return cv


def do_cvalue_cons_int(x, ctx):
	type = x.type
	value = x.value
	from_type = value.type

	# WordN -> IntN: в C WordN это uintN_t, поэтому приведение обязательно,
	# иначе сравнения/деление/сдвиги останутся беззнаковыми
	if from_type.is_word() and type.width == from_type.width:
		if type.is_signed():
			return do_cvalue_cast(type, value, ctx=ctx)
		return do_cvalue(value, ctx=ctx)

	if x.method in ['implicit', 'default']:
		return do_cvalue(value, ctx=ctx)

	cv = do_cvalue_cast(type, value, ctx=ctx)
	return cv


def do_cvalue_cons_nat(x, ctx):
	type = x.type
	value = x.value
	from_type = value.type

	if from_type.is_word() and type.width == from_type.width:
		cv = do_cvalue(value, ctx=ctx)
		return cv

	if from_type.is_int():
		arg = do_cvalue(value, ctx=ctx)

		acall = None
		use('use_abs')
		if value.type.width <= 32:
			acall = CValueCall(CValueIdentifier("abs"), [arg])
		elif value.type.width <= 64:
			acall = CValueCall(CValueIdentifier("llabs"), [arg])
		elif value.type.width <= 128:
			acall = CValueCall(CValueIdentifier("llabs"), [arg])
		else:
			1/0
			#return "<ABS_TOO_BIG>"

		ctype = do_ctype(type)
		return CValueCast(ctype, acall)

	if from_type.is_float():
		return do_cvalue_cons_nat_from_float(x, ctx)

	if x.method in ['implicit', 'default']:
		return do_cvalue(value, ctx=ctx)

	cv = do_cvalue_cast(type, value, ctx=ctx)
	return cv


# FloatY -> NatX - модуль, как у IntY -> NatX, но во float и ДО приведения:
#   (uint8_t)f  ->  (uint8_t)__builtin_fabs(f)
# Отрицательный float в беззнаковый - UB в C (6.3.1.4p1), а abs() после
# (int32_t) переполнился бы на верхней половине NatX (Nat32 из 3e9f).
# Свернутую константу печатаем значением: так же печатает и LLVM, и
# вызов в статическом инициализаторе не нужен
def do_cvalue_cons_nat_from_float(x, ctx):
	t = x.type
	from_type = x.value.type

	if x.is_immediate() and x.asset != None:
		return cvalue_literal_integer(int(x.asset), is_unsigned=True, ctx=ctx)

	if from_type.width <= 32:
		fn = "__builtin_fabsf"
	elif from_type.width <= 64:
		fn = "__builtin_fabs"
	else:
		fn = "__builtin_fabsl"

	acall = CValueCall(CValueIdentifier(fn), [do_cvalue(x.value, ctx=ctx)])
	return CValueCast(do_ctype(t), acall)


# Rational, свернутый в FloatX уже double. Сам Rational C печатает как
# double, и если отдать его компилятору C как есть - `(float)16777217.0`,
# - тот округлит дважды: точное значение до double, потом до float (BUG#119).
# Свертка уже округлила точное значение до ширины цели один раз, поэтому
# печатаем ее результат: он точен в double, и приведение к float его не
# меняет. Целые источники не трогаем: `(float)BIG` C округляет один раз сам.
# Ноль - тоже: он точен в любой ширине, а знак у свернутого нуля потерян
# (Fraction), и `-0.0` должен печататься как выражение, со своим минусом.
def folded_rational_to_narrow_float(x):
	t = x.type
	if not (t.is_float() and t.width < 64):
		return False
	if not (x.is_immediate() and x.value.type.is_rational()):
		return False
	if x.asset == 0:
		return False

	# выражение, которое C посчитает в double точно как мы и чье двойное
	# округление дает то же, что одно, печатаем как написано
	#   Float32 (1.5 * 2.0)  ->  1.5 * 2.0, а не 3.0
	v = x.value
	if c_float_result(v) != None:
		if pack_float(pack_float(v.asset, 64), t.width) == pack_float(v.asset, t.width):
			return False
	return True


def do_cvalue_cons_float(x, ctx):
	type = x.type
	value = x.value
	from_type = value.type

	if value.is_literal() and (type.width == 64):
		return do_cvalue_literal_rational(value, ctx)

	if folded_rational_to_narrow_float(x):
		return CValueCast(do_ctype(type), do_cvalue_literal_rational(x, ctx))

	if x.method in ['implicit', 'default']:

		if not Type.eq(type, value.type):
			if not (from_type.is_generic() or is_the_same_in_c(type, value.type)):
				return do_cvalue_cast(type, value, ctx=ctx)

		if type.width != 64:
			# ⚠️ Необходимо привести, тк в C литералы с плавающей точкой по умолчанию double
			return do_cvalue_cast(type, value, ctx=ctx)

	return do_cvalue_cast(type, value, ctx=ctx)


def do_cvalue_cons_char(x, ctx):
	type = x.type
	value = x.value
	if value.type.is_string():
		cv = None
		if value.is_literal():
			cv = do_cvalue_literal_char(type, x, ctx)
		else:
			cv = CValueIndex(do_cvalue(value), CValueInteger(0))
		return cv

	df = do_cvalue_cast(type, value, ctx=ctx)
	return df



# Generic-строка как указатель на символы ширины char_width: префикс
# литерала - по цели, а не по самой строке (у нее он - по ее символам):
#   var s = "яю"          ->  char *s = "яю", а не u"яю"
#   var w: *Str16 = "ok"  ->  char16_t *w = u"ok"
# Макрос константы годится как есть, если его префикс тот же; макрос
# без префикса (ASCII) _STRn делает широким, иначе - литерал заново
def cvalue_string_as(value, char_width, ctx):
	if value.is_bin() and value.op == HLIR_VALUE_OP_STRCAT:
		return do_cvalue(value, ctx=ctx)

	own = c_string_char_width(value.type)
	target = c_string_char_width_of(char_width)
	if target > 8:
		use('use_unicode')

	if value.is_const():
		if own == target:
			return do_cvalue(value)
		if own == 8:
			return CValueCall(CValueIdentifier("_STR%d" % target), [do_cvalue(value)])

	return do_cvalue_literal_string(value.asset, width=char_width)


def do_cvalue_cons_pointer(x, ctx):
	type = x.type
	value = x.value

	cv = None

	# строку - ниже: ширину символа задает тип по умолчанию (Str), а не
	# сам литерал:  var s = "яю"  ->  char *s = "яю", а не u"яю"
	if x.method == 'default' and not value.type.is_string():
		cv = do_cvalue(value, ctx=ctx)
		return cv

	if value.type.is_free_pointer():
		if value.asset == 0:
			cv = do_cvalue(value, ctx=ctx)
		else:
			cv = do_cvalue_cast(type, value, ctx=ctx)
		return cv

	# *RecordA -> *RecordB
	# у нас типы структурные, а в си - номинальные
	# поэтому даже если структуры одинаковы, но имена разные
	# - их нужно жестко приводить
	if type.is_pointer_to_record() and value.type.is_pointer_to_record():
		if value.type.to.definition != type.to.definition:
			#return str_cast(type, value, ctx=ctx)
			cv = do_cvalue_cast(type, value, ctx)
			return cv

	elif type.is_pointer_to_array():
		if type.is_pointer_to_array_of_char() and value.type.is_string():
			return cvalue_string_as(value, type.to.of.width, ctx)

		if x.method in ['explicit', 'unsafe']:
			cv = do_cvalue_cast(type, value, ctx)
		else:
			cv = do_cvalue(value, ctx)
		return cv

	if x.method in ['explicit', 'unsafe']:
		cv = do_cvalue_cast(type, value, ctx=ctx)
	else:
		cv = do_cvalue(value, ctx=ctx)
	return cv


def do_cvalue_cast(type, value, ctx):
	# у generic Integer тоже есть c_alias (int8_t для 5), но это не тип
	# значения в C: литерал там int, и без приведения Int8 5 станет int
	if is_named(type) and not value.type.is_generic():
		if get_id_str(type) == get_id_str(value.type):
			return do_cvalue(value, ctx=ctx)

	ctype = do_ctype(type)
	cvalue = do_cvalue(value, ctx=ctx)
	cv = CValueCast(ctype, cvalue)
	return cv



def do_cvalue_cast_raw(type, value, ctx):
	use('use_raw_cast')
	return CValueCall(
		CValueIdentifier("RAWCAST"),
		[
			CValueIdentifier(str_type(type)),
			CValueIdentifier(str_type(value.type)),
			# в скобках: запятые compound literal иначе станут лишними аргументами макроса
			CValueParen(do_cvalue(value, ctx=ctx))
		]
	)

# Если layout у двух структур разный, то C-cast недопустим: смещения полей в exact/packed/union не совпадают.
# Перепаковываем поля по значению - читаем каждое поле из источника и складываем литерал целевого типа,
# а уже его раскладку посчитает сам C-компилятор
def do_cvalue_cast_layout(to_type, value, ctx, ti):
	asset = []
	for field_to in to_type.fields:
		field_from = value.type.record_field_get(field_to.id.str)
		assert(field_from != None)
		access = ValueAccessRecord(field_from.type, value, field_from, ti=ti)
		initializer = Initializer(field_to.id, access, ti=ti)
		initializer.nl = 1
		asset.append(initializer)

	return do_cvalue_literal_record_from_asset_list(asset, ctx, ctype=do_ctype(to_type))


def do_cvalue_cons_variant(x, ctx):
	# Возвращаем литерал структуры с полем __tag = 0 и полем __value = value
	citems = []
	tag = x.type.getVariantId(x.value.type)
	citems.append(KV('tag', CValueInteger(tag, as_hex=True), nl=x.nl))
	citems.append(KV('value._%d' % tag, do_cvalue(x.value, ctx=ctx), nl=x.nl))
	return do_cvalue_literal_struct_from_citems(citems=citems, cast_to_ctype=do_ctype(x.type))



def do_cvalue_literal_struct_from_citems(citems, cast_to_ctype=None):
	struct = CValueStruct(citems)
	if cast_to_ctype is None:
		return struct
	return CValueCast(cast_to_ctype, struct)


def do_cvalue_literal_array_from_citems(citems, cast_to_ctype=None):
	array = CValueArray(citems)
	if cast_to_ctype is None:
		return array
	return CValueCast(cast_to_ctype, array)


# Наложение масштаба при конструировании FixedX.
# (!) Возвращает значение ВСЕГДА. do_cvalue_cons2 зовет эту функцию через
# 'return', так что провалиться в разбор ниже уже нельзя, а None в этом
# месте означает не "не обработал", а "инициализатора нет": CStmtDefVar
# именно так кодирует объявление без значения, и молча напечатает
# '__fixed32 f;' вместо '__fixed32 f = ...'
def do_cvalue_cons_fixed(x, ctx):
	type = x.type
	value = x.value
	from_type = value.type

	if fixed_cons_via_macro(value, x):
		# позиция двоичной точки берется из типа
		args = [do_cvalue(value), CValueInteger(type.fraction)]
		use('use_fixed_point')
		return CValueCall(CValueIdentifier("FIXED%d" % type.width), args)

	if x.is_immediate():
		# масштаб посчитан на этапе свертки (см. semantic/cons/fixed.py),
		# здесь печатаем готовое хранилище
		cv = do_cvalue_fixed(type, x, ctx)
		# с -fnofp сюда уходит и то, что иначе напечатал бы FIXEDX():
		# по голому 1638400 в .c не видно, что человек написал 25.0
		if nofp() and not from_type.is_fixed():
			cv.mark = str_cvalue(do_cvalue(value))
		return cv

	if from_type.is_float():
		if nofp():
			error("FloatX -> FixedX at runtime requires floating point (-fnofp)", x.ti)
		# (!) не макрос: операнд может иметь побочный эффект
		# (`Fixed32 next()`), а FIXED*() вычисляет его дважды
		args = [do_cvalue(value), CValueInteger(type.fraction)]
		use('use_fixed_point')
		fn = "__fixed%d_from_float64" % type.width
		return CValueCall(CValueIdentifier(fn), args)

	if from_type.is_int() or from_type.is_nat():
		args = [do_cvalue(value), CValueInteger(type.fraction)]
		use('use_fixed_point')
		fn = "__fixed%d_from_int%d" % (type.width, type.width)
		return CValueCall(CValueIdentifier(fn), args)

	if from_type.is_fixed() and from_type.fraction != type.fraction:
		# перенос двоичной точки
		args = [do_cvalue(value),
			CValueInteger(from_type.fraction),
			CValueInteger(type.fraction)]
		use('use_fixed_point')
		cv = CValueCall(CValueIdentifier("__fixed_rescale"), args)
		if type.width != 64:
			cv = CValueCast(do_ctype(type), cv)
		return cv

	# Дальше масштаб трогать не надо, остается только ширина:
	# - WordX отдает сырое хранилище как есть (docs/CHEATSHEET.md)
	# - FixedY с тем же @fraction: двоичная точка уже на месте
	# do_cvalue_cast сам не поставит приведение, если C-имена совпали
	return do_cvalue_cast(type, value, ctx)
	
	


def do_cvalue_call(x, ctx, sret=None):
	# вызов чистой функции, свернутый на этапе компиляции (ct_call):
	# вызов в C не константа, поэтому там, где C ждет константу, печатаем
	# значение, а в теле функции оставляем сам вызов - C свернет его сам,
	# а в .c виден исходный вызов
	#   const n = sq(3)       ->  #define N 9
	#   var a: [sq(3)]Int32   ->  int32_t a[9];
	#   x = sq(3)             ->  x = sq(3);
	if x.is_immediate() and x.asset != None:
		if is_global_context() or in_array_size_context > 0:
			return do_cvalue_literal_with_type(x, x.type, ctx)

	cv = doo_call(x.func, x.args, ctx)

	# Массив возвращается через sret-параметр, и в позиции значения буфер
	# взять неоткуда - подставляем составной литерал.  Он lvalue, живет до
	# конца блока и остается ВНУТРИ выражения, так что ленивость `and`/`or`
	# не страдает.  Там, где буфер уже есть (`a = f()`, `return f()`), его
	# передают явно через sret
	if x.type.is_sized_array():
		if sret == None:
			sret = do_cvalue_literal_array_from_citems(citems=[], cast_to_ctype=do_ctype(x.type))
		insert_out_arg(x.func, cv.args, sret)

	return cv



# __out объявлен после параметров, но до `...`:
#	f(5, 7)  ->  f(5, buf, 7), а не f(5, 7, buf)
def insert_out_arg(func, args, out):
	ftype = func.type
	if ftype.is_pointer():
		ftype = ftype.to
	args.insert(len(ftype.params), out)



def do_cvalue_arg(av):
	if av.type.is_array() and not av.type.is_array_of_char():
		# Если в функцию передается массив по значению - передаем указатель на него ⚠️
		# тк функции си не умеют получать массивы по значению
		a = do_cvalue_addr_of(av, parr_relax=POINTER_TO_ARRAY_RELAX)
	else:
		if not PTR_TO_ARR_AS_PTR_TO_ITEM:
			if av.type.is_pointer_to_array():
				if POINTER_TO_ARRAY_RELAX:
					if not av.type.to.is_array_of_char():
						if av.is_ref() and not (av.value.is_index() or av.value.is_slice()):
							av = av.value
						else:
							tt = TypePointer(av.type.to.of)
							av = ValueCons(tt, tt, av, 'explicit', av.ti)
		a = do_cvalue(av)

	return a


def doo_call(func, args, ctx):
	left = do_cvalue(func)
	xargs = []
	for arg in args:
		xargs.append(do_cvalue_arg(arg.value))
	return CValueCall(left, xargs)



def do_cvalue_index(x, ctx):
	left = x.left
	lx = do_cvalue(left)
	index = do_cvalue(x.index)

	# константа другого модуля ('font.glyphs[c]') приходит обернутой в
	# ValueAccessModule, а у обертки is_const() уже False: без этого
	# массив-макрос из чужого .h индексировался без compound literal
	# (`STORE_TABLE[i]` - индекс у списка инициализаторов)
	cl = left
	while cl.is_access_module():
		cl = cl.value

	# литерал-макрос индексируем через compound literal; у run-time
	# generic `let` есть свое хранилище, а к типу массива C не приводит:
	#   let q = [{x = w}]   // q[0], а не ((struct {...} [1])q)[0]
	if cl.is_const():
		if const_as_macro(cl):
			if not left.type.is_string():
				ts = do_ctype(left.type)
				lx = CValueCast(ts, lx)

	# поле-массив константной записи semantic свернул в литерал, и
	# do_cvalue_access напечатал голый список инициализаторов; приводим
	# здесь, а не там - `int32_t x[3] = (int32_t [3]){...}` не C
	#   box.a[i]  ->  {7, 8, 9}[i]  ->  ((int32_t [3]){7, 8, 9})[i]
	elif isinstance(lx, CValueArray):
		lx = CValueCast(do_ctype(left.type), lx)

	if left.type.is_pointer_to_array():
		if POINTER_TO_ARRAY_RELAX:
			if left.is_param():
				if left.type.is_pointer_to_array():
					return CValueIndex(lx, index)

		if not need_ptr_to_item_instead_of_ptr_to_array(left.type.to):
			lx = CValueDereference(lx)

	return CValueIndex(lx, index)


def do_cvalue_slice(x, ctx):
	y = ValueIndex(x.type, x.left, x.index_from, ti=None)
	cv = do_cvalue_index(y, ctx=ctx)
	return CValueReference(cv)


def do_cvalue_access(x, ctx):
	left = x.left

	# поле константной записи semantic уже свернул (acc): выводим литерал
	# поля, а не обращение к полю у литерала всей записи ({...}.f - не C).
	# Кроме строки: она известна только при линковке, числа (asset) у нее
	# нет - ее поле берем у макроса записи, он compound literal:
	#   ((Item){.name = "solo"}).name
	if x.is_immediate() and x.asset != None and not left.type.is_pointer():
		return do_cvalue_literal_with_type(x, x.type, ctx)

	# если имеем дело c константной записью (глоб константа)
	# и результат операции доступа - константа которая уже тут
	#if not left.is_const():
	#if value_is_generic_immediate_const(left):
	#	return do_cvalue_literal_with_type(x, x.type, ctx)

	lx = do_cvalue(left, ctx=ctx)
	if value_is_generic_immediate_const(left):
		lx = CValueCast(do_ctype(left.type), lx)

	field_id_str = get_id_str(x.field)
	if left.type.is_pointer():
		return CValuePtrFieldAccess(lx, field_id_str)

	return CValueFieldAccess(lx, field_id_str)



# Значение generic-слова semantic уже свернул в asset - печатаем его: у C
# свои ширина и знак литерала, и запись выражения дала бы другое значение
#   ~0x0F      // C: -16, у нас 0xF0
#   0x01 << 8  // C: 256, у нас 0 (сдвиг в ширине записи, 8 бит)
# Число цифр - из ширины типа: 0x0F -> 8 бит -> две цифры
def cvalue_generic_word(x, ctx):
	return cvalue_literal_integer(int(x.asset), is_unsigned=True,
		as_hex=True, nsigns=(x.type.width + 3) // 4, ctx=ctx)


def do_cvalue_shl(x, ctx):
	left = do_cvalue(x.left)
	#left.mark = '~~~' + str(left.__class__)

	#if x.type.width > 32:
	#if x.left.type.width < x.type.width:
	if x.left.type.is_generic():
		left = CValueCast(do_ctype(x.type), left)

	right = do_cvalue(x.right)
	cv = CValueShiftLeft(left, right)
	return cvalue_narrow_word(x, cv)


# (!) C продвигает uint8_t/uint16_t до int раньше операции, и биты, ушедшие
# за ширину WordX, остаются в результате: '(uint8_t)0x81 << 1' это 0x102,
# '~(uint8_t)0xF0' это 0xFFFFFF0F. У нас результат имеет тип операнда,
# поэтому возвращаем его в эту ширину сами. Присваивание прятало это (C
# обрезает при записи), а в сравнении или аргументе вызова - нет
def cvalue_narrow_word(x, cv):
	if x.type.is_word() and x.type.width < 32:
		return CValueCast(do_ctype(x.type), cv)
	return cv


def do_cvalue_shr(x, ctx):
	left = do_cvalue(x.left)

	if x.type.width > 32 and x.left.type.width < x.type.width:
		left = CValueCast(do_ctype(x.type), left)

	right = do_cvalue(x.right)
	cv = CValueShiftRight(left, right)
	return cv


def do_cvalue_ref(x, ctx):
	value = x.value
	cv = do_cvalue(value, ctx=ctx)

	if PTR_TO_ARR_AS_PTR_TO_ITEM:
		if x.type.is_pointer_to_array() and value.type.is_array():
			if not value.is_slice():
				return cv

	if need_ptr_to_item_instead_of_ptr_to_array(x.type.to):
		if not (value.is_index() or value.is_slice()):
			#return CValueReference(cv)
			# просто печатаем массив чаров как есть тк он автоматом decay to pointer
			return cv

	if PTR_TO_ARR_AS_PTR_TO_ITEM and value.is_slice():
		return cv  # slice is already &a[from]

	cv = CValueReference(cv)

	if not PTR_TO_ARR_AS_PTR_TO_ITEM:
		if value.is_slice():
			# "ref to slice" in C is just pointer to array item,
			# therefore we need cast it to pointer to result array
			return CValueCast(do_ctype(x.type), cv)

	return cv


def do_cvalue_deref(x, ctx):
	v = do_cvalue(x.value)
	return CValueDereference(v)


def do_cvalue_subexpr(x, ctx):
	# скобки из исходника значимы: 'a - (b - c)' это не 'a - b - c'
	v = do_cvalue(x.value)
	return CValueParen(v)


def do_cvalue_not(x, ctx):
	v = do_cvalue(x.value)
	if x.value.type.is_bool():
		return CValueLogicalNot(v)
	return cvalue_narrow_word(x, CValueBitwiseNot(v))


def do_cvalue_neg(x, ctx):
	# (!) отрицательное Integer печатаем сразу числом со знаком. Иначе
	# это минус над положительным литералом, а тот у Integer беззнаковый
	# (6442450944ULL) - и сравнение/деление с IntX рядом уходит в
	# беззнаковую арифметику: `a > -6442450944` при a = 0 дает false
	if x.type.is_integer() and x.is_immediate() and int(x.asset) < 0:
		return cvalue_literal_integer(int(x.asset), ctx=ctx)

	v = do_cvalue(x.value)
	return CValueUnaryMinus(v)


def do_cvalue_pos(x, ctx):
	v = do_cvalue(x.value)
	return CValueUnaryPlus(v)


def do_cvalue_const(x, ctx):
	if x.definition != None and x.definition.hasAttribute('cbyvalue'):
		# cbyvalue говорит о том что следует печатать значение константы (а не ее id)
		return do_cvalue(x.init_value, ctx=ctx)

	if const_has_symbol(x):
		if is_global_context():
			# в инициализаторе глобала нужно константное выражение, а
			# объект им в C не является:
			#   static int32_t copy[4] = tbl;  // error: initializer is not constant
			return const_macro_value(x.definition)
		cv = CValueIdentifier(get_id_str(x))
		if const_string_chars(x.definition) != None:
			cv = CValueCast(do_ctype(x.type), cv)
		return cv

	id_str = get_id_str(x)
	if x.is_global(): #and not x.id.hasAttribute('nodecorate'):
		if x.id.c_alias == None and x.id.common == None:
			id_str = camel_to_upper_snake(id_str)
	elif const_as_macro(x):
		id_str = local_macro_name(x)

	cv = CValueIdentifier(id_str)

#	if x.is_global() and x.type.is_array() and not x.type.is_generic():
#		cv = CValueCast(do_ctype(x.type), cv)
	return cv


def do_cvalue_access_module(x, ctx):
	return do_cvalue(x.value, ctx)



def do_cvalue_lengthof(array_value):
	if array_value.type.is_string():
		return CValueInteger(array_value.type.length)
	if array_value.is_immediate():
		return cvalue_volume(array_value.type)
	if array_value.is_const() and array_value.is_global():
		return cvalue_volume(array_value.type)
	elif array_value.is_slice():
		return cvalue_volume(array_value.type)

	lengthof_arg = do_cvalue(array_value)
	if PTR_TO_ARR_AS_PTR_TO_ITEM:
		if array_value.is_deref():
			return cvalue_volume(array_value.type)

	use('use_lengthof')
	return CValueCall(CValueIdentifier("LENGTHOF"), [lengthof_arg])


def do_cvalue_lengthof_value(x, ctx):
	value = x.value
	cv = do_cvalue_lengthof(value)
	return cv


# У массива размер берём из типа, а не из самого значения: массив живёт в C
# как указатель на элемент (PTR_TO_ARR_AS_PTR_TO_ITEM, срез, параметр), и
# `sizeof x` дал бы размер элемента либо указателя, а не массива.
# Ср. llvm.do_eval_sizeof_value - там размер всегда считается по типу
def do_cvalue_sizeof_value(x, ctx):
	# у пустой записи в C есть байт-заглушка, у языка - нет (BUG#170)
	if x.ofvalue.type.is_empty_record():
		return CValueCast(CTypeIdentifier("size_t"), CValueInteger(0))
	if x.ofvalue.type.is_array():
		return cvalue_sizeof_type(x.ofvalue.type)
	return CValueSizeofValue(do_cvalue(x.ofvalue))

def do_cvalue_sizeof_type(x, ctx):
	# у пустой записи в C есть байт-заглушка, у языка - нет (BUG#170)
	if x.oftype.is_unit() or x.oftype.is_empty_record():
		return CValueCast(CTypeIdentifier("size_t"), CValueInteger(0))
	return cvalue_sizeof_type(x.oftype)

def do_cvalue_lengthof_type(x, ctx):
	# у VLA объём известен только в рантайме - печатаем само выражение,
	# а не литерал (asset у такого объёма пуст). Ср. llvm.do_eval_lengthof_type
	if x.oftype.is_vla():
		return cvalue_volume(x.oftype)
	return cvalue_literal_integer(x.asset, is_unsigned=True, ctx=ctx)

def do_cvalue_alignof_type(x, ctx):
	if x.oftype.is_unit():
		return CValueCast(CTypeIdentifier("size_t"), CValueInteger(1))
	return CValueCall(CValueIdentifier("__alignof"), [CValueIdentifier(str_type(x.oftype))])

def do_cvalue_alignof_value(x, ctx):
	return CValueCall(
		CValueIdentifier("__alignof"), [
			CValueCall(
				CValueIdentifier("__typeof__"), [do_cvalue(x.value)]
			)
		]
	)



def do_cvalue_va_start(x, ctx):
	use('use_va_arg')
	# C ждет последний параметр перед `...`, а это __out, если он есть
	if cfunc.type.to.is_array():
		last_param = CValueIdentifier("__out")
	else:
		last_param = do_cvalue(x.last_param)
	return CValueVaStart(do_cvalue(x.va_list), last_param)

def do_cvalue_va_arg(x, ctx):
	use('use_va_arg')
	return CValueVaArg(do_cvalue(x.va_list), do_ctype(x.type))

def do_cvalue_va_end(x, ctx):
	use('use_va_arg')
	return CValueVaEnd(do_cvalue(x.va_list))

def do_cvalue_va_copy(x, ctx):
	use('use_va_arg')
	return CValueVaCopy(do_cvalue(x.dst), do_cvalue(x.src))


def do_cvalue_eq(x, logic, ctx):
	left = x.left
	right = x.right

	#if x.is_immediate():
	#	return str_value_literal_bool2(x.asset)

	lx = None
	rx = None
	if left.type.is_aggregate():
		a = do_cvalue_addr_of(left)
		b = do_cvalue_addr_of(right)

		if not is_compared_bytewise(left.type):
			# по полям / по элементам, см. cvalue_aggregate_eq
			eq = cvalue_aggregate_eq(left.type, a, b)
			return eq if logic else CValueLogicalNot(eq)

		# сравниваем массивы / записи просто побайтово; общий тип выбрала
		# семантика, и оба операнда уже сконструированы в него
		sz = cvalue_sizeof_type(left.type)
		lx = cvalue_memcmp(a, b, sz)
		rx = CValueInteger(0)

	#elif left.type.is_str() and right.type.is_str():
	elif left.type.is_str() or left.type.is_string():
		# сравниваем строки (Str8, Str16, Str32)
		a = do_cvalue_addr_of(left)
		b = do_cvalue_addr_of(right)
		ctype_pointer_to_chars = CTypePointer(CTypeIdentifier("char"))
		ctype_pointer_to_chars.specifiers = ['const']
		lx = CValueCall(CValueIdentifier("__builtin_strcmp"), [
			CValueCast(ctype_pointer_to_chars, a),
			CValueCast(ctype_pointer_to_chars, b)
		])
		rx = CValueInteger(0)

	else:
		lx = do_cvalue(left)
		rx = do_cvalue(right)

	if logic:
		return CValueEq(lx, rx)

	return CValueNe(lx, rx)



# `({ ...; result; })` - выражение-блок GNU C (gcc и clang). Печатается
# одной строкой: декларации, необязательный цикл без тела
# `while (cond) step;` и значение блока
class CValueStmtExpr(CValue):
	def __init__(self, decls, result, loop=None):
		super().__init__()
		self.decls = decls
		self.loop = loop
		self.result = result
		self.precedence = 15

	def __str__(self):
		sstr = '({'
		for d in self.decls:
			sstr += ' ' + str(d)
		if self.loop != None:
			cond, step = self.loop
			sstr += ' while (%s) %s;' % (str_cvalue(cond), step)
		sstr += ' %s; })' % str_cvalue(self.result)
		return sstr


# Равенство записей и массивов, у которых байты не годятся (BUG#26, см.
# is_compared_bytewise в backend/common.py): запись сравнивается по
# полям, массив - по элементам, с заходом внутрь вложенных записей и
# массивов. То, что внутри побайтовое, по-прежнему уходит в memcmp.
#
# Делается на месте, выражением-блоком, а не отдельной функцией на тип: тип
# может быть локальным (`type L = {...}` в теле функции печатается в C внутри
# нее), и функция уровня файла его просто не увидит. Блок же видит все имена
# в точке сравнения и вычисляет каждый операнд ровно один раз - указатели на
# них привязываются к переменным в его начале.
#
# a, b - указатели на сравниваемые значения (C-выражения); результат - int,
# ненулевой, если значения равны
def cvalue_aggregate_eq(t, a, b):
	if t.is_array():
		return cvalue_array_eq(t, a, b)

	ptype = cvalue_eq_ptr_type(t)
	l = unique_local_name('eq_l')
	r = unique_local_name('eq_r')
	decls = [
		CStmtDefVar(l, ptype, initializer=CValueCast(ptype, a)),
		CStmtDefVar(r, ptype, initializer=CValueCast(ptype, b)),
	]
	result = cvalue_eq_in_place(
		t,
		CValueDereference(CValueIdentifier(l)),
		CValueDereference(CValueIdentifier(r))
	)
	return CValueStmtExpr(decls, result)


# Массив любой вложенности сравнивается одним циклом по корневым элементам:
# у [m][n]T между строками дыр нет, и он лежит в памяти ровно как [m*n]T
def cvalue_array_eq(t, a, b):
	root = t.get_array_root()
	ptype = cvalue_eq_ptr_type(root)
	l = unique_local_name('eq_l')
	r = unique_local_name('eq_r')
	n = unique_local_name('eq_n')
	i = unique_local_name('eq_i')
	size_t = CTypeIdentifier('size_t')
	decls = [
		CStmtDefVar(l, ptype, initializer=CValueCast(ptype, a)),
		CStmtDefVar(r, ptype, initializer=CValueCast(ptype, b)),
		CStmtDefVar(n, size_t, initializer=cvalue_array_roots(t)),
		CStmtDefVar(i, size_t, initializer=CValueInteger(0)),
	]
	item_eq = cvalue_eq_in_place(
		root,
		CValueIndex(CValueIdentifier(l), CValueIdentifier(i)),
		CValueIndex(CValueIdentifier(r), CValueIdentifier(i))
	)
	cond = CValueLogicalAnd(CValueLt(CValueIdentifier(i), CValueIdentifier(n)), item_eq)
	result = CValueEq(CValueIdentifier(i), CValueIdentifier(n))
	return CValueStmtExpr(decls, result, loop=(cond, '%s++' % i))


# `const T *`
def cvalue_eq_ptr_type(t):
	to = do_ctype(t)
	if 'const' not in to.specifiers:
		to.specifiers = to.specifiers + ['const']
	return CTypePointer(to)


# Число корневых элементов массива: произведение объемов всех его уровней
def cvalue_array_roots(t):
	n = None
	while t.is_array():
		v = cvalue_volume(t)
		n = v if n == None else CValueMul(n, v)
		t = t.of
	return n


# l, r - сами сравниваемые значения типа t, а не указатели на них; это
# lvalue без побочных эффектов (разыменованная переменная блока, ее поле,
# ее элемент), их можно упоминать сколько угодно раз
def cvalue_eq_in_place(t, l, r):
	if not t.is_aggregate():
		# в т.ч. FloatX: здесь `==` по значению, а не по байтам
		return CValueEq(l, r)

	if is_compared_bytewise(t):
		eq = cvalue_memcmp(CValueReference(l), CValueReference(r), cvalue_sizeof_type(t))
		return CValueEq(eq, CValueInteger(0))

	if t.is_array():
		return cvalue_array_eq(t, CValueReference(l), CValueReference(r))

	result = None
	for field in t.fields:
		field_id = get_id_str(field)
		eq = cvalue_eq_in_place(
			field.type,
			cvalue_field_of(l, field_id),
			cvalue_field_of(r, field_id)
		)
		result = eq if result == None else CValueLogicalAnd(result, eq)
	return result


# `(*p).f` печатаем как `p->f`
def cvalue_field_of(x, field_id):
	if isinstance(x, CValueDereference):
		return CValuePtrFieldAccess(x.value, field_id)
	return CValueFieldAccess(x, field_id)



# Размер типа как C-выражение.
#
# Для массива с неконстантным объёмом печатаем `sizeof(item) * n`, а не
# `sizeof(item [n])`: второе - это VLA-тип, а они в C11 необязательны
# (__STDC_NO_VLA__), не поддержаны MSVC и запрещены MISRA C:2012 (18.8).
# Машинный код получается тот же самый.
def cvalue_sizeof_type(t):
	if t.is_runtime_sized():
		return CValueMul(cvalue_sizeof_type(t.of), cvalue_volume(t))
	return CValueSizeofType(do_ctype(t))



def cvalue_memcpy(dst, src, size):
	assert(isinstance(dst, CValue))
	assert(isinstance(src, CValue))
	assert(isinstance(size, CValue))
	return CValueCall(CValueIdentifier("__builtin_memcpy"), [dst, src, size])


# Приемник присваивания может делить память с источником, приемник
# инициализации - никогда.  При перекрытии memcpy - UB, нужен memmove
#	a[1:7] = a[0:6]   ->   __builtin_memmove(&a[1], &a[0], ...)
def cvalue_memcopy(dst, src, size, may_overlap):
	if not may_overlap:
		return cvalue_memcpy(dst, src, size)
	return CValueCall(CValueIdentifier("__builtin_memmove"), [dst, src, size])


def cvalue_memcmp(a, b, size):
	assert(isinstance(a, CValue))
	assert(isinstance(b, CValue))
	assert(isinstance(size, CValue))
	return CValueCall(CValueIdentifier("__builtin_memcmp"), [a, b, size])


def cvalue_memzero(ptr, size):
	assert(isinstance(ptr, CValue))
	assert(isinstance(size, CValue))
	return CValueCall(CValueIdentifier("__builtin_bzero"), [ptr, size])


def cvalue_malloc(size):
	assert(isinstance(size, CValue))
	use('use_malloc')
	return CValueCall(CValueIdentifier("malloc"), [size])



def do_cvalue_new(x, ctx):
	sizeof = cvalue_sizeof_type(x.value.type)
	xvalue = do_cvalue_addr_of(x.value)
	return CValueCast(do_ctype(x.type), cvalue_memcpy(cvalue_malloc(sizeof), xvalue, sizeof))



# Смещение поля печатаем символьно - offsetof() из <stddef.h>, а не готовым
# числом: раскладка записи остаётся делом C-компилятора (ср. cvalue_sizeof_type)
def do_cvalue_offsetof(x, ctx):
	return CValueCall(
		CValueIdentifier("offsetof"), [
			CValueIdentifier(str_type(x.oftype)),
			CValueIdentifier(get_id_str(x.field))
		]
	)


# Значения, уже вычисленные в C-выражение на месте: `left op= right` с
# хелпером справа читает lvalue через указатель, взятый один раз (см.
# do_cstmt_assign_op), и сам узел lvalue внутри `left op right` печатается
# этим указателем. Ключ - id() узла HLIR
cvalue_override = {}


def do_cvalue(x, ctx=[]):
	if id(x) in cvalue_override: return cvalue_override[id(x)]
	# у generic-слова нет рантайма: оно всегда свернуто (см. do_value_shift_op)
	if x.type.is_generic_word() and x.is_immediate() and x.asset != None:
		return cvalue_generic_word(x, ctx)
	if x.is_cons(): return do_cvalue_cons(x, ctx)
	elif x.is_literal(): return do_cvalue_literal_with_type(x, x.type, ctx)
	elif x.is_const(): return do_cvalue_const(x, ctx)
	elif x.is_var(): return CValueIdentifier(get_id_str(x))
	elif x.is_func(): return CValueIdentifier(get_id_str(x))
	elif x.is_bin(): return do_cvalue_bin(x, ctx)
	elif x.is_call(): return do_cvalue_call(x, ctx)
	elif x.is_access_record(): return do_cvalue_access(x, ctx)
	elif x.is_array(): return do_cvalue_literal_array(x, ctx)
	elif x.is_record(): return do_cvalue_literal_record(x, ctx)
	elif x.is_index(): return do_cvalue_index(x, ctx)
	elif x.is_shl(): return do_cvalue_shl(x, ctx)
	elif x.is_shr(): return do_cvalue_shr(x, ctx)
	elif x.is_ref(): return do_cvalue_ref(x, ctx)
	elif x.is_deref(): return do_cvalue_deref(x, ctx)
	elif x.is_subexpr(): return do_cvalue_subexpr(x, ctx)
	elif x.is_not(): return do_cvalue_not(x, ctx)
	elif x.is_neg(): return do_cvalue_neg(x, ctx)
	elif x.is_pos(): return do_cvalue_pos(x, ctx)
	elif x.is_slice(): return do_cvalue_slice(x, ctx)
	elif x.is_access_module(): return do_cvalue_access_module(x, ctx)
	elif x.is_lengthof_value(): return do_cvalue_lengthof_value(x, ctx)
	elif x.is_sizeof_type(): return do_cvalue_sizeof_type(x, ctx)
	elif x.is_sizeof_value(): return do_cvalue_sizeof_value(x, ctx)
	elif x.is_lengthof_type(): return do_cvalue_lengthof_type(x, ctx)
	elif x.is_alignof_type(): return do_cvalue_alignof_type(x, ctx)
	elif x.is_alignof_value(): return do_cvalue_alignof_value(x, ctx)
	elif x.is_offsetof(): return do_cvalue_offsetof(x, ctx)
	elif x.is_va_arg(): return do_cvalue_va_arg(x, ctx)
	elif x.is_va_start(): return do_cvalue_va_start(x, ctx)
	elif x.is_va_end(): return do_cvalue_va_end(x, ctx)
	elif x.is_va_copy(): return do_cvalue_va_copy(x, ctx)
	elif x.is_new(): return do_cvalue_new(x, ctx)
	elif x.is_undefined():
		error("value undef in C backend", x.ti)
		exit(1)
	elif x.is_bad():
		error("value bad in C backend", x.ti)
		exit(1)

	print(x)
	assert(False)

#	elif x.is_new(): sstr += str_value_new(x, ctx)
#	else: sstr += str(x)

	return None


# Коррекция масштаба у FixedX '*' и '/' ('+' и '-' в ней не нуждаются -
# там масштаб сокращается сам). Известное на этапе компиляции выражение
# у Fixed32 печатаем макросом, у Fixed64 - сверткой: оно попадает в
# статические инициализаторы, где вызов функции недопустим. Ценой этого
# макрос вычисляет операнды дважды, поэтому все остальное идет через
# inline-функцию
# (то же правило, что и у fixed_cons_via_macro выше)
def do_cvalue_fixed_bin(x, ctx):
	use('use_fixed_point')

	# У Fixed64 макроса нет: деление 128 на 64 без __int128 (32-битная
	# цель) в константное выражение не уложить - печатаем свертку:
	#   __FIXED64_MUL(FIXED64(1.5, 32), FIXED64(2.0, 32), 32)  ->  12884901888
	if x.is_immediate() and x.type.width == 64:
		return do_cvalue_fixed(x.type, x, ctx)

	args = [do_cvalue(x.left, ctx), do_cvalue(x.right, ctx)]
	# позиция двоичной точки берется из типа
	args.append(CValueInteger(x.type.fraction))

	op = "mul" if x.op == HLIR_VALUE_OP_MUL else "div"

	if x.is_immediate():
		fn = "__FIXED%d_%s" % (x.type.width, op.upper())
	else:
		fn = "__fixed%d_%s" % (x.type.width, op)

	return CValueCall(CValueIdentifier(fn), args)


def do_cvalue_bin(x, ctx):
	# (!) у FixedX масштаб не сокращается сам: 'a * b' над хранилищами
	# это не хранилище a*b
	if x.type.is_fixed() and x.op in [HLIR_VALUE_OP_MUL, HLIR_VALUE_OP_DIV]:
		return do_cvalue_fixed_bin(x, ctx)

	# Свернутое при компиляции печатаем значением, а не выражением, если
	# C пересчитал бы его в своих типах и получил бы другое число.
	# Rational свернут точно (Fraction), FloatX - с округлением один раз:
	#   0.1 + 0.2       у нас 0.29999999999999998890, у C 0.30000000000000004441
	# Integer - в произвольной ширине, а C считает в int:
	#   0x7FFFFFFF + 1  у нас 2147483648, у C переполнение int
	# Выражение, которое C посчитает так же, оставляем выражением - иначе
	# в .c появляются магические числа:
	#   const kk = 10 * c0  ->  #define KK (10 * C0), а не 100
	# Дробное - так же: выражение, если C получит то же число
	#   0.5 + 0.25  ->  0.5 + 0.25 (точно в double)
	if x.is_immediate() and (x.asset != None):
		if x.type.is_float() and c_float_result(x) == None:
			return do_cvalue_literal_float(x, x.type, ctx)
		if x.type.is_rational() and c_float_result(x) == None:
			return do_cvalue_literal_rational(x, ctx)
		if x.type.is_integer() and not is_integer_exact_in_c_int(x):
			return do_cvalue_literal_number(x.type, x, ctx)

	return do_cvalue_bin_expr(x, ctx)


# Выражение как оно есть, без учета свертки
def do_cvalue_bin_expr(x, ctx):
	left = do_cvalue(x.left)
	right = do_cvalue(x.right)

	if x.op == HLIR_VALUE_OP_ADD: return CValueAdd(left, right)
	if x.op == HLIR_VALUE_OP_SUB: return CValueSub(left, right)
	if x.op == HLIR_VALUE_OP_MUL: return CValueMul(left, right)
	if x.op == HLIR_VALUE_OP_DIV: return CValueDiv(left, right)
	if x.op == HLIR_VALUE_OP_REM: return CValueMod(left, right)
	if x.op == HLIR_VALUE_OP_SHL: return cvalue_narrow_word(x, CValueShiftLeft(left, right))
	if x.op == HLIR_VALUE_OP_SHR: return CValueShiftRight(left, right)
	if x.op == HLIR_VALUE_OP_LE: return CValueLE(left, right)
	if x.op == HLIR_VALUE_OP_GE: return CValueGE(left, right)
	if x.op == HLIR_VALUE_OP_LT: return CValueLt(left, right)
	if x.op == HLIR_VALUE_OP_GT: return CValueGt(left, right)
	if x.op == HLIR_VALUE_OP_EQ: return do_cvalue_eq(x, logic=True, ctx=ctx)
	if x.op == HLIR_VALUE_OP_NE: return do_cvalue_eq(x, logic=False, ctx=ctx)
	if x.op == HLIR_VALUE_OP_BITWISE_OR: return CValueBitwiseOr(left, right)
	if x.op == HLIR_VALUE_OP_BITWISE_XOR: return CValueBitwiseXor(left, right)
	if x.op == HLIR_VALUE_OP_BITWISE_AND: return CValueBitwiseAnd(left, right)
	if x.op == HLIR_VALUE_OP_LOGIC_OR: return CValueLogicalOr(left, right)
	if x.op == HLIR_VALUE_OP_LOGIC_AND: return CValueLogicalAnd(left, right)
	if x.op == HLIR_VALUE_OP_STRCAT: return CValueStringConcat(left, right)
	if x.op == HLIR_VALUE_OP_ARRCAT: return do_array_literal_from_citems(x.asset, ctx=ctx)

	assert(False)


def do_cvalue_initializer(_type, value, ctx, is_macro=False):
	if not value.is_cons():
		return do_cvalue(value, ctx=ctx)

	v = value.value
	to = value.type

	if to.is_pointer_to_array_of_char() and v.type.is_string():
		return cvalue_string_as(v, to.to.of.width, ctx)

	# ⚠️ C не позволяет приводить литерал массива к типу массива в инициализаторах
	# Вот все можно приводить, все ок, а массив - нет.
	if to.is_array():
		if v.is_array():
			# элементы, приведенные к типу элемента, - в value.asset (см.
			# do_cvalue_cons_array).  Опускаем лишь нулевой хвост - его C
			# допишет сам; хвост из записей с полями по умолчанию - нет:
			#   [2]Cell [] -> {{.n = 7}, {.n = 7}}, а не {0}
			if value.asset != None:
				n = len(value.asset)
				while n > 0 and value.asset[n - 1].is_zero_bits():
					n -= 1
				return do_array_literal_from_citems(value.asset[0:n], ctx=ctx)
			return do_cvalue_literal_with_type(v, to, ctx=ctx)

		elif v.type.is_string():
			return do_cvalue_array_from_string(to, v.asset)

	# Бессмысленно писать приведение в случаях вроде: uint32_t x = (uint32_t)0x12345678;
	# А вот в случае макроса: #define X (uint32_t)0x12345678, это совершенно необходимо
	if not is_macro:
		if v.type.is_generic() and v.type.is_simple_type():
			if to.brand == v.type.brand:
				if folded_rational_to_narrow_float(value):
					return do_cvalue_literal_rational(value, ctx)
				if to.is_float() and v.type.is_rational():
					return do_cvalue(v, ctx=ctx)
				# литерал по типу цели, а не по своему Integer:
				#   uint32_t n = 3000000000LL;  ->  uint32_t n = 3000000000U;
				if v.is_literal() and is_generic_number(v.type) and (to.is_int() or to.is_nat() or to.is_word()):
					return do_cvalue_literal_number(to, v, ctx)
				if not (to.is_fixed() or to.is_char()):
					return do_cvalue(v, ctx=ctx)

	# print cast as is
	return do_cvalue(value, ctx=ctx)


#
# Stmt
#

# may_overlap - см. cvalue_memcopy
def do_assign_array(left, right, ti, may_overlap=False):
	# array = function()
	if right.is_call():
		rv = Initializer(Id("sret"), left)
		args = list(right.args)
		insert_out_arg(right.func, args, rv)
		return CStmtExpr(doo_call(right.func, args, ctx=[]))

	rv = get_root_value(right)
	if rv.is_zero_bits():
		return do_memzero(left)

	if vla_literal_type(left.type, right) != None:
		return assign_vla_literal(left, right)

	# Тип элемента справа тот же, что слева (или это строка): другой
	# семантика не пропускает
	#	[3]Int64 a    // a: [3]Int32 - cannot construct
	return assign_by_memcopy(left, right, may_overlap)



# Литерал в VLA (см. vla_literal_type).  Составной литерал VLA-типа C
# запрещает, поэтому литерал строим своей длины - `(T [L]){...}`.  Если
# VLA внутри (`[2][n]T`), литерал нужен построчно: кладем его в
# переменную, чтобы элементы времени исполнения вычислялись один раз
def assign_vla_literal(left, right):
	t = left.type
	lt = vla_literal_type(t, right)
	stmts = [do_memzero(left)]

	dst = do_cvalue_addr_of(left)
	if isinstance(dst, CValueReference):
		dst = dst.value
	else:
		dst = CValueDereference(dst)

	if t.of.is_runtime_sized():
		name = unique_local_name('literal')
		stmts.append(CStmtDefVar(name, do_ctype(lt), initializer=do_cvalue(right), storage_class=None))
		src = CValueIdentifier(name)
		stmts.extend(copy_vla_literal_rows(dst, src, t, lt, []))
	else:
		size = cvalue_vla_literal_size(t, lt)
		stmts.append(CStmtExpr(cvalue_memcpy(CValueReference(dst), do_cvalue_addr_of(right), size)))

	return tuple(stmts)


# min(L, n) элементов в байтах
def cvalue_vla_literal_size(t, lt):
	n = cvalue_volume(t)
	length = CValueInteger(lt.volume.asset)
	count = CValueCond(CValueLt(n, length), n, length)
	return CValueMul(cvalue_sizeof_type(t.of), count)


# Строки литерала, лежащие за концом VLA, не копируем: каждой - свое
# условие `i < n` по всем VLA-уровням над ней
def copy_vla_literal_rows(dst, src, t, lt, guards):
	if not t.of.is_runtime_sized():
		size = cvalue_vla_literal_size(t, lt)
		stmt = CStmtExpr(cvalue_memcpy(CValueReference(dst), CValueReference(src), size))
		if guards == []:
			return [stmt]
		cond = guards[0]
		for g in guards[1:]:
			cond = CValueLogicalAnd(cond, g)
		return [CStmtIf(cond, CStmtBlock([stmt]), None)]

	rows = lt.volume.asset
	if not t.is_vla():
		rows = min(rows, t.volume.asset)

	stmts = []
	i = 0
	while i < rows:
		row_guards = guards
		if t.is_vla():
			row_guards = guards + [CValueLt(CValueInteger(i), cvalue_volume(t))]
		row_dst = CValueIndex(dst, CValueInteger(i))
		row_src = CValueIndex(src, CValueInteger(i))
		stmts.extend(copy_vla_literal_rows(row_dst, row_src, t.of, lt.of, row_guards))
		i += 1
	return stmts


# `cond ? a : b` - такого узла в cshape нет
class CValueCond(CValue):
	def __init__(self, cond, a, b):
		super().__init__()
		self.cond = cond
		self.a = a
		self.b = b
		self.precedence = 2

	def __str__(self):
		c = str_cvalue(self.cond, ext_precedence=self.precedence + 1)
		a = str_cvalue(self.a, ext_precedence=self.precedence + 1)
		b = str_cvalue(self.b, ext_precedence=self.precedence)
		return '%s ? %s : %s' % (c, a, b)


def do_cstmt_block(x):
	cstmts = []
	for stmt in x.stmts:
		xx = do_cstmt(stmt)
		if isinstance(xx, tuple):
			cstmts.extend(xx)
		else:
			cstmts.append(xx)
	return CStmtBlock(cstmts)


def do_cstmt_value_expr(x):
	if discarded_parts(x.value) != [x.value]:
		return CStmtExpr(do_cvalue_discarded(x.value))
	return CStmtExpr(do_cvalue(x.value))


def do_cstmt_assign(x):
	left = x.left
	right = x.right

	if left.type.is_array():
		# литерал, расширение массива - свежая копия, перекрываться не с чем
		may_overlap = memory_path_kind(right) != None
		return do_assign_array(left, right, x.ti, may_overlap=may_overlap)

	if left.type.is_record() and record_copy_may_overlap(left, right):
		return CStmtExpr(cvalue_memcopy(
			do_cvalue_addr_of(left),
			do_cvalue_addr_of(right),
			cvalue_sizeof_type(left.type),
			may_overlap=True
		))

	return CStmtAssignment(do_cvalue(left), do_cvalue(right))


# Присваивание структур C допускает только точное совпадение приемника с
# источником.  Частично записи перекрываются лишь через union или через
# указатель (q смотрит со сдвигом внутрь *p):
#	u.tail.t = u.head.t        *p = *q
# Путь без того и другого - переменная, ее поля и элементы - с другим
# таким путем совпадает целиком или не пересекается вовсе
def record_copy_may_overlap(left, right):
	l = memory_path_kind(left)
	r = memory_path_kind(right)
	if l == None or r == None:
		return False
	return l == 'shared' or r == 'shared'


# None - значение не в памяти (вызов, литерал, приведение с копией);
# 'shared' - путь идет через union или указатель; 'plain' - нет
def memory_path_kind(v):
	kind = 'plain'
	while True:
		if v.is_subexpr():
			v = v.value
		elif v.is_cons():
			# у записи насквозь проходит только приведение к той же записи
			# (см. do_cvalue_cons_record), остальные строят копию: RAWCAST,
			# литерал.  Массив копирует из корня (get_root_value), кроме
			# расширения
			t = v.type
			f = v.value.type
			if t.is_array():
				if is_array_widening(v):
					return None
			elif not (t.is_record() and f.is_record() and t.uid == f.uid and t.brand == f.brand):
				return None
			v = v.value
		elif v.is_deref():
			return 'shared'
		elif v.is_access_record():
			lt = v.left.type
			if lt.is_pointer():
				return 'shared'
			if lt.is_record() and lt.layout == TYPE_RECORD_LAYOUT_UNION:
				kind = 'shared'
			v = v.left
		elif v.is_index() or v.is_slice():
			if v.left.type.is_pointer():
				return 'shared'
			v = v.left
		elif v.is_var():
			return kind
		elif v.is_const():
			# константа-макрос адреса не имеет, и перекрываться ей не с чем
			if const_as_macro(v):
				return None
			return kind
		else:
			return None



def do_cstmt_return(x):
	global cfunc

	if cfunc.type.to.is_sized_array():
		# `return f()`: буфер вызываемой функции - наш собственный __out,
		# копировать нечего
		if x.value.is_call():
			return CStmtReturn(
				do_cvalue_call(x.value, ctx=[], sret=CValueIdentifier("__out"))
			)

		# memmove отдает dst, так что он же и есть результат.  __out - часто
		# сам приемник присваивания у вызывающего (do_assign_array), и
		# источник может с ним перекрываться:
		#	g.tail.items = headItems()    // return g.head.items
		return CStmtReturn(
			cvalue_memcopy(
				CValueIdentifier("__out"),
				do_cvalue_addr_of(x.value),
				cvalue_sizeof_type(x.value.type),
				may_overlap=True
			)
		)

	cretval = None
	if x.value != None and not x.value.type.is_unit():
		cretval = do_cvalue(x.value)
	cstmt_return = CStmtReturn(cretval)
	return cstmt_return


def do_cstmt_if(x):
	ccond = do_cvalue(x.cond)
	cthen = do_cstmt_block(x.then)
	cels = None
	if x.els:
		cels = do_cstmt(x.els)
		cels.nl = 0
	return CStmtIf(ccond, cthen, cels)


def do_cstmt_while(x):
	ccond = do_cvalue(x.cond)
	cblock = do_cstmt_block(x.stmt)
	return CStmtWhile(ccond, cblock)


def do_cstmt_var(x):
	var_value = x.value
	init_value = x.init_value

	dynamic_init = init_value.type.is_array() and (init_value.is_runtime() or var_value.type.is_runtime_sized() or reads_const_symbol(init_value))

	volumes = freeze_vla_volumes(var_value.type, get_id_str(var_value))

	civ = None
	if not dynamic_init and not init_value.is_undefined() and not init_value.type.is_va_list():
		civ = do_cvalue_initializer(var_value.type, init_value, ctx=[])

	storage_class = ''
	if x.hasAttribute('static'):
		storage_class = 'static'

	warn_alignment_below_natural(x)

	dv = CStmtDefVar(get_id_str(var_value), do_ctype(var_value.type), initializer=civ, storage_class=storage_class, attributes=x.attributes)

	if dynamic_init:
		return tuple(volumes) + (dv,) + as_stmts(do_assign_array(var_value, init_value, x.ti))

	return tuple(volumes) + (dv,)


# aligned у переменной в C выравнивание только повышает, меньшее молча
# игнорируется; LLVM же ставит N как написано:
#   @alignment(1) var x: Int32  ->  C: align 4,  LLVM: align 1
# Язык это разрешает, а C-бэкенд предупреждает, что не может исполнить
def warn_alignment_below_natural(x):
	if not x.hasAttribute('alignment'):
		return
	n = x.getAttribute('alignment').asset
	natural = layout.align_of(x.value.type)
	if n < natural:
		warning("@alignment(%d) is below the natural alignment %d of the type; C ignores it, the variable stays aligned to %d" % (n, natural, natural), x.ti)


def as_stmts(x):
	if isinstance(x, tuple):
		return x
	return (x,)


def const_as_macro(v):
	if v.is_global():
		# в функции константа с символом читается как глобальная var
		return not (const_has_symbol(v) and not is_global_context())
	if v.is_local():
		return value_is_generic_immediate(v)
	return False


# Локальную generic-константу печатаем макросом, а он заменяет все токены
# с ее именем до #undef, имена полей тоже - поэтому имя с постфиксом
# (не префиксом: `__x` зарезервировано за реализацией C).  См. DOUBT#3
#   let x = 5;  Point {x = 1}
#   #define x 5    ... (struct point){.x = 1}   ->  .5 = 1
#   #define x__ 5  ... (struct point){.x = 1}
def local_macro_name(v):
	return get_id_str(v) + '__'


def do_cstmt_const(x):
	const_value = x.value
	type = const_value.type
	init_value = x.init_value

#	if type.is_integer():
#		dt = CTypeEnum([CEnumItem(get_id_str(x), do_cvalue(init_value))])
#		dv = CStmtDefVar('', dt, storage_class='')#, attributes=x.attributes)
#		return (dv,)

	# print only generic constant as C macrodefinition
	if const_as_macro(const_value):
		id_str = local_macro_name(const_value)
		global func_undef_list
		func_undef_list.append(id_str)
		# если точный тип константы неизвестен - печатаем ее как макро
		iv = do_cvalue_initializer(type, init_value, ctx=[], is_macro=True)
		macro = CMacroDefValue(id_str, iv)
		return macro

	volumes = freeze_vla_volumes(type, get_id_str(const_value))

	# литерал массива включающий в себя переменные печатаем отдельно;
	# VLA, как и у `var`, C не дает инициализировать в объявлении
	dynamic_init = init_value.type.is_array() and (init_value.is_runtime() or type.is_runtime_sized() or reads_const_symbol(init_value))

	civ = None
	if not dynamic_init:
		civ = do_cvalue_initializer(type, init_value, ctx=[])

	# `const` — свойство объявления, а не типа значения: в тип его не кладем,
	# иначе он утекает дальше (`var b = a` -> `const int32_t b`).
	# Массив, заполняемый после объявления, печатаем без него
	ct = do_ctype(type)
	if not (type.is_array() and (dynamic_init or not init_value.is_immediate())):
		if 'const' not in ct.specifiers:
			ct.specifiers = ['const'] + ct.specifiers
	dv = CStmtDefVar(get_id_str(x), ct, initializer=civ, storage_class=None)

	# print constant as 'variable'
	if dynamic_init:
		return tuple(volumes) + (dv,) + as_stmts(do_assign_array(const_value, init_value, x.ti))

	return tuple(volumes) + (dv,)


def do_stmt_asm(x):
	text = x.text.asset

	outputs = []
	for output in x.outputs:
		outputs.append((do_cvalue(output[0]), do_cvalue(output[1])))

	inputs = []
	for _input in x.inputs:
		inputs.append((do_cvalue(_input[0]), do_cvalue(_input[1])))

	clobbers = []
	for clobber in x.clobbers:
		clobbers.append(do_cvalue(clobber))

	return CStmtInlineAsm(text, outputs, inputs, clobbers)



def do_stmt_comment(x):
	if isinstance(x, StmtCommentLine):
		return (CStmtLineComment(x.lines),)
	elif isinstance(x, StmtCommentBlock):
		return (CStmtBlockComment(x.text),)
	return ()



def do_cstmt(x):
	if x.is_stmt_block(): return do_cstmt_block(x)
	elif x.is_stmt_value_expr(): return do_cstmt_value_expr(x)
	elif x.is_stmt_assign(): return do_cstmt_assign(x)
	elif x.is_stmt_return(): return do_cstmt_return(x)
	elif x.is_stmt_if(): return do_cstmt_if(x)
	elif x.is_stmt_while(): return do_cstmt_while(x)
	elif x.is_stmt_def_var(): return do_cstmt_var(x)
	elif x.is_stmt_def_const(): return do_cstmt_const(x)
	elif x.is_stmt_break(): return CStmtBreak()
	elif x.is_stmt_again(): return CStmtContinue()
	elif x.is_stmt_comment(): return do_stmt_comment(x)
	elif x.is_stmt_asm(): return do_stmt_asm(x)
	elif x.is_stmt_def_type(): return do_def_type(x)
	elif x.is_stmt_def_func(): return CRawText("") #do_def_func(x)
	elif x.is_stmt_assign_op(): return do_cstmt_assign_op(x)
	1/0


# `op=` в C по стандарту и есть `left = left op right` с одним вычислением
# left, а Modest-операторы печатаются в C как есть (do_cvalue_bin_expr,
# do_cvalue_shl/shr: приведения там только у generic-левого, а слева тут
# всегда lvalue), так что `x op= y` переходит в C тем же `x op= y`
c_assign_op_token = {
	HLIR_VALUE_OP_ADD: '+=',
	HLIR_VALUE_OP_SUB: '-=',
	HLIR_VALUE_OP_MUL: '*=',
	HLIR_VALUE_OP_DIV: '/=',
	HLIR_VALUE_OP_REM: '%=',
	HLIR_VALUE_OP_BITWISE_AND: '&=',
	HLIR_VALUE_OP_BITWISE_OR: '|=',
	HLIR_VALUE_OP_BITWISE_XOR: '^=',
	HLIR_VALUE_OP_SHL: '<<=',
	HLIR_VALUE_OP_SHR: '>>=',
}


def do_cstmt_assign_op(x):
	value = x.value

	# у FixedX '*' и '/' - вызов хелпера (do_cvalue_fixed_bin), а не
	# оператор C, и `op=` его не выразит
	if not (value.type.is_fixed() and x.op in [HLIR_VALUE_OP_MUL, HLIR_VALUE_OP_DIV]):
		return CStmtCompoundAssignment(do_cvalue(x.left), c_assign_op_token[x.op], do_cvalue(x.right))

	# lvalue без вызовов можно написать дважды: `q = __fixed32_mul(q, r, 16)`
	if value_is_reevaluable(x.left):
		return CStmtAssignment(do_cvalue(x.left), do_cvalue(value))

	# иначе адрес берется один раз:
	# `{ T *__p = &a[f()]; *__p = __fixed32_mul(*__p, r, 16); }`
	p = CValueDereference(CValueIdentifier('__p'))
	decl = CStmtDefVar('__p', CTypePointer(do_ctype(x.left.type)), initializer=CValueReference(do_cvalue(x.left)))
	cvalue_override[id(x.left)] = p
	try:
		rv = do_cvalue(value)
	finally:
		del cvalue_override[id(x.left)]
	return CStmtBlock([decl, CStmtAssignment(p, rv)])


# Повторное вычисление значения ничего не меняет в программе: в нем нет
# вызовов и ничего, кроме чтений
def value_is_reevaluable(v):
	if v.is_var() or v.is_const() or v.is_literal():
		return True
	if v.is_access_record():
		return value_is_reevaluable(v.left)
	if v.is_index():
		return value_is_reevaluable(v.left) and value_is_reevaluable(v.index)
	if v.is_deref() or v.is_subexpr() or v.is_cons() or v.is_access_module():
		return value_is_reevaluable(v.value)
	if v.is_bin() or v.is_shl() or v.is_shr():
		return value_is_reevaluable(v.left) and value_is_reevaluable(v.right)
	if v.is_neg() or v.is_pos() or v.is_not():
		return value_is_reevaluable(v.value)
	return False


def do_decl_func(x):
	if x in declared:
		return []

	func = x.value
	storage_class = ''
	if x.hasAttribute('extern'):
		storage_class = 'extern'
	elif is_c_static(x):
		storage_class = 'static'

	if x.hasAttribute('inline'):
		if storage_class != '':
			storage_class = storage_class + ' inline'
		else:
			storage_class = 'inline'

	ftype = do_ctype(func.type)
	dv = CStmtDefVar(get_id_str(func), ftype, storage_class=storage_class, attributes=x.attributes)
	declared.append(x)
	return (dv,)


def do_def_func(x):
	global cfunc
	global defined

	if x in defined:
		return []

	if x.stmt == None:
		return do_decl_func(x)

	func = x.value

	old_cfunc = cfunc
	cfunc = func

	xdefs = []

	for df in func.funcs:
		xdefs.extend(do_def_func(df))

	storage_class = ''
	if x.hasAttribute('extern'):
		storage_class = 'extern'
	elif is_c_static(x):
		storage_class = 'static'

	if x.hasAttribute('inline'):
		if storage_class != '':
			storage_class += ' inline'
		else:
			storage_class = 'inline'

	global local_names
	old_local_names = local_names
	local_names = set()
	for param in func.type.params:
		local_names.add(get_id_str(param))
		local_names.add('_' + get_id_str(param))
	collect_local_names(x.stmt, local_names)

	cblock = do_cstmt_block(x.stmt)

	#create local copy for array parameters
	for param in func.type.params:
		if param.type.is_sized_array():
			paramId = get_id_str(param)
			dv = CStmtDefVar(paramId, do_ctype(param.type))
			mx = CStmtExpr(
				cvalue_memcpy(
					CValueIdentifier(paramId),
					CValueIdentifier('_' + paramId),
					cvalue_sizeof_type(param.type)
				)
			)

			cblock.stmts = [dv, mx] + cblock.stmts


	global func_undef_list
	for id_str in func_undef_list:
		cblock.stmts.append(CMacroUndef(id_str))
	func_undef_list = []

	# a function definition always needs the parameter list spelled out,
	# even if func.type is a named alias (e.g. `func handler: FailHandler { ... }`)
	ftype = do_ctype_func(func.type)
	dv = CStmtDefFunc(get_id_str(func), ftype, cblock, storage_class=storage_class, attributes=x.attributes)

	cfunc = old_cfunc
	local_names = old_local_names

	xdefs.append(dv)
	defined.append(x)
	return xdefs


def do_def_type(x):
	global defined

	if x in defined:
		return []

	# @extern type: определен в C-заголовке, печатать нечего
	if x.hasAttribute('extern'):
		return []

	do_deps(x.deps)

	id_str = get_id_str(x.type)
	orig_type = x.original_type

	print_right = False
	if orig_type.is_record():
		if not is_named(orig_type):
			print_right = True
		elif orig_type.ast_annotations != []:
			# именной тип, но со своей аннотацией (@layout/@alignment/...):
			# переиспользовать тег исходной структуры нельзя, т.к. раскладка/выравнивание
			# у неё уже другие - нужен собственный struct-литерал с C-атрибутами
			print_right = True

	defined.append(x)

	if print_right:
		result = do_def_type_record(x.type)
		return result

	# Именованный вариант анонимного тега не имеет (semantic его снял) -
	# структура получает тег от имени типа, а имя - typedef на нее (BUG#56):
	#   type Res = Int32 or Err  ->  typedef struct res Res; struct res {...};
	if orig_type.is_variant() and not is_named(orig_type):
		tag = get_record_tag(x.type)
		dt = CStmtDefType(id_str, CTypeIdentifier('struct ' + tag))
		return (dt,) + tuple(do_def_type_variant(orig_type, tag=tag))

	volumes = freeze_vla_volumes(orig_type, id_str)
	# x.type - копия orig_type, сделанная до freeze (Type.update), и
	# снятую границу верхнего уровня ей нужно передать самим; уровни
	# глубже у них общие
	if x.type.is_array() and id(orig_type) in frozen_vla_volumes:
		frozen_vla_volumes[id(x.type)] = frozen_vla_volumes[id(orig_type)]
	dt = CStmtDefType(id_str, do_ctype(orig_type))
	return tuple(volumes) + (dt,)


# В C границы VLA вычисляются один раз, когда выполняется объявление типа,
# а мы печатаем границу ее выражением при каждом использовании типа
# (sizeof - как `sizeof(item) * n`, см. cvalue_sizeof_type), и после
# `type A = [n]Int32; n = 0` размер A стал бы нулевым. Поэтому значение
# каждой границы здесь снимается во временную переменную, и дальше все
# использования типа печатаются ею (см. cvalue_volume). BUG#110
#
# Вызывается для объявлений типа, переменной и константы: у `var a: [n]Int32`
# граница фиксируется там же, где у typedef. Уровни, уже зафиксированные
# своим typedef'ом (`var a: A`), не трогаем
def freeze_vla_volumes(t, id_str):
	stmts = []
	dim = 0
	while t.is_array() or t.is_pointer():
		if t.is_pointer():
			t = t.to
			continue
		if t.is_vla() and not id(t) in frozen_vla_volumes:
			name = unique_local_name('%s_%d' % (id_str, dim))
			ct = do_ctype(t.volume.type)
			if 'const' not in ct.specifiers:
				ct.specifiers.append('const')
			stmts.append(CStmtDefVar(name, ct, initializer=do_cvalue(t.volume), storage_class=None))
			frozen_vla_volumes[id(t)] = CValueIdentifier(name)
		t = t.of
		dim = dim + 1
	return stmts


def do_def_type_record(t):
	id_str = get_id_str(t)

	defs = ()

	# Печатаем typedef, если у типа есть собственное имя, которым он может
	# быть упомянут в C (см. has_typedef)
	if (not id_str in declared) and has_typedef(t):
		tag = get_record_tag(t)
		isa = 'struct' if not t.layout == TYPE_RECORD_LAYOUT_UNION else 'union'
		kisa = isa + ' ' + tag
		dt = CStmtDefType(get_id_str(t), CTypeIdentifier(kisa))
		defs = (dt,)

	dt = do_ctype_struct(t, tag=get_record_tag(t), specs=[])
	dv = CStmtDefVar('', dt, storage_class='')
	defs = defs + (dv,)
	return defs


# A global variable used above its definition (a function body sees the
# whole module): declared before the use, defined at its place
#   static int32_t counter;        // tentative, for the use above
#   ...
#   static int32_t counter = 0;
def do_decl_var(x):
	if x in declared or x in defined:
		return []
	var_value = x.value
	storage_class = "static" if is_c_static(x) else "extern"
	dv = CStmtDefVar(get_id_str(var_value), do_ctype(var_value.type), storage_class=storage_class)
	declared.append(x)
	return (dv,)


def do_def_var(x, isdecl=False):
	global defined

	is_extern = isdecl

	if isdecl:
		if x in declared:
			return []
	else:
		if x in defined:
			return []


	var_value = x.value

	# TODO: Почему-то атрибут 'extern' не работает, и накостылил через is_extern
	is_extern = is_extern or x.hasAttribute('extern')

	storage_class = ''
	if not is_extern and is_c_static(x):
		storage_class = "static"

	if is_extern:
		storage_class = "extern"

	civ = None
	if not (x.init_value.is_undefined() or x.init_value.is_default() or is_extern):
		civ = do_cvalue_initializer(var_value.type, x.init_value, ctx=[])

	if not (isdecl or is_extern):
		warn_alignment_below_natural(x)

	dv = CStmtDefVar(get_id_str(var_value), do_ctype(var_value.type), initializer=civ, storage_class=storage_class, attributes=x.attributes)

	if isdecl:
		declared.append(x)
	else:
		defined.append(x)

	return (dv,)


def do_def_const(x, isdecl=False):
	global defined

	if x.required_symbol:
		return do_def_const_symbol(x, isdecl)

	if x in defined:
		return []

	if x.hasAttribute('extern'):
		return (CRawText(""),)

	id_str = camel_to_upper_snake(get_id_str(x.value))

	civ = const_macro_value(x)
	macro = CMacroDefValue(id_str, civ)
	module_undef_list.append(id_str)
	defined.append(x)
	return (macro,)


# значение константы в том виде, в каком оно уходит в ее макрос
def const_macro_value(x):
	iv = x.init_value
	civ = do_cvalue_initializer(x.value.type, iv, ctx=[], is_macro=True)

	if iv.is_cons() and iv.method != 'explicit':
		if iv.value.type.is_generic() and not iv.type.is_array():
			if not isinstance(civ, CValueCast):
				civ = CValueCast(do_ctype(x.value.type), civ)

#	if not isinstance(civ, CValueCast):
#		if not iv.type.is_generic() and not iv.type.is_array():
#			civ = CValueCast(do_ctype(x.value.type), civ)
	return civ


# Константа, которой нужен символ (StmtDefConst.required_symbol), - объект,
# а не макрос: секции, выравниванию и `used` нужно определение.  Строка
# `*StrX` хранится самими данными, как в LLVM:
#   @used const banner: *Str8 = "hi"
#   __attribute__((used)) static const char banner[3] = "hi";
# Публичная в заголовке объявлена: `extern const uint32_t m_width;`
def do_def_const_symbol(x, isdecl):
	if isdecl:
		if x in declared:
			return []
		declared.append(x)
	else:
		if x in defined:
			return []
		defined.append(x)

	v = x.value
	chars = const_string_chars(x)
	if chars != None:
		width = v.type.to.of.width
		ct = CTypeArray(do_ctype(v.type.to.of), CValueInteger(len(chars) + 1))
		civ = do_cvalue_literal_string(chars, width=width)
	else:
		ct = do_ctype(v.type)
		civ = do_cvalue_initializer(v.type, x.init_value, ctx=[])
	if 'const' not in ct.specifiers:
		ct.specifiers = ['const'] + ct.specifiers

	if isdecl:
		return (CStmtDefVar(get_id_str(v), ct, storage_class='extern'),)

	storage_class = 'static' if is_private(x) else ''
	warn_alignment_below_natural(x)
	return (CStmtDefVar(get_id_str(v), ct, initializer=civ, storage_class=storage_class, attributes=x.attributes),)


# глобальная константа, которую C-бэкенд печатает объектом, а не макросом
def const_has_symbol(v):
	d = v.definition
	return v.is_global() and isinstance(d, StmtDefConst) and d.required_symbol


# символ константы, из которого значение надо копировать, как из var:
#   var lc = tbl  ->  int32_t lc[4]; __builtin_memcpy(&lc, &tbl, ...)
def reads_const_symbol(v):
	while v.is_access_module():
		v = v.value
	return v.is_const() and const_as_macro(v) == False


# символы строки, которой задана константа `*StrX`, или None
def const_string_chars(x):
	if not x.value.type.is_pointer_to_array_of_char():
		return None
	iv = x.init_value
	while iv.is_cons():
		iv = iv.value
	if iv.is_literal() and iv.type.is_string():
		return iv.asset
	return None


already_included = []
def include(path, local=True):
	if path in already_included:
		return ()
	already_included.append(path)
	dv = CInclude(path, is_system=not local)
	return (dv,)


# C includes needed to use module m (imported or included):
# its own header, or - for a 'do_not_include' module that has no header -
# its c_include directives and the includes of the modules it uses
def include_module(m, hname):
	if not m.hasAttribute('do_not_include'):
		if hname == "":
			return ()
		return include(hname, local=True)

	xs = []
	for d in m.defs:
		if isinstance(d, StmtDirectiveCInclude):
			xs.extend(include(d.c_name, local=d.is_local))
	xs.extend(include_imports(m))
	return xs


def include_imports(module):
	xs = []
	for inc in module.included_modules:
		xs.extend(include_module(inc, inc.id + '.h'))
	for x in module.defs:
		if x.is_stmt_import() and x.module != None:
			hname = getattr(x, 'cinclude', os.path.basename(x.impline + '.h'))
			xs.extend(include_module(x.module, hname))
	return xs


# A 'do_not_include' module is never printed, so its types reach C only by
# their @alias name; one with no alias has no C name at all (BUG#106):
#
#	include "libc/stat"     // public type DevT = Nat32
#	let d: DevT = 0         // C: unknown type name 'DevT'
#
# Such types are printed as typedefs in the header of every module that
# includes or imports the binding module.  Two headers may both define one,
# which C11 allows for a typedef of the same type.  Records are left out:
# a struct can be defined only once.
def binding_typedefs(module, seen=None):
	if seen == None:
		seen = []
	xs = []
	deps = list(module.included_modules)
	for x in module.defs:
		if x.is_stmt_import() and x.module != None:
			deps.append(x.module)

	for m in deps:
		if not m.hasAttribute('do_not_include') or m in seen:
			continue
		seen.append(m)
		xs.extend(binding_typedefs(m, seen))
		for d in m.defs:
			if not d.is_stmt_def_type() or d.hasAttribute('extern'):
				continue
			if d.type.id.c_alias != None or d.type.id.common != None:
				continue
			if d.original_type.is_record():
				continue
			xs.append(CStmtDefType(get_id_str(d.type), do_ctype(d.original_type)))
	return xs



def is_private(x):
	if isinstance(x, StmtDef):
		return x.access_level == HLIR_ACCESS_LEVEL_PRIVATE
	return False


# Закрытое определение - static, кроме @nonstatic и @weak: слабое должно
# быть видно линкеру, иначе сильному из другого модуля нечего заменять
# (а clang и не примет: "weak declaration cannot have internal linkage").
# Прототип и определение решают одинаково, иначе
#   static void f(void); ... void f(void) {}  // non-static declaration follows static
def is_c_static(x):
	if x.hasAttribute('static'):
		return True
	if x.hasAttribute('nonstatic') or x.hasAttribute('weak'):
		return False
	return is_private(x)



def do_deps(deps):
	xdeps = []
	for dep in deps:
		xdeps.extend(do_dep(dep))
	return xdeps



def do_dep(dep):
	global defined, declared

	if dep.definition != None:
		if isinstance(dep, ValueConst):
			return do_def_const(dep.definition)

		if isinstance(dep, ValueFunc):
			return do_decl_func(dep.definition)

		if isinstance(dep, ValueVar):
			return do_decl_var(dep.definition)

		if isinstance(dep, TypeRecord):
			return do_decl_type_record(dep.definition)

	return []



def do_decl_type_record(x):
	if x in declared:
		return []

	t = x.type
	tag = get_record_tag(t)
	isa = 'struct' if not t.layout == TYPE_RECORD_LAYOUT_UNION else 'union'
	kisa = isa + ' ' + tag
	dt = CStmtDeclType(CTypeIdentifier(kisa))
	declared.append(x)
	if has_public_fields(t):
		df = CStmtDefType(get_id_str(t), CTypeIdentifier(kisa))
		return (dt, df)
	return (dt,)


def do_helpers():

	if 'use_unicode' in uses:
		pairs = [
			(
				"!defined(__STR_UNICODE__)",
				[
					CMacroDef("__STR_UNICODE__", None),
					CStmtDefType("char8_t", CTypeIdentifier("uint8_t")),
					CStmtDefType("char16_t", CTypeIdentifier("uint16_t")),
					CStmtDefType("char32_t", CTypeIdentifier("uint32_t")),
					CMacroDef("__STR8(x)", "x"),
					CMacroDef("__STR16(x)", "u##x"),
					CMacroDef("__STR32(x)", "U##x"),
					CMacroDef("_STR8(x)", "__STR8(x)"),
					CMacroDef("_STR16(x)", "__STR16(x)"),
					CMacroDef("_STR32(x)", "__STR32(x)"),
				]
			)
		]

		return [CConditionalRegion(pairs)]
	return []


def do_helper_use_stdlib():
	return include("stdlib.h", local=False)


def do_helper_use_va_arg():
	return include("stdarg.h", local=False)


def do_helper_use_lengthof():
	#module_undef_list.append("LENGTHOF")
	df = CConditionalRegion([("!defined(LENGTHOF)", [CMacroDef("LENGTHOF(x)", "(sizeof(x) / sizeof((x)[0]))")])])
	return (df,)


def do_helper_use_rawcast():
	# из-за strict aliasing в C трюк с укзаателями не гарантирует что мы не словим UB при оптимизациях
	# union же гарантирует нам преобразование и данный трюк сработает на стандартах начиная с C99 и выше
	df = CMacroDef("RAWCAST(type_dst, type_src, value)", "(((union { type_src src; type_dst dst; }){ .src = (value) }).dst)")
	return (df,)


def do_helper_use_bigint():
	sstr = ''
	sstr += ("\n#ifndef __BIG_INT128__")
	sstr += ("\n#define __BIG_INT128__")
	sstr += ("\n#define BIG_INT128(hi64, lo64) (((unsigned __int128)(hi64) << 64) | ((unsigned __int128)(lo64)))")
	sstr += ("\n__attribute__((unused)) static inline __int128 abs128(__int128 x) {return x < 0 ? -x : x;}")
	sstr += ("\n#endif  /* __BIG_INT128__ */")
	sstr += ("\n")
	#sstr += ("\n#ifndef __BIG_INT256__")
	#sstr += ("\n#define BIG_INT256(a, b, c, d)")
	#sstr += ("\n#endif  /* __BIG_INT256__ */")
	module_undef_list.append("__BIG_INT128__")
	#module_undef_list.append("__BIG_INT256__")
	return (CRawText(sstr),)


#func packFixed32 (i: Nat32, m: Nat32, n: Nat32 fraction: Nat8) -> Fixed32 {
#	let tail = Nat64 m * (Nat64(Word32 1 << fraction) - 1) / Nat64 n
#	return unsafe Fixed32 ((Word32 i << fraction) or unsafe Word32 tail)
#}

# Содержимое - в rt/c/fixed.h; сюда он попадает включением, а сам файл
# копируется рядом с выхлопом (см. copy_runtime_headers), чтобы собранный
# .c оставался самодостаточным и не требовал -I наружу.
# Заголовку все равно, кто его включает - .h или .c: с повторным
# включением разбирается его собственный include guard. Поэтому прежнего
# деления на "только typedef'ы для заголовка" и "полный текст для .c"
# больше нет - оно существовало лишь оттого, что static inline нельзя
# было продублировать текстом.
def do_helper_use_fixed_point():
	return include(FIXED_HEADER, local=True)


h_helpers = {
	'use_bigint': do_helper_use_bigint,
	'use_va_arg': do_helper_use_va_arg,
	'use_fixed_point': do_helper_use_fixed_point,
}

c_helpers = {
	'use_abs': do_helper_use_stdlib,
	'use_lengthof': do_helper_use_lengthof,
	'use_raw_cast': do_helper_use_rawcast,
	'use_fixed_point': do_helper_use_fixed_point,
	'use_bigint': do_helper_use_bigint,
	'use_malloc': do_helper_use_stdlib,
	'use_va_arg': do_helper_use_va_arg,
}


def do_header(module, hname):
	defs = module.defs

	global already_included
	already_included = []

	xdefs = []

	# guard follows the file actually written (-o), not the source name:
	# two modules that share a basename must not share a guard (BUG#68)
	guardsymbol = re.sub(r'\W', '_', camel_to_upper_snake(hname)) + '_H'
	if guardsymbol[0].isdigit():
		guardsymbol = 'M' + guardsymbol
	xdefs.append(CMacroDef(guardsymbol, None))

	if defs != []:
		for x in defs:
			if x.is_stmt_directive() and isinstance(x, StmtDirectiveCInclude):
				xdefs.extend(include(x.c_name, local=x.is_local))

	# add C include directives for included & imported modules
	xdefs.extend(include_imports(module))

	xdefs.extend(include("stddef.h", local=False))
	xdefs.extend(include("stdint.h", local=False))
	xdefs.extend(include("stdbool.h", local=False))
	xdefs.extend(binding_typedefs(module))
	prelude_at = len(xdefs)

	#xdefs.append(CRawText("\n"))

	global pending_anons
	pending_anons = public_anons(module)
	xdefs.extend(flush_anons(module))

	for x in defs:
		xdefs.extend(flush_anons(module))

		if is_private(x):
			continue

		if x.hasAttribute('c_no_print') or x.hasAttribute('no_print'):
			continue

		#if x.is_stmt_directive():
		#	if isinstance(x, StmtDirectiveCInclude):
		#		continue

		if x.is_stmt_def_func():
			if x.access_level == HLIR_ACCESS_LEVEL_PUBLIC and x.hasAttribute('inline'):
				xdefs.extend(do_def_func(x))
				continue
			xdefs.extend(do_decl_func(x))
		elif x.is_stmt_def_var():
			xdefs.extend(do_def_var(x, isdecl=True))
		elif x.is_stmt_def_type():
			xdefs.extend(do_deps(x.deps))
			xdefs.extend(do_private_types_for(x.original_type, module))
			xdefs.extend(flush_anons(module))
			xdefs.extend(do_def_type(x))
		elif x.is_stmt_def_const():
			xdefs.extend(do_deps(x.deps))
			xdefs.extend(do_def_const(x, isdecl=True))
		elif x.is_stmt_comment():
			xdefs.extend(do_stmt_comment(x))

	# последнее определение тоже могло кого-то дождаться
	xdefs.extend(flush_anons(module))

	# пролог - когда файл собран: метки (uses) ставит его печать
	prelude = do_helpers()
	for x in uses:
		if x in h_helpers:
			prelude.extend(h_helpers[x]())
	xdefs[prelude_at:prelude_at] = prelude

	dv = CConditionalRegion(pairs=[("!defined(%s)" % guardsymbol, xdefs)])
	return (dv,)


# Закрытые типы модуля, без которых не собрать C-определение типа t
# (BUG#88): у публичной записи может быть закрытое поле закрытого типа -
# в интерфейс Modest оно не входит, но C нужен полный struct, а значит и
# все имена в нем. Такие типы уходят в заголовок перед t (закрытыми в
# Modest они остаются: импортер их не назовет), а .c их уже не повторит -
# они попали в defined. Публичные именованные типы не трогаем: их выведет
# основной цикл
def do_private_types_for(t, module, seen=None):
	if seen is None:
		seen = []
	xdefs = []
	for c in type_children(t):
		if c in seen:
			continue
		seen.append(c)
		d = getattr(c, 'definition', None)
		if isinstance(d, StmtDefType) and getattr(c, 'module', None) == module:
			if not is_private(d):
				continue
			xdefs.extend(do_private_types_for(d.original_type, module, seen))
			xdefs.extend(do_deps(d.deps))
			xdefs.extend(do_def_type(d))
		else:
			xdefs.extend(do_private_types_for(c, module, seen))
	return xdefs


def was_defined(x):
	global defined
	if not x in defined:
		defined.append(x)


def extt(module):
	for m in module.included_modules:
		extt(m)
	for d in module.defs:
		was_defined(d)


# Анонимные записи и варианты (BUG#48).
# Своего места в module.defs у них нет, а struct, держащий другой по
# значению, в C должен идти после него. Поэтому каждый анонимный тип
# выводим, как только выведено всё, что он держит по значению: в начале
# файла и затем после каждого определения - топологическая сортировка
# "по готовности". Указатели не в счет: им хватает неполного типа.
# Те, что видны в публичном интерфейсе, уходят в заголовок, остальные -
# в .c (он заголовок и так включает)
pending_anons = []
anons_done = []


# C-имена анонимных типов: (вид, uid) -> имя.  Имя должно совпасть в .h
# модуля и в .c того, кто его импортирует, а uid сквозной на весь процесс
# и при отдельной сборке модуля другой.  Поэтому номер - место типа в
# Module.anon_types, а префикс - модуля:
#   module m:  var p: record {x: Int32}  ->  struct m__anonymous_struct_0
# По uid, а не по объекту: копии типа (аннотации, приведения) сохраняют uid
anon_names = {}


def anon_key(t):
	return ('variant' if t.is_variant() else 'struct', t.uid)


def anon_name(t):
	return anon_names[anon_key(t)]


def collect_anon_names(module):
	seen = []

	def walk(m):
		if m == None or m in seen:
			return
		seen.append(m)
		# a C type name has no linkage, so it follows the module, not its
		# symbol prefix: under `pragma prefix ""` two modules would both
		# give `_anonymous_record_0`
		base = (m.name or m.id).replace('/', '_')
		for i, t in enumerate(m.anon_types):
			kind, _ = key = anon_key(t)
			anon_names[key] = '%s_anonymous_%s_%d' % (base, kind, i)
		for imp in m.imports.values():
			walk(imp.module)
		for im in m.included_modules:
			walk(im)

	anon_names.clear()
	walk(module)


# записи раньше вариантов - как выходили прежде
def module_anons(module):
	recs = [t for t in module.anon_types if t.is_record()]
	return recs + [t for t in module.anon_types if t.is_variant()]


def type_children(t):
	if t.is_record():
		return [f.type for f in t.fields]
	if t.is_variant():
		return list(t.variants)
	if t.is_pointer():
		return [t.to]
	if t.is_array():
		return [t.of]
	if t.is_func():
		return [t.to] + [p.type for p in t.params]
	return []


# Анонимные типы, видимые снаружи модуля: в полях публичных типов, в
# сигнатурах публичных функций, в типах публичных переменных и констант
def public_anons(module):
	anons = module_anons(module)
	found = []

	def walk(t):
		if t in anons:
			if t in found:
				return
			found.append(t)
		elif getattr(t, 'definition', None) != None:
			# именованный тип - публичный обойдется по своему определению
			return
		for c in type_children(t):
			walk(c)

	for x in module.defs:
		if is_private(x) or x.hasAttribute('c_no_print') or x.hasAttribute('no_print'):
			continue
		if x.is_stmt_def_type():
			t = x.type
		elif x.is_stmt_def_func() or x.is_stmt_def_var() or x.is_stmt_def_const():
			t = x.value.type
		else:
			continue
		# сам тип определения - тоже именованный, смотрим сразу внутрь
		for c in type_children(t):
			walk(c)

	return found


# Типы, которые должны быть определены раньше t:
# - всё, что t держит по значению (массив - не отдельный тип в C, смотрим сквозь него);
# - за указателем - только typedef'ы (Err), записи там довольно неполной -
#   иначе {next: *Node} внутри самой Node ждал бы её вечно
def value_deps(t):
	if t.is_record():
		subs = [f.type for f in t.fields]
	elif t.is_variant():
		subs = list(t.variants)
	else:
		return []

	deps = []
	for s in subs:
		collect_deps(s, True, deps)
	return deps


def collect_deps(t, by_value, deps):
	if getattr(t, 'definition', None) != None:
		if by_value or not t.is_record():
			deps.append(t)
	elif t.is_array():
		collect_deps(t.of, by_value, deps)
	elif t.is_pointer():
		collect_deps(t.to, False, deps)
	elif t.is_func():
		collect_deps(t.to, False, deps)
		for p in t.params:
			collect_deps(p.type, False, deps)
	elif t.is_record() or t.is_variant():
		if by_value:
			deps.append(t)


def anon_ready(t, module):
	for d in value_deps(t):
		if d in pending_anons:
			return False
		definition = getattr(d, 'definition', None)
		# тип чужого модуля приходит через его заголовок
		if definition in module.defs and not definition in defined:
			return False
	return True


def flush_anons(module):
	result = []
	progress = True
	while progress:
		progress = False
		for t in list(pending_anons):
			if anon_ready(t, module):
				pending_anons.remove(t)
				anons_done.append(t)
				if t.is_variant():
					result.extend(do_def_type_variant(t))
				else:
					result.extend(do_def_type_record(t))
				progress = True
	return result



def do_cfile(module, hname):
	defs = module.defs

	global already_included, defined
	already_included = []

	xdefs = []

	if module.id != 'main':
		xdefs.extend(include(hname + '.h'))

	xdefs.extend(include("stddef.h", local=False))
	xdefs.extend(include("stdint.h", local=False))
	xdefs.extend(include("stdbool.h", local=False))
	#xdefs.extend(include("string.h", local=False))

	for x in defs:
		if isinstance(x, StmtDirectiveCInclude) and (not x.is_local and x.c_name in STD_HEADERS):
			xdefs.extend(include(x.c_name, local=x.is_local))

	for x in defs:
		if x.is_stmt_directive() and isinstance(x, StmtDirectiveCInclude):
			xdefs.extend(include(x.c_name, local=x.is_local))

	# add C include directives for included & imported modules
	xdefs.extend(include_imports(module))

	for x in defs:
		if isinstance(x, StmtDirectiveCInclude):
			xdefs.extend(include(x.c_name, local=x.is_local))


	# закидываем в defined все StmtDefXXX из импортируемых модулей ⚠️
	for m in module.included_modules:
		extt(m)


	prelude_at = len(xdefs)

	global pending_anons
	pending_anons = [t for t in module_anons(module) if not t in anons_done]
	xdefs.extend(flush_anons(module))

	for x in defs:
		xdefs.extend(flush_anons(module))

		if x.hasAttribute('c_no_print') or x.hasAttribute('no_print'):
			continue

		if isinstance(x, StmtDirectiveCInclude):
			continue

		if x.comment != None:
			#out(str_newline(n=x.comment.nl))
			#print_comment(x.comment)
			pass

		if x.is_stmt_def_const() and (is_private(x) or x.required_symbol):
			xdefs.extend(do_deps(x.deps))
			xdefs.extend(do_def_const(x))

		elif x.is_stmt_def_type() and is_private(x):
			xdefs.extend(do_deps(x.deps))
			xdefs.extend(do_def_type(x))

		elif x.is_stmt_def_var():
			xdefs.extend(do_deps(x.deps))
			xdefs.extend(do_def_var(x))

		elif x.is_stmt_def_func():
			if x.access_level == HLIR_ACCESS_LEVEL_PUBLIC and x.hasAttribute('inline'):
				continue
			if x.deps != []:
				xdefs.append(CRawText("\n"))
				xdefs.extend(do_deps(x.deps))
			xdefs.extend(do_def_func(x))
		elif x.is_stmt_comment():
			xdefs.extend(do_stmt_comment(x))
			#print_comment(x)
			pass

	# пролог - когда файл собран (см. do_header)
	prelude = []
	for x in uses:
		if x in c_helpers:
			prelude.extend(c_helpers[x]())
	prelude.extend(do_helpers())
	xdefs[prelude_at:prelude_at] = prelude

	return xdefs


def dump(filename, defs):
	global file
	dirname = os.path.dirname(filename)
	if dirname != '':
		os.makedirs(dirname, exist_ok=True)
	file = open(filename, "w", encoding=get_setting('backend.encoding'))
	for d in defs:
		file.write(render(d, style='legacy'))
	file.write("\n\n")
	file.close()


# Кладем заголовки рантайма рядом с выхлопом: так собранный .c остается
# самодостаточным - ни -I, ни MODEST_DIR на этапе сборки C не нужны.
# Каталогов может быть два, если заголовок модуля уводили в include_dir
# Блоки рантайма, которым нужна плавающая точка (см. шапку rt/c/fixed.h).
# Вырезаем текстом, а не оставляем на #ifndef: с -fnofp в собранном
# заголовке не должно остаться ни одного double вообще
FP_BLOCK = re.compile(r'^#ifndef MODEST_NOFP\n.*?^#endif /\* MODEST_NOFP \*/\n', re.S | re.M)

def strip_fp_blocks(text):
	return FP_BLOCK.sub('', text)


def copy_runtime_headers(module, dirs):
	for x in uses:
		if not x in runtime_headers:
			continue
		name = runtime_headers[x]
		src = os.path.normpath(os.path.join(RUNTIME_DIR, name))
		if not os.path.isfile(src):
			fatal("runtime header not found: %s" % src)
		for d in dirs:
			os.makedirs(d, exist_ok=True)
			dst = os.path.join(d, name)
			if os.path.abspath(dst) == os.path.abspath(src):
				continue
			if nofp():
				with open(src) as f:
					text = strip_fp_blocks(f.read())
				with open(dst, 'w') as f:
					f.write(text)
			else:
				shutil.copyfile(src, dst)


def run(module, _outname):
	global csettings

	if module.hasAttribute('c_no_print'):
		return

	global anons_done
	anons_done = []
	collect_anon_names(module)
	collect_type_definitions(module)
	uses.clear()
	frozen_vla_volumes.clear()

	# the module's own header is named after -o, and so are its guard and
	# the .c file's self-include (BUG#68)
	hname = os.path.basename(_outname)
	hpath = _outname
	if 'include_dir' in csettings:
		inc_dir = csettings['include_dir']
		hpath = os.path.join(inc_dir, hname)


	if not has_feature('no-h-file'):
		if module.id != 'main':
			hh = do_header(module, hname)
			dump(hpath + '.h', hh)

	if not has_feature('no-c-file'):
		cc = do_cfile(module, hname)
		dump(_outname + '.c', cc)

	dirs = set()
	if not has_feature('no-h-file') and module.id != 'main':
		dirs.add(os.path.dirname(hpath) or '.')
	if not has_feature('no-c-file'):
		dirs.add(os.path.dirname(_outname) or '.')
	copy_runtime_headers(module, dirs)




# возвращает корневое значение из цепочки ValueCons & ValueSubexpr
# Костыль конечно, но пока C backend не разделен на два слоя, это хоть как то помогает
def get_root_value(x):
	if is_c_array_widening(x):
		return x
	if x.is_cons():
		return get_root_value(x.value)
	if x.is_subexpr():
		return get_root_value(x.value)
	return x



def cons_vla_from_literal_array(x):
	if x.is_cons():
		if x.type.is_runtime_sized():
			#return x['value']['kind'] in ['literal', HLIR_VALUE_OP_ADD]
			if x.is_bin():
				return x.op in ['literal', HLIR_VALUE_OP_ADD]
	return False



# cons из run-time generic-константы (`let r = [{m = k}]`, а не литерала):
# семантика разложила ее в asset поэлементно, и печатается такой cons
# литералом, как cons над литералом
#   [2]Cell r  ->  (struct cell [2]){{.n = 7, .m = r[0].m}, ...}
def is_cons_from_generic_runtime(x):
	return x.is_cons() and x.asset != None and x.value.asset == None and x.value.type.is_generic()


# cons из строки generic-массива: индекс константный (в run-time generic
# индексировать нельзя), семантика свернула строку в asset уже с типом
# элемента цели - печатаем ее литералом, как cons над литералом
#   let m = [[1, 2], [3, 400]];  row = m[1]
#   &{3, 400}  ->  &(int64_t [2]){3, 400}
def is_cons_from_generic_row(x):
	return x.is_cons() and x.asset != None and x.value.is_index() and x.value.type.is_generic()


def is_cons_printed_as_literal(x):
	return is_cons_from_generic_runtime(x) or is_cons_from_generic_row(x)


# получает Value, возаращает такой CValue у которого можно взять ref ⚠️
def do_cvalue_mem(x):
	cv = do_cvalue(x)

	if x.type.is_string():
		return cv

	if x.is_array() or (x.is_cons() and x.value.is_array()) or is_cons_printed_as_literal(x):
		t = vla_literal_type(x.type, x) or x.type
		cv = CValueCast(do_ctype(t), cv)
		return cv

	if x.is_runtime():
		return cv

	if not x.type.is_aggregate():
		error("attempt to load non aggregate", x.ti)
		print(x)
		exit(1)

	if x.type.is_generic():
		cv = CValueCast(do_ctype(x.type), cv)
		return cv

	if x.type.is_array():
		root = get_root_value(x)
		if root.is_const() and const_as_macro(root):
			ts = do_ctype(x.type)
			cv = CValueCast(ts, cv)
			return cv

	return cv



def do_cvalue_addr_of(x, parr_relax=False):

	if x.is_deref():
		return do_cvalue(x.value)  # Если это разыменовывание - просто вернем его аргумент (это указатель)

	if x.is_call() or is_c_array_widening(x):
		if x.type.is_sized_array():
			return do_cvalue(x)

		if x.type.is_record():
			item = do_cvalue(x)
			item.nl = 0
			ctype = CTypeArray(do_ctype(x.type), CValueInteger(1))
			return do_cvalue_literal_array_from_citems(citems=[item], cast_to_ctype=ctype)

	if x.type.is_array() and parr_relax:
		root = get_root_value(x)
		# у cons из run-time generic-массива корень - сам источник в чужой
		# раскладке; передаем литерал, собранный из asset, как литерал
		if root.is_array() or is_cons_printed_as_literal(x):
			return do_cvalue_mem(x)
		if PTR_TO_ARR_AS_PTR_TO_ITEM and root.is_const() and const_as_macro(root):
			return do_cvalue_mem(x)
		if root.is_var() or (root.is_const() and not const_as_macro(root)) or root.is_access_record():
			return do_cvalue(root)	

	cv = do_cvalue_mem(x)
	if PTR_TO_ARR_AS_PTR_TO_ITEM and x.is_slice():
		return cv  # slice is already &a[from]
	cv = CValueReference(cv)

	# Если взяли адрес у array item - нужно привести его к *[]
	if not PTR_TO_ARR_AS_PTR_TO_ITEM:
		if x.is_slice():
			cv = CValueCast(CTypePointer(do_ctype(x.type)), cv)

		if parr_relax and x.type.is_array():
			cv = CValueCast(CTypePointer(do_ctype_item(x.type)), cv)

	return cv


def do_memzero(value):
	return CStmtExpr(cvalue_memzero(do_cvalue_addr_of(value), cvalue_sizeof_type(value.type)))


def assign_by_memcopy(left, right, may_overlap):
	# TODO: improve it
	if get_root_value(right).is_zero_bits():
		return do_memzero(left)

	return CStmtExpr(
		cvalue_memcopy(
			do_cvalue_addr_of(left),
			do_cvalue_addr_of(right),
			cvalue_sizeof_type(left.type),
			may_overlap
		)
	)



libc_headers = [
    "stdio.h",

    # Общие утилиты, память, сортировка, случайные числа
    "stdlib.h",

    # Строки и память
    "string.h",
    "strings.h",  # POSIX, не ISO, но часто включён в libc

    # Символьная классификация и преобразование
    "ctype.h",

    # Арифметика и математика
    "math.h",
    "fenv.h",
    "complex.h",

    # Время и даты
    "time.h",

    # Ограничения, типы, стандартные константы
    "limits.h",
    "float.h",
    "stdint.h",
    "inttypes.h",
    "stddef.h",
    "stdbool.h",
    "stdalign.h",
    "stdarg.h",
    "stdnoreturn.h",
    "stdatomic.h",
    "uchar.h",   # char16_t / char32_t

    # Локализация
    "locale.h",

    # Сигналы и ошибки
    "errno.h",
    "signal.h",
    "setjmp.h",

    # Юникод и широкий текст
    "wchar.h",
    "wctype.h",

    # Диагностика, утверждения
    "assert.h",

    # ISO/IEC TR 24731 (дополнения безопасных функций)
    "stdio_ext.h",  # GNU extension, опционально
]


iso_c_headers = [
    "assert.h",
    "complex.h",
    "ctype.h",
    "errno.h",
    "fenv.h",
    "float.h",
    "inttypes.h",
    "iso646.h",
    "limits.h",
    "locale.h",
    "math.h",
    "setjmp.h",
    "signal.h",
    "stdalign.h",
    "stdarg.h",
    "stdatomic.h",
    "stdbool.h",
    "stddef.h",
    "stdint.h",
    "stdio.h",
    "stdlib.h",
    "stdnoreturn.h",
    "string.h",
    "tgmath.h",
    "threads.h",
    "time.h",
    "uchar.h",
    "wchar.h",
    "wctype.h",
]


posix_headers = [
    # Базовые системные вызовы и типы
    "unistd.h",
    "sys/types.h",
    "sys/stat.h",
    "sys/time.h",
    "sys/times.h",
    "sys/wait.h",
    "sys/utsname.h",
    "sys/uio.h",
    "sys/resource.h",
    "sys/mman.h",
    "sys/ipc.h",
    "sys/msg.h",
    "sys/sem.h",
    "sys/shm.h",
    "sys/socket.h",
    "sys/select.h",
    "sys/statvfs.h",
    "syslog.h",

    # Потоки и синхронизация
    "pthread.h",
    "semaphore.h",
    "mqueue.h",
    "sched.h",
    "spawn.h",
    "time.h",        # POSIX расширяет ISO C time.h
    "utime.h",
    "utmpx.h",

    # Работа с файлами, каталогами и путями
    "fcntl.h",
    "dirent.h",
    "ftw.h",
    "glob.h",
    "fnmatch.h",
    "paths.h",
    "wordexp.h",

    # Работа с пользователями, группами и правами
    "pwd.h",
    "grp.h",
    "shadow.h",
    "getopt.h",
    "sys/file.h",
    "sys/statfs.h",
    "sys/mount.h",

    # Терминалы, сигналы, управление процессами
    "termios.h",
    "termio.h",
    "signal.h",      # POSIX расширяет ISO C signal.h
    "ucontext.h",
    "setjmp.h",      # тоже расширяется
    "sys/signal.h",
    "sys/ioctl.h",
    "sys/param.h",

    # Ввод-вывод, устройства, ресурсы
    "poll.h",
    "sys/poll.h",
    "sys/eventfd.h",
    "sys/epoll.h",
    "aio.h",

    # Сети и адреса
    "netdb.h",
    "netinet/in.h",
    "netinet/ip.h",
    "netinet/tcp.h",
    "arpa/inet.h",
    "net/if.h",

    # Локализация и строки
    "iconv.h",
    "nl_types.h",
    "langinfo.h",
    "regex.h",

    # Работа с паролями и авторизацией
    "crypt.h",
    "utmp.h",
    "sys/sysmacros.h",

    # Расширения POSIX и XSI
    "dlfcn.h",
    "sys/ptrace.h",
    "sys/un.h",
    "sys/syscall.h",
    "sys/klog.h",
    "sys/procfs.h",
]


network_headers = [
    # --- POSIX core networking ---
    "sys/socket.h",     # базовые сокеты (socket, bind, connect, send, recv)
    "netdb.h",          # getaddrinfo(), gethostbyname(), etc.

    # --- BSD networking extensions (стандарт де-факто) ---
    "arpa/inet.h",      # inet_ntoa(), inet_pton(), htons(), ntohl()
    "netinet/in.h",     # sockaddr_in, sockaddr_in6, IPPROTO_TCP, INADDR_ANY
    "netinet/ip.h",     # структура IP-заголовка (iphdr)
    "netinet/tcp.h",    # структура TCP-заголовка, флаги TH_SYN и др.
    "netinet/udp.h",    # структура UDP-заголовка
    "netinet/icmp.h",   # структура ICMP-заголовка
    "netinet/if_ether.h",  # Ethernet фреймы, ETH_P_IP, ETH_ALEN и т.д.
    "netinet/ether.h",     # функции для MAC-адресов (ether_ntoa, ether_aton)

    # --- сетевые интерфейсы и низкоуровневые протоколы ---
    "net/if.h",         # структура ifreq, ioctl для интерфейсов
    "net/if_arp.h",     # ARP протокол
    "net/route.h",      # таблицы маршрутизации
    "net/ethernet.h",   # Ethernet типы пакетов
    "netpacket/packet.h",  # Linux raw sockets (AF_PACKET)
    "net/ppp_defs.h",   # PPP протокол (опционально)
    "net/if_dl.h",      # BSD link-level адреса (MAC и т.п.)

    # --- протоколы верхнего уровня (иногда присутствуют) ---
    "arpa/nameser.h",   # DNS resolver API
    "arpa/tftp.h",      # TFTP
    "arpa/ftp.h",       # FTP
    "arpa/telnet.h",    # TELNET
    "arpa/rpc.h",       # RPC/XDR (устаревшее, но всё ещё в glibc)
    "rpc/xdr.h",        # XDR (External Data Representation)
    "rpc/rpc.h",        # старый SunRPC API

    # --- дополнительные / Linux-specific ---
    "linux/if_packet.h",   # Linux-specific raw socket API
    "linux/if_ether.h",
    "linux/if_link.h",
    "linux/if_tun.h",
    "linux/netlink.h",
    "linux/rtnetlink.h",
    "linux/icmpv6.h",
    "linux/tcp.h",
    "linux/udp.h",
    "linux/ipv6.h",
]

STD_HEADERS = libc_headers + iso_c_headers + posix_headers + network_headers


def get_initializer_by_id_str(initializers, initializer_id_str):
	#print("get_initializer_by_id_str(%s)" % initializer_id_str)
	for ini in initializers:
		if ini.id.str == initializer_id_str:
			return ini
	return None


# `a, b` - вычислить слева направо
class CValueComma(CValue):
	def __init__(self, items):
		super().__init__()
		self.items = items
		self.precedence = 0

	def __str__(self):
		return ', '.join(str_cvalue(item, ext_precedence=1) for item in self.items)


# Значение отбрасывают (`Unit x`, `x` отдельной строкой). Литерал записи
# или массива печатается голым списком, и приведение к void сделало бы из
# него составной литерал типа void - печатаем то, что в нем вычисляется:
#   Unit {a = 1}                 ->  (void)0             // не (void){.a = 1}
#   Unit {a = f(), b = g(), c = 5}   ->  (void)(f(), g())
# Ср. llvm.do_eval_discarded
def do_cvalue_discarded(x):
	parts = [do_cvalue(part) for part in discarded_parts(x)]
	if parts == []:
		cv = CValueInteger(0)
	elif len(parts) == 1:
		cv = parts[0]
	else:
		cv = CValueComma(parts)
	return CValueCast(CTypeIdentifier("void"), cv)


# части x, которые остается вычислить; [x] - если само x печатать можно
def discarded_parts(x) -> list:
	if x.is_subexpr() or (x.is_cons() and x.type.is_array()):
		parts = discarded_parts(x.value)
		return [x] if parts == [x.value] else parts

	items = None
	if x.is_record() and x.type.is_generic():
		items = [initializer.value for initializer in x.asset]
	elif x.is_array():
		items = x.asset
	elif x.is_slice() and x.left.type.is_generic():
		items = [x.left, x.index_from, x.index_to]
	elif x.type.is_generic() and (x.type.is_record() or x.type.is_array()) and x.is_immediate():
		items = []

	if items == None:
		return [x]

	parts = []
	for item in items:
		if not (item.is_undefined() or item.is_immediate()):
			parts.extend(discarded_parts(item))
	return parts



# Посчитает ли C свернутое Integer-выражение так же, как мы: каждый узел
# (лист и промежуточный результат) влезает в int, деление и остаток у
# обоих усекающие. Листья - только то, что печатается int-литералом или
# макросом с ним; sizeof и прочие size_t не берем: там арифметика беззнаковая
#   2147483647 + 1  ->  нет: сумма не влезает в int
#   (c0 + 1) * 2    ->  да
def is_integer_exact_in_c_int(x) -> bool:
	if not (x.is_immediate() and x.asset != None and x.type.is_integer()):
		return False

	limit = 1 << (csettings['int_width'] - 1)
	if not (-limit <= int(x.asset) < limit):
		return False

	if x.is_bin():
		if x.op not in [HLIR_VALUE_OP_ADD, HLIR_VALUE_OP_SUB, HLIR_VALUE_OP_MUL, HLIR_VALUE_OP_DIV, HLIR_VALUE_OP_REM]:
			return False
		return is_integer_exact_in_c_int(x.left) and is_integer_exact_in_c_int(x.right)

	if x.is_subexpr() or x.is_neg() or x.is_pos():
		return is_integer_exact_in_c_int(x.value)

	return x.is_literal() or x.is_const() or x.is_cons() or x.is_access_module()



# Число, которое C получит из свернутого дробного выражения, если печатать
# его как написано; None - если не то, что получили мы, или не уверены.
# Каждый узел C считает в ширине своего типа (Rational - double) с
# округлением на каждом шаге, а мы - точно, с одним округлением в конце:
#   0.1 + 0.2  у нас 0.3, у C 0.30000000000000004  ->  None
# Проверяем каждый узел, а не только верхний: иначе вложенное выражение,
# напечатанное сверткой, сдвинуло бы результат родителя.
# Ноль не берем: Fraction теряет знак, а -0.0 и 0.0 в C различимы
def c_float_result(x):
	if not (x.is_immediate() and x.asset != None):
		return None
	if not (x.type.is_float() or x.type.is_rational()):
		return None

	width = x.type.width if x.type.is_float() else 64
	if width not in [32, 64] or x.asset == 0:
		return None

	expected = pack_float(x.asset, width)
	if float_special(expected) is not None:
		return None

	if x.is_bin():
		if x.op not in [HLIR_VALUE_OP_ADD, HLIR_VALUE_OP_SUB, HLIR_VALUE_OP_MUL, HLIR_VALUE_OP_DIV]:
			return None
		# операнды другой ширины C приведет к общей, и узел посчитается
		# не в ширине своего типа
		if not (c_float_width(x.left) == width == c_float_width(x.right)):
			return None
		a = c_float_result(x.left)
		b = c_float_result(x.right)
		if a == None or b == None:
			return None
		if x.op == HLIR_VALUE_OP_ADD: r = a + b
		elif x.op == HLIR_VALUE_OP_SUB: r = a - b
		elif x.op == HLIR_VALUE_OP_MUL: r = a * b
		else: r = a / b
		# float * float в double и округление до float - то же, что в float:
		# у double больше чем 2 * 24 + 2 бит, двойное округление безвредно
		r = pack_float(r, width)

	elif x.is_subexpr() or x.is_pos():
		r = c_float_result(x.value)

	elif x.is_neg():
		r = c_float_result(x.value)
		if r != None:
			r = -r

	# лист печатается своим значением в ширине своего типа
	elif x.is_literal() or x.is_const() or x.is_cons() or x.is_access_module():
		r = expected

	else:
		return None

	return r if r == expected else None


# ширина, в которой C держит дробное значение
def c_float_width(x):
	if x.type.is_float():
		return x.type.width
	if x.type.is_rational():
		return 64
	return None


# Массив символов из строки - ее code units, а не code points:
#   var a: [8]Char8 = "яю"  ->  char a[8] = "яю"  (4 байта UTF-8, а не 'я', 'ю')
# Литерал - только для char и только если в массиве остается место под
# '\0': C11 его тогда молча отбрасывает, а GCC 15 (-Wextra) - предупреждает
#   [5]Char8 = "Hello"  ->  {'H', 'e', 'l', 'l', 'o'}
# char16_t/char32_t у нас - typedef на uintN_t, а u"..." - массив
# uint_leastN_t, их совместимость C не обещает; для них - тоже список
def do_cvalue_array_from_string(t, chars):
	width = c_string_char_width_of(t.of.width) if t.is_concretic() else 8
	codes = utf32_chars_to_utfx_cc(chars, width)
	volume = t.volume.asset if t.is_sized_array() else None
	if width == 8 and volume != None and len(codes) < volume:
		return do_cvalue_literal_string(chars, width=8)

	citems = []
	for cc in codes:
		citems.append(cvalue_char_code(cc, width))
	return do_cvalue_literal_array_from_citems(citems=citems, cast_to_ctype=None)


# Code unit как символьная константа C.  Байт UTF-8 и половинку суррогатной
# пары - через \x: сам символ лег бы в файл не тем ('Ñ' вместо 0xD1)
#   [3]Char8 "я"  ->  {'\xD1', '\x8F'},   [2]Char16 "я"  ->  {u'я'}
def cvalue_char_code(cc, width):
	is_ascii = 0x20 <= cc <= 0x7E and chr(cc) not in "'\\"
	is_wide = width > 8 and cc > 0x7E and not (0xD800 <= cc <= 0xDFFF)
	if is_ascii or is_wide:
		return CValueChar(cc, width=width)
	esc = "\\" + chr(cc) if chr(cc) in "'\\" else "\\x%X" % cc
	return CValueIdentifier("%s'%s'" % (string_literal_prefix(width), esc))

