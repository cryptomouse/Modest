# src/semantic/attrs.py
#
# Annotations of definitions: placement, alignment, alias, extern, attributes.

from hlir import *
from error import *
from parser import AST_VALUE_UNDEFINED
from annotations import pop_anno, def_set_output_names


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


# sibling modules last: see __init__.py
from .expr import do_value
