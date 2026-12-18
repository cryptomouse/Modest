# src/semantic/attributes.py
#
# Что значат аннотации определений и какими атрибутами HLIR они
# становятся: размещение (@section, @alignment), имена в выводе (@alias,
# @extern), @deprecated. На входе - аннотации, уже разобранные
# annotations.do_annotations.

#
# Из модулей semantic ничего не импортирует: def_* читают его константы
# при загрузке (TYPE_ANNOS = attributes.COMMON_ANNOS + ...), и он должен
# быть загружен целиком при любом порядке импорта.

from error import error
from parser import AST_VALUE_UNDEFINED


# Аннотации, общие для всех глобальных определений (def_set_common).
# Аннотации глобальных определений разбираются и ставятся на определение
# в фазе C, на прототипах (toplevel.annotate)
COMMON_ANNOS = ('alias', 'extern', 'used', 'unused', 'c_no_print', 'deprecated')

# Могут повторяться - по одной на бэкенд (def_set_output_names):
#   @extern("cName", backend="c11") @extern("llName", backend="llvm")
REPEATABLE_ANNOS = ('alias', 'extern')

# def_set_placement; у всех глобальных определений, кроме типа
PLACEMENT_ANNOS = ('section', 'alignment')

# Бэкенды (из -mbackend), у которых есть выходные имена символов
OUTPUT_NAME_BACKENDS = ['c11', 'llvm']


# Все аннотации глобального определения -> атрибуты самого определения.
# x - AST определения: есть ли у него тело, видно только там.
# flags - флаги его вида сверх общих (def_func.FUNC_FLAGS, ...)
def def_set_global(df, annos, x, flags):
	kind = x['kind']
	# `type T` без @extern - уже ошибка (def_type.def_type_extern), его
	# @alias - только ее следствие:  @alias("X") type T
	if kind == 'type' and x['is_decl'] and _find_all(annos, 'extern') == []:
		return
	def_set_common(df, annos, x)
	if kind != 'type':
		def_set_placement(df, annos)
	set_flags(df, annos, flags)


# Общее для всех глобальных определений: имена в выводе, флаги, @deprecated
def def_set_common(df, annos, x):
	def_set_linkage(df, annos, x)
	set_flags(df, annos, ('c_no_print', 'used', 'unused'))
	def_set_deprecated(df, annos)


# @alignment(N) и @section("name", alignment=N) на определении. Именованный
# alignment= - сокращение для отдельной @alignment, ради одной аннотации там,
# где нужны обе:
#   @section(".dma", alignment=32)  ==  @section(".dma") @alignment(32)
# Если указаны оба, побеждает отдельная @alignment (их совпадение
# пока не проверяется)
def def_set_placement(df, annos):
	alignment = None

	section = find(annos, 'section')
	if section != None:
		if str_of(section['arg']) != None:
			df.addAttribute("section", section['arg'])
		alignment = int_of(section['named_args'].get('alignment'))

	alignment_anno = find(annos, 'alignment')
	if alignment_anno != None and int_of(alignment_anno['arg']) != None:
		alignment = alignment_anno['arg']

	if alignment != None:
		df.addAttribute("alignment", alignment)


# @deprecated и @deprecated("message"): значение атрибута - сообщение или None
def def_set_deprecated(df, annos):
	a = find(annos, 'deprecated')
	if a == None:
		return
	df.addAttribute('deprecated', str_of(a['arg']))


# @extern и @alias, общие для всех глобальных определений
def def_set_linkage(df, annos, x):
	extern_annos = _find_all(annos, 'extern')
	alias_annos = _find_all(annos, 'alias')
	if extern_annos != [] and alias_annos != []:
		error("@extern and @alias cannot be used together", alias_annos[0]['ti'])
	elif extern_annos != []:
		def_set_extern(df, extern_annos, x)
	elif alias_annos != []:
		def_set_alias(df, alias_annos, x)


# @alias("name")                  - имя для всех бэкендов
# @alias("name", backend="llvm")  - для одного; таких может быть несколько
# @alias переименовывает то, что определено здесь
def def_set_alias(df, alias_annos, x):
	if not def_has_body(df, x):
		error("@alias on a declaration, use @extern for a symbol defined elsewhere", alias_annos[0]['ti'])
		return

	def_set_output_names(df, alias_annos)


# @extern                          - символ под своим именем
# @extern("name")                  - под другим именем
# @extern("name", backend="llvm")  - для одного бэкенда
# @extern объявляет то, что определено снаружи: тела у него нет
def def_set_extern(df, extern_annos, x):
	if def_has_body(df, x):
		# у var это уже отловил def_var_common ("initializer in extern variable definition")
		if not df.is_stmt_def_var():
			error("@extern on a definition, use @alias to rename a symbol defined here", extern_annos[0]['ti'])
		return

	df.addAttribute("extern")
	df.id.common = df.id.str

	# голый @extern имени не задает
	named = [a for a in extern_annos if a['arg'] != None or a['named_args'] != {}]
	if len(named) < len(extern_annos) and len(extern_annos) > 1:
		error("bare @extern together with a named one", extern_annos[0]['ti'])
	def_set_output_names(df, named)


# @alias у поля - имя поля в выводе, по тем же правилам, что у определений
def field_set_alias(f, annos):
	def_set_output_names(f, _find_all(annos, 'alias'))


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
				error("duplicate @%s without a backend" % a['annotation'], a['ti'])
			else:
				error("duplicate @%s for backend '%s'" % (a['annotation'], backend), a['ti'])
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
def parse_output_name(a):
	name = str_of(a['arg'])
	if name == None:
		return None

	backend = str_of(a['named_args'].get('backend'))
	if backend != None and backend not in OUTPUT_NAME_BACKENDS:
		error("unknown backend in @%s, expected \"c11\" or \"llvm\"" % a['annotation'], a['ti'])
		return None

	return (name, backend)


# Хелперы

# Есть ли у определения тело: у функции - блок, у var/const - инициализатор,
# у типа - всегда (правая часть). Без тела это декларация.
# Смотрим в AST: var без инициализатора к этому моменту уже получил
# значение по умолчанию
def def_has_body(df, x):
	if df.is_stmt_def_func():
		return x['stmt'] != None
	if df.is_stmt_def_var() or df.is_stmt_def_const():
		return x['init_value']['kind'] != AST_VALUE_UNDEFINED
	if df.is_stmt_def_type():
		return not x['is_decl']
	return True


# Первая аннотация kind из разобранных (annotations.do_annotations); None, если ее нет
def find(annos, kind):
	for a in annos:
		if a['annotation'] == kind:
			return a
	return None


def _find_all(annos, kind):
	return [a for a in annos if a['annotation'] == kind]


# Аннотации-флаги -> атрибуты:  @used  ->  x.addAttribute('used', {})
def set_flags(x, annos, kinds):
	for a in annos:
		if a['annotation'] in kinds:
			x.addAttribute(a['annotation'], {})


# Строка из значения аргумента; None, если это не строковая константа.
# Типизированная строка к этому времени - массив символов:
#   const nm: Str8 = "ab"   ->   [Char8 'a', Char8 'b']
def str_of(v):
	if v == None or v.is_bad() or not v.is_immediate():
		return None
	if v.type.is_string():
		return v.asset
	if v.type.is_array_of_char() and isinstance(v.asset, list):
		return ''.join(chr(int(ch.asset)) for ch in v.asset)
	return None


# Значение аргумента, если это целая константа, иначе None
def int_of(v):
	if v == None or v.is_bad() or not v.is_immediate() or not v.type.is_integral():
		return None
	return v

