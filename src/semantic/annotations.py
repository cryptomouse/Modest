# src/semantic/annotations.py

from error import error
from . import expr


# Аннотация -> dict с ее аргументами в виде HLIR Value. Безымянный
# аргумент - не больше одного и только первым:
#   @used                         ->  {'annotation': 'used', 'arg': None, 'named_args': {}}
#   @fraction(16)                 ->  {..., 'arg': <16>, 'named_args': {}}
#   @alias("abs", backend="c11")  ->  {..., 'arg': <"abs">, 'named_args': {'backend': <"c11">}}
# Аргумент с ошибкой остается как ValueBad
def do_annotation(ast_annotation):
	kind = ast_annotation['kind']
	arg = None
	named_args = {}
	for i, ast_arg in enumerate(ast_annotation['args']):
		if ast_arg['key'] == None:
			if i > 0:
				error("@%s: arguments after the first must be named, like key=value" % kind, ast_arg['ti'])
				continue
			arg = expr.do_value(ast_arg['value'], ctx=None)
			continue
		key = ast_arg['key']['str']
		if key in named_args:
			error("duplicate argument '%s' in @%s" % (key, kind), ast_arg['ti'])
			continue
		named_args[key] = expr.do_value(ast_arg['value'], ctx=None)
	return {
		'annotation': kind,
		'arg': arg,
		'named_args': named_args,
	}


# TODO: повтор аннотации не проверяется - @used @used дает две записи
def do_annotations(ast_annotations):
	return [do_annotation(a) for a in ast_annotations]


# Применяет разобранные аннотации (do_annotations) к объекту HLIR
# TODO: пока ничего не делает
def apply_annotations(obj, annos):
	pass

