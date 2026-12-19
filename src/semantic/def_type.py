# src/semantic/def_type.py
#
# Type definitions: `type T = ...` and `@extern type T`.

import re

from hlir import *
from error import *
from parser import AST_VALUE_STRING
from . import annotations, attributes, define, resolver, state, typeexpr, util


TYPE_FLAGS = ()
TYPE_ANNOS = attributes.COMMON_ANNOS + TYPE_FLAGS

LOCAL_TYPE_ANNOS = ()


def def_type_proto(x):
	log("def_type_proto %s" % x['id']['str'])

	# Имя встроенного типа (Bool, Size, Int32, ...) занято: LLVM-бэкенд
	# выдает глобальные типы под их собственным именем, и `%Size` столкнулся
	# бы с прелюдией. Word/Int/Nat (модуль builtin) переопределять можно:
	# libc/ctypes* делает их C-алиасами.
	id_str = x['id']['str']
	if state.builtinSymtab.type_get(id_str) != None:
		error("redefinition of builtin type `%s`" % id_str, x['id']['ti'])

	is_public = define.get_access_level(x) == HLIR_ACCESS_LEVEL_PUBLIC
	t = Type(x['ti'])  # Incomplete type (!)
	definition = new_def_type(x, t)
	state.csymtab.type_add(x['id']['str'], t, is_public=is_public)
	t.id = definition.id
	return definition


def def_type_global(x):
	log("def_type_global %s" % x['id']['str'])

	# глобальный тип уже был задекларирован при первом проходе,
	# теперь доопределяем его
	nt = state.csymtab.type_get(x['id']['str'])
	if not nt.is_incompleted():
		error("type redefinition", x['ti'])
		return StmtBad(x['ti'])

	if x['is_decl']:
		return def_type_extern(x, nt)
	return def_type_common(x, nt)


# Тип в теле функции: прототипа нет, тип заводится и определяется здесь же
def def_type_local(x):
	log("def_type_local %s" % x['id']['str'])

	if x['is_decl']:
		error("type declaration is allowed only at the top level, with @extern", x['ti'])
		return StmtBad(x['ti'])

	annotations.do_annotations(x['annos'], LOCAL_TYPE_ANNOS, 'local type')

	nt = Type(x['ti'])  # Incomplete type (!)
	definition = new_def_type(x, nt)
	nt.id = definition.id
	df = def_type_common(x, nt)
	if df.is_stmt_bad():
		# плохой тип тоже регистрируем, иначе `var a: L` ниже - еще
		# одна ошибка "undefined type"
		if nt.is_bad():
			state.csymtab.type_add(x['id']['str'], nt, is_public=False)
		return df

	state.csymtab.type_add(df.id.str, nt, is_public=False)
	return df


def def_type_common(x, nt):
	log("def_type_common %s" % x['id']['str'])

	if x['type'] == None:
		return StmtBad(x['ti'])  # the parser has already reported it

	# StmtDefType уже создан при декларации типа (def_type_proto)
	definition = nt.definition
	id = definition.id

	prev_cdef = state.cdef
	state.cdef = definition

	ty = typeexpr.do_type(x['type'], ctx=None)

	# an alias of a type still resolving is the cycle itself:
	#   type A = B
	#   type B = A   ->   'A' depends on itself: A -> B -> A
	if ty.is_incompleted():
		resolver.error_incompleted_type(state.csem.resolver, ty, x['type']['ti'])
		ty = TypeBad(x['ti'])

	if ty.is_record():
		# 'default' -> 'private' &
		# 'default' -> 'public' for @public record
		for f in ty.fields:
			if f.access_level == HLIR_ACCESS_LEVEL_UNDEFINED:
				if ty.hasAttribute("public"): #or is_local_context():
					f.access_level = HLIR_ACCESS_LEVEL_PUBLIC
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
		nt.module = state.csem.hlir
		state.cdef = prev_cdef
		return StmtBad(x['ti'])

	if definition.access_level == HLIR_ACCESS_LEVEL_PUBLIC:
		define.error_if_exposes_private("type", definition.id.str, ty, x['type']['ti'])

	definition.original_type = ty

	# поскольку этот тип здесь связывается с идентификатором
	# он уже не анонимный
	if ty in state.csem.hlir.anon_types:
		state.csem.hlir.anon_types.remove(ty)

	# Замещаем внутренности undefined типа на тип справа
	# расширяем атрибуты
	nt.update(ty)


	nt.definition = definition
	nt.module = state.csem.hlir

	if nt.is_record() and nt.layout == TYPE_RECORD_LAYOUT_UNKNOWN:
		nt.layout = TYPE_RECORD_LAYOUT_EXACT

	assert(nt.definition != None)

	state.cdef = prev_cdef

	return definition


# `@extern type T` - тип определен снаружи: известно только имя.
# Сам @extern (выходное имя) разбирает attributes.def_set_extern
def def_type_extern(x, nt):
	log("def_type_extern %s" % x['id']['str'])

	ast_annos = x['annos']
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
	nt.module = state.csem.hlir
	definition.original_type = nt
	return definition


def new_def_type(x, nt):
	definition = StmtDefType(util.do_id(x['id']), nt, None, x['ti'])
	definition.module = state.csem.hlir
	definition.access_level = define.get_access_level(x)
	definition.nl = x['nl']
	nt.definition = definition
	return definition

