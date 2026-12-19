# src/semantic/toplevel.py
#
# Modules: translate, process_module, import, directives, resolution of items.

import os
import re
import pathlib

from hlir import *
from error import *
from lexer import CmLexer
from parser import Parser, AST_VALUE_STRING
from settings import get_setting
from . import (
	annotations, attributes, def_const, def_func, def_type, def_var, define, expr,
	resolver, state, statement,
)
from .module import SemModule, sem_of
from .symtab import Symtab


lexer = CmLexer()
parser = Parser()


def translate(abspath):
	log("\"%s\":" % abspath)
	log_push()
	assert(abspath != None)
	assert(abspath != "")

	if not os.path.exists(abspath):
		return None

	prev_file_dir = state.env_current_file_dir
	state.env_current_file_dir = os.path.dirname(abspath)

	tokens = lexer.run(abspath)
	ast = parser.parse(tokens)

	m = None
	if ast != None:
		idStr = pathlib.Path(abspath).stem
		m = process_module(idStr, abspath, ast)

	state.env_current_file_dir = prev_file_dir

	log_pop()
	log("")
	return m


def process_module(idStr, sourcename, ast):
	prev_symtab = state.csymtab
	prev_sem = state.csem
	prev_global_prefix = state.global_prefix

	state.global_prefix = idStr + '_'
	state.csymtab = Symtab(parent=state.builtinSymtab)
	m = Module(id_str=idStr, sourcename=sourcename)
	state.csem = SemModule(m, state.csymtab)
	state.sem_modules[m] = state.csem

	import_builtin = StmtImport(impline="builtin", name="builtin", module=state.builtin_module, ti=builtin_ti, include=False)
	state.csem.used_imports.add(id(import_builtin))
	# синтетический импорт: модуля 'builtin' на диске нет, и напечатанный
	# 'import "builtin"' не импортируется обратно ("module builtin not found")
	import_builtin.addAttribute('no_print')
	state.csem.hlir.imports["builtin"] = import_builtin

	# phase A: the items
	# Фаза A не создаёт HLIR.
	# Она создаёт Item: служебный объект resolver'а, по одному на каждый элемент файла (определение, директиву, комментарий)
	state.csem.resolver = resolver.Resolver(state.csem)
	resolver.collect_items(state.csem.resolver, ast)

	# phase B: the imports & directives
	resolver.resolve_directives(state.csem.resolver)

	# phase C: the prototypes and the annotations
	# 1. Если имя уже занято, выдаётся ошибка переопределения, и прототип не создаётся.
	# 2. def_func.def_func_proto создаёт ValueFunc с неполным типом Type(ti) и StmtDefFunc
	# и кладёт значение в symtab
	# 3. Когда прототипы готовы у всех определений, annotate разбирает аннотации
	create_prototypes()

	# phase D: the outlines
	# Здесь уже резолвятся все определения, кроме тел функций.
	# Они могут ссылаться друг на друга, но не на тела.
	# Если же нам потребовался вызов функции в compile time (например для константы),
	# то ее тело по требованию резолвится тоже здесь (в phase D)
	resolver.resolve_outlines(state.csem.resolver)

	# phase E: the bodies
	resolver.resolve_bodies(state.csem.resolver)

	# defs in source order, whatever order the items were resolved in:
	# -mbackend=modest prints the module back from them
	for item in state.csem.resolver.items:
		if item.hlir != None:
			state.csem.hlir.defs.append(item.hlir)

	# the items hold the AST; nothing resolves in this module any more
	state.csem.resolver = None

	for imp in m.imports.values():
		imp.is_used = id(imp) in state.csem.used_imports
		if not imp.is_used:
			warning("unused import", imp.ti)

	state.csem = prev_sem
	state.csymtab = prev_symtab
	state.global_prefix = prev_global_prefix

	return m


# Every global definition gets its prototype: a type - an incomplete
# type, a function - its value with an incomplete type, a constant or a
# variable - its value with an incomplete type.  A pointer needs no more than
# that, and the lookups fill them on demand.
#
# A name taken already (by an include, a builtin, a definition above)
# gives no prototype: the one below is the redefinition, whatever kind
# either of them is:
#   const f = 1
#   func f() -> Int32 {...}   // error: redefinition of 'f'
# A function reports it here, a constant or a variable - its definition
def create_prototypes():
	log("# create_prototypes:")
	r = state.csem.resolver
	for item in r.items:
		k = item.kind
		if k == resolver.ITEM_KIND_TYPE:
			item.proto = def_type.def_type_proto(item.ast)

		elif k == resolver.ITEM_KIND_FUNC:
			if state.csymtab.value_get(item.name, shallow=True) != None:
				define.error_redefinition(item.ast)
				continue
			item.proto = def_func.def_func_proto(item.ast)

		elif k in (resolver.ITEM_KIND_CONST, resolver.ITEM_KIND_VAR):
			if r.item_table.get(item.name) is not item:
				continue
			if state.csymtab.value_get(item.name) != None:
				continue
			if k == resolver.ITEM_KIND_CONST:
				item.proto = def_const.def_const_proto(item.ast)
			elif k == resolver.ITEM_KIND_VAR:
				item.proto = def_var.def_var_proto(item.ast)

		else:
			continue

		r.item_by_def[id(item.proto)] = item

	# The annotations go onto the prototypes once every prototype is in
	# place: an argument may name a constant, resolved on demand.  They are
	# there before any use is resolved - @deprecated applies to every use,
	# the ones above the definition too:
	#   @deprecated(why) type Old = Int32   // why: const why = "use New"
	for item in r.items:
		if item.proto != None:
			annotate(item)


# The annotations of a global definition: parsed and set on its prototype
# (attributes.def_set_global) once - in phase C, or earlier if the
# definition is resolved on demand before its turn.  The arguments are
# read with cdef = the prototype: a constant named there becomes its
# dependency.  While they are read the item counts as resolving, so an
# argument that needs the definition itself is a cycle:
#   @alignment(sizeof(buf)) var buf: [8]Word8   ->   'buf' depends on itself
# Returns them parsed: a definition without a prototype (its name was
# taken) sets them itself
def annotate(item):
	if item.annos != None:
		return item.annos

	allowed, flags, for_what = _item_annos(item.kind)
	ctx = _save_context()
	_enter_item(item)
	state.cdef = item.proto

	mark = item.state == resolver.ITEM_UNRESOLVED
	if mark:
		item.state = resolver.ITEM_RESOLVING
		item.module.resolver.resolving_stack.append(item)

	item.annos = annotations.do_annotations(item.ast['annos'], allowed, for_what)
	if item.proto != None:
		attributes.def_set_global(item.proto, item.annos, item.ast, flags)

	if mark:
		item.module.resolver.resolving_stack.pop()
		item.state = resolver.ITEM_UNRESOLVED

	_restore_context(ctx)
	return item.annos


# what resolving an item means, for resolver.resolve_item: its HLIR
# (StmtDef*, StmtComment, StmtImport, ...), or None if it gives nothing to
# defs: it went bad, or it is `module` or the header comment, or a
# function redefined (create_prototypes has reported it)
def define_item(item):
	if item.kind == resolver.ITEM_KIND_DIRECTIVE:
		return do_directive(item.ast)
	if item.kind == resolver.ITEM_KIND_COMMENT:
		return do_comment(item.ast)
	if item.kind == resolver.ITEM_KIND_FUNC:
		if item.proto == None:
			return None
		resolver.resolve_signature(item)
	annos = annotate(item)
	ctx = _save_context()
	_enter_item(item)
	df = def_global(item.ast, annos, item.proto)
	_restore_context(ctx)
	return df


# the signature of a function, for resolver.resolve_signature
def define_func_signature(item):
	if item.proto == None:
		return
	ctx = _save_context()
	_enter_item(item)
	fn = state.csymtab.value_get(item.name)
	if fn.type.is_incompleted():
		state.cdef = fn.definition
		def_func.build_func_type(item.ast, fn)
	_restore_context(ctx)


# Returns the definition, or None if it went bad.  proto - its prototype
# with the annotations set (annotate); annos - them parsed, for a
# constant or a variable without one
def def_global(x, annos, proto):
	kind = x['kind']

	log("define %s %s" % (kind, x['id']['str']))  # for verbose mode
	log("def_global %s %s" % (kind, x['id']['str']))

	df = None
	if kind == 'type': df = def_type.def_type_global(x)
	elif kind == 'const': df = def_const.def_const_global(x, annos, proto)
	elif kind == 'func': df = def_func.def_func_global(x)
	elif kind == 'var': df = def_var.def_var_global(x, annos, proto)

	assert(df != None)
	if df.is_stmt_bad():
		return None

	df.annotations = x.get('annos') or []

	# атрибуты определения уже все на месте (@extern, @used - выше)
	if df.is_stmt_def_const():
		df.required_symbol = def_const.const_requires_symbol(df)

	if define.get_access_level(x) == HLIR_ACCESS_LEVEL_PUBLIC or df.is_stmt_def_type():
		df.id.prefix = state.global_prefix

	if 'comment' in x and x['comment'] != None:
		df.comment = statement.do_stmt_comment(x['comment'])

	return df




def do_import(x):

	import_expr = expr.do_value_immediate_string(x['expr'], ctx=None)

	if import_expr.is_bad():
		return None

	# Literal string to python string
	impline = import_expr.asset
	#log('do_import("%s")' % impline)

	_as = None
	if x['as'] != None:
		_as = x['as']['str']
	else:
		_as = os.path.basename(impline)


	abspath = _get_import_abspath(impline, ext='.modest')
	if abspath == None:
		abspath = _get_import_abspath(impline, ext='.m')

	if abspath == None:
		error("module %s not found" % impline, import_expr.ti)
		return None

	# recursive import protection
	err = False
	pos = 0
	kk = [abspath, state.csem.hlir.sourcename, _as]
	ii = len(state.import_stack) - 1
	while ii >= 0:
		im = state.import_stack[ii]
		if im[0] == abspath:
			err = True
			pos = ii
		ii -= 1
	if err:
		error("recursive import detected", x['ti'])
		print(colorize(state.csem.hlir.id, BOLD))
		j = pos
		while j < len(state.import_stack):
			print("    " * (j-pos) + "`-> %s (from '%s')" % (colorize(state.import_stack[j][2], BOLD), state.import_stack[j][1]))
			j += 1
		fatal("recursive import detected '%s'" % abspath)
	state.import_stack.append(kk)


	m = None

	# Seek in global modules pool
	if abspath in state.modules:
		m = state.modules[abspath]

	is_include_form = x['is_include']

	if m == None:
		m = translate(abspath)
		state.modules[abspath] = m

		if m == None:
			fatal("cannot import module")

		if m.hasAttribute('c_no_print'):
			for xx in m.defs:
				xx['annos'].append('c_no_print')

	# recursive import protection
	state.import_stack.remove(kk)

	if is_include_form:
		# INCLUDE: m's exports enter our namespace; only `public include`
		# passes them on to whoever includes or imports us
		#   b: public func f    a: include "./b"    c: include "./a"
		#   c sees f only if a says `public include "./b"`
		is_public = x['access_modifier'] == HLIR_ACCESS_LEVEL_PUBLIC

		for id_str, t in sem_of(m).symtab.public_types.items():
			state.csymtab.type_add(id_str, t, is_public=is_public)

		for id_str, v in sem_of(m).symtab.public_values.items():
			state.csymtab.value_add(id_str, v, is_public=is_public)

		state.csem.hlir.included_modules.append(m)
		y = StmtImport(impline, name=None, module=None, ti=x['ti'], include=True)
		y.is_public = is_public
		return y

	y = StmtImport(impline, _as, module=m, ti=x['ti'], include=False)

	state.csem.hlir.imports[_as] = y

	annos = annotations.do_annotations(x['annos'], ('cinclude',), 'import')
	cinclude = attributes.find(annos, 'cinclude')
	if cinclude != None and attributes.str_of(cinclude['arg']) != None:
		y.cinclude = attributes.str_of(cinclude['arg'])

	return y


def do_directive_pragma(x) -> StmtDirective | None:
	id = x['id']['str']
	args = x['args']

	# a pragma that only switches a setting still gets a node:
	# -mbackend=modest prints it back from there
	y = None
	if id == 'do_not_include':
		state.csem.hlir.addAttribute('do_not_include')
		y = StmtDirectivePragma(id, [], x['ti'])
	elif id == 'c_include':
		y = StmtDirectiveCInclude(args[0]['str'], x['ti'])
	elif id == 'c_no_print':
		state.csem.hlir.addAttribute('c_no_print')
		y = StmtDirectivePragma(id, [], x['ti'])
	elif id == 'feature':
		state.csem.hlir.addAttribute(args[0])
	elif id == 'unsafe':
		# Deprecated for now: `unsafe(...)` at the use site is marker
		# enough, and a module-wide permission written into nearly every
		# file was noise.  Kept as a directive so that it still parses and
		# round-trips, and may come back once the language settles.
		warning("'pragma unsafe' is deprecated: 'unsafe(...)' no longer needs it", x['ti'])
		y = StmtDirectivePragma(id, [], x['ti'])
	elif id == 'prefix':
		if args[0]['kind'] != AST_VALUE_STRING:
			error("expected string literal", args[0]['ti'])
			return None
		prefix = args[0]['str']
		state.global_prefix = prefix
		y = StmtDirectivePragma(id, [prefix], x['ti'])
	else:
		error("unknown pragma '%s'" % id, x['ti'])

	return y


# A directive (import, include, pragma) goes into the module's defs with
# the blank lines and the comment above it, and keeps its place there, so
# that -mbackend=modest prints the head of a file back as it was written:
#   pragma do_not_include  // why
#   include "libc/stdio"
# All of them are resolved in phase B of process_module: the parser refuses
# a directive below a definition, so the head of the file is all there is.
# Returns its StmtImport / StmtDirective*, or None if there is nothing to
# print (`module`, `pragma feature`) or it went bad.
def do_directive(x):
	y = None
	if x['kind'] == 'module':
		_do_directive_module(x)
	elif x['kind'] in ('import', 'include'):
		y = do_import(x)
	elif x['kind'] == 'pragma':
		y = do_directive_pragma(x)

	if y != None:
		y.nl = x['nl']
		if x.get('comment') != None:
			y.comment = statement.do_stmt_comment(x['comment'])
	return y


# The comment at the head of the file, above everything, is the module's
# own: -mbackend=modest prints it first, apart from the defs
def do_comment(x):
	y = statement.do_stmt_comment(x)
	if x.get('header'):
		state.csem.hlir.header_comment = y
		return None
	return y




def _do_directive_module(x):
	# `module "misc/crc32"`: the module's own name, written in its source so
	# that every compilation that meets the module - its own and each of its
	# importers' - names its symbols the same way.  It replaces the source
	# basename as the prefix of public C/LLVM names (`misc_crc32_run`); file
	# names (header, guard, -o) stay with the file (BUG#121).
	MODULE_NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]*(/[A-Za-z_][A-Za-z0-9_]*)*')

	name = x['line']['str']
	if not MODULE_NAME.fullmatch(name):
		error("bad module name \"%s\": expected identifiers separated by '/'" % name, x['line']['ti'])
		return
	# the name ends with the file's own: `module "geo/point"` lives in
	# `point.modest`, so the file can be found by the name and vice versa
	last = name.rsplit('/', 1)[-1]
	if last != state.csem.hlir.id:
		error("module name \"%s\" does not match the file name: expected it to end in \"%s\"" % (name, state.csem.hlir.id), x['line']['ti'])
		return
	state.csem.hlir.name = name
	if x.get('comment') != None:
		state.csem.hlir.header_comment = statement.do_stmt_comment(x['comment'])
	state.global_prefix = name.replace('/', '_') + '_'


# получает строку импорта (и неявно глобальный контекст)
# и возвращает полный путь к модулю
def _get_import_abspath(s, ext='.modest'):
	fname = s + ext

	local_name = fname
	if state.env_current_file_dir != "":
		local_name = os.path.join(state.env_current_file_dir, fname)

	full_name = ''

	is_local = fname[0] == '.'
	if is_local:
		full_name = local_name
	elif os.path.exists(local_name):
		full_name = local_name
	else:
		full_name = os.path.join(get_setting('lib'), fname)

	if not os.path.exists(full_name):
		return None

	return os.path.abspath(full_name)


# A definition may be resolved from the middle of another one; it must not
# see that one's state, nor leave its own behind:
#   const c1 = sum(1, c0)   // sum's signature is built with cdef = sum, not c1
def _save_context():
	return (state.csem, state.csymtab, state.cdef, state.cfunc, state.loop_depth)


def _restore_context(ctx):
	state.csem, state.csymtab, state.cdef, state.cfunc, state.loop_depth = ctx


def _enter_item(item):
	state.csem = item.module
	state.csymtab = item.module.symtab
	state.cdef = None
	state.cfunc = None
	state.loop_depth = 0


# what annotations a global definition may have, which of them are its
# flags (attributes.def_set_global), and its name in errors.
# A function, not a dict: resolver imports this module, so its constants
# are not there yet while this one loads
def _item_annos(kind):
	if kind == resolver.ITEM_KIND_TYPE:
		return def_type.TYPE_ANNOS, def_type.TYPE_FLAGS, 'type'
	if kind == resolver.ITEM_KIND_CONST:
		return def_const.CONST_ANNOS, def_const.CONST_FLAGS, 'constant'
	if kind == resolver.ITEM_KIND_VAR:
		return def_var.VAR_ANNOS, def_var.VAR_FLAGS, 'variable'
	assert kind == resolver.ITEM_KIND_FUNC, kind
	return def_func.FUNC_ANNOS, def_func.FUNC_FLAGS, 'function'

