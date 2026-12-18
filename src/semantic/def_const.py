# src/semantic/def_const.py
#
# Constant definitions, global and local.

from hlir import *
from error import *
from . import annotations, attributes, define, state, typeexpr, util


# Флаги глобальной константы (сверх общих); вместе с размещением это
# и есть ее аннотации
CONST_FLAGS = ('cbyvalue',)
CONST_ANNOS = attributes.COMMON_ANNOS + attributes.PLACEMENT_ANNOS + CONST_FLAGS

# У локальной символа нет: ни секции, ни @weak, ни имени в выводе
#   clang: 'section' attribute only applies to functions, global variables...
LOCAL_CONST_ANNOS = ('cbyvalue',)

# Константа не говорит, как хранится, но размещение - требование извне
# программы (секция, выравнивание, символ для C или отладчика) - делает
# глобальную константу символом модуля, скаляр тоже:
#   @used const version: Nat32 = 0x0102  ->  @version = internal constant i32 258
# Константа с @extern уже символ, только чужого модуля
CONST_SYMBOL_ANNOTATIONS = ('section', 'alignment', 'used')


# Прототип глобальной константы (фаза C): определение и значение с
# неполным типом под ее именем. Найдя его, поиск разбирает определение
# по требованию, а def_const_global заменяет его настоящим значением:
#   const b = a + 1   // a - прототип: разбирается здесь
#   const a = 1
def def_const_proto(x):
	definition = new_def_const(x)
	t = Type(x['ti'])  # Incomplete type (!)
	v = ValueConst(t, definition.id, init_value=ValueUndefined(t, x['ti']), ti=x['ti'])
	v.definition = definition
	definition.value = v
	is_public = define.get_access_level(x) == HLIR_ACCESS_LEVEL_PUBLIC
	state.csymtab.value_add(x['id']['str'], v, is_public=is_public)
	return definition



# proto - прототип фазы C, с аннотациями. Его нет, если имя уже было
# занято: тогда это ошибка, а аннотации ставятся здесь (annos)
def def_const_global(x, annos, proto):
	if proto == None and util.id_already_used(x['id']['str']):
		define.error_redefinition(x)
		return StmtBad(x['ti'])

	df = def_const_common(x, is_global=True, definition=proto)
	if proto == None:
		attributes.def_set_global(df, annos, x, CONST_FLAGS)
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

	return df


# let/const в теле функции
def def_const_local(x):
	if util.id_already_used(x['id']['str'], shallow=True):
		error("redefinition of '%s'" % x['id']['str'], x['id']['ti'])

	df = def_const_common(x)
	if df.is_stmt_bad():
		return df

	#if df.init_value.is_undefined():
	#	error("undefined constant initializer value", x['ti'])

	df.value.storage_class = HLIR_VALUE_STORAGE_CLASS_LOCAL

	return df


# common method for global & local consts
# Глобальной константе definition приходит готовым (прототип фазы C), и
# аннотации на нем уже стоят (toplevel.annotate); локальная заводит все здесь
def def_const_common(x, is_global=False, definition=None):
	ctx = None

	if definition == None:
		definition = new_def_const(x)
	id = definition.id

	prev_cdef = state.cdef
	state.cdef = definition

	# пока cdef - сама константа: ссылка из аргумента становится зависимостью
	if not is_global:
		annos = annotations.do_annotations(x['annos'], LOCAL_CONST_ANNOS, 'local constant')
		attributes.set_flags(definition, annos, ('cbyvalue',))

	const_type, init_value, definition.written_type = define.process_field_common(x, ctx=ctx)
	if init_value.is_bad():
		# осознанно пропускаем ошибку, чтобы не плодить кучу ошибок дальше; это ок
		pass

	if const_type.is_opaque():
		define.error_extern_type_value(const_type, x['ti'])
	elif typeexpr.is_forbidden_const(const_type):
		error("unsuitable type", x['ti'])

	if definition.access_level == HLIR_ACCESS_LEVEL_PUBLIC:
		# generic public const разрешена: в .h она уходит макросом со значением
		#   public const msInSecond = 1000  ->  #define M_MS_IN_SECOND 1000
		#if const_type.is_generic():
		#	error("public constant must have a non-generic type", x['ti'])
		pi = define.check_public_interface(const_type, x['type']['ti'] if x['type'] != None else x['ti'])
		if pi != None:
			define.error_private_in_public("constant", id.str, pi)

	const_value = ValueConst(const_type, id, init_value=init_value, ti=id.ti)
	const_value.is_initialized = True  #not init_value.is_undefined()
	const_value.stage = init_value.stage
	state.csymtab.value_add(id.str, const_value, is_public=define.get_access_level(x) == HLIR_ACCESS_LEVEL_PUBLIC)

	if init_value.is_immediate():
		Value.cp_immediate(const_value, init_value)

	#definition = StmtDefConst(id, const_value, init_value, x['ti'])
	definition.value = const_value
	definition.init_value = init_value
	const_value.definition = definition

	state.cdef = prev_cdef
	return definition


def const_requires_symbol(df):
	if df.hasAttribute('extern'):
		return False
	return any(df.hasAttribute(a) for a in CONST_SYMBOL_ANNOTATIONS)


def new_def_const(x):
	definition = StmtDefConst(util.do_id(x['id']), const_value=None, init_value=None, ti=x['ti'])
	definition.module = state.csem.hlir
	definition.access_level = define.get_access_level(x)
	definition.nl = x['nl']
	return definition

