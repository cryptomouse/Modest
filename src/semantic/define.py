# src/semantic/define.py
#
# Common to all definitions: access level, the checks of a public
# interface, errors about names. The definitions themselves - def_type,
# def_const, def_var, def_func.

from hlir import *
from printer import str_type
from error import *
from . import expr, state, typeexpr, util
from .cons import value_cons_implicit, value_cons_default, info_number_into_word


def get_access_level(x, default=HLIR_ACCESS_LEVEL_PRIVATE):
	if util.is_local_context():
		return HLIR_ACCESS_LEVEL_LOCAL

	if x['access_modifier'] == HLIR_ACCESS_LEVEL_UNDEFINED:
		return default
	return x['access_modifier']


# Returns (type, init value, the type as written or None if inferred).
# The written one is kept apart: a holed type is replaced by the
# initializer's, `var a: []Int32 = [1, 2]` -> [2]Int32
def process_field_common(x, allow_cons_default=False, *, ctx):
	var_type = None
	if x['type'] != None:
		var_type = typeexpr.do_type(x['type'], ctx=ctx)
	written_type = var_type

	init_value = expr.do_rvalue(x['init_value'], ctx=ctx)
	if var_type != None:
		init_value = value_cons_implicit(var_type, init_value)
		if var_type.is_holed():
			var_type = init_value.type

	else: # var_type == None:
		if init_value.is_undefined():
			# ERROR: type & value are undefined!
			nv = ValueBad(ti=x['ti'])
			state.csymtab.value_add(x['id']['str'], nv, is_public=get_access_level(x) == HLIR_ACCESS_LEVEL_PUBLIC)
			return nv.type, nv, None

		if allow_cons_default:
			init_value = value_cons_default(init_value)
		var_type = Type.copy(init_value.type)

	if not Type.eq(var_type, init_value.type):
		error("type mismatch %s & %s" % (str_type(var_type), str_type(init_value.type)), x['ti'])
		info_number_into_word(var_type, init_value.type, init_value.ti)

	return var_type, init_value, written_type


# `m.x` names something m has but does not export: either m's own private
# definition, or one m took in with a plain (not `public`) include
def error_not_exported(kind, module, ns, name, x, ti):
	definition = getattr(x, 'definition', None)
	if definition == None or getattr(definition, 'module', None) in [None, module]:
		error("access to private %s `%s.%s`" % (kind, ns, name), ti)
	else:
		error("%s `%s.%s` is not exported: `%s` includes it without `public`" % (kind, ns, name, ns), ti)


# x - a global definition whose name a value above it has taken (or an
# include, a builtin): only the first one gets defined
def error_redefinition(x):
	name = x['id']['str']
	error("redefinition of '%s'" % name, x['id']['ti'])
	info("previous definition was here", state.csymtab.value_get(name).ti)


# Public определение (kind name) с типом t не должно раскрывать private
# типы. Ошибка ставится на упоминание private типа (поле/параметр-виновник),
# а текст называет публичное определение, которое его раскрывает.
# ti - позиция типа в AST определения (см. _find_private_in_type)
def error_if_exposes_private(kind, name, t, ti):
	pi = _find_private_in_type(t, ti)
	if pi != None:
		pt, pti = pi
		error("public %s `%s` exposes private type `%s`" % (kind, name, str_type(pt)), pti)


# Значение @extern типа завести нельзя: размер его неизвестен
def error_extern_type_value(t, ti):
	error("value of extern type '%s', use a pointer" % str_type(t), ti)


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
def _find_private_in_type(t, ti):
	if t.definition != None:
		if t.definition.access_level == HLIR_ACCESS_LEVEL_PRIVATE:
			return (t, ti)
		return None

	if t.is_pointer():
		return _find_private_in_type(t.to, ti)

	if t.is_array():
		return _find_private_in_type(t.of, ti)

	if t.is_record():
		for f in t.fields:
			if f.access_level != HLIR_ACCESS_LEVEL_PRIVATE:
				pi = _find_private_in_type(f.type, f.ti)
				if pi != None:
					return pi
		return None

	if t.is_func():
		for p in t.params:
			pi = _find_private_in_type(p.type, p.ti)
			if pi != None:
				return pi
		return _find_private_in_type(t.to, ti)

	if t.is_variant():
		for v in t.variants:
			pi = _find_private_in_type(v, ti)
			if pi != None:
				return pi
		return None

	return None

