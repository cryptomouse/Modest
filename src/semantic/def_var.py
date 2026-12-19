# src/semantic/def_var.py
#
# Variable definitions, global and local.

from hlir import *
from error import *
from settings import get_setting
from . import annotations, attributes, define, state, typeexpr, util


# Флаги глобальной переменной (сверх общих); вместе с размещением это
# и есть ее аннотации
VAR_FLAGS = ('nonstatic', 'weak')
VAR_ANNOS = attributes.COMMON_ANNOS + attributes.PLACEMENT_ANNOS + VAR_FLAGS

# У локальной символа нет: ни секции, ни @weak, ни имени в выводе
#   clang: 'section' attribute only applies to functions, global variables...
LOCAL_VAR_ANNOS = ('alignment', 'nonstatic', 'static')


# Прототип глобальной переменной (фаза C), как у константы (def_const.def_const_proto):
# def_var_global заменяет его настоящим значением
def def_var_proto(x):
	log("def_var_proto %s" % x['id']['str'])

	df = new_def_var(x)
	t = Type(x['ti'])  # Incomplete type (!)
	v = ValueVar(t, df.id, init_value=ValueUndefined(t, x['ti']), ti=x['ti'])
	v.definition = df
	df.value = v
	is_public = define.get_access_level(x) == HLIR_ACCESS_LEVEL_PUBLIC
	state.csymtab.value_add(x['id']['str'], v, is_public=is_public)
	return df


# proto - прототип фазы C, с аннотациями. Его нет, если имя уже было
# занято: тогда это ошибка, а аннотации ставятся здесь (annos)
def def_var_global(x, annos, proto):
	log("def_var_global %s" % x['id']['str'])

	if proto == None and util.id_already_used(x['id']['str']):
		define.error_redefinition(x)
		return StmtBad(x['ti'])

	df = def_var_common(x, definition=proto)
	if proto == None:
		attributes.def_set_global(df, annos, x, VAR_FLAGS)
	if df.is_stmt_bad():
		return df

	df.value.storage_class = HLIR_VALUE_STORAGE_CLASS_GLOBAL
	df.value.is_initialized = True

	# the value of a variable is not a constant, its address is:
	#   var a: Int32 = v   // C: static int32_t a = v;  - clang refuses
	#   var p = &v
	iv = df.init_value
	if not iv.is_undefined() and not iv.is_bad() and iv.is_runtime():
		error("a global initializer must be a compile-time expression", iv.ti)

	return df


# var в теле функции
def def_var_local(x):
	log("def_var_local %s" % x['id']['str'])

	if util.id_already_used(x['id']['str'], shallow=True):
		error("redefinition of '%s'" % x['id']['str'], x['id']['ti'])

	df = def_var_common(x)
	if df.is_stmt_bad():
		return df

	df.value.storage_class = HLIR_VALUE_STORAGE_CLASS_LOCAL
	return df


# common method for global & local vars
# Глобальной переменной definition приходит готовым (прототип фазы C), и
# аннотации на нем уже стоят (toplevel.annotate); локальная заводит все здесь
def def_var_common(x, definition=None):
	if definition == None:
		definition = new_def_var(x)

	log("def_var_common %s" % x['id']['str'])

	id = definition.id
	prev_cdef = state.cdef
	state.cdef = definition

	# пока cdef - сама переменная: ссылка из аргумента становится зависимостью
	if util.is_local_context():
		annos = annotations.do_annotations(x['annos'], LOCAL_VAR_ANNOS, 'local variable')
		attributes.def_set_placement(definition, annos)
		attributes.set_flags(definition, annos, ('nonstatic', 'static'))

	var_type, init_value, definition.written_type = define.process_field_common(x, allow_cons_default=True, ctx=None)

	if init_value.is_bad():
		# осознанно пропускаем ошибку, чтобы не плодить кучу ошибок дальше; это ок
		pass

	if definition.access_level == HLIR_ACCESS_LEVEL_PUBLIC:
		if get_setting('public_vars_forbidden'):
			error("public variables are forbidden", x['ti'])
		else:
			define.error_if_exposes_private("variable", id.str, var_type, x['type']['ti'] if x['type'] != None else x['ti'])

	if var_type.is_opaque():
		define.error_extern_type_value(var_type, x['ti'])
	elif typeexpr.is_forbidden_var(var_type):
		error("unsuitable type", x['ti'])

	# аннотации навешиваются уже после def_var_common, поэтому смотрим в AST;
	# extern бывает только у глобала, у него размер массива приходит извне
	# mass
	is_extern = any(a['kind'] == 'extern' for a in x['annos'])
	if is_extern:
		if not init_value.is_undefined():
			error("initializer in extern variable definition", init_value.ti)
		# only the outer length may come from outside:
		#   []Int32    ->  extern int32_t a[];       // ok
		#   [2][]Int32 ->  extern int32_t a[2][];    // incomplete element type
		if var_type.is_array() and var_type.of.is_holed():
			error("extern variable of array of unsized arrays type", x['ti'])
	else:
		# [2][]Int32 needs the initializer too: it gives the rows their length
		if var_type.is_holed() and init_value.is_undefined():
			error("variable of unsized array type requires an initializer", x['ti'])

	if init_value.is_undefined():
		init_value = zero_default_value(var_type)

	var_value = ValueVar(var_type, id, init_value=init_value, ti=id.ti)
	var_value.is_initialized = not init_value.is_undefined()
	var_value.stage = HLIR_VALUE_STAGE_RUNTIME
	state.csymtab.value_add(id.str, var_value, is_public=define.get_access_level(x) == HLIR_ACCESS_LEVEL_PUBLIC)

	definition.value = var_value
	definition.init_value = init_value
	var_value.definition = definition

	state.cdef = prev_cdef

	return definition



def new_def_var(x):
	definition = StmtDefVar(util.do_id(x['id']), var_value=None, init_value=None, ti=x['ti'])
	definition.module = state.csem.hlir
	definition.access_level = define.get_access_level(x)
	definition.nl = x['nl']
	return definition

