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
			error("@%s is not allowed on a %s" % (a['kind'], for_what), a['ti'])
			continue
		if a['kind'] in seen and a['kind'] not in attributes.REPEATABLE_ANNOS:
			error("duplicate @%s" % a['kind'], a['ti'])
			continue
		seen.append(a['kind'])
		res.append(do_annotation(a))
	return res

