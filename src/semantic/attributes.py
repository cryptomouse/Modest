# src/semantic/attributes.py
#
# Что значат аннотации определений и какими атрибутами HLIR они
# становятся: размещение (@section, @alignment), имена в выводе (@alias,
# @extern), @deprecated. Снять аннотацию со списка и разобрать ее
# аргументы - механизм, он в annotations.

from error import error
from . import annotations, define, expr


# Бэкенды (из -mbackend), у которых есть выходные имена символов
OUTPUT_NAME_BACKENDS = ['c11', 'llvm']

# аргументы @extern и @alias: ("name", backend="llvm")
OUTPUT_NAME_KEYS = (None, 'backend')


# @alignment(N) и @section("name", alignment=N) на определении. Именованный
# alignment= - сокращение для отдельной @alignment, ради одной аннотации там,
# где нужны обе:
#   @section(".dma", alignment=32)  ==  @section(".dma") @alignment(32)
# Если указаны оба, побеждает отдельная @alignment (их совпадение
# пока не проверяется)
def def_set_placement(df, ast_annos):
	alignment = None

	section_anno = annotations.pop_anno(ast_annos, 'section', keys=(None, 'alignment'))
	if section_anno != None:
		if section_anno.str(what="the section name") != None:
			df.addAttribute("section", expr.do_value(section_anno.value(), ctx=None))
		if section_anno.has('alignment'):
			alignment = section_anno.int_value('alignment')

	alignment_anno = annotations.pop_anno(ast_annos, 'alignment', keys=(None,))
	if alignment_anno != None:
		x = alignment_anno.int_value()
		if x != None:
			alignment = x

	if alignment != None:
		df.addAttribute("alignment", alignment)


# @deprecated и @deprecated("message"): значение атрибута - сообщение или None
def def_set_deprecated(x, ast_annos):
	a = annotations.pop_anno(ast_annos, 'deprecated', keys=(None,))
	if a == None:
		return
	x.addAttribute('deprecated', a.str(required=False))


# @extern и @alias, общие для всех глобальных определений. ast - AST
# определения: есть ли у него тело, видно только там
def def_set_linkage(df, ast_annos, ast):
	extern_annos = annotations.pop_annos(ast_annos, 'extern', OUTPUT_NAME_KEYS)
	alias_annos = annotations.pop_annos(ast_annos, 'alias', OUTPUT_NAME_KEYS)
	if extern_annos != [] and alias_annos != []:
		error("@extern and @alias cannot be used together", alias_annos[0].ti)
	elif extern_annos != []:
		def_set_extern(df, extern_annos, ast)
	elif alias_annos != []:
		def_set_alias(df, alias_annos, ast)


# @alias("name")                  - имя для всех бэкендов
# @alias("name", backend="llvm")  - для одного; таких может быть несколько
# @alias переименовывает то, что определено здесь
def def_set_alias(x, alias_annos, ast):
	if not define.def_has_body(x, ast):
		error("@alias on a declaration, use @extern for a symbol defined elsewhere", alias_annos[0].ti)
		return

	def_set_output_names(x, alias_annos)


# @extern                          - символ под своим именем
# @extern("name")                  - под другим именем
# @extern("name", backend="llvm")  - для одного бэкенда
# @extern объявляет то, что определено снаружи: тела у него нет
def def_set_extern(x, extern_annos, ast):
	if define.def_has_body(x, ast):
		# у var это уже отловил def_var_common ("initializer in extern variable definition")
		if not x.is_stmt_def_var():
			error("@extern on a definition, use @alias to rename a symbol defined here", extern_annos[0].ti)
		return

	x.addAttribute("extern")
	x.id.common = x.id.str

	# голый @extern имени не задает
	named = [a for a in extern_annos if a.args != {}]
	if len(named) < len(extern_annos) and len(extern_annos) > 1:
		error("bare @extern together with a named one", extern_annos[0].ti)
	def_set_output_names(x, named)


# @alias у поля - имя поля в выводе, по тем же правилам, что у определений
def field_set_alias(f, ast_annos):
	def_set_output_names(f, annotations.pop_annos(ast_annos, 'alias', OUTPUT_NAME_KEYS))


# Общая часть @alias и @extern: каждая аннотация задает имя для своего
# бэкенда (или общее), повторяться для одного и того же они не могут
def def_set_output_names(x, output_annos):
	seen = []
	for a in output_annos:
		r = parse_output_name(a)
		if r == None:
			continue

		name, backend = r
		if backend in seen:
			if backend == None:
				error("duplicate @%s without a backend" % a.kind, a.ti)
			else:
				error("duplicate @%s for backend '%s'" % (a.kind, backend), a.ti)
			continue
		seen.append(backend)

		if backend == None:
			x.id.common = name
		elif backend == 'c11':
			x.id.c_alias = name
		elif backend == 'llvm':
			x.id.llvm_alias = name


# Разбирает @alias/@extern: ("name") или ("name", backend="c11"|"llvm").
# Возвращает (name, backend) - backend None, если имя общее, - или None
def parse_output_name(args):
	name = args.str(what="the symbol name")
	backend = args.str('backend', required=False)
	if not args.ok:
		return None

	if backend != None and backend not in OUTPUT_NAME_BACKENDS:
		error("unknown backend in @%s, expected \"c11\" or \"llvm\"" % args.kind, args.value('backend')['ti'])
		return None

	return (name, backend)

