# src/semantic/annotations.py

from error import error
from . import attributes
from . import expr


# Аннотация -> dict с ее аргументами в виде HLIR Value:
#   @used                         ->  {'annotation': 'used', 'arg': None, 'named_args': {}}
#   @fraction(16)                 ->  {..., 'arg': <16>, 'named_args': {}}
#   @alias("abs", backend="c11")  ->  {..., 'arg': <"abs">, 'named_args': {'backend': <"c11">}}
# Что значат аргументы - решает attributes
def do_annotation(ast_annotation):
	arg = None
	named_args = {}
	for ast_arg in ast_annotation['args']:
		v = expr.do_value(ast_arg['value'], ctx=None)
		if ast_arg['key'] == None:
			arg = v
		else:
			named_args[ast_arg['key']['str']] = v
	return {
		'annotation': ast_annotation['kind'],
		'arg': arg,
		'named_args': named_args,
		'ti': ast_annotation['ti'],
	}


# allowed - какие аннотации допустимы здесь, for_what - как назвать это
# место в ошибке. Аргументы недопустимой не считаются. Повтор - ошибка на
# копии, и копия отбрасывается, иначе attributes молча взял бы первую:
#   @section(".a") @section(".b") var v: Int32  ->  duplicate @section
def do_annotations(ast_annotations, allowed, for_what):
	res = []
	seen = []
	for a in ast_annotations:
		if a['kind'] not in allowed:
			if not is_known_annotation(a['kind']):
				error("annotation '%s' not defined" % a['kind'], a['ti'])
				continue
			error("@%s is not allowed on a %s" % (a['kind'], for_what), a['ti'])
			continue
		if a['kind'] in seen and a['kind'] not in attributes.REPEATABLE_ANNOS:
			error("duplicate @%s" % a['kind'], a['ti'])
			continue
		seen.append(a['kind'])
		res.append(do_annotation(a))
	return res


# Допустима ли такая аннотация хоть где-нибудь; нет - ее не существует:
#   @immutable var v: Int32  ->  annotation 'immutable' not defined
#   @inline    var v: Int32  ->  @inline is not allowed on a variable
# Импорт внутри: эти модули сами импортируют annotations
def is_known_annotation(kind):
	from . import def_const, def_func, def_type, def_var, toplevel, typeexpr
	return any(kind in annos for annos in (
		def_type.TYPE_ANNOS, def_type.LOCAL_TYPE_ANNOS,
		def_const.CONST_ANNOS, def_const.LOCAL_CONST_ANNOS,
		def_var.VAR_ANNOS, def_var.LOCAL_VAR_ANNOS,
		def_func.FUNC_ANNOS, def_func.LOCAL_FUNC_ANNOS,
		typeexpr.FIELD_ANNOS, typeexpr.TYPE_EXPR_ANNOS,
		toplevel.IMPORT_ANNOS,
	))

