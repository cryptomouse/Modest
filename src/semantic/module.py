# src/semantic/module.py
#
# Modules: translate, process_module, import, directives, resolution of entities.

import os
import re
import pathlib

from hlir import *
from error import *
from lexer import CmLexer
from parser import Parser, AST_VALUE_STRING
from common import settings
from annotations import (
	pop_anno, pop_annos, ast_annos_to_attributes, reject_unknown_annos,
	deprecated_ast_annos_to_attribute, OUTPUT_NAME_KEYS,
)
from symtab import Symtab
import resolver
from . import state


lexer = CmLexer()


parser = Parser()


def do_import(x):

	import_expr = do_value_immediate_string(x['expr'], ctx=None)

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


	abspath = get_import_abspath(impline, ext='.modest')
	if abspath == None:
		abspath = get_import_abspath(impline, ext='.m')

	if abspath == None:
		error("module %s not found" % impline, import_expr.ti)
		return None

	# recursive import protection
	err = False
	pos = 0
	kk = [abspath, state.cmodule.sourcename, _as]
	ii = len(state.import_stack) - 1
	while ii >= 0:
		im = state.import_stack[ii]
		if im[0] == abspath:
			err = True
			pos = ii
		ii -= 1
	if err:
		error("recursive import detected", x['ti'])
		print(colorize(state.cmodule.id, BOLD))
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

		for id_str, t in m.symtab.public_types.items():
			state.csymtab.type_add(id_str, t, is_public=is_public)

		for id_str, v in m.symtab.public_values.items():
			state.csymtab.value_add(id_str, v, is_public=is_public)

		state.cmodule.included_modules.append(m)
		y = StmtImport(impline, name=None, module=None, ti=x['ti'], include=True)
		y.is_public = is_public
		return y

	y = StmtImport(impline, _as, module=m, ti=x['ti'], include=False)

	state.cmodule.imports[_as] = y

	cinclude_anno = pop_anno(x['annos'].copy(), 'cinclude', keys=(None,))
	if cinclude_anno != None:
		cinclude = cinclude_anno.str()
		if cinclude != None:
			y.cinclude = cinclude

	return y


def do_directive(x) -> StmtDirective | None:
	if x['kind'] == 'pragma':
		return do_directive_pragma(x)

#	elif x['kind'] == 'module':
#		print("MODULE('%s')" % x['line']['str'])
#	elif x['kind'] == 'import':
#		y = do_import(x)
#	elif x['kind'] == 'include':
#		y = do_import(x)

	return None


def do_directive_pragma(x) -> StmtDirective | None:

	id = x['id']['str']
	args = x['args']

	# a pragma that only switches a setting still gets a node:
	# -mbackend=modest prints it back from there
	y = None
	if id == 'do_not_include':
		state.cmodule.addAttribute('do_not_include')
		y = StmtDirectivePragma(id, [], x['ti'])
	elif id == 'c_include':
		y = StmtDirectiveCInclude(args[0]['str'], x['ti'])
	elif id == 'c_no_print':
		state.cmodule.addAttribute('c_no_print')
		y = StmtDirectivePragma(id, [], x['ti'])
	elif id == 'feature':
		state.cmodule.addAttribute(args[0])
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
def define_directive(x):
	y = None
	if x['kind'] == 'module':
		do_directive_module(x)
	elif x['kind'] in ('import', 'include'):
		y = do_import(x)
	elif x['kind'] == 'pragma':
		y = do_directive(x)

	if y != None:
		y.nl = x['nl']
		if x.get('comment') != None:
			y.comment = do_stmt_comment(x['comment'])
	return y


# The comment at the head of the file, above everything, is the module's
# own: -mbackend=modest prints it first, apart from the defs
def define_comment(x):
	y = do_stmt_comment(x)
	if x.get('header'):
		state.cmodule.header_comment = y
		return None
	return y


def translate(abspath):
	log("\"%s\":" % abspath)
	log_push()
	assert(abspath != None)
	assert(abspath != "")

	if not os.path.exists(abspath):
		return None

	prev_builtin_current_file_dir = state.env_current_file_dir
	state.env_current_file_dir = os.path.dirname(abspath)

	tokens = lexer.run(abspath)
	ast = parser.parse(tokens)

	m = None
	if ast != None:
		idStr = pathlib.Path(abspath).stem
		m = process_module(idStr, abspath, ast)
		#m.prefix = m.id
		m.source_abspath = abspath

	state.env_current_file_dir = prev_builtin_current_file_dir

	log_pop()
	log("")
	return m


# `module "misc/crc32"`: the module's own name, written in its source so
# that every compilation that meets the module - its own and each of its
# importers' - names its symbols the same way.  It replaces the source
# basename as the prefix of public C/LLVM names (`misc_crc32_run`); file
# names (header, guard, -o) stay with the file (BUG#121).
MODULE_NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]*(/[A-Za-z_][A-Za-z0-9_]*)*')


def do_directive_module(x):
	name = x['line']['str']
	if not MODULE_NAME.fullmatch(name):
		error("bad module name \"%s\": expected identifiers separated by '/'" % name, x['line']['ti'])
		return
	# the name ends with the file's own: `module "geo/point"` lives in
	# `point.modest`, so the file can be found by the name and vice versa
	last = name.rsplit('/', 1)[-1]
	if last != state.cmodule.id:
		error("module name \"%s\" does not match the file name: expected it to end in \"%s\"" % (name, state.cmodule.id), x['line']['ti'])
		return
	state.cmodule.name = name
	if x.get('comment') != None:
		state.cmodule.header_comment = do_stmt_comment(x['comment'])
	state.global_prefix = name.replace('/', '_') + '_'


def process_module(idStr, sourcename, ast):

	prev_symtab = state.csymtab
	prev_module = state.cmodule
	prev_global_prefix = state.global_prefix

	state.global_prefix = idStr + '_'
	state.csymtab = Symtab(parent=state.builtinSymtab)
	state.cmodule = Module(id_str=idStr, ast=ast, symtab=state.csymtab, defs=[], sourcename=sourcename)

	import_builtin = StmtImport(impline="builtin", name="builtin", module=state.builtin_module, ti=builtin_ti, include=False)
	import_builtin.usecnt = 1
	# синтетический импорт: модуля 'builtin' на диске нет, и напечатанный
	# 'import "builtin"' не импортируется обратно ("module builtin not found")
	import_builtin.addAttribute('no_print')
	state.cmodule.imports["builtin"] = import_builtin

	# phase A: the entities
	resolver.collect_entities(ast, state.cmodule)

	# phase B: the imports & directives
	resolver.resolve_directives(state.cmodule)

	# phase C: the prototypes
	create_type_and_func_prototypes()

	# phase D: the outlines
	resolver.resolve_outlines(state.cmodule)

	# phase E: the bodies
	resolver.resolve_bodies(state.cmodule)

	# defs in source order, whatever order the entities were resolved in:
	# -mbackend=modest prints the module back from them
	for entity in state.cmodule.entities:
		if entity.hlir != None:
			state.cmodule.defs.append(entity.hlir)

	m = state.cmodule

	state.cmodule = prev_module
	state.csymtab = prev_symtab
	state.global_prefix = prev_global_prefix

	for k in m.imports:
		imp = m.imports[k]
		if imp.usecnt == 0:
			warning("unised import", imp.ti)

	return m


# Every global type gets its prototype, every function its value with an
# incomplete type: a pointer needs no more than that, and the lookups
# fill them on demand.
def create_type_and_func_prototypes():
	protos = []
	for entity in state.cmodule.entities:
		if entity.kind == 'type':
			definition = def_type1(entity.ast, read_deprecated=False)
			protos.append((entity, definition))
		elif entity.kind == 'func':
			definition = def_func1(entity.ast, read_deprecated=False)
			protos.append((entity, definition.value))
		else:
			continue
		definition.entity = entity

	# @deprecated applies to every use, the ones above the definition too,
	# so it is read before any is resolved - but after every prototype is
	# in place: its message may name a constant, resolved on demand
	#   @deprecated(why) type Old = Int32   // why: const why = "use New"
	for entity, target in protos:
		ctx = save_context()
		enter_entity(entity)
		deprecated_ast_annos_to_attribute(target, entity.ast['annos'])
		restore_context(ctx)


# A definition may be resolved from the middle of another one; it must not
# see that one's state, nor leave its own behind:
#   const c1 = sum(1, c0)   // sum's signature is built with cdef = sum, not c1
def save_context():
	return (state.cmodule, state.csymtab, state.cdef, state.cfunc, state.loop_depth)


def restore_context(ctx):
	state.cmodule, state.csymtab, state.cdef, state.cfunc, state.loop_depth = ctx


def enter_entity(entity):
	state.cmodule = entity.module
	state.csymtab = entity.module.symtab
	state.cdef = None
	state.cfunc = None
	state.loop_depth = 0


# what resolving an entity means, for resolver.define
def define_entity(entity):
	if entity.kind == 'directive':
		return define_directive(entity.ast)
	if entity.kind == 'comment':
		return define_comment(entity.ast)
	if entity.kind == 'func':
		resolver.resolve_signature(entity)
	ctx = save_context()
	enter_entity(entity)
	df = def_global(entity.ast)
	restore_context(ctx)
	return df


# the signature of a function, for resolver.define_signature
def define_func_signature(entity):
	ctx = save_context()
	enter_entity(entity)
	fn = state.csymtab.value_get(entity.name)
	if fn.type.is_incompleted():
		state.cdef = fn.definition
		build_func_type(entity.ast, fn)
	restore_context(ctx)


resolver.define = define_entity


resolver.define_signature = define_func_signature


# Returns the definition, or None if it went bad
def def_global(x):
	kind = x['kind']

	log("define %s %s" % (kind, x['id']['str']))  # for verbose mode

	ast_annos = []
	if 'annos' in x and x['annos'] != None:
		ast_annos = x['annos'].copy()

	df = None
	if kind == 'type': df = def_type_global(x, ast_annos)
	elif kind == 'const': df = def_const_global(x, ast_annos)
	elif kind == 'func': df = def_func2(x, ast_annos)
	elif kind == 'var': df = def_var_global(x, ast_annos)

	assert(df != None)
	if df.is_stmt_bad():
		return None

	df.annotations = x.get('annos') or []

	# handle common annotations for all definitions

	extern_annos = pop_annos(ast_annos, 'extern', OUTPUT_NAME_KEYS)
	alias_annos = pop_annos(ast_annos, 'alias', OUTPUT_NAME_KEYS)
	if extern_annos != [] and alias_annos != []:
		error("@extern and @alias cannot be used together", alias_annos[0].ti)
	elif extern_annos != []:
		def_add_annotation_extern(df, extern_annos, x)
	elif alias_annos != []:
		def_add_annotation_alias(df, alias_annos, x)

	allowed_annos = ('c_no_print', 'used', 'unused')
	ast_annos_to_attributes(df, ast_annos, allowed_annos)

	reject_unknown_annos(ast_annos)

	if get_access_level(x) == HLIR_ACCESS_LEVEL_PUBLIC or df.is_stmt_def_type():
		df.id.prefix = state.global_prefix

	if 'comment' in x and x['comment'] != None:
		df.comment = do_stmt_comment(x['comment'])

	return df


# получает строку импорта (и неявно глобальный контекст)
# и возвращает полный путь к модулю
def get_import_abspath(s, ext='.modest'):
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
		full_name = os.path.join(settings['lib'], fname)

	if not os.path.exists(full_name):
		return None

	return os.path.abspath(full_name)


# sibling modules last: see __init__.py
from .expr import do_value_immediate_string
from .stmt import do_stmt_comment
from .definition import (
	build_func_type, def_const_global, def_func1, def_func2, def_type1,
	def_type_global, def_var_global, get_access_level,
)
from .attrs import def_add_annotation_alias, def_add_annotation_extern
