# src/semantic/builtin.py
#
# init() and the builtin module: builtin types, values and the `builtin` namespace.

import math
import decimal

from hlir import *
from error import *
from common import settings
from value.bool import value_bool_create
from value.float import value_float_create
from value.string import value_string_create
from value.record import value_record_create
from value.cons import value_cons_implicit
from symtab import Symtab
from . import state


def init():
	#lib_path = settings['lib']
	types.init(settings['pointer_width'])


	# max number of signs after .
	# decimal operation precision
	decimal.getcontext().prec = settings['precision']

	# init main context
	state.builtinSymtab = Symtab()

	state.builtinSymtab.type_add('Unit', typeUnit)
	state.builtinSymtab.type_add('Bool', typeBool)

	typeUnit.definition = builtin_type_definition(typeUnit)
	typeBool.definition = builtin_type_definition(typeBool)

	state.builtinSymtab.type_add('Integer', typeInteger)
	state.builtinSymtab.type_add('Rational', typeRational)

	state.builtinSymtab.type_add('Byte', typeByte)

	state.builtinSymtab.type_add('Word8', typeWord8)
	state.builtinSymtab.type_add('Word16', typeWord16)
	state.builtinSymtab.type_add('Word32', typeWord32)
	state.builtinSymtab.type_add('Word64', typeWord64)
	state.builtinSymtab.type_add('Word128', typeWord128)
	#builtinSymtab.type_add('Word256', typeWord256)

	state.builtinSymtab.type_add('Int8', typeInt8)
	state.builtinSymtab.type_add('Int16', typeInt16)
	state.builtinSymtab.type_add('Int32', typeInt32)
	state.builtinSymtab.type_add('Int64', typeInt64)
	state.builtinSymtab.type_add('Int128', typeInt128)
	#builtinSymtab.type_add('Int256', typeInt256)

	state.builtinSymtab.type_add('Nat8', typeNat8)
	state.builtinSymtab.type_add('Nat16', typeNat16)
	state.builtinSymtab.type_add('Nat32', typeNat32)
	state.builtinSymtab.type_add('Nat64', typeNat64)
	state.builtinSymtab.type_add('Nat128', typeNat128)
	#builtinSymtab.type_add('Nat256', typeNat256)

	state.builtinSymtab.type_add('Float16', typeFloat16)
	state.builtinSymtab.type_add('Float32', typeFloat32)
	state.builtinSymtab.type_add('Float64', typeFloat64)

	state.builtinSymtab.type_add('Fixed32', typeFixed32)
	state.builtinSymtab.type_add('Fixed64', typeFixed64)

	#builtinSymtab.type_add('Decimal32', typeDecimal32)
	#builtinSymtab.type_add('Decimal64', typeDecimal64)
	#builtinSymtab.type_add('Decimal128', typeDecimal128)

	state.builtinSymtab.type_add('Char8', typeChar8)
	state.builtinSymtab.type_add('Char16', typeChar16)
	state.builtinSymtab.type_add('Char32', typeChar32)

	
	state.builtinSymtab.type_add('Str8', typeStr8)
	state.builtinSymtab.type_add('Str16', typeStr16)
	state.builtinSymtab.type_add('Str32', typeStr32)

	typeStr8.definition = builtin_type_definition(typeStr8)
	typeStr16.definition = builtin_type_definition(typeStr16)
	typeStr32.definition = builtin_type_definition(typeStr32)

	state.builtinSymtab.type_add('Ptr', typeFreePointer)
	typeFreePointer.definition = builtin_type_definition(typeFreePointer, Id('Ptr'))

	state.builtinSymtab.type_add('__VA_List', type__VA_List)
	type__VA_List.definition = builtin_type_definition(type__VA_List, Id('__VA_List'))


	state.valueNil = ValueLiteral(typeNil, 0, ti=builtin_ti)
	state.valueTrue = value_bool_create(1, ti=builtin_ti)
	state.valueFalse = value_bool_create(0, ti=builtin_ti)

	state.builtinSymtab.value_add('nil', state.valueNil)
	state.builtinSymtab.value_add('true', state.valueTrue)
	state.builtinSymtab.value_add('false', state.valueFalse)

	word_width = int(settings['word_width'])
	state.char_width = int(settings['char_width'])
	state.int_width = int(settings['integer_width'])
	state.float_width = int(settings['float_width'])
	state.pointer_width = int(settings['pointer_width'])

	state.typeSysWord = type_word_create(word_width)
	state.typeSysChar = type_select_char(state.char_width)
	state.typeSysInt = type_select_int(state.int_width)
	state.typeSysNat = type_select_nat(state.int_width)
	state.typeSysFloat = typeFloat64

	state.typeSysSize = type_select_nat(settings['size_width']).copy()
	state.typeSysSize.id = Id('Size')
	state.typeSysSize.id.c = 'size_t'

	state.builtinSymtab.type_add('Size', state.typeSysSize)

	undefinedVolume = ValueUndefined(state.typeSysNat, ti=None)
	state.typeSysStr = TypePointer(TypeArray(state.typeSysChar, undefinedVolume))

	state.target_name = str(settings['target_name'])

	state.builtin_module = create_builtin_module()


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
	add_field(ti, "charWidth", ValueLiteral(typeInteger, state.char_width, ti=builtin_ti))
	add_field(ti, "intWidth", ValueLiteral(typeInteger, state.int_width, ti=builtin_ti))
	add_field(ti, "floatWidth", ValueLiteral(typeInteger, state.float_width, ti=builtin_ti))
	add_field(ti, "pointerWidth", ValueLiteral(typeInteger, state.pointer_width, ti=builtin_ti))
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


