# src/semantic.py

import os
import re
import contextlib
import copy
import math
import decimal
import pathlib

from hlir import *
from error import *
from lexer import CmLexer
from parser import (
	Parser,
	AST_VALUE_ID, AST_VALUE_NUMBER, AST_VALUE_STRING, AST_VALUE_RECORD, AST_VALUE_ARRAY, AST_VALUE_UNDEFINED, AST_VALUE_BAD,
	AST_VALUE_OP_LOGIC_OR, AST_VALUE_OP_LOGIC_AND, AST_VALUE_OP_LOGIC_NOT,
	AST_VALUE_OP_BITWISE_AND, AST_VALUE_OP_BITWISE_XOR, AST_VALUE_OP_BITWISE_OR, AST_VALUE_OP_BITWISE_NOT,
	AST_VALUE_OP_SHL, AST_VALUE_OP_SHR,
	AST_VALUE_OP_LT, AST_VALUE_OP_GT, AST_VALUE_OP_LE, AST_VALUE_OP_GE, AST_VALUE_OP_EQ, AST_VALUE_OP_NE,
	AST_VALUE_OP_ADD, AST_VALUE_OP_SUB, AST_VALUE_OP_MUL, AST_VALUE_OP_DIV, AST_VALUE_OP_REM, AST_VALUE_OP_NEG, AST_VALUE_OP_POS,
	AST_VALUE_OP_CONS, AST_VALUE_OP_DEREF, AST_VALUE_OP_INDEX, AST_VALUE_OP_ACCESS,
	AST_VALUE_OP_CALL, AST_VALUE_OP_REF, AST_VALUE_OP_SLICE, AST_VALUE_OP_SUBEXPR, AST_VALUE_OP_NEW, AST_VALUE_OP_UNSAFE,
	AST_VALUE_OP_SIZEOF_TYPE, AST_VALUE_OP_SIZEOF_VALUE, AST_VALUE_OP_ALIGNOF_TYPE, AST_VALUE_OP_ALIGNOF_VALUE, AST_VALUE_OP_LENGTHOF_TYPE, AST_VALUE_OP_LENGTHOF_VALUE, AST_VALUE_OP_OFFSETOF,
	AST_VALUE_OP_DEFINED_TYPE, AST_VALUE_OP_DEFINED_VALUE,
	AST_VALUE_OP_VA_START, AST_VALUE_OP_VA_ARG, AST_VALUE_OP_VA_COPY, AST_VALUE_OP_VA_END,
)
from common import settings
from annotations import (
	pop_anno, pop_annos, ast_annos_to_attributes, ast_annos_not_allowed, reject_unknown_annos,
	deprecated_ast_annos_to_attribute, def_set_output_names, OUTPUT_NAME_KEYS,
)

from value.bool import value_bool_create
from value.integer import value_integer_create
from value.rational import value_rational_create
from value.float import value_float_create
from value.string import value_string_create, value_string_concat
from value.array import value_array_create, value_array_concat
from value.record import value_record_create
from value.word import value_word_create
from value.fixed import fixed_from_number, fixed_to_number



lexer = CmLexer()
parser = Parser()



# сущность из текущего модуля
def is_local_entity(x):
	global cmodule
	if hasattr(x, 'definition') and x.definition != None:
		return x.definition.module == cmodule
	return True



def is_local_context():
	global cfunc
	return cfunc != None



# Контекст обхода (ctx) — dict ключ -> значение, None == пустой контекст.
# Хелперы НЕ мутируют переданный ctx, а возвращают новый:
# ctx разделяется между соседними узлами (напр. полями одной записи),
# и изменение в одной ветке не должно протекать в другие.

def ctxAppend(ctx, key, value):
	assert(not (ctx != None and key in ctx))
	new_ctx = dict(ctx) if ctx != None else {}
	new_ctx[key] = value
	return new_ctx


def ctxGet(ctx, key, default=None):
	if ctx == None:
		return default
	return ctx.get(key, default)


def ctxRemove(ctx, key):
	if ctx == None or key not in ctx:
		return ctx
	new_ctx = dict(ctx)
	del new_ctx[key]
	return new_ctx if len(new_ctx) > 0 else None


def ctxModify(ctx, key, value):
	assert(ctx != None and key in ctx)
	new_ctx = dict(ctx)
	new_ctx[key] = value
	return new_ctx


def ctxCheck(ctx, key, value):
	return ctx != None and key in ctx and ctx[key] == value


from value.cons import value_cons, value_cons_implicit, value_cons_implicit_check, value_cons_explicit, value_cons_default


from symtab import Symtab
from resolver import collect_decls, resolve_decl, resolve_header, cycle_chain, current_decl, DECL_UNRESOLVED, DECL_RESOLVING
from bits import nbits_for_num, nbytes_for_bits
from real import float_max, float_overflows, str_fractional


# У питона свое видение того как следует делить целые числа
# аргументы аннотаций - константные выражения (annotations.AnnoArgs)
import annotations
annotations.eval_value = lambda x: do_value(x, ctx=None)


def python_div(a, b):
	# Целочисленное деление с усечением к нулю
	if (a < 0) != (b < 0):
		return -(-a // b)
	else:
		return a // b


# Целочисленное деление с усечением к нулю и остаток от него
def python_rem(op, a, b):
	q = python_div(a, b)
	return a - (q * b)



global_prefix = ''

# current file directory
env_current_file_dir = ""


# All already translate imported modules
# path => module
modules = {}

# этот модуль по умолчанию импортирован в любой другой
# он позволяет получить данные о компиляторе, окружении и целевой платформе
builtin_module = None

builtinSymtab = None

cmodule = None  # Current module
csymtab = None  # current symtab (symtab)
cdef = None     # current definition
cfunc = None	# current function
loop_depth = 0	# number of `while` statements around the current statement

import_stack = []



def cmodule_use(x):
	#print("USE: " + str(x))
	global cmodule
	if not x in cmodule.helpers:
		cmodule.helpers.append(x)



# TODO: attribute 'unsafe' for cast operation
unsafe_mode = False
def is_unsafe_mode():
	return unsafe_mode


# тепреь вызывается только из конструктора строки (value)
def cmodule_strings_add(v):
	global cmodule
	cmodule.strings.append(v)



def id_already_used(id_str, shallow=False):
	global csymtab
	return csymtab.value_get(id_str, shallow=shallow) != None



def cmodule_feature_add(s):
	cmodule.addAttribute(s)


typeSysWord = None
typeSysChar = None
typeSysInt = None
typeSysNat = None
typeSysFloat = None
typeSysStr = None
typeSysSize = None

valueNil = None
valueTrue = None
valueFalse = None


target_name = "<unknown>"
char_width = 0
int_width = 0
float_width = 0
pointer_width = 0


def init():
	#lib_path = settings['lib']
	types.init(settings['pointer_width'])

	global target_name
	global char_width, int_width, float_width, pointer_width
	global typeSysWord, typeSysInt, typeSysNat, typeSysFloat, typeSysChar, typeSysStr, typeSysSize
	global builtin_module

	# max number of signs after .
	# decimal operation precision
	decimal.getcontext().prec = settings['precision']

	global builtinSymtab
	# init main context
	builtinSymtab = Symtab()

	builtinSymtab.type_add('Unit', typeUnit)
	builtinSymtab.type_add('Bool', typeBool)

	typeUnit.definition = builtin_type_definition(typeUnit)
	typeBool.definition = builtin_type_definition(typeBool)

	builtinSymtab.type_add('Integer', typeInteger)
	builtinSymtab.type_add('Rational', typeRational)

	builtinSymtab.type_add('Byte', typeByte)

	builtinSymtab.type_add('Word8', typeWord8)
	builtinSymtab.type_add('Word16', typeWord16)
	builtinSymtab.type_add('Word32', typeWord32)
	builtinSymtab.type_add('Word64', typeWord64)
	builtinSymtab.type_add('Word128', typeWord128)
	#builtinSymtab.type_add('Word256', typeWord256)

	builtinSymtab.type_add('Int8', typeInt8)
	builtinSymtab.type_add('Int16', typeInt16)
	builtinSymtab.type_add('Int32', typeInt32)
	builtinSymtab.type_add('Int64', typeInt64)
	builtinSymtab.type_add('Int128', typeInt128)
	#builtinSymtab.type_add('Int256', typeInt256)

	builtinSymtab.type_add('Nat8', typeNat8)
	builtinSymtab.type_add('Nat16', typeNat16)
	builtinSymtab.type_add('Nat32', typeNat32)
	builtinSymtab.type_add('Nat64', typeNat64)
	builtinSymtab.type_add('Nat128', typeNat128)
	#builtinSymtab.type_add('Nat256', typeNat256)

	builtinSymtab.type_add('Float16', typeFloat16)
	builtinSymtab.type_add('Float32', typeFloat32)
	builtinSymtab.type_add('Float64', typeFloat64)

	builtinSymtab.type_add('Fixed32', typeFixed32)
	builtinSymtab.type_add('Fixed64', typeFixed64)

	#builtinSymtab.type_add('Decimal32', typeDecimal32)
	#builtinSymtab.type_add('Decimal64', typeDecimal64)
	#builtinSymtab.type_add('Decimal128', typeDecimal128)

	builtinSymtab.type_add('Char8', typeChar8)
	builtinSymtab.type_add('Char16', typeChar16)
	builtinSymtab.type_add('Char32', typeChar32)

	
	builtinSymtab.type_add('Str8', typeStr8)
	builtinSymtab.type_add('Str16', typeStr16)
	builtinSymtab.type_add('Str32', typeStr32)

	typeStr8.definition = builtin_type_definition(typeStr8)
	typeStr16.definition = builtin_type_definition(typeStr16)
	typeStr32.definition = builtin_type_definition(typeStr32)

	builtinSymtab.type_add('Ptr', typeFreePointer)
	typeFreePointer.definition = builtin_type_definition(typeFreePointer, Id('Ptr'))

	builtinSymtab.type_add('__VA_List', type__VA_List)
	type__VA_List.definition = builtin_type_definition(type__VA_List, Id('__VA_List'))


	global valueTrue, valueFalse, valueNil
	valueNil = ValueLiteral(typeNil, 0, ti=builtin_ti)
	valueTrue = value_bool_create(1, ti=builtin_ti)
	valueFalse = value_bool_create(0, ti=builtin_ti)

	builtinSymtab.value_add('nil', valueNil)
	builtinSymtab.value_add('true', valueTrue)
	builtinSymtab.value_add('false', valueFalse)

	word_width = int(settings['word_width'])
	char_width = int(settings['char_width'])
	int_width = int(settings['integer_width'])
	float_width = int(settings['float_width'])
	pointer_width = int(settings['pointer_width'])

	typeSysWord = type_word_create(word_width)
	typeSysChar = type_select_char(char_width)
	typeSysInt = type_select_int(int_width)
	typeSysNat = type_select_nat(int_width)
	typeSysFloat = typeFloat64

	typeSysSize = type_select_nat(settings['size_width']).copy()
	typeSysSize.id = Id('Size')
	typeSysSize.id.c = 'size_t'

	builtinSymtab.type_add('Size', typeSysSize)

	undefinedVolume = ValueUndefined(typeSysNat, ti=None)
	typeSysStr = TypePointer(TypeArray(typeSysChar, undefinedVolume))

	target_name = str(settings['target_name'])

	builtin_module = create_builtin_module()




def create_const(symtab, id_str, value, type=None, ti=None):
	if type == None:
		type = value.type
	if ti == None:
		ti = builtin_ti
	assert(value.ti != None)
	value = value_cons_implicit(type, value)
	const_value = ValueConst(type, Id(id_str), init_value=value, ti=ti)
	const_value.is_initialized = True
	const_value.stage = value.stage
	if value.is_immediate():
		Value.cp_immediate(const_value, value)
	const_value.addAttribute('cbyvalue')
	# builtin-константы видны из любого модуля как builtin.<id>
	const_value.definition = StmtDefConst(Id(id_str), const_value, init_value=value, ti=ti)
	const_value.definition.access_level = HLIR_ACCESS_LEVEL_PUBLIC
	symtab.value_add(id_str, const_value, is_public=True)
	return const_value


def create_builtin_module():
	global target_name
	global char_width
	global int_width
	global float_width
	global pointer_width
	# Set taget depended Int & Nat types
	# (used in index, extra agrs & generic numeric var definitions)

	builtin_symtab = Symtab()
	builtin_module = Module("builtin", ast=None, symtab=builtin_symtab, defs=[], sourcename="__builtin_source__")

	# builtin.compiler и builtin.target - константы-записи модуля builtin,
	# а не вложенные модули: сквозной доступ через импорт запрещен
	# (см. do_type_named), и вложенные модули делали их недоступными

	def add_field(initializers, name, value, type=None):
		if type == None:
			type = value.type
		v = value_cons_implicit(type, value)
		initializers.append(Initializer(Id(name), v))
		return v

	#
	# builtin.compiler
	#

	compiler_initializers = []
	add_field(compiler_initializers, "name", value_string_create("m2"))

	compiler_version_initializers = [
		Initializer(Id('major'), ValueLiteral(typeNat32, 0, ti=builtin_ti)),
		Initializer(Id('minor'), ValueLiteral(typeNat32, 7, ti=builtin_ti)),
		Initializer(Id('patch'), ValueLiteral(typeNat32, 100, ti=builtin_ti)),
	]
	compilerVersionRecord = value_record_create(t=None, initializers=compiler_version_initializers, ti=builtin_ti)
	add_field(compiler_initializers, "version", compilerVersionRecord)

	compilerRecord = value_record_create(t=None, initializers=compiler_initializers, ti=builtin_ti)
	create_const(builtin_symtab, "compiler", compilerRecord)

	#
	# builtin.target
	#

	ti = []  # target initializers

	# Варианты arch/os/abi/endian - поля-константы записи (archX86, ...),
	# а текущий - тот, что назван в cfg/*.toml: (поле, значение, ключ в cfg)
	def add_choices(cfg_key, choices):
		t = type_string_create(32, 0, ti=builtin_ti)
		t.brand = get_brand()
		cfg_value = str(settings.get(cfg_key, ''))
		selected = None
		for field_name, value_str, cfg_name in choices:
			v = add_field(ti, field_name, value_string_create(value_str), type=t)
			if cfg_name == cfg_value:
				selected = v
		if selected == None:
			known = ", ".join('"%s"' % c[2] for c in choices)
			fatal("config: unknown %s = \"%s\" (expected one of %s)" % (cfg_key, cfg_value, known))
		return selected

	add_field(ti, "name", value_string_create(str(settings['target_name'])))

	arch = add_choices('arch', [
		("archX86", "x86", "x86"),
		("archX86_64", "x86_64", "x86_64"),
		("archArm", "arm", "arm"),
		("archAarch64", "aarch64", "aarch64"),
		("archRiscv32", "riscv32", "riscv32"),
		("archRiscv64", "riscv64", "riscv64"),
	])

	os_ = add_choices('os', [
		("osLinux", "linux", "linux"),
		("osWindows", "windows", "windows"),
		("osMacos", "darwin", "macos"),
		("osNoos", "noos", "noos"),
	])

	abi = add_choices('abi', [
		("abiSysV", "sysv", "sysv"),
		("abiWin32", "win32", "win32"),
		("abiWin64", "win64", "win64"),
		("abiEabi", "eabi", "eabi"),
		("abiUnknown", "unknown_abi", "unknown"),
	])

	endian = add_choices('endianness', [
		("endianBig", "big-endian", "big"),
		("endianLittle", "little-endian", "little"),
	])

	add_field(ti, "endian", endian)
	add_field(ti, "arch", arch)
	add_field(ti, "os", os_)
	add_field(ti, "abi", abi)
	add_field(ti, "wordWidth", ValueLiteral(typeInteger, int(settings['word_width']), ti=builtin_ti))
	add_field(ti, "charWidth", ValueLiteral(typeInteger, char_width, ti=builtin_ti))
	add_field(ti, "intWidth", ValueLiteral(typeInteger, int_width, ti=builtin_ti))
	add_field(ti, "floatWidth", ValueLiteral(typeInteger, float_width, ti=builtin_ti))
	add_field(ti, "pointerWidth", ValueLiteral(typeInteger, pointer_width, ti=builtin_ti))
	add_field(ti, "rationalPrecision", ValueLiteral(typeInteger, int(settings['precision']), ti=builtin_ti))

	targetRecord = value_record_create(t=None, initializers=ti, ti=builtin_ti)
	create_const(builtin_symtab, "target", targetRecord)

	#
	# builtin.nan, builtin.inf: у Rational (Fraction) их не бывает, поэтому
	# это generic Float - неявно приводится к любому FloatX
	#

	create_const(builtin_symtab, "nan", value_float_create(math.nan, ti=builtin_ti))
	create_const(builtin_symtab, "inf", value_float_create(math.inf, ti=builtin_ti))

	#
	# target-width types: builtin.Word, builtin.Int, builtin.Nat
	# (в запись тип не положить; ширина - word_width/integer_width из cfg)
	#

	mw = type_word_create(width=int(settings['word_width']))
	mw.definition = StmtDefType("Word", mw, None, ti=builtin_ti)
	mw.definition.access_level = HLIR_ACCESS_LEVEL_PUBLIC
	builtin_symtab.type_add('Word', mw, is_public=True)

	mi = type_int_create(width=int(settings['integer_width']))
	mi.definition = StmtDefType("Int", mi, None, ti=builtin_ti)
	mi.definition.access_level = HLIR_ACCESS_LEVEL_PUBLIC
	builtin_symtab.type_add('Int', mi, is_public=True)

	mn = type_nat_create(width=int(settings['integer_width']))
	mn.definition = StmtDefType("Nat", mn, None, ti=builtin_ti)
	mn.definition.access_level = HLIR_ACCESS_LEVEL_PUBLIC
	builtin_symtab.type_add('Nat', mn, is_public=True)

	return builtin_module


# last fiels of record can be zero size array (!)
# pos - position no
# offset - real offset (address inside container struct)
def do_field(x, ctx, default_access_level=HLIR_ACCESS_LEVEL_PRIVATE):
	id = do_id(x['id'])
	field_type, init_value, _ = process_field_common(x, ctx=ctx)
	if field_type.is_opaque():
		error_extern_type_value(field_type, x['ti'])
	elif field_type.is_forbidden_field():
		error("unsuitable type", x['ti'])

	if field_type.is_incompleted():
		error_incompleted_type(field_type, x['type']['ti'] if x['type'] != None else x['ti'])
		field_type = TypeBad(x['ti'])

	# get_access_level тут не подходит: в локальном контексте он вернет
	# LOCAL, затерев явный модификатор поля
	access_level = x['access_modifier']
	if access_level == HLIR_ACCESS_LEVEL_UNDEFINED:
		access_level = default_access_level
	f = Field(id, field_type, init_value=init_value, access_level = access_level, ti=x['ti'])
	# @alias у поля - имя поля в выводе, по тем же правилам, что у определений
	ast_annos = x['annos'].copy()
	def_set_output_names(f, pop_annos(ast_annos, 'alias', OUTPUT_NAME_KEYS))
	f.add_atts(ast_annos)
	f.nl = x['nl']
	return f


#
# Do Type
#

# Использовался для сквозного доступа по вложенным импортам
# но я принял решения запретить сквозной импорт тк это создает много проблем
# Если что то нужно - импортируй явно
#def get_module_by_path(path):
#	global cmodule
#	mod = cmodule
#	with_private=True
#	for id in path:
#		if isinstance(id, Id):
#			id_str = id.str
#		else:
#			id_str = id['str']
#		imp = mod.get_import(id_str, with_private=True)
#		with_private=False
#		if imp == None:
#			#error("module '%s' not found" % id_str, id.ti)
#			return None  # not found
#		mod = imp.module
#	return mod


def do_type_named(x, anno, ctx):
	global cmodule, csymtab
	id = x['id']
	id_str = id['str']

	t = None
	if 'module_path' in x:
		if len(x['module_path']) > 1:
			error("via import is forbidden", x['ti'])
			return TypeBad(x['ti'])

		left_id_str = x['module_path'][0]['str']
		imp = cmodule.get_import(left_id_str, with_private=True)
		if imp == None:
			error("module '%s' not found" % left_id_str, x['ti'])
			return TypeBad(x['ti'])

		module = imp.module #get_module_by_path(x['module_path'])

		if module == None:
			error("unknown namespace", x['ti'])
			return TypeBad(x['ti'])

		t = module.public_type_get(id_str)

		if t == None:
			pt = module.private_type_get(id_str)
			if pt != None:
				error_not_exported("type", module, left_id_str, id_str, pt, x['ti'])
			else:
				error("undefined type2", x['ti'])
			return TypeBad(x['ti'])

		# импорт уже разобран целиком (рекурсивный запрещен), а плохой
		# алиас в нем - TypeBad: недоопределенным тип отсюда не приходит
		assert not t.is_incompleted()

	else:
		global csymtab
		if id_str in ['Char16', 'Char32', 'Str16', 'Str32']:
			# включаем в модуле поддержку unicode
			cmodule_use('use_unicode')
		elif id_str in ['Fixed32', 'Fixed64']:
			# (!) не только операции, но и само УПОМИНАНИЕ типа требует
			# хелпера: в C имя типа это __fixedX, и без typedef объявление
			# не соберется (var x: Fixed32 без единой операции над ним)
			cmodule_use('use_fixed_point')

		t = csymtab.type_get(id_str)

	if t == None:
		error("undefined type", x['ti'])
		return TypeBad(x['ti'])

	# если дело происходит не в определении типа и пришел undefined тип
	if cdef != None and t.is_incompleted():
		cdef.deps.append(t)

	if t.is_incompleted() and not type_on_demand_off:
		type_on_demand(t)

	definition = getattr(t, 'definition', None)
	if definition != None:
		check_deprecated(definition, "type", x['ti'])

	return t


# The header of a module's function not built yet: its signature is built
# there and then, in the function's own context.  Returns False once a
# cycle is reported:
#   const n = f()
#   func f (x: [n]Int32) -> Int32   ->   'f' depends on itself: f -> n -> f
def func_header_on_demand(v, ti):
	decl = func_decl(v)
	if decl == None:
		return True
	if decl.header_state == DECL_RESOLVING:
		error("'%s' depends on itself: %s" % (decl.name, " -> ".join(cycle_chain(decl))), ti)
		return False
	if decl.header_state == DECL_UNRESOLVED:
		assert not cmodule.headers_done, "%s: header unresolved in phase B" % decl
	resolve_header(decl, define_func_header)
	return True


# A function of this module not resolved yet is resolved whole, body and
# all.  One still resolving stays as it is: a call from its own body is a
# call at run time
def func_body_on_demand(fn):
	decl = func_decl(fn)
	if decl != None and decl.state == DECL_UNRESOLVED:
		resolve_decl(decl, define_decl)


# the declaration whose value `v` is, if it is a function of this module
def func_decl(v):
	return value_decl(v, ('func',))


# the declaration whose value `v` is, if it is one of `kinds` of this module
def value_decl(v, kinds):
	definition = getattr(v, 'definition', None)
	if definition == None or getattr(definition, 'module', None) != cmodule:
		return None
	decl = cmodule.decl_table.get(definition.id.str)
	if decl == None or not decl.kind in kinds:
		return None
	if cmodule.symtab.value_get(decl.name) is not v:
		return None
	return decl


# `v` is a function or a global variable defined below the declaration
# being resolved
def defined_below(v):
	decl = value_decl(v, ('func', 'var'))
	cur = current_decl()
	return decl != None and cur != None and decl.index > cur.index


# set by do_type_pointer for the named type it points to
type_on_demand_off = False


# The prototype of a module's type not resolved yet is filled there and
# then, wherever the type stands (the object stays, nt.update fills it):
#   type Arr = [lengthof(Q)]Int32   // resolves Q
#   type Q = [3]Int32
# One still resolving stays a prototype: a pointer to it needs no more
#   type N = {next: *N}
def type_on_demand(t):
	decl = type_decl(t)
	if decl != None and decl.state == DECL_UNRESOLVED:
		assert not cmodule.headers_done, "%s unresolved in phase B" % decl
		resolve_decl(decl, define_decl)


# the declaration whose prototype `t` is, if it is one of this module
def type_decl(t):
	definition = getattr(t, 'definition', None)
	if definition == None or definition.module != cmodule:
		return None
	decl = cmodule.decl_table.get(definition.id.str)
	if decl == None or decl.kind != 'type':
		return None
	if cmodule.symtab.type_get(decl.name) is not t:
		return None
	return decl


# Where a type is needed whole (a field, an array element, a result),
# a prototype left incomplete is one still resolving: a cycle
#   type A = {b: B}
#   type B = {a: A}   ->   'A' depends on itself: A -> B -> A
def error_incompleted_type(t, ti):
	decl = type_decl(t)
	if decl != None and decl.state == DECL_RESOLVING:
		error("'%s' depends on itself: %s" % (decl.name, " -> ".join(cycle_chain(decl))), ti)
	else:
		error("using of an incompleted type", ti)


def change_type_layout(t, layout, ti):
	if not layout in [TYPE_RECORD_LAYOUT_UNKNOWN, TYPE_RECORD_LAYOUT_EXACT, TYPE_RECORD_LAYOUT_PACKED, TYPE_RECORD_LAYOUT_UNION]:
		error("unsupported layout", ti)

	# раскладку записи считает calc_record_size_align, а она
	# отработала в TypeRecord.__init__ - до того, как атрибут
	# вообще стало откуда взять; пересчитываем её здесь.
	# Поля при этом копируем: copy() поверхностный, а смещение
	# живёт в самом поле - иначе packed-копия сдвинет поля
	# исходному типу
	if t.is_record():
		t.fields = [copy.copy(f) for f in t.fields]
		t.size, t.align = calc_record_size_align(t.fields, layout)

		if t.layout != layout:
			# copy() перед вызовом (do_type) - поверхностный и
			# сохраняет uid исходной записи, а раскладка - её часть: две
			# записи с одинаковыми полями, но разными смещениями/размером -
			# это разные C-структуры, и бэкенды используют uid именно
			# чтобы это различать (см. rec_uid) - иначе `Packed.uid ==
			# Record.uid` при разных @layout, и приведение между ними
			# бэкенд принимает за отождествление одной и той же структуры
			t.uid = get_record_uid()

	t.layout = layout
	return t


def do_type_pointer(x, anno, ctx):
	global type_on_demand_off
	# a pointer needs no more than the prototype, and resolving the type
	# behind it would make a cycle out of nothing:
	#   type L = {head: *M}   // M -> L, while L is resolving
	#   type M = {l: L}
	prev = type_on_demand_off
	type_on_demand_off = x['to']['kind'] == 'named'
	try:
		to = do_type(x['to'], ctx=ctx)
	finally:
		type_on_demand_off = prev
	return TypePointer(to, ti=x['ti'])


def do_type_array(x, anno, ctx):
	of = do_type(x['of'], ctx=ctx)

	if of.is_incompleted():
		error_incompleted_type(of, x['of']['ti'])
		return TypeBad(x['ti'])
	elif of.is_opaque():
		error("array of an extern type, use a pointer", x['of']['ti'])

	volume = do_rvalue_integral(x['size'], ctx=ctx)

	# размер не вычислился - сам тип плохой: массив с bad-размером считался
	# бы sized (volume не undefined), а volume.asset у него None
	#	var a: [zz]Int32
	#	a = [1, 2]   // дополнение нулями до None -> падение компилятора
	if volume.is_bad():
		return TypeBad(x['ti'])

	if not volume.is_undefined():
		if volume.is_runtime():
			if is_local_context():
				global cfunc
				cfunc.addAttribute('stacksave')
			else:
				error("non local VLA are forbidden", x['ti'])

	nt = TypeArray(of, volume, ti=x['ti'])

	# [][] разрешено создавать, но они отольются в [] в backend, и чтобы снмим работать нужно привести явно к [n][m] (!)
	#if nt.is_unsized_array() and of.is_unsized_array():
	#	error("unsized arrays of unsized arrays are forbidden", of.ti)
	return nt


# Нужен для анонимных структур
# и чтобы отличать копии типа структура от реально другой структуры (C)
rec_uid = 0

def get_record_uid():
	global rec_uid
	x = rec_uid
	rec_uid += 1
	return x

var_uid = 0

def get_var_uid():
	global var_uid
	x = var_uid
	var_uid += 1
	return x


def do_type_record(x, anno, ctx):
	fields = []

	uid = get_record_uid()

	for ast_field in x['fields']:
		field = do_field(ast_field, ctx=ctx, default_access_level=HLIR_ACCESS_LEVEL_UNDEFINED)

		# redefinition?
		field_id_str = field.id.str
		field_already_exist = get_item_by_id(fields, field_id_str)
		if field_already_exist != None:
			error("redefinition of '%s' field" % field_id_str, field.ti)
			continue

		#if 'comments' in field:
		for comment in ast_field['comments']:
			field.comments.append(do_stmt_comment(comment))

		if ast_field['line_comment']:
			field.line_comment = do_stmt_comment(ast_field['line_comment'])

		check_no_vla(field.type, "a record field", field.ti)

		fields.append(field)

	t = TypeRecord(fields, ti=x['ti'])

	t.uid = uid

	return t


# VLA бывает только типом самой переменной, константы или локального
# типа (и значения: конструирование, sizeof) - там его границы снимаются
# при объявлении. Внутри поля записи, параметра или варианта их снять
# негде, и размер такого типа не определен. Вне функции VLA уже отверг
# do_type_array, второй раз об этом не говорим
def check_no_vla(t, where, ti):
	if is_local_context() and t.contains_vla():
		error("VLA in %s is forbidden" % where, ti)


def do_type_variant(x, anno, ctx):
	#info("variant type", x['ti'])
	uid = get_var_uid()
	variants = [do_type(v, ctx=ctx) for v in x['variants']]
	for v, ast_v in zip(variants, x['variants']):
		check_no_vla(v, "a variant", ast_v['ti'])
	t = TypeVariant(variants=variants, ti=x['ti'])
	t.uid = uid
	return t



def do_type_func(x, anno, func_id="_", *, ctx):
	params = []
	for _param in x['params']:
		param = do_field(_param, ctx=ctx)
		# @extern type уже отловил do_field
		if param.type.is_forbidden_param() and not param.type.is_opaque():
			error("forbidden param type", param.ti)
		check_no_vla(param.type, "a function type", param.ti)
		if param != None:
			params.append(param)

	to = do_type(x['to'], ctx=ctx)
	check_no_vla(to, "a function type", x['to']['ti'])

	if to.is_incompleted():
		error_incompleted_type(to, x['to']['ti'])

	if to.is_opaque():
		error_extern_type_value(to, x['to']['ti'])
	elif to.is_forbidden_retval():
		error("forbidden retval type", x['to']['ti'])

	return TypeFunc(params, to, x['arghack'], ti=x['ti'])


def do_type(x, ctx):
	t = None

	ast_annos = copy.copy(x['annos'])

	k = x['kind']
	if k == 'named': t = do_type_named(x, ast_annos, ctx=ctx)
	elif k == 'func': t = do_type_func(x, ast_annos, ctx=ctx)
	elif k == 'pointer': t = do_type_pointer(x, ast_annos, ctx=ctx)
	elif k == 'array': t = do_type_array(x, ast_annos, ctx=ctx)
	elif k == 'record': t = do_type_record(x, ast_annos, ctx=ctx)
	elif k == 'variant': t = do_type_variant(x, ast_annos, ctx=ctx)
	else: t = TypeBad(x['ti'])

	t = append_common_type_annos(t, ast_annos)

	t.ast_annotations = x['annos']  # FIXME: портим глобальный обьект типа локальными аннотациями

	if k == 'record' and not t.is_unit():
		# кароч прикол такой:
		# тк t.add_atts вызывается здесь и создает НОВЫЙ тип то в таблице cmodule.anon_recs
		# оказывается оригинальная структура, а при поиске для удаления ее оттуда ищется новая (обернутая)
		# поэтому этот костыль тут а не в do_type_record где ему казалось бы - место
		t.c_anon_id = anon_c_tag('struct')
		cmodule.anon_recs.append(t)

	if k == 'variant':
		t.c_anon_id = anon_c_tag('variant')
		cmodule.anon_vars.append(t)

	return t


# C-имя анонимного типа. Не uid: тот сквозной на весь процесс, и модуль,
# разобранный при импорте, получил бы другие номера, чем при собственной
# сборке - а имя должно совпасть в его .h и в .c импортирующего.
# Отсюда префикс модуля и счетчик внутри него
def anon_c_tag(kind):
	n = cmodule.anon_count
	cmodule.anon_count += 1
	return '%s_anonymous_%s_%d' % (global_prefix, kind, n)


def append_common_type_annos(t, ast_annos):
	if ast_annos != []:
		# аннотированный тип - новый тип, а не имя исходного: копия не
		# должна отвечать за чужое определение (is_local_entity, getModule)
		t = t.copy()
		t.definition = None

		layout_anno = pop_anno(ast_annos, 'layout', keys=(None,))
		if layout_anno != None:
			layout = layout_anno.str()
			if layout != None:
				t = change_type_layout(t, layout, ti=layout_anno.ti)

		branded_anno = pop_anno(ast_annos, 'branded')
		if branded_anno:
			t.brand = get_brand()

		fraction_anno = pop_anno(ast_annos, 'fraction', keys=(None,))
		if fraction_anno:
			fraction = fraction_anno.int()
			if fraction != None:
				t.fraction = fraction

		# N пока теряется (BUG#71), но без него @alignment не пишут
		alignment_anno = pop_anno(ast_annos, 'alignment', keys=(None,))
		if alignment_anno and alignment_anno.value() != None:
			t.addAttribute('alignment', {})

		allowed_annotations = (
			'unused',
			'public',
			'register',
			'restrict',
			'volatile'
		)
		ast_annos_to_attributes(t, ast_annos, allowed_annotations)

	reject_unknown_annos(ast_annos)

	return t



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


def is_good_value_for_ref(v):
	if v.is_access_module():
		return is_good_value_for_ref(v.value)

	if v.is_var() or v.is_func() or v.is_access_record() or v.is_index() or v.is_slice() or v.is_deref():
		return True

	return False


def do_value_ref(x, ctx):
	v = do_value(x['value'], ctx=ctx)

	# FIXIT: Сейчас сам факт того что взяли указатель на переменную считается тем что она инициализирована,
	# что конечно неверно, но пока так. Однажды нужно придумать как проверить судьбу этого указателя.
	value_lvalue_root(v).is_initialized = True

	if v.is_bad() or v.is_undefined():
		return v

	ti = x['ti']
	op = x['kind']
	vtype = v.type

	if not is_good_value_for_ref(v):
		if not vtype.is_func() or vtype.is_incompleted():
			error("expected mutable value or function", v.ti)
			return ValueBad(ti=ti)

	nv = ValueRef(v, ti=ti)

	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	if v.is_global():
		nv.stage = HLIR_VALUE_STAGE_LINKTIME

	return nv


def do_value_new(x, ctx):
	v = do_value(x['value'], ctx=ctx)

	if v.is_bad() or v.is_undefined():
		return ValueBad(ti=x['ti'])

	if not v.type.is_aggregate():
		error("operation new requires value with aggregate type", v.ti)
		return ValueBad(ti=x['ti'])

	# for C backend, because C cannot do lengthof(x)
	cmodule_use('use_malloc')

	nv = ValueNew(v)
	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	return nv


def do_value_deref(x, ctx):
	v = do_rvalue(x['value'], ctx=ctx)

	if v.is_bad() or v.is_undefined():
		return v

	vtype = v.type
	if not vtype.is_pointer():
		error("expected pointer value", v.ti)
		return ValueBad(ti=x['ti'])

	# you can't deref:
	#   - pointer to Unit
	#   - pointer to function
	#   - pointer to unsized array
	to = vtype.to
	is_func_ptr = to.is_func()
	is_free_ptr = to.is_free_pointer()
	is_unsized_array_ptr = to.is_unsized_array()
	is_vla = to.is_vla()
	if to.is_opaque():
		error("cannot dereference a pointer to an extern type", v.ti)
		return ValueBad(ti=x['ti'])
	if is_func_ptr or is_free_ptr or is_unsized_array_ptr:# or is_vla:
		error("cannot dereference the pointer", v.ti)
		return ValueBad(ti=x['ti'])

	nv = ValueDeref(v, ti=x['ti'])
	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	return nv




def do_value_lengthof_value(x, ctx):
	ti = x['ti']
	arg = do_value(x['value'], ctx=ctx)

	if arg.is_bad() or arg.is_undefined():
		return arg

	if not (arg.type.is_array() or arg.type.is_string()):
		error("expected value with array type", x['value']['ti'])
		return ValueBad(ti=ti)

	# for C backend, because C cannot do lengthof(x)
	cmodule_use('use_lengthof')

	return ValueLengthofValue(arg, ti)


def do_value_lengthof_type(x, ctx):
	ti = x['ti']
	t = do_type(x['type'], ctx=ctx)

	if t.is_bad(): #or arg.is_undefined():
		return ValueBad(ti=ti)

	if not t.is_array():
		error("expected array type", x['type']['ti'])
		return ValueBad(ti=ti)

	# for C backend, because C cannot do lengthof(x)
	cmodule_use('use_lengthof')

	return ValueLengthofType(t, ti)


def do_value_va_start(x, ctx):
	args = x['values']
	va_list = do_value(args[0], ctx=ctx)
	va_list.is_initialized = True
	last_param = do_rvalue(args[1], ctx=ctx)
	nv = ValueVaStart(typeUnit, va_list, last_param, x['ti'])
	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	return nv


def do_value_va_arg(x, ctx):
	va_list = do_value(x['va_list'], ctx=ctx)
	type = do_type(x['type'], ctx=ctx)
	nv = ValueVaArg(type, va_list, x['ti'])
	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	return nv


def do_value_va_end(x, ctx):
	va_list = do_value(x['value'], ctx=ctx)
	nv = ValueVaEnd(typeUnit, va_list, x['ti'])
	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	return nv


def do_value_va_copy(x, ctx):
	args = x['values']
	va_list0 = do_value(args[0], ctx=ctx)
	va_list1 = do_value(args[1], ctx=ctx)
	va_list0.is_initialized = True
	nv = ValueVaCopy(typeUnit, va_list0, va_list1, x['ti'])
	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	return nv


def do_value_defined_type(x, ctx):
	t = csymtab.type_get(x['type']['id'].str)
	return t != None


def do_value_defined_value(x, ctx):
	global csymtab
	v = csymtab.value_get(x['value']['id'].str)
	return v != None


# проверяет и выполняет приведение при передаче значения
# - при присваивании
# - при передаче аргумента в функцию
# - при возарате значения из функции
def transmission(to_type, value, ti):
	return value_cons_implicit_check(to_type, value)


def do_value_call(x, ctx):
	fn = do_rvalue(x['left'], ctx=ctx)

	if fn.is_bad() or fn.is_undefined():
		return fn

	if fn.is_bad():
		#error("undefined value", fn.ti)
		return ValueBad(ti=x['ti'])

	ftype = fn.type

	# pointer to function?
	if ftype.is_pointer():
		ftype = ftype.to

	# a function with a bad signature: reported at the signature
	if ftype.is_bad():
		return ValueBad(ti=x['ti'])

	if not ftype.is_func():
		error("expected function or pointer to function", x['ti'])
		return ValueBad(ti=x['ti'])

	params = ftype.params

	npars = len(params)
	nargs = len(x['args'])

	if nargs > npars:
		if not ftype.extra_args:
			error("too many arguments", x['ti'])
			return ValueBad(ti=x['ti'])


	def do_arg(param, arg, named=False):
		arg = transmission(param.type, arg, arg.ti)
		ini = Initializer(param.id, arg, named=named, ti=arg.ti, nl=arg.nl)
		return ini


	sorted_args = []

	#
	# process positional args
	#

	# Сперва обработаем позиционные аргументы
	# Для которых существует соотв. параметр
	i = 0
	while i < nargs and i < npars:
		param = params[i]
		#p_id_str = param.id.str
		a = x['args'][i]
		if a['key'] != None:
			break
		av = do_rvalue(a['value'], ctx=ctx)
		arg = do_arg(param, av)
		sorted_args.append(arg)
		i += 1

	# проверим все именованные аргументы на наличие одноименного параметра
	u = 0
	while u < nargs:
		a = x['args'][u]
		if a['key']:
			param_found = False
			for p in params:
				if p.id.str == a['key']['str']:
					param_found = True
					break
			if not param_found:
				error("unknown argument '%s'" % a['key']['str'], a['ti'])
		u += 1

	# для каждого парамерта ищем соотв. именованный аргумент
	# идем по порядку и формируем список передвавемых аргументов

	args_is_ct = True

	#
	# process named args
	#
	j = i
	while j < npars:
		param = params[j]
		p_id_str = param.id.str
		k = i
		found = False
		while k < nargs:
			a = x['args'][k]
			if a['key'] == None:
				error("positional argument follows keyword argument", a['ti'])
				break
			if param.id.str == a['key']['str']:
				found = True
				break
			k += 1


		vx = param.init_value
		if found:
			vx = do_rvalue(a['value'], ctx=ctx)
			if vx.stage != HLIR_VALUE_STAGE_COMPILETIME:
				args_is_ct = False
		else:
			if vx.is_undefined():
				error("unspecified parameter '%s'" % p_id_str, x['ti'])
		arg = do_arg(param, vx, named=True)
		sorted_args.append(arg)
		j += 1


	if len(sorted_args) < npars:
		error("not enough arguments", x['ti'])
		return ValueBad(ti=x['ti'])

	#
	# process extra args
	#

	i = j

	# extra_args rest args
	while i < nargs:
		yy = x['args'][i]
		a = yy['value']
		arg = do_rvalue(a, ctx=ctx)

		if arg.stage != HLIR_VALUE_STAGE_COMPILETIME:
			args_is_ct = False

		if not arg.is_bad():
			# величина размера (sizeof и родня) - тоже generic, но её тип
			# по умолчанию однозначен (Size), поэтому предупреждать не о чем
			if arg.type.is_generic() and not arg.type.is_unsigned():
				warning("extra argument with generic type", a['ti'])
			arg = value_cons_default(arg)

			if arg.is_runtime():
				imm_args = False

			ini = Initializer(None, arg, ti=yy['ti'], nl=yy['nl'])
			sorted_args.append(ini)

		i += 1


	nv = ValueCall(ftype.to, fn, sorted_args, ti=x['ti'])
	nv.stage = HLIR_VALUE_STAGE_RUNTIME

	# вызов чистой функции с аргументами, известными на этапе компиляции,
	# сворачиваем (см. ct_call): узел остается вызовом - modest-бэкенду
	# есть что напечатать, - но получает значение, как свернутый ValueBin
	if all(a.value.is_immediate() for a in sorted_args):
		rv = ct_call(fn, [a.value for a in sorted_args], x['ti'])
		if rv != None:
			if rv.is_bad():
				return rv
			nv.stage = HLIR_VALUE_STAGE_COMPILETIME
			nv.set_asset(rv.asset)

	return nv



# Вычисление вызова чистой функции на этапе компиляции.
# Тело чистой функции - один `return <выражение>` (см. func_is_pure),
# и оно уже разобрано в HLIR: проходим по дереву этого выражения,
# подставляя вместо параметров значения аргументов, и пересобираем
# каждый узел теми же *_op функциями, что строят его при разборе -
# так свертка (ширина, переполнение, деление на ноль, округление
# FloatX) ровно та же, что у обычного константного выражения.
# Возвращает значение вызова (asset - результат), None, если вызов
# вычислить нельзя (тогда он остается вызовом времени исполнения), или
# ValueBad, если при вычислении нашлась ошибка (она уже выдана)
CT_CALL_MAX_DEPTH = 256
ct_call_depth = 0

def ct_call(fn, args, ti):
	global ct_call_depth

	if isinstance(fn, ValueAccessModule):
		fn = fn.value
	if not isinstance(fn, ValueFunc):
		return None
	# whether it is pure is known once its body is resolved:
	#   const c1 = sum(1, c0)   // resolves the body of sum, below
	# an error there (a cycle back to the caller) is reported already, and
	# the call is bad, not a run-time call that the caller rejects again
	errcnt0 = get_errcnt()
	func_body_on_demand(fn)
	if not fn.is_pure:
		if get_errcnt() != errcnt0:
			return ValueBad(ti=ti)
		return None

	# пока что только скаляры: свертка записей и массивов - следующий шаг
	if fn.type.to.is_aggregate():
		return None
	for a in args:
		if a.type.is_aggregate() or a.asset == None:
			return None

	if ct_call_depth >= CT_CALL_MAX_DEPTH:
		return None

	# параметр -> значение аргумента (ключ - сам ValueConst параметра,
	# на него и ссылаются узлы тела)
	env = {}
	for pv, a in zip(fn.param_values, args):
		env[id(pv)] = a

	errcnt0 = get_errcnt()
	ct_call_depth += 1
	try:
		rv = ct_eval(fn.pure_retval, env)
	finally:
		ct_call_depth -= 1

	if get_errcnt() != errcnt0:
		info("in compile-time call of '%s'" % fn.id.str, ti)
		return ValueBad(type=fn.type.to, ti=ti)

	if rv == None or rv.is_bad() or not rv.is_immediate() or rv.asset == None:
		return None

	return rv


# Значение выражения `v` из тела чистой функции при параметрах из `env`.
# None - узел вычислить не умеем
def ct_eval(v, env):
	# от параметров не зависит - уже свернуто при разборе тела
	if v.is_immediate():
		return v

	if isinstance(v, ValueConst) and v.is_param():
		return env.get(id(v))

	if v.type.is_aggregate():
		return None

	if isinstance(v, (ValueSubexpr, ValueAccessModule)):
		return ct_eval(v.value, env)

	if isinstance(v, ValueBin):
		l = ct_eval(v.left, env)
		r = ct_eval(v.right, env)
		if l == None or r == None:
			return None
		return do_value_bin_op(v.op, l, r, v.ti, ctx=None)

	if isinstance(v, (ValueShl, ValueShr)):
		l = ct_eval(v.left, env)
		r = ct_eval(v.right, env)
		if l == None or r == None:
			return None
		op = HLIR_VALUE_OP_SHL if isinstance(v, ValueShl) else HLIR_VALUE_OP_SHR
		return do_value_shift_op(op, l, r, v.ti)

	if isinstance(v, (ValueNot, ValueNeg, ValuePos)):
		a = ct_eval(v.value, env)
		if a == None:
			return None
		if isinstance(v, ValueNeg):
			return do_value_neg_op(a, v.ti, ctx=None)
		if isinstance(v, ValuePos):
			return do_value_pos_op(a, v.ti, ctx=None)
		# ValueNot - и `not` над Bool, и `~` над WordX
		if a.type.is_bool():
			return do_value_not_op(a, v.ti, ctx=None)
		return do_value_bitwise_not_op(a, v.ti, ctx=None)

	if isinstance(v, ValueCons):
		a = ct_eval(v.value, env)
		if a == None:
			return None
		method = v.method
		if method == 'default':
			method = 'implicit'
		nv = value_cons(v.type, a, method, v.ti)
		if nv == None:
			return ValueBad(ti=v.ti)
		return nv

	if isinstance(v, ValueCall):
		args = []
		for a in v.args:
			av = ct_eval(a.value, env)
			if av == None:
				return None
			args.append(av)
		return ct_call(v.func, args, v.ti)

	return None



def do_rvalue_integral(x, ctx):
	rv = do_rvalue(x, ctx=ctx)
	if rv.is_bad() or rv.is_undefined():
		return rv
	if not rv.type.is_integral():
		error("expected integral value", rv.ti)
		return ValueBad(ti=rv.ti)
	return rv


def do_rvalue_bool(x, ctx):
	rv = do_rvalue(x, ctx=ctx)
	if rv.is_bad():
		return rv
	if not rv.type.is_bool():
		error("expected value with Bool type", rv.ti)
		return ValueBad(ti=rv.ti)
	return rv



def do_value_index(x, ctx):
	left = do_value(x['left'], ctx=ctx)
	ti=x['ti']

	if left.is_bad():
		return ValueBad(ti=x['ti'])

	if left.is_undefined():
		return ValueUndefined(Type(x['ti']), x['ti'])

	left_type = left.type
	via_pointer = left_type.is_pointer()

	array_type = left_type
	if via_pointer:
		array_type = left_type.to

	index = do_rvalue_integral(x['index'], ctx=ctx)

	if index.type.is_bad():
		return ValueBad(ti=ti)

	if index.is_immediate():
		if index.asset < 0:
			error("array index must be non-negative", index.ti)
			return ValueBad(ti=ti)

	if array_type.is_string():
		if index.is_runtime():
			error("cannot index string in runtime", ti)
			return ValueBad(ti=ti)

		char_code = 0
		if len(left.asset) > index.asset:
			char_code = ord(left.asset[index.asset])
		else:
			error("string index out of bounds", ti)
			return ValueBad(ti=ti)

		char_width = nbits_for_num(char_code)
		from hlir.defs import type_char_create
		_type = type_char_create(width=char_width, ti=ti)
		nv = ValueIndex(_type, left, index, ti=ti)
		nv.is_initialized = left.is_initialized
		nv.set_asset(char_code)
		nv.stage = HLIR_VALUE_STAGE_COMPILETIME
		return nv

	
	if index.type.is_generic():
		index = value_cons_implicit_check(typeSysInt, index)

	if not (array_type.is_array() or array_type.is_string()):
		error("expected array, pointer to array, or string", left.ti)
		return ValueBad(ti=ti)

	# Can index *[]AnyNonArrayType
	# Can't index *[][]AnyType
	if array_type.is_array_of_unsized_array():
		error("cannot index an array of unsized array", ti)
		return ValueBad(ti=ti)

	if array_type.is_generic() and index.is_runtime():
		error("cannot index array with generic type in runtime", ti)

	# индекс не выходит за массив, если длина массива известна
	# (у *[]T длины нет)
	volume = array_type.volume
	if index.is_immediate() and volume != None and volume.is_immediate():
		if index.asset >= volume.asset:
			error("array index out of bounds", index.ti)
			return ValueBad(ti=ti)


	item_type = array_type.of

	nv = ValueIndex(item_type, left, index, ti=ti)
	nv.is_initialized = left.is_initialized

	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	if not left.type.is_pointer():
		array_type = left.type

		if left.is_immediate() and index.is_immediate():
			index_imm = index.asset

			if index_imm < len(left.asset):
				item = left.asset[index_imm]
			else:
				item = create_default_value(array_type.of, ti=ti)

			Value.cp_immediate(nv, item)
			nv.stage = HLIR_VALUE_STAGE_COMPILETIME
			return nv

	return nv


def do_value_slice(x, ctx):
	ti = x['ti']

	left = do_value(x['left'], ctx=ctx)
	if left.is_bad():
		return ValueBad(ti=x['ti'])

	stage = HLIR_VALUE_STAGE_RUNTIME

	index_from = None
	index_to = None

	if x['index_from'] != None:
		index_from = do_rvalue_integral(x['index_from'], ctx=ctx)
		if index_from.is_bad():
			return ValueBad(ti=ti)
	else:
		index_from = value_integer_create(0, ti=x['ti'])

	if x['index_to'] != None:
		index_to = do_rvalue_integral(x['index_to'], ctx=ctx)
		if index_to.is_bad():
			return ValueBad(ti=ti)


	via_pointer = left.type.is_pointer()
	array_type = left.type
	if via_pointer:
		array_type = left.type.to

	if not array_type.is_array():
		error("expected array or pointer to array", left.ti)
		return ValueBad(ti=x['ti'])


	# Can slice *[]AnyNonArrayType
	# Can't slice *[][]AnyType
	if array_type.is_array_of_unsized_array():
		error("cannot slice array of an unsized array", x['ti'])
		return ValueBad(ti=x['ti'])


	# открытая правая граница ([i:], [:]) — это длина массива (если она известна)
	if index_to == None:
		if array_type.volume != None and not array_type.volume.is_undefined():
			index_to = array_type.volume
		else:
			index_to = ValueUndefined(type_integer_create(ti=x['ti']))

	for index in (index_from, index_to):
		if index.is_immediate() and index.asset < 0:
			error("slice index must be non-negative", index.ti)
			return ValueBad(ti=x['ti'])

	if index_from.is_immediate() and index_to.is_immediate():
		if index_from.asset == index_to.asset:
			error("empty slice", x['ti'])
			return ValueBad(ti=x['ti'])
		if index_from.asset > index_to.asset:
			error("wrong slice direction", x['ti'])
			return ValueBad(ti=x['ti'])

	# границы не выходят за массив (если его длина известна);
	# пустой слайс в самом конце (a[8:i] при i == 8) допустим
	volume = array_type.volume
	if volume != None and volume.is_immediate():
		if index_to.is_immediate() and index_to.asset > volume.asset:
			error("slice index out of bounds", index_to.ti)
			return ValueBad(ti=x['ti'])
		if index_from.is_immediate() and index_from.asset > volume.asset:
			error("slice index out of bounds", index_from.ti)
			return ValueBad(ti=x['ti'])

	# получаем размер слайса
	# строим выражения для C бекенда в частности
	# тк volume of array должен быть выражением
	# а для слайса [a:b] это (b - a)
	slice_volume = do_value_bin_op(HLIR_VALUE_OP_SUB, index_to, index_from, x['ti'], ctx=ctx)
	type = TypeArray(array_type.of, slice_volume, generic=False, ti=x['ti'])
	type.slice = True
	nv = ValueSlice(type, left, index_from, index_to, x['ti'])
	nv.is_initialized = left.is_initialized
	nv.stage = stage
	return nv



def is_import_name(module, id_str):
	return id_str in module.imports


def do_value_access(x, ctx):
	global cmodule
	global csymtab

	#info("do_value_access", x['ti'])
	left = x['left']
	if left['kind'] == AST_VALUE_ID and csymtab.value_get(left['str']) == None and is_import_name(cmodule, left['str']):
		# left is id of import
		imp = cmodule.get_import(left['str'], with_private=True)
		xv = imp.module.public_value_get(x['right']['str'])
		if xv == None:
			pv = imp.module.private_value_get(x['right']['str'])
			if pv != None:
				error_not_exported("value", imp.module, left['str'], x['right']['str'], pv, x['ti'])
			else:
				error("unknown value", x['ti'])
			return ValueBad(ti=x['right']['ti'])
		nv = ValueAccessModule(xv.type, imp, do_id(x['right']), xv, ti=x['ti'])
		return nv

	left = do_value(x['left'], ctx=ctx)
	if left.is_bad():
		return ValueBad(ti=x['right']['ti'])
	return acc(left, x['right'], ti=x['ti'])


def acc(left, field_id, ti):

	# доступ через переменную-указатель
	via_pointer = left.type.is_pointer()

	record_type = left.type
	if via_pointer:
		record_type = left.type.to

	# check if is record
	if not record_type.is_record():
		error("expected record or pointer to record", left.ti)
		return ValueBad(ti=ti)

	field = TypeRecord.record_field_get(record_type, field_id['str'])

	# if field not found
	if field == None:
		error("undefined field '%s'" % field_id['str'], field_id['ti'])
		return ValueBad(ti=ti)

	if field.type.is_bad():
		return ValueBad(ti=ti)

	# Check access permissions

	# не у всех типов есть 'definition' (его нет у анонимных записей например)
	if not is_local_entity(record_type):
		if field.access_level == HLIR_ACCESS_LEVEL_PRIVATE:
			error("access to private field of record", ti)

	nv = ValueAccessRecord(field.type, left, field, ti=ti)
	nv.is_initialized = left.is_initialized

	nv.stage = HLIR_VALUE_STAGE_RUNTIME
	# поле union не сворачиваем: у литерала есть значение только названного
	# поля, остальные - те же байты под другим типом, а не их инициализаторы
	is_union = record_type.layout == TYPE_RECORD_LAYOUT_UNION
	if left.is_immediate() and not via_pointer and not is_union:
		initializer = get_item_by_id(left.asset, field_id['str'])
		Value.cp_immediate(nv, initializer.value)
		nv.stage = HLIR_VALUE_STAGE_COMPILETIME

	return nv


def do_value_cons(x, ctx):
	v = do_rvalue(x['value'], ctx=ctx)
	if v.is_bad():
		return ValueBad(ti=x['ti'])

	t = do_type(x['type'], ctx=ctx)
	if t.is_bad():
		return ValueBad(ti=x['ti'])

	return value_cons_explicit(t, v, x['ti'])



def do_value_named(x, ctx):
	global csymtab

	id_str = x['str']
	v = csymtab.value_get(id_str)

	if v == None:
		v = value_on_demand(id_str, x['ti'])

	if v == None:
		error("undefined value '%s'" % id_str, x['ti'])
		# ERROR:
		# Но чтобы не генерил ошибки дальше
		# создадим bad value и пропишем его глобально (wrong!)
		v = ValueBad(ti=x['ti'])
		csymtab.value_add(id_str, v, is_public=False)
		return v

	global cdef

	if v.is_bad():
		return v

	check_deprecated(v, "value", x['ti'])

	if v.type.is_incompleted():
		# a function whose header is not built yet: build it in its own
		# context, not in the caller's (BUG#152)
		if not func_header_on_demand(v, x['ti']):
			return ValueBad(ti=x['ti'])
		if v.type.is_incompleted():
			error("use of incomplete value", x['ti'])
			return ValueBad(ti=x['ti'])

	# the C backend prints the definitions in source order, and declares
	# before its use one that comes below it:
	#   func f () -> Int32 { return g() }   ->   static int32_t g(void);
	#   func g () -> Int32 { ... }               static int32_t f(void) {...
	if defined_below(v) and cdef != None:
		cdef.deps.append(v)
		if cfunc != None:
			cfunc.definition.deps.append(v)
		return v

	if isinstance(v, ValueConst) and v.is_param():
		v.usecnt += 1

	# no cdef: an argument of @deprecated, read before any definition
	if v.is_const() and v.is_global() and cdef != None:
		cdef.deps.append(v)

	return v



# A miss in the symbol table that names a global declaration not resolved
# yet.  A constant is resolved there and then, wherever it stands:
#   const b = a + 1   // resolves a
#   const a = 1
# Returns the value, a ValueBad once the error is reported, or None if no
# declaration has the name.
def value_on_demand(id_str, ti):
	decl = cmodule.decl_table.get(id_str)
	if decl == None:
		return None

	if decl.state == DECL_RESOLVING:
		error("'%s' depends on itself: %s" % (id_str, " -> ".join(cycle_chain(decl))), ti)
		return ValueBad(ti=ti)

	if decl.state != DECL_UNRESOLVED:
		return None
	assert not cmodule.headers_done, "%s unresolved in phase B" % decl

	# no ValueBad goes into the table for it: the definition below would
	# then find its name taken (BUG#153)
	if decl.kind == 'var':
		error("global variable '%s' is used above its definition" % id_str, ti)
		return ValueBad(ti=ti)

	if decl.kind != 'const':
		return None

	resolve_decl(decl, define_decl)
	return csymtab.value_get(id_str)



def do_value_string(x, ctx):
	return value_string_create(x['str'], ti=x['ti'])



# было решено не пытаться приводить generic элементы массива
# к общему знаменателю, а оставить как есть;
# потом, когда массив будет приводиться к конкретному типу
# всплывут ошибки типизации если они есть.
# Сейчас не знаю правильно ли, но вроде так хоть работает

def do_value_array(x, ctx):
	#info("do_value_array", x['ti'])
	is_bad = False
	items = []
	for item in x['items']:
		# skip comments
		#if item['isa'] == 'ast_comment':
		#	continue
		if item['isa'] == 'ast_kv':
			item_value = do_rvalue(item['value'], ctx=ctx)
			item_value.nl = item['nl']
			items.append(item_value)
			if item_value.is_bad():
				is_bad = True

	# Плохой элемент отравляет весь литерал, иначе ошибка
	# в нем всплывет повторно при конструировании (BUG#80)
	if is_bad:
		return ValueBad(ti=x['ti'])

	v = value_array_create(t=None, items=items, ti=x['ti'])
	return v


# Создает value с типом GenericRecord
# которое далее уже можно привести к конкретной записи
def do_value_record(x, ctx):
	#info("do_value_record", x['ti'])
	is_bad = False
	initializers = []
	for item in x['items']:
		# skip comments
		if item['isa'] == 'ast_comment':
			continue

		if item['isa'] == 'ast_kv':
			item_value = do_rvalue(item['value'], ctx=ctx)
			p = Initializer(
				do_id(item['key']),
				item_value,
				ti=item['ti'],
				nl=item['nl']
			)
			initializers.append(p)
			if item_value.is_bad():
				is_bad = True

	# Плохое поле отравляет весь литерал (см. do_value_array)
	if is_bad:
		return ValueBad(ti=x['ti'])

	v = value_record_create(t=None, initializers=initializers, ti=x['ti'])
	return v



def do_value_number(x, ctx):
	if '.' in x['str']:
		return do_value_rational(x, ctx=ctx)

	return do_value_integer(x, ctx=ctx)



def do_value_integer(x, ctx):
	base = 10
	s = x['str']
	num_string_len = len(s)
	if num_string_len > 2 and x['str'][0:2] == '0x':
		num_string_len -= 2
		base = 16

	num = int(s, base)
	if nbits_for_num(num) > 64:
		cmodule_use('use_bigint')

	v = value_integer_create(num, ti=x['ti'])
#	if base == 10:
#		v = value_integer_create(num, ti=x['ti'])
#	else:
#		v = value_word_create(num, x['ti'])

	v.nsigns = num_string_len

	if base == 16:
		v.addAttribute('hexadecimal', {})
		v.change_type(type_integer_spelled(hex_literal_width(s[2:], num), ti=x['ti']))

	return v


# Ширина hex-литерала - по его записи: каждая цифра после первой значащей
# дает 4 бита, а сама первая - столько, сколько ей нужно; ведущий ноль
# это тоже цифра.  0x7 - 3 бита, 0xF - 4, 0x0F - 8, 0x0 - 4.
# Без ведущих нулей это то же, что ширина по значению
def hex_literal_width(digits, num):
	if digits[0] == '0':
		return 4 * len(digits)
	return nbits_for_num(num)


def type_integer_spelled(width, ti=None):
	t = type_integer_create(width=width, ti=ti)
	t.spelled = True
	return t



def do_value_rational(x, ctx):
	return value_rational_create(x['str'], ti=x['ti'])


def do_value_sizeof_type(x, ctx):
	t = do_type(x['type'], ctx=ctx)
	if t.is_func():
		error("sizeof(<#type_function#>) are forbidden", x['type']['ti'])
	elif t.is_opaque():
		error("sizeof of an extern type: its size is unknown", x['type']['ti'])
	return ValueSizeofType(t, ti=x['ti'])


def do_value_sizeof_value(x, ctx):
	v = do_value(x['value'], ctx=ctx)
	if v.type.is_func():
		error("sizeof(<#value_function#>) are forbidden", v.ti)
	elif v.type.is_opaque():
		error("sizeof of an extern type: its size is unknown", v.ti)
	return ValueSizeofValue(v, ti=x['ti'])



def do_value_alignof_type(x, ctx):
	of = do_type(x['type'], ctx=ctx)
	if of.is_opaque():
		error("alignof of an extern type: its alignment is unknown", x['type']['ti'])
	return ValueAlignofType(of, ti=x['ti'])


def do_value_alignof_value(x, ctx):
	of = do_value(x['value'], ctx=ctx)
	return ValueAlignofValue(of, ti=x['ti'])


def do_value_offsetof(x, ctx):
	of = do_type(x['type'], ctx=ctx)
	field_id = do_id(x['field'])
	return ValueOffsetof(of, field_id, ti=x['ti'])



# AST operator -> HLIR operator, for the ones that become `ValueBin.op`,
# `ValueShl`/`ValueShr` or `StmtAssignOp.op`
hlir_op_of_ast = {
	AST_VALUE_OP_LOGIC_OR: HLIR_VALUE_OP_LOGIC_OR,
	AST_VALUE_OP_LOGIC_AND: HLIR_VALUE_OP_LOGIC_AND,
	AST_VALUE_OP_BITWISE_AND: HLIR_VALUE_OP_BITWISE_AND,
	AST_VALUE_OP_BITWISE_XOR: HLIR_VALUE_OP_BITWISE_XOR,
	AST_VALUE_OP_BITWISE_OR: HLIR_VALUE_OP_BITWISE_OR,
	AST_VALUE_OP_LT: HLIR_VALUE_OP_LT,
	AST_VALUE_OP_GT: HLIR_VALUE_OP_GT,
	AST_VALUE_OP_LE: HLIR_VALUE_OP_LE,
	AST_VALUE_OP_GE: HLIR_VALUE_OP_GE,
	AST_VALUE_OP_EQ: HLIR_VALUE_OP_EQ,
	AST_VALUE_OP_NE: HLIR_VALUE_OP_NE,
	AST_VALUE_OP_ADD: HLIR_VALUE_OP_ADD,
	AST_VALUE_OP_SUB: HLIR_VALUE_OP_SUB,
	AST_VALUE_OP_MUL: HLIR_VALUE_OP_MUL,
	AST_VALUE_OP_DIV: HLIR_VALUE_OP_DIV,
	AST_VALUE_OP_REM: HLIR_VALUE_OP_REM,
	AST_VALUE_OP_SHL: HLIR_VALUE_OP_SHL,
	AST_VALUE_OP_SHR: HLIR_VALUE_OP_SHR,
}

bin_ops = [
	AST_VALUE_OP_LOGIC_OR,
	AST_VALUE_OP_LOGIC_AND,
	AST_VALUE_OP_BITWISE_AND,
	AST_VALUE_OP_BITWISE_XOR,
	AST_VALUE_OP_BITWISE_OR,
	AST_VALUE_OP_LT,
	AST_VALUE_OP_GT,
	AST_VALUE_OP_LE,
	AST_VALUE_OP_GE,
	AST_VALUE_OP_EQ,
	AST_VALUE_OP_NE,
	AST_VALUE_OP_ADD,
	AST_VALUE_OP_SUB,
	AST_VALUE_OP_MUL,
	AST_VALUE_OP_DIV,
	AST_VALUE_OP_REM,
]


def do_value_immediate(x, allow_ptr_to_str=False, *, ctx):
	v = do_value(x, ctx=ctx)

	if v.is_bad():
		return v

	if not v.is_immediate():
		if allow_ptr_to_str:
			if v.type.is_pointer_to_str():
				return v
		error("expected immediate value2", x['ti'])
		return ValueBad(ti=x['ti'])

	return v


def do_value_immediate_string(x, ctx):
	v = do_value_immediate(x, ctx=ctx)

	if v.is_bad():
		return v

	if not v.type.is_string():
		error("expected string value", x['ti'])

	return v



def do_value_unsafe(x, ctx):
	global unsafe_mode
	prev_unsafe_mode = unsafe_mode
	unsafe_mode = True
	rv = do_rvalue(x['value'], ctx=ctx)
	unsafe_mode = prev_unsafe_mode
	return rv


def do_value_bad(x, ctx):
	return ValueBad(ti=x['ti'])


def do_value_undefined(x, ctx):
	#t = TypeBad(x['ti'])
	t = TypeUndefined(x['ti'])
	return ValueUndefined(t, x['ti'])


def do_rvalue(x, ctx):
	v = do_value(x, ctx=ctx)
	if not v.is_initialized:
		error("attempt to use an uninitialized value", x['ti'])
	return v


def do_value_subexpr(x, ctx):
	v = do_rvalue(x['value'], ctx=ctx)
	if v.is_bad():
		return ValueBad(ti=x['ti'])
	nv = ValueSubexpr(v, ti=x['ti'])
	nv.stage = v.stage
	nv.is_initialized = v.is_initialized
	Value.cp_immediate(nv, v)
	return nv




def do_value(x, ctx):
	assert(x['isa'] == 'ast_value')
	v = None

	k = x['kind']
	if k == AST_VALUE_ID: v = do_value_named(x, ctx=ctx)
	elif k == AST_VALUE_NUMBER: v = do_value_number(x, ctx=ctx)
	elif k == AST_VALUE_STRING: v = do_value_string(x, ctx=ctx)
	elif k == AST_VALUE_RECORD: v = do_value_record(x, ctx=ctx)
	elif k == AST_VALUE_ARRAY: v = do_value_array(x, ctx=ctx)
	elif k == AST_VALUE_OP_CONS: v = do_value_cons(x, ctx=ctx)
	elif k == AST_VALUE_OP_CALL: v = do_value_call(x, ctx=ctx)
	elif k in bin_ops: v = do_value_bin(x, ctx=ctx)
	elif k == AST_VALUE_OP_REF: v = do_value_ref(x, ctx=ctx)
	elif k == AST_VALUE_OP_LOGIC_NOT: v = do_value_not(x, ctx=ctx)
	elif k == AST_VALUE_OP_BITWISE_NOT: v = do_value_bitwise_not(x, ctx=ctx)
	elif k == AST_VALUE_OP_DEREF: v = do_value_deref(x, ctx=ctx)
	elif k == AST_VALUE_OP_INDEX: v = do_value_index(x, ctx=ctx)
	elif k == AST_VALUE_OP_SLICE: v = do_value_slice(x, ctx=ctx)
	elif k == AST_VALUE_OP_ACCESS: v = do_value_access(x, ctx=ctx)
	elif k == AST_VALUE_OP_NEG: v = do_value_neg(x, ctx=ctx)
	elif k == AST_VALUE_OP_POS: v = do_value_pos(x, ctx=ctx)
	elif k == AST_VALUE_OP_SHL: v = do_value_shift(x, ctx=ctx)
	elif k == AST_VALUE_OP_SHR: v = do_value_shift(x, ctx=ctx)
	elif k == AST_VALUE_OP_NEW: v = do_value_new(x, ctx=ctx)  # just experimental
	elif k == AST_VALUE_OP_UNSAFE: v = do_value_unsafe(x, ctx=ctx)
	elif k == AST_VALUE_OP_SUBEXPR: v = do_value_subexpr(x, ctx=ctx)
	elif k == AST_VALUE_OP_SIZEOF_TYPE: v = do_value_sizeof_type(x, ctx=ctx)
	elif k == AST_VALUE_OP_SIZEOF_VALUE: v = do_value_sizeof_value(x, ctx=ctx)
	elif k == AST_VALUE_OP_ALIGNOF_TYPE: v = do_value_alignof_type(x, ctx=ctx)
	elif k == AST_VALUE_OP_ALIGNOF_VALUE: v = do_value_alignof_value(x, ctx=ctx)
	elif k == AST_VALUE_OP_OFFSETOF: v = do_value_offsetof(x, ctx=ctx)
	elif k == AST_VALUE_OP_LENGTHOF_VALUE: v = do_value_lengthof_value(x, ctx=ctx)
	elif k == AST_VALUE_OP_LENGTHOF_TYPE: v = do_value_lengthof_type(x, ctx=ctx)
	elif k == AST_VALUE_OP_VA_ARG: v = do_value_va_arg(x, ctx=ctx)
	elif k == AST_VALUE_OP_VA_START: v = do_value_va_start(x, ctx=ctx)
	elif k == AST_VALUE_OP_VA_END: v = do_value_va_end(x, ctx=ctx)
	elif k == AST_VALUE_OP_VA_COPY: v = do_value_va_copy(x, ctx=ctx)
	elif k == AST_VALUE_OP_DEFINED_TYPE: v = do_value_defined_type(x, ctx=ctx)
	elif k == AST_VALUE_OP_DEFINED_VALUE: v = do_value_defined_value(x, ctx=ctx)
	elif k == AST_VALUE_UNDEFINED: v = do_value_undefined(x, ctx=ctx)
	elif k == AST_VALUE_BAD: v = do_value_bad(x, ctx=ctx)

	if v == None:
		error("unknown value kind '%s'" % k, x['ti'])
		return ValueBad(ti=x['ti'])

	assert(v != None)
	v.ti = x['ti']
	return v.add_atts(x['annos'])


#
# Do Statement
#


def do_stmt_let(x, ast_annos):
	global cfunc
	if id_already_used(x['id']['str'], shallow=True):
		error("redefinition of '%s'" % x['id']['str'], x['id']['ti'])

	df = def_const_common(x, ast_annos)

	if df.is_stmt_bad():
		return df

	#if df.init_value.is_undefined():
	#	error("undefined constant initializer value", x['ti'])

	df.value.storage_class = HLIR_VALUE_STORAGE_CLASS_LOCAL

	ast_annos_to_attributes(df.value, ast_annos, ('cbyvalue',))

	return df


def do_stmt_const(x, ast_annos):
	return do_stmt_let(x, ast_annos=ast_annos)


def do_stmt_var(x, ast_annos):
	#info("do_stmt_var", x['ti'])
	global cfunc

	if id_already_used(x['id']['str'], shallow=True):
		error("redefinition of '%s'" % x['id']['str'], x['id']['ti'])

	# Секция - свойство символа в объектном файле, у локальной переменной
	# его нет (clang: "'section' attribute only applies to functions,
	# global variables...")
	ast_annos_not_allowed(ast_annos, ('section', 'weak'), 'local variable')

	df = def_var_common(x, ast_annos=ast_annos)

	if df.is_stmt_bad():
		return df

	df.value.storage_class = HLIR_VALUE_STORAGE_CLASS_LOCAL

	ast_annos_to_attributes(df, ast_annos, ('static',))

	return df



def do_stmt_if(x):
	cond = do_rvalue_bool(x['cond'], ctx=None)
	if cond.is_bad():
		return StmtBad(x['ti'])

	_then = do_stmt(x['then'])

	if _then.is_stmt_bad():
		return StmtBad(x['ti'])

	_else = None
	if x['else'] != None:
		_else = do_stmt(x['else'])
		if _else.is_stmt_bad():
			return StmtBad(x['ti'])

	return StmtIf(cond, _then, _else, ti=x['ti'])



def do_stmt_while(x):
	cond = do_rvalue_bool(x['cond'], ctx=None)
	if cond.is_bad():
		return StmtBad(x['ti'])

	global loop_depth
	loop_depth += 1
	block = do_stmt(x['stmt'])
	loop_depth -= 1

	if block.is_stmt_bad():
		return StmtBad(x['ti'])

	return StmtWhile(cond, block, ti=x['ti'])



def do_stmt_return(x):
	global cfunc

	func_ret_type = cfunc.type.to

	# (!) in return statement retval can be None (!)
	retval = None
	if x['value'] != None:
		rv = do_rvalue(x['value'], ctx=None)
		retval = transmission(func_ret_type, rv, rv.ti)
	elif not func_ret_type.is_unit():
		error("expected return value", x['ti'])

	return StmtReturn(retval, ti=x['ti'])


def do_stmt_type(x):
	global csymtab

	if x['is_decl']:
		error("type declaration is allowed only at the top level, with @extern", x['ti'])
		return StmtBad(x['ti'])

	nt = Type(x['ti'])
	definition = new_def_type(x, nt)
	nt.id = definition.id
	df = def_type_common(x, nt)
	if df == None or df.is_stmt_bad():
		# плохой тип тоже регистрируем, иначе `var a: L` ниже - еще
		# одна ошибка "undefined type"
		if nt.is_bad():
			csymtab.type_add(x['id']['str'], nt, is_public=False)
		return StmtBad(x['ti'])
	df.id.llvm = cfunc.id.str + '.' + df.id.str
	csymtab.type_add(df.id.str, nt, is_public=False)

	cfunc.typedefs.append(df)
	return df


def do_stmt_func(x):
	global csymtab
	symtab_before = csymtab
	csymtab = cmodule.symtab
	df = def_func2(x, ast_annos=[])
	csymtab = symtab_before
	cfunc.funcs.append(df)
	return df


def do_stmt_again(x):
	if loop_depth == 0:
		error("`again` outside of a loop", x['ti'])
		return StmtBad(x['ti'])
	return StmtAgain(x['ti'])


def do_stmt_break(x):
	if loop_depth == 0:
		error("`break` outside of a loop", x['ti'])
		return StmtBad(x['ti'])
	return StmtBreak(x['ti'])


def do_stmt_assign(x):
	l = do_value(x['left'], ctx=None)
	r = do_rvalue(x['right'], ctx=None)

	if l.is_bad() or r.is_bad():
		return StmtBad(x['ti'])

	if not l.isLvalue():
		error("expected lvalue", l.ti)
		return StmtBad(x['ti'])

	if l.is_immutable():
		error("expected mutable value", l.ti)
		return StmtBad(x['ti'])

	if l.is_var():
		l.is_initialized = True
	elif l.is_index() or l.is_access_record() or l.is_slice():
		# FIXIT: Пока считаем что если мы присвоили что то элементу массива или записи
		# значит их (массив/запись) можно считать инициализированными, но это конечно полуправда
		value_lvalue_root(l).is_initialized = True

	r = transmission(l.type, r, x['ti'])
	return StmtAssign(l, r, ti=x['ti'])



# `x op= y` is checked as `x = x op y`, with the diagnostics of both: the
# left side has to be assignable, and the operator has to take both sides.
# The `x op y` stays in the statement, and its left operand is the lvalue
# itself - backends read the place they write through it, once
def do_stmt_assign_op(x):
	op = hlir_op_of_ast[x['op']]
	l = do_value(x['left'], ctx=None)
	r = do_rvalue(x['right'], ctx=None)

	if l.is_bad() or r.is_bad():
		return StmtBad(x['ti'])

	if not l.isLvalue():
		error("expected lvalue", l.ti)
		return StmtBad(x['ti'])

	if l.is_immutable():
		error("expected mutable value", l.ti)
		return StmtBad(x['ti'])

	if not l.is_initialized:
		error("attempt to use an uninitialized value", l.ti)
		return StmtBad(x['ti'])

	# `+` on arrays is a compile-time concat: nothing to accumulate in place
	if l.type.is_array():
		error("unsuitable value type '%s' for '%s' operation" % (l.type.to_str(), op), l.ti)
		return StmtBad(x['ti'])

	if op in [HLIR_VALUE_OP_SHL, HLIR_VALUE_OP_SHR]:
		v = do_value_shift_op(op, l, r, x['ti'])
	else:
		v = do_value_bin_op(op, l, r, x['ti'], ctx=None)

	if v.is_bad():
		return StmtBad(x['ti'])

	# the operator has to leave the left side as it is: no construction
	# around it, and a result of its own type
	if v.left is not l or not Type.eq(v.type, l.type, []):
		error("cannot assign '%s' to '%s'" % (v.type.to_str(), l.type.to_str()), x['ti'])
		return StmtBad(x['ti'])

	return StmtAssignOp(op, l, v.right, v, ti=x['ti'])




def do_stmt_value(x):
	v = do_rvalue(x['value'], ctx=None)

	if v.is_bad():
		return StmtBad(x['ti'])

	if not v.type.is_unit():
		if not v.type.hasAttribute('unused'):
			#warning("unused result of %s expression" % x['value']['kind'], v.ti)
			pass

	return StmtValueExpression(v, ti=x['ti'])



def do_stmt_comment(x):
	if x['kind'] == 'comment-line':
		return do_stmt_comment_line(x)
	elif x['kind'] == 'comment-block':
		return do_stmt_comment_block(x)
	return None


def do_stmt_comment_line(x):
	lines = []
	for xl in x['lines']:
		lines.append(xl)
	return StmtCommentLine(lines, ti=x['ti'], nl=x['nl'])


def do_stmt_comment_block(x):
	return StmtCommentBlock(x['text'], ti=x['ti'], nl=x['nl'])



def do_stmt_asm(x):
	# asm реализован как вызов функции:
	# __asm(
	#	"add %0, %1, %2",       // asm text
	#	[["=r", sum]],          // outputs
	#	[["r", a], ["r", b]],   // inputs
	#	["cc"]                  // clobbers
	# )
	#
	xargs = x['args']
	ti = x['ti']

	asm_text = do_rvalue(xargs[0]['value'], ctx=None)

	outputs = []
	inputs = []
	clobbers = []

	if len(xargs) > 1:
		for c in xargs[1]['value']['items']:
			items = c['value']['items']
			spec = do_rvalue(items[0]['value'], ctx=None)
			val = do_value(items[1]['value'], ctx=None)
			value_lvalue_root(val).is_initialized = True
			pair = (spec, val)
			outputs.append(pair)

	if len(xargs) > 2:
		for c in xargs[2]['value']['items']:
			items = c['value']['items']
			spec = do_rvalue(items[0]['value'], ctx=None)
			val = do_rvalue(items[1]['value'], ctx=None)
			pair = (spec, val)
			inputs.append(pair)

	if len(xargs) > 3:
		for c in xargs[3]['value']['items']:
			spec = do_rvalue(c['value'], ctx=None)
			clobbers.append(spec)

	return StmtAsm(asm_text, outputs, inputs, clobbers, ti)



def do_stmt(x):
	s = None

	ast_annos = x['annos'].copy()

	k = x['kind']
	if k == 'value': s = do_stmt_value(x)
	elif k == 'assign': s = do_stmt_assign(x)
	elif k == 'assign_op': s = do_stmt_assign_op(x)
	elif k == 'let': s = do_stmt_let(x, ast_annos=ast_annos)
	elif k == 'var': s = do_stmt_var(x, ast_annos=ast_annos)
	elif k == 'block': s = do_stmt_block(x)
	elif k == 'if': s = do_stmt_if(x)
	elif k == 'while': s = do_stmt_while(x)
	elif k == 'return': s = do_stmt_return(x)
	elif k == 'comment-line': s = do_stmt_comment_line(x)
	elif k == 'comment-block': s = do_stmt_comment_block(x)
	elif k == 'again': s = do_stmt_again(x)
	elif k == 'break': s = do_stmt_break(x)
	elif k == 'type': s = do_stmt_type(x)
	elif k == 'func': s = do_stmt_func(x)
	elif k == 'const': s = do_stmt_const(x, ast_annos=ast_annos)
	elif k == 'asm': s = do_stmt_asm(x)
	# a kind the parser makes and nobody handles here would otherwise
	# vanish from the program without a word
	else: assert False, "unhandled statement kind '%s'" % k

	reject_unknown_annos(ast_annos)

	assert(s != None)
	s.nl = x['nl']
	if isinstance(s, StmtDef):
		s.annotations = x['annos']

	if 'comment' in x and x['comment'] != None:
		s.comment = do_stmt_comment(x['comment'])


	#for a in x['annos']:
	#	if x['kind'] == 'static':

	return s



def do_stmt_block(x):
	global csymtab

	csymtab = Symtab(parent=csymtab)

	block = StmtBlock([], ti=x['ti'])

	stmts = []
	for stmt in x['stmts']:
		s = do_stmt(stmt)
		if not s.is_stmt_bad():
			block.stmts.append(s)

	for c in x.get('end_comments', []):
		block.end_comments.append(do_stmt_comment(c))

	csymtab = csymtab.parent_get()

	return block



def do_id(x):
	return Id(x['str'], ti=x['ti'])



def def_type1(x, read_deprecated=True):
	# Имя встроенного типа (Bool, Size, Int32, ...) занято: LLVM-бэкенд
	# выдает глобальные типы под их собственным именем, и `%Size` столкнулся
	# бы с прелюдией. Word/Int/Nat (модуль builtin) переопределять можно:
	# libc/ctypes* делает их C-алиасами.
	id_str = x['id']['str']
	if builtinSymtab.type_get(id_str) != None:
		error("redefinition of builtin type `%s`" % id_str, x['id']['ti'])

	is_public = get_access_level(x) == HLIR_ACCESS_LEVEL_PUBLIC
	t = Type(x['ti'])  # Incomplete type (!)
	definition = new_def_type(x, t)
	csymtab.type_add(x['id']['str'], t, is_public=is_public)

	# deprecated - свойство имени, а не типа: держим его на определении,
	# чтобы алиасы (type New = Old) его не наследовали
	if read_deprecated:
		deprecated_ast_annos_to_attribute(definition, x['annos'])
	t.id = definition.id
	return definition


def def_type_common(x, nt):
	global cmodule
	global cdef

	ctx = None

	if x['type'] == None:
		return StmtBad(x['ti'])  # the parser has already reported it

	# StmtDefType уже создан при декларации типа (def_type1)
	definition = nt.definition
	id = definition.id

	prev_cdef = cdef
	cdef = definition

	ty = do_type(x['type'], ctx=ctx)

	# an alias of a type still resolving is the cycle itself:
	#   type A = B
	#   type B = A   ->   'A' depends on itself: A -> B -> A
	if ty.is_incompleted():
		error_incompleted_type(ty, x['type']['ti'])
		ty = TypeBad(x['ti'])

	is_open_record = False
	if ty.is_record():
		# 'default' -> 'private' &
		# 'default' -> 'public' for @public record
		for f in ty.fields:
			if f.access_level == HLIR_ACCESS_LEVEL_PUBLIC:
				is_open_record = True
			elif f.access_level == HLIR_ACCESS_LEVEL_UNDEFINED:
				if ty.hasAttribute("public"): #or is_local_context():
					f.access_level = HLIR_ACCESS_LEVEL_PUBLIC
					is_open_record = True
				else:
					f.access_level = HLIR_ACCESS_LEVEL_PRIVATE

	# правая часть плохая - имя становится плохим типом, а не остается
	# недоопределенным: иначе каждое его использование - еще одна ошибка,
	# а из другого модуля - падение (BUG#130)
	#	type A = Zzz   // error: undefined type
	#	var a: A       // молча, как с ValueBad
	# definition сохраняем: по нему проверяется доступ (a.T приватный?)
	if ty.is_bad():
		nt.update(TypeBad(x['ti']))
		nt.definition = definition
		nt.module = cmodule
		cdef = prev_cdef
		return StmtBad(x['ti'])

	if definition.access_level == HLIR_ACCESS_LEVEL_PUBLIC:
		pi = check_public_interface(ty, x['type']['ti'])
		if pi != None:
			error_private_in_public("type", definition.id.str, pi)

	definition.original_type = ty

	# поскольку этот тип здесь связывается с идентификатором
	# он уже не анонимный
	if ty in cmodule.anon_recs:
		cmodule.anon_recs.remove(ty)
	if ty in cmodule.anon_vars:
		cmodule.anon_vars.remove(ty)
	ty.c_anon_id = None

	# Замещаем внутренности undefined типа на тип справа
	# расширяем атрибуты
	nt.update(ty)


	nt.definition = definition
	nt.module = cmodule
	nt.is_open_record = is_open_record
	nt.is_open_access = is_open_record or hasattr(ty, 'id')

	if nt.is_record() and nt.layout == TYPE_RECORD_LAYOUT_UNKNOWN:
		nt.layout = TYPE_RECORD_LAYOUT_EXACT

	# Проверяем если наши прямые зависимости не зависят от нас напрямую
	# Это ошибочная ситуация, так как сложные типы не могут взаимно напрямую включать друг друга
	xdeps = nt.get_dir_deps([])

	if nt in xdeps:
		error("rec dep!", x['type']['ti'])

	for dep in xdeps:
		if dep.is_incompleted():
			error("is_incompleted", dep.ti)

	assert(nt.definition != None)

	cdef = prev_cdef

	return definition




def def_type_global(x, ast_annos):
	# глобальный тип уже был задекларирован при первом проходе,
	# теперь доопределяем его
	nt = csymtab.type_get(x['id']['str'])
	if not nt.is_incompleted():
		error("type redefinition", x['ti'])
		return StmtBad(x['ti'])
	if x['is_decl']:
		return def_type_extern(x, nt, ast_annos)
	df = def_type_common(x, nt)
	return df


# Значение @extern типа завести нельзя: размер его неизвестен
def error_extern_type_value(t, ti):
	error("value of extern type '%s', use a pointer" % t.to_str(), ti)


# `@extern type T` - тип определен снаружи: известно только имя.
# Сам @extern (выходное имя) разбирает def_add_annotation_extern
def def_type_extern(x, nt, ast_annos):
	if not any(a['kind'] == 'extern' for a in ast_annos):
		error("type declaration without @extern, expected '='", x['ti'])
		return StmtBad(x['ti'])

	# имя уходит в C как есть: только typedef, не `struct tag`
	for a in ast_annos:
		if a['kind'] != 'extern' or a['args'] == []:
			continue
		v = a['args'][0]['value']
		if v['kind'] == AST_VALUE_STRING and not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', v['str']):
			error("@extern on a type takes a typedef name, like \"FILE\"", v['ti'])

	definition = nt.definition
	nt.update(TypeOpaque(x['ti']))
	nt.origin = nt
	nt.definition = definition
	nt.module = cmodule
	definition.original_type = nt
	return definition


# Returns (type, init value, the type as written or None if inferred).
# The written one is kept apart: a holed type is replaced by the
# initializer's, `var a: []Int32 = [1, 2]` -> [2]Int32
def process_field_common(x, allow_cons_default=False, *, ctx):
	global csymtab

	var_type = None
	if x['type'] != None:
		var_type = do_type(x['type'], ctx=ctx)
	written_type = var_type

	init_value = do_rvalue(x['init_value'], ctx=ctx)
	if var_type != None:
		init_value = value_cons_implicit(var_type, init_value)
		if var_type.is_holed():
			var_type = init_value.type

	else: # var_type == None:
		if init_value.is_undefined():
			# ERROR: type & value are undefined!
			nv = ValueBad(ti=x['ti'])
			csymtab.value_add(x['id']['str'], nv, is_public=get_access_level(x) == HLIR_ACCESS_LEVEL_PUBLIC)
			return nv.type, nv, None

		if allow_cons_default:
			init_value = value_cons_default(init_value)
		var_type = Type.copy(init_value.type)

	if not Type.eq(var_type, init_value.type):
		error("type mismatch %s & %s" % (var_type.to_str(), init_value.type.to_str()), x['ti'])

	return var_type, init_value, written_type


# `m.x` names something m has but does not export: either m's own private
# definition, or one m took in with a plain (not `public`) include
def error_not_exported(kind, module, ns, name, x, ti):
	definition = getattr(x, 'definition', None)
	if definition == None or getattr(definition, 'module', None) in [None, module]:
		error("access to private %s `%s.%s`" % (kind, ns, name), ti)
	else:
		error("%s `%s.%s` is not exported: `%s` includes it without `public`" % (kind, ns, name, ns), ti)


# Ошибка ставится на упоминание private типа (поле/параметр-виновник),
# а текст называет публичное определение, которое его раскрывает.
def error_private_in_public(kind, name, pi):
	pt, ti = pi
	error("public %s `%s` exposes private type `%s`" % (kind, name, pt.to_str()), ti)


# Ищет private тип в интерфейсе типа t (тип public сущности).
# Возвращает (первый найденный private тип, позиция его упоминания)
# или None.
# На именованном типе спуск останавливается: его собственное
# определение проверяется отдельно, при его объявлении
# (это же защищает от зацикливания на рекурсивных типах).
# Private поля записи в интерфейс не входят.
#
# Позиция: именованный тип - общий объект из таблицы символов, и его
# ti - позиция определения, а не упоминания. Поэтому позицию берем
# у ближайшего поля/параметра, а выше них - ti из AST, который
# передает вызывающий (ti).
def check_public_interface(t, ti):
	if t.definition != None:
		if t.definition.access_level == HLIR_ACCESS_LEVEL_PRIVATE:
			return (t, ti)
		return None

	if t.is_pointer():
		return check_public_interface(t.to, ti)

	if t.is_array():
		return check_public_interface(t.of, ti)

	if t.is_record():
		for f in t.fields:
			if f.access_level != HLIR_ACCESS_LEVEL_PRIVATE:
				pi = check_public_interface(f.type, f.ti)
				if pi != None:
					return pi
		return None

	if t.is_func():
		for p in t.params:
			pi = check_public_interface(p.type, p.ti)
			if pi != None:
				return pi
		return check_public_interface(t.to, ti)

	if t.is_variant():
		for v in t.variants:
			pi = check_public_interface(v, ti)
			if pi != None:
				return pi
		return None

	return None


# common method for global & local consts
def def_const_common(x, ast_annos, is_global=False):
	global cmodule
	global cdef
	global csymtab

	ctx = None

	# Размещение делает глобальную константу символом модуля (см.
	# StmtDefConst.needs_symbol); у локальной символа нет, как и у
	# локальной var с @section
	if not is_global:
		ast_annos_not_allowed(ast_annos, ('alignment', 'section'), 'local constant')

	# Значение константы известно на месте использования и подставляется
	# там, так что определение из другого модуля до этих мест не дойдет:
	#   @weak const level: Int32 = 1   // level - всегда 1
	# Переопределяемое значение - это `@weak var`
	ast_annos_not_allowed(ast_annos, ('weak',), 'constant, its value is known at the use site; use a var')

	id = do_id(x['id'])
	definition = StmtDefConst(id, const_value=None, init_value=None, ti=x['ti'])
	definition.module = cmodule
	definition.access_level = get_access_level(x)
	definition.nl = x['nl']

	prev_cdef = cdef
	cdef = definition

	const_type, init_value, definition.written_type = process_field_common(x, ctx=ctx)
	if init_value.is_bad():
		# осознанно пропускаем ошибку, чтобы не плодить кучу ошибок дальше; это ок
		pass

	if const_type.is_opaque():
		error_extern_type_value(const_type, x['ti'])
	elif const_type.is_forbidden_const():
		error("unsuitable type", x['ti'])

	if definition.access_level == HLIR_ACCESS_LEVEL_PUBLIC:
		# generic public const разрешена: в .h она уходит макросом со значением
		#   public const msInSecond = 1000  ->  #define M_MS_IN_SECOND 1000
		#if const_type.is_generic():
		#	error("public constant must have a non-generic type", x['ti'])
		pi = check_public_interface(const_type, x['type']['ti'] if x['type'] != None else x['ti'])
		if pi != None:
			error_private_in_public("constant", id.str, pi)

	const_value = ValueConst(const_type, id, init_value=init_value, ti=id.ti)
	const_value.is_initialized = True  #not init_value.is_undefined()
	const_value.stage = init_value.stage
	csymtab.value_add(id.str, const_value, is_public=get_access_level(x) == HLIR_ACCESS_LEVEL_PUBLIC)

	if init_value.is_immediate():
		Value.cp_immediate(const_value, init_value)

	#definition = StmtDefConst(id, const_value, init_value, x['ti'])
	definition.value = const_value
	definition.init_value = init_value
	const_value.definition = definition

	if is_global:
		# пока cdef - сама константа: N из @alignment(N) может быть
		# другой константой, и она становится зависимостью (как у var)
		def_set_placement(definition, ast_annos)

	cdef = prev_cdef
	return definition


def def_var_common(x, ast_annos):
	global csymtab, cdef

	id = do_id(x['id'])

	definition = StmtDefVar(id, var_value=None, init_value=None, ti=x['ti'])
	definition.module = cmodule
	definition.access_level = get_access_level(x)
	definition.nl = x['nl']

	prev_cdef = cdef
	cdef = definition

	var_type, init_value, definition.written_type = process_field_common(x, allow_cons_default=True, ctx=None)

	if init_value.is_bad():
		# осознанно пропускаем ошибку, чтобы не плодить кучу ошибок дальше; это ок
		pass

	if definition.access_level == HLIR_ACCESS_LEVEL_PUBLIC:
		if settings['public_vars_forbidden']:
			error("public variables are forbidden", x['ti'])
		else:
			pi = check_public_interface(var_type, x['type']['ti'] if x['type'] != None else x['ti'])
			if pi != None:
				error_private_in_public("variable", id.str, pi)

	if var_type.is_opaque():
		error_extern_type_value(var_type, x['ti'])
	elif var_type.is_forbidden_var():
		error("unsuitable type", x['ti'])

	# аннотации навешиваются уже после def_var_common, поэтому смотрим в AST;
	# extern бывает только у глобала, у него размер массива приходит извне
	# mass
	is_extern = any(a['kind'] == 'extern' for a in x['annos'])
	if is_extern:
		if not init_value.is_undefined():
			error("initializer in extern variable definition", init_value.ti)
	else:
		if var_type.is_unsized_array() and init_value.is_undefined():
			error("variable of unsized array type requires an initializer", x['ti'])

	if init_value.is_undefined():
		init_value = var_type.get_default_value()

	var_value = ValueVar(var_type, id, init_value=init_value, ti=id.ti)
	var_value.is_initialized = not init_value.is_undefined()
	var_value.stage = HLIR_VALUE_STAGE_RUNTIME
	csymtab.value_add(id.str, var_value, is_public=get_access_level(x) == HLIR_ACCESS_LEVEL_PUBLIC)

	definition.value = var_value
	definition.init_value = init_value
	var_value.definition = definition

	# Аргументы аннотаций разбираются, пока cdef - сама переменная: ссылка
	# на глобальную константу становится ее зависимостью (а у глобальной
	# var prev_cdef == None):
	#   const align = 16
	#   @alignment(align) var buf: [64]Word8
	def_set_placement(definition, ast_annos)

	cdef = prev_cdef

	ast_annos_to_attributes(definition, ast_annos, ('nonstatic', 'weak'))

	#nonstatic_anno = pop_anno(ast_annos, 'nonstatic')
	#if nonstatic_anno != None:
	#	definition.addAttribute('nonstatic')

	return definition



# TODO: centity -> instead cmodule/cfunc;
# rm Value#module -> tree instead

def def_const_global(x, ast_annos):
	global cmodule

	if id_already_used(x['id']['str']):
		error("redefinition of '%s'" % x['id']['str'], x['id']['ti'])

	df = def_const_common(x, ast_annos, is_global=True)
	if df.is_stmt_bad():
		return df

	df.value.storage_class = HLIR_VALUE_STORAGE_CLASS_GLOBAL

	iv = df.init_value
	if not iv.is_undefined():
		if iv.is_runtime():
			error("expected immediate value", iv.ti)

	# у символа должен быть тип, а generic-константа его обретает только
	# на месте использования:
	#   @section(".rodata") const k = 4         // Int32? Nat8?
	#   @section(".rodata") const k: Int32 = 4
	if df.value.type.is_generic():
		for a in x.get('annos') or []:
			if a['kind'] in CONST_SYMBOL_ANNOTATIONS:
				error("@%s needs a constant of a concrete type, like `const k: Int32 = 4`" % a['kind'], a['ti'])
				break

	ast_annos_to_attributes(df.value, ast_annos, ('cbyvalue',))
	deprecated_ast_annos_to_attribute(df.value, ast_annos)

	return df



def def_var_global(x, ast_annos):
	global cmodule

	if id_already_used(x['id']['str']):
		error("redefinition of '%s'" % x['id']['str'], x['id']['ti'])

	df = def_var_common(x, ast_annos)
	if df.is_stmt_bad():
		return df

	df.value.storage_class = HLIR_VALUE_STORAGE_CLASS_GLOBAL
	df.value.is_initialized = True
	deprecated_ast_annos_to_attribute(df.value, ast_annos)
	return df



def create_params(fn):
	global csymtab

	params = fn.type.params
	fn.param_values = []

	i = 0
	while i < len(params):
		param = params[i]
		param_value = ValueConst(param.type, param.id, init_value=ValueUndefined(param.type), ti=param.ti)
		param_value.storage_class = HLIR_VALUE_STORAGE_CLASS_PARAM
		param_value.stage = HLIR_VALUE_STAGE_RUNTIME
		param_value.usecnt = 0  # см. check_unused_params
		csymtab.value_add(param.id.str, param_value, is_public=False)
		fn.param_values.append(param_value)
		i += 1





def def_func1(x, read_deprecated=True):
	is_public = get_access_level(x) == HLIR_ACCESS_LEVEL_PUBLIC

	if id_already_used(x['id']['str'], shallow=True):
		exist = csymtab.value_get(x['id']['str'])
		error("redefinition of '%s'" % x['id']['str'], x['id']['ti'])
		info("previous definition was here", exist.ti)

	# Create function value with incomplete type
	t = Type(x['ti'])  # Incomplete type (!)
	v = ValueFunc(t, do_id(x['id']), x['ti'])

	definition = StmtDefFunc(v.id, v, None, x['ti'])
	definition.id = v.id
	definition.module = cmodule
	definition.access_level = get_access_level(x)
	definition.nl = x['nl']
	v.definition = definition

	csymtab.value_add(x['id']['str'], v, is_public=is_public)
	v.storage_class = HLIR_VALUE_STORAGE_CLASS_GLOBAL

	if read_deprecated:
		deprecated_ast_annos_to_attribute(v, x['annos'])

	return definition


def def_func2(x, ast_annos):
	global cmodule, cdef, cfunc, csymtab, loop_depth

	if is_local_context():
		# this is a nested function
		def_func1(x)

	# значение функции уже существует, (возможно - undefined)
	# тк мы ранее сделали проход
	fn = csymtab.value_get(x['id']['str'])

	prev_cdef = cdef
	df = fn.definition
	cdef = df

	# a global function has its header built already (define_decl);
	# a nested one is built here
	if fn.type.is_incompleted():
		build_func_type(x, fn)
		if fn.type.is_incompleted():
			cdef = prev_cdef
			return StmtBad(x['ti'])

	if cdef.access_level == HLIR_ACCESS_LEVEL_PUBLIC:
		# позиция для возвращаемого типа (параметры несут свою)
		xt = x['type']
		pi = check_public_interface(fn.type, xt['to']['ti'] if xt['kind'] == 'func' else xt['ti'])
		if pi != None:
			error_private_in_public("func", df.id.str, pi)

	allowed_annos = (
		# @runtime: функция не считается чистой, и ее вызов никогда не
		# сворачивается на этапе компиляции (см. func_is_pure, ct_call)
		'noinline', 'inlinehint', 'inline', 'nonstatic', 'runtime', 'weak'
	)
	ast_annos_to_attributes(df, ast_annos, allowed_annos)	

	def_set_placement(df, ast_annos)


	if fn.type.is_bad():
		cdef = prev_cdef
		return df

	if fn.id.str == 'main':
		#fn.id.prefix = None
		cdef.addAttribute('nonstatic')
		#fn.id.addAttribute('nodecorate')
		fn.id.addAttribute('entrypoint')

	if x['stmt'] == None:
		cdef = prev_cdef
		return df

	# чистота решается после разбора тела (см. func_is_pure); пока тело
	# разбирается, функция нечистая - и рекурсивный вызов делает её такой же
	fn.is_pure = False

	csymtab = Symtab(parent=csymtab)  # create params csymtab

	prev_cfunc = cfunc
	cfunc = fn

	# a loop around a nested function's definition is not around its body
	prev_loop_depth = loop_depth
	loop_depth = 0

	create_params(fn)

	# for C backend, for #include <stdarg.h>
	if fn.type.extra_args:
		cmodule_use('use_va_arg')

	stmt = None

	if x['stmt'] != None:
		stmt = do_stmt_block(x['stmt'])
		check_block(stmt)
		check_unused_params(fn)

		# check if return present
		# Если функция возвращает значение, но последний оператор
		# не return - предупреждаем и дописываем возврат значения по
		# умолчанию: иначе каждый бэкенд затыкает эту дыру по-своему.
		# Проверка синтаксическая, не по потоку управления, так что
		# функция, возвращающая на всех путях, тоже получит и warning,
		# и недостижимый return (QUESTION#1)
		if not fn.type.to.is_unit():
			stmts = stmt.stmts
			if len(stmts) == 0 or not stmts[-1].is_stmt_return():
				warning("expected return operator at end", stmt.ti)
				retval = create_default_value(fn.type.to, ti=stmt.ti)
				stmts.append(StmtReturn(retval, ti=stmt.ti))

	df.stmt = stmt
	# тело слабой функции может заменить определение из другого модуля,
	# так что ее вызов нельзя сворачивать по этому телу:
	#   @weak func level () -> Int32 { return 1 }   // level() != 1, если есть сильная
	fn.is_pure = func_is_pure(fn, stmt) and not (df.hasAttribute('runtime') or df.hasAttribute('weak'))
	if fn.is_pure:
		fn.pure_retval = func_pure_retval(stmt)

	csymtab = csymtab.parent_get()  # remove params symtab

	cfunc = prev_cfunc
	loop_depth = prev_loop_depth
	cdef = prev_cdef

#	if fn.is_pure:
#		info("pure function", x['ti'])

	return df



def build_func_type(x, fn):
	xt = x['type']
	if xt['kind'] == 'func':
		ft = do_type_func(xt, anno=[], ctx=None)
	else:
		# experimental: `func name: FuncType { ... }` — signature borrowed
		# from a named function type instead of spelled out inline
		ft = do_type(xt, ctx=None)
		if not ft.is_bad() and not ft.is_func():
			error("expected a function type", xt['ti'])
			ft = TypeBad(xt['ti'])
	# a bad parameter or result is reported already; the function is then
	# bad as a whole, and its calls and body stay quiet
	if ft.is_func():
		if ft.to.is_bad() or any(p.type.is_bad() for p in ft.params):
			ft = TypeBad(xt['ti'])
	fn.change_type(ft)



# Чистая функция - та, вызов которой с одними и теми же аргументами можно
# вычислить на этапе компиляции: её тип чист (Type#is_pure_func), а тело -
# ровно один `return <выражение>`, и само выражение чисто (Value#is_pure_expr).
# Функция без тела (внешняя) чистой не бывает: что она делает - неизвестно
def func_is_pure(fn, body):
	if body == None or not fn.type.is_func():
		return False
	if not fn.type.is_pure_func():
		return False
	retval = func_pure_retval(body)
	if retval == None:
		return False
	return retval.is_pure_expr()


# Выражение под единственным `return` тела, либо None
def func_pure_retval(body):
	stmts = [s for s in body.stmts if not s.is_stmt_comment()]
	if len(stmts) != 1 or not stmts[0].is_stmt_return():
		return None
	return stmts[0].value



# Параметр, к которому тело ни разу не обратилось - warning.
# Намеренно неиспользуемый параметр помечается `x: @unused T`.
# Функции без тела (объявления) сюда не попадают.
def check_unused_params(fn):
	for p in fn.param_values:
		if p.usecnt == 0 and not p.type.hasAttribute('unused'):
			warning("parameter '%s' is not used" % p.id.str, p.ti)



# check block for unused vars
def check_block(block):
	for stmt in block.stmts:
	#	check_stmt(stmt)
		pass



def do_import(x):
	global modules
	global cmodule

	import_expr = do_value_immediate_string(x['expr'], ctx=None)

	if import_expr.is_bad():
		return None

	# Literal string to python string
	impline = import_expr.asset
	#log('do_import("%s")' % impline)

	_as = None
	if x['as'] != None:
		_as = x['as']['str']
	else:
		_as = os.path.basename(impline)


	abspath = get_import_abspath(impline, ext='.modest')
	if abspath == None:
		abspath = get_import_abspath(impline, ext='.m')

	if abspath == None:
		error("module %s not found" % impline, import_expr.ti)
		return None

	# recursive import protection
	err = False
	pos = 0
	kk = [abspath, cmodule.sourcename, _as]
	ii = len(import_stack) - 1
	while ii >= 0:
		im = import_stack[ii]
		if im[0] == abspath:
			err = True
			pos = ii
		ii -= 1
	if err:
		error("recursive import detected", x['ti'])
		print(colorize(cmodule.id, BOLD))
		j = pos
		while j < len(import_stack):
			print("    " * (j-pos) + "`-> %s (from '%s')" % (colorize(import_stack[j][2], BOLD), import_stack[j][1]))
			j += 1
		fatal("recursive import detected '%s'" % abspath)
	import_stack.append(kk)


	m = None

	# Seek in global modules pool
	if abspath in modules:
		m = modules[abspath]

	is_include_form = x['is_include']

	if m == None:
		m = translate(abspath)
		modules[abspath] = m

		if m == None:
			fatal("cannot import module")

		if m.hasAttribute('c_no_print'):
			for xx in m.defs:
				xx['annos'].append('c_no_print')

	# recursive import protection
	import_stack.remove(kk)

	if is_include_form:
		# INCLUDE: m's exports enter our namespace; only `public include`
		# passes them on to whoever includes or imports us
		#   b: public func f    a: include "./b"    c: include "./a"
		#   c sees f only if a says `public include "./b"`
		is_public = x['access_modifier'] == HLIR_ACCESS_LEVEL_PUBLIC

		for id_str, t in m.symtab.public_types.items():
			csymtab.type_add(id_str, t, is_public=is_public)

		for id_str, v in m.symtab.public_values.items():
			csymtab.value_add(id_str, v, is_public=is_public)

		cmodule.included_modules.append(m)
		y = StmtImport(impline, name=None, module=None, ti=x['ti'], include=True)
		y.is_public = is_public
		return y

	y = StmtImport(impline, _as, module=m, ti=x['ti'], include=False)

	cmodule.imports[_as] = y

	cinclude_anno = pop_anno(x['annos'].copy(), 'cinclude', keys=(None,))
	if cinclude_anno != None:
		cinclude = cinclude_anno.str()
		if cinclude != None:
			y.cinclude = cinclude

	return y



def do_directive(x) -> StmtDirective | None:
	if x['kind'] == 'pragma':
		return do_directive_pragma(x)

#	elif x['kind'] == 'module':
#		print("MODULE('%s')" % x['line']['str'])
#	elif x['kind'] == 'import':
#		y = do_import(x)
#	elif x['kind'] == 'include':
#		y = do_import(x)

	return None


def do_directive_pragma(x) -> StmtDirective | None:
	global cmodule
	global global_prefix

	id = x['id']['str']
	args = x['args']

	# a pragma that only switches a setting still gets a node:
	# -mbackend=modest prints it back from there
	y = None
	if id == 'do_not_include':
		cmodule.addAttribute('do_not_include')
		y = StmtDirectivePragma(id, [], x['ti'])
	elif id == 'c_include':
		y = StmtDirectiveCInclude(args[0]['str'], x['ti'])
	elif id == 'c_no_print':
		cmodule.addAttribute('c_no_print')
		y = StmtDirectivePragma(id, [], x['ti'])
	elif id == 'feature':
		cmodule.addAttribute(args[0])
	elif id == 'unsafe':
		# Deprecated for now: `unsafe(...)` at the use site is marker
		# enough, and a module-wide permission written into nearly every
		# file was noise.  Kept as a directive so that it still parses and
		# round-trips, and may come back once the language settles.
		warning("'pragma unsafe' is deprecated: 'unsafe(...)' no longer needs it", x['ti'])
		y = StmtDirectivePragma(id, [], x['ti'])
	elif id == 'prefix':
		if args[0]['kind'] != AST_VALUE_STRING:
			error("expected string literal", args[0]['ti'])
			return None
		prefix = args[0]['str']
		global_prefix = prefix
		y = StmtDirectivePragma(id, [prefix], x['ti'])
	else:
		error("unknown pragma '%s'" % id, x['ti'])

	return y


# A directive (import, include, pragma) goes into the module's defs with
# the blank lines and the comment above it, and keeps its place there, so
# that -mbackend=modest prints the head of a file back as it was written:
#   pragma do_not_include  // why
#   include "libc/stdio"
# All of them are placed in step 0 of translate(): the parser refuses a
# directive below a definition, so the head of the file is all there is.
def add_top_level_directive(y, x):
	y.nl = x['nl']
	if x.get('comment') != None:
		y.comment = do_stmt_comment(x['comment'])
	cmodule.defs.append(y)


def translate(abspath):
	log("\"%s\":" % abspath)
	log_push()
	assert(abspath != None)
	assert(abspath != "")

	if not os.path.exists(abspath):
		return None

	global env_current_file_dir
	prev_builtin_current_file_dir = env_current_file_dir
	env_current_file_dir = os.path.dirname(abspath)

	tokens = lexer.run(abspath)
	ast = parser.parse(tokens)

	m = None
	if ast != None:
		idStr = pathlib.Path(abspath).stem
		m = process_module(idStr, abspath, ast)
		#m.prefix = m.id
		m.source_abspath = abspath

	env_current_file_dir = prev_builtin_current_file_dir

	log_pop()
	log("")
	return m




# `module "misc/crc32"`: the module's own name, written in its source so
# that every compilation that meets the module - its own and each of its
# importers' - names its symbols the same way.  It replaces the source
# basename as the prefix of public C/LLVM names (`misc_crc32_run`); file
# names (header, guard, -o) stay with the file (BUG#121).
MODULE_NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]*(/[A-Za-z_][A-Za-z0-9_]*)*')

def do_directive_module(x):
	global global_prefix
	name = x['line']['str']
	if not MODULE_NAME.fullmatch(name):
		error("bad module name \"%s\": expected identifiers separated by '/'" % name, x['line']['ti'])
		return
	# the name ends with the file's own: `module "geo/point"` lives in
	# `point.modest`, so the file can be found by the name and vice versa
	last = name.rsplit('/', 1)[-1]
	if last != cmodule.id:
		error("module name \"%s\" does not match the file name: expected it to end in \"%s\"" % (name, cmodule.id), x['line']['ti'])
		return
	cmodule.name = name
	if x.get('comment') != None:
		cmodule.header_comment = do_stmt_comment(x['comment'])
	global_prefix = name.replace('/', '_') + '_'


def process_module(idStr, sourcename, ast):
	global csymtab, cmodule, global_prefix

	prev_symtab = csymtab
	prev_module = cmodule
	prev_global_prefix = global_prefix

	global_prefix = idStr + '_'
	csymtab = Symtab(parent=builtinSymtab)
	cmodule = Module(id_str=idStr, ast=ast, symtab=csymtab, defs=[], sourcename=sourcename)

	import_builtin = StmtImport(impline="builtin", name="builtin", module=builtin_module, ti=builtin_ti, include=False)
	import_builtin.usecnt = 1
	# синтетический импорт: модуля 'builtin' на диске нет, и напечатанный
	# 'import "builtin"' не импортируется обратно ("module builtin not found")
	import_builtin.addAttribute('no_print')
	cmodule.imports["builtin"] = import_builtin

	# 0. do imports & directives
	i = 0
	while i < len(ast):
		x = ast[i]
		isa = x['isa']
		y = None
		if isa == 'ast_directive':
			y = None
			if x['kind'] == 'module':
				do_directive_module(x)
			elif x['kind'] == 'import':
				y = do_import(x)
			elif x['kind'] == 'include':
				y = do_import(x)
			elif x['kind'] == 'pragma':
				y = do_directive(x)

			if y != None:
				add_top_level_directive(y, x)
		elif isa == 'ast_comment':
			# a comment between the imports stays between them
			y = do_stmt_comment(x)
			if x.get('header'):
				cmodule.header_comment = y
			else:
				cmodule.defs.append(y)
			x['stmt'] = y
		else:
			break

		i += 1


	collect_decls(ast, cmodule)
	declare_decls()
	def_phase2(ast)

	m = cmodule

	cmodule = prev_module
	csymtab = prev_symtab
	global_prefix = prev_global_prefix

	for k in m.imports:
		imp = m.imports[k]
		if imp.usecnt == 0:
			warning("unised import", imp.ti)

	return m



def get_access_level(x, default=HLIR_ACCESS_LEVEL_PRIVATE):
	if is_local_context():
		return HLIR_ACCESS_LEVEL_LOCAL

	if x['access_modifier'] == HLIR_ACCESS_LEVEL_UNDEFINED:
		return default
	return x['access_modifier']



def new_def_type(x, nt):
	definition = StmtDefType(do_id(x['id']), nt, None, x['ti'])
	definition.module = cmodule
	definition.access_level = get_access_level(x)
	definition.nl = x['nl']
	nt.definition = definition
	return definition



# Every global type gets its prototype, every function its value with an
# incomplete type: a pointer needs no more than that, and the lookups
# fill them on demand.
def declare_decls():
	protos = []
	for decl in cmodule.decls:
		if decl.kind == 'type':
			protos.append((decl, def_type1(decl.x, read_deprecated=False)))
		elif decl.kind == 'func':
			protos.append((decl, def_func1(decl.x, read_deprecated=False).value))

	# @deprecated applies to every use, the ones above the definition too,
	# so it is read before any is resolved - but after every prototype is
	# in place: its message may name a constant, resolved on demand
	#   @deprecated(why) type Old = Int32   // why: const why = "use New"
	for decl, target in protos:
		with decl_context(decl):
			deprecated_ast_annos_to_attribute(target, decl.x['annos'])


# A declaration may be resolved from the middle of another one; it must not
# see that one's state, nor leave its own behind:
#   const c1 = sum(1, c0)   // sum's signature is built with cdef = sum, not c1
@contextlib.contextmanager
def decl_context(decl):
	global cmodule, csymtab, cdef, cfunc, loop_depth
	saved = (cmodule, csymtab, cdef, cfunc, loop_depth)
	cmodule = decl.module
	csymtab = decl.module.symtab
	cdef = None
	cfunc = None
	loop_depth = 0
	try:
		yield
	finally:
		cmodule, csymtab, cdef, cfunc, loop_depth = saved


# what resolving a declaration means, for resolver.resolve_decl
def define_decl(decl):
	if decl.kind == 'func':
		resolve_header(decl, define_func_header)
	with decl_context(decl):
		return def_global(decl.x)


# the header of a function, for resolver.resolve_header
def define_func_header(decl):
	global cdef
	with decl_context(decl):
		fn = csymtab.value_get(decl.name)
		if fn.type.is_incompleted():
			cdef = fn.definition
			build_func_type(decl.x, fn)


# Phase A resolves every header: constants, types, variables, function
# signatures; phase B the bodies of the functions.  A body thus sees every
# global name, a variable below it too:
#   func reset () -> Unit { counter = 0 }
#   var counter: Int32 = 0
# A body may still be resolved in phase A, on demand: a compile-time call
# needs it (func_body_on_demand).
def def_phase2(ast):
	for decl in cmodule.decls:
		if decl.kind == 'func':
			resolve_header(decl, define_func_header)
		else:
			resolve_decl(decl, define_decl)

	cmodule.headers_done = True
	for decl in cmodule.decls:
		if decl.kind == 'func':
			resolve_decl(decl, define_decl)

	# defs in source order, whatever order the declarations were resolved
	# in: -mbackend=modest prints the module back from them
	for x in ast:
		isa = x['isa']
		if isa == 'ast_definition':
			df = x['decl'].df
			if df != None:
				cmodule.defs.append(df)
		elif isa == 'ast_comment':
			if not 'stmt' in x:  # placed in step 0 of translate()
				cmodule.defs.append(do_stmt_comment(x))
		# ast_directive: done in step 0 of translate(), the parser keeps
		# them at the head


# Returns the definition, or None if it went bad
def def_global(x):
	kind = x['kind']

	log("define %s %s" % (kind, x['id']['str']))  # for verbose mode

	ast_annos = []
	if 'annos' in x and x['annos'] != None:
		ast_annos = x['annos'].copy()

	df = None
	if kind == 'type': df = def_type_global(x, ast_annos)
	elif kind == 'const': df = def_const_global(x, ast_annos)
	elif kind == 'func': df = def_func2(x, ast_annos)
	elif kind == 'var': df = def_var_global(x, ast_annos)

	assert(df != None)
	if df.is_stmt_bad():
		return None

	df.annotations = x.get('annos') or []

	# handle common annotations for all definitions

	extern_annos = pop_annos(ast_annos, 'extern', OUTPUT_NAME_KEYS)
	alias_annos = pop_annos(ast_annos, 'alias', OUTPUT_NAME_KEYS)
	if extern_annos != [] and alias_annos != []:
		error("@extern and @alias cannot be used together", alias_annos[0].ti)
	elif extern_annos != []:
		def_add_annotation_extern(df, extern_annos, x)
	elif alias_annos != []:
		def_add_annotation_alias(df, alias_annos, x)

	allowed_annos = ('c_no_print', 'used', 'unused')
	ast_annos_to_attributes(df, ast_annos, allowed_annos)

	reject_unknown_annos(ast_annos)

	if get_access_level(x) == HLIR_ACCESS_LEVEL_PUBLIC or df.is_stmt_def_type():
		df.id.prefix = global_prefix

	if 'comment' in x and x['comment'] != None:
		df.comment = do_stmt_comment(x['comment'])

	return df



# получает строку импорта (и неявно глобальный контекст)
# и возвращает полный путь к модулю
def get_import_abspath(s, ext='.modest'):
	fname = s + ext

	local_name = fname
	if env_current_file_dir != "":
		local_name = os.path.join(env_current_file_dir, fname)

	full_name = ''

	is_local = fname[0] == '.'
	if is_local:
		full_name = local_name
	elif os.path.exists(local_name):
		full_name = local_name
	else:
		full_name = os.path.join(settings['lib'], fname)

	if not os.path.exists(full_name):
		return None

	return os.path.abspath(full_name)


# example: path = "value.type"
def getObjAttrByPath(x, path):
	steps = path.split(".")
	for step in steps:
		if not hasattr(x, step):
			fatal("Object %s has not attribute %s" % (str(x), step))
			return None
		x = getattr(x, step)
	return x


def setObjAttrByPath(x, path, value):
	steps = path.split(".")
	for step in steps[0:-1]:
		if not hasattr(x, step):
			fatal("Object %s has not attribute %s" % (str(x), step))
			return
		x = getattr(x, step)

	if x != None:
		setattr(x, steps[-1], value)




# Есть ли у определения тело: у функции - блок, у var/const - инициализатор,
# у типа - всегда (правая часть). Без тела это декларация.
# Смотрим в AST: var без инициализатора к этому моменту уже получил
# значение по умолчанию
def def_has_body(df, x):
	if df.is_stmt_def_func():
		return df.stmt != None
	if df.is_stmt_def_var() or df.is_stmt_def_const():
		return x['init_value']['kind'] != AST_VALUE_UNDEFINED
	if df.is_stmt_def_type():
		return not x['is_decl']
	return True


# @alignment(N) и @section("name", alignment=N) на определении. Именованный
# alignment= - сокращение для отдельной @alignment, ради одной аннотации там,
# где нужны обе:
#   @section(".dma", alignment=32)  ==  @section(".dma") @alignment(32)
# Если указаны оба, побеждает отдельная @alignment (их совпадение
# пока не проверяется)
def def_set_placement(df, ast_annos):
	alignment = None

	# снимаем все копии, иначе лишняя дойдет до общей проверки:
	#   @section(".a") @section(".b")  ->  "annotation 'section' not defined"
	for kind in ('section', 'alignment'):
		annos = [a for a in ast_annos if a['kind'] == kind]
		if len(annos) > 1:
			error("duplicate @%s" % kind, annos[1]['ti'])
			for a in annos[1:]:
				ast_annos.remove(a)

	section_anno = pop_anno(ast_annos, 'section', keys=(None, 'alignment'))
	if section_anno != None:
		if section_anno.str(what="the section name") != None:
			df.addAttribute("section", do_value(section_anno.value(), ctx=None))
		if section_anno.has('alignment'):
			alignment = do_alignment(section_anno.value('alignment'))

	alignment_anno = pop_anno(ast_annos, 'alignment', keys=(None,))
	if alignment_anno != None:
		x = alignment_anno.value()
		if x != None:
			alignment = do_alignment(x)

	if alignment != None:
		df.addAttribute("alignment", alignment)


# N из @alignment(N) - литерал или константа, но обязательно целое:
#   @alignment("a") var x: Int32  ->  expected integer constant
def do_alignment(x):
	v = do_value(x, ctx=None)
	if v.is_bad():
		return None
	if not v.type.is_integral() or not v.is_immediate():
		error("expected integer constant", x['ti'])
		return None
	return v


def def_add_annotation_alias(x, ast_annos, ast):
	# @alias("name")                  - имя для всех бэкендов
	# @alias("name", backend="llvm")  - для одного; таких может быть несколько
	# @alias переименовывает то, что определено здесь
	if not def_has_body(x, ast):
		error("@alias on a declaration, use @extern for a symbol defined elsewhere", ast_annos[0].ti)
		return

	def_set_output_names(x, ast_annos)


def def_add_annotation_extern(x, ast_annos, ast):
	# @extern                          - символ под своим именем
	# @extern("name")                  - под другим именем
	# @extern("name", backend="llvm")  - для одного бэкенда
	# @extern объявляет то, что определено снаружи: тела у него нет
	if def_has_body(x, ast):
		# у var это уже отловил def_var_common ("initializer in extern variable definition")
		if not x.is_stmt_def_var():
			error("@extern on a definition, use @alias to rename a symbol defined here", ast_annos[0].ti)
		return

	add_att(x, "extern")
	x.id.common = x.id.str

	# голый @extern имени не задает
	named = [a for a in ast_annos if a.args != {}]
	if len(named) < len(ast_annos) and len(ast_annos) > 1:
		error("bare @extern together with a named one", ast_annos[0].ti)
	def_set_output_names(x, named)


def add_att(x, att):
	# Add Properties
	lr = att.split(":")
	if len(lr) == 1:
		att = lr[0]
		x.addAttribute(att)
	elif len(lr) > 1:
		x2 = getObjAttrByPath(x, lr[0])
		if x2 != None:
			x2.addAttribute(lr[1])


# for check print/scanf params
# returns list of specifiers
# ex: "%s = %d" -> ['c', 'd']
#def get_cspecs(s):
#	specs = []
#	i = 0
#	while i < len(s):
#		c = s[i]
#		if c == '%':
#			i += 1
#			c = s[i]
#			specs.append(c)
#		i += 1
#	return specs


# check extra arguments of print, scanf, etc.
# requires specs from get_cspecs & extra_args list
# expected_pointers for case of scanf("%d", &x)
#def extra_args_check(specs, extra_args, expected_pointers):
#	i = 0
#	# extra_args rest args
#	nargs = len(extra_args)
#	nspec = len(specs)
#	while i < nargs and i < nspec:
#		arg = extra_args[i]
#		arg_type = arg.type
#
#		if arg.is_bad():
#			i += 1
#			continue
#
#		spec = specs[i]
#
#		if expected_pointers:
#			if not arg_type.is_pointer():
#				warning("expected pointer", arg.ti)
#				i += 1
#				continue
#
#			arg_type = arg_type.to
#
#
#		if spec in ['i', 'd']:
#			if arg_type.is_int():
#				if arg_type.is_unsigned():
#					warning("expected signed integer value", arg.ti)
#			else:
#				warning("expected integer value2", arg.ti)
#
#		elif spec == 'x':
#			if not arg_type.is_int():
#				warning("expected integer value3", arg.ti)
#
#		elif spec == 'u':
#			if arg_type.is_int():
#				if arg_type.is_signed():
#					warning("expected unsigned integer value", arg.ti)
#			else:
#				warning("expected integer value4", arg.ti)
#
#		elif spec == 's':
#			if not arg_type.is_pointer_to_str():
#				warning("expected pointer to string", arg.ti)
#
#		elif spec == 'f':
#			if not arg_type.is_float():
#				warning("expected float value", arg.ti)
#
#		elif spec == 'c':
#			if not arg_type.is_char():
#				warning("expected char value", arg.ti)
#
#		elif spec == 'p':
#			if not arg_type.is_pointer():
#				warning("expected pointer value", arg.ti)
#
#		i += 1
#	return




def value_lvalue_root(v):
	# Спускаемся по цепочке доступа (a.b[i].c) к переменной, из которой она читает.
	# Флаг is_initialized живёт на самой переменной, а узлы доступа создаются заново
	# на каждое обращение, поэтому помечать нужно именно корень.
	while v.is_index() or v.is_access_record() or v.is_slice():
		v = v.left
	return v


def check_deprecated(entity, what, ti):
	if not entity.hasAttribute('deprecated'):
		return
	msg = entity.getAttribute('deprecated')
	if msg != None:
		warning("using a deprecated %s: %s" % (what, msg), ti)
	else:
		warning("using a deprecated %s" % what, ti)
