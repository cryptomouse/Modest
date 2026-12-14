# src/backend/modest.py
#
# -mbackend=modest: the module printed back as Modest source.  Types and
# expressions are printed by printer.py; here are the statements, the
# definitions and the file.

import os

from hlir import *
from settings import get_setting
from error import fatal
import printer
from printer import *

f = None

# уровень отступа печатаемого оператора; выражение в нем принтер печатает
# от этого уровня (indent=indent_level), свою вложенность добавляет сам
indent_level = 0


def output_open(fname):
	global f
	dirname = os.path.dirname(fname)
	if dirname != '':
		os.makedirs(dirname, exist_ok=True)
	f = open(fname, "w", encoding=get_setting('backend.encoding'))


def output_close():
	global f
	f.close()


def out(s):
	global f
	f.write(str(s))


def indent_up():
	global indent_level
	indent_level = indent_level + 1


def indent_down():
	global indent_level
	indent_level = indent_level - 1


def str_newline(n=1):
	return nl_symbol * n


def str_indent():
	return indent_symbol * indent_level


def str_nl_indent(nl=1):
	return nl_indent(nl, indent_level)


# where a body's '{' goes relative to its header, and where 'else' goes
# relative to the '}' before it: 'same-line' or 'next-line' — settings
# backend.modest.brace_style / backend.modest.else_style
def style_setting(name):
	v = get_setting('backend.modest.%s' % name)
	if v not in ('same-line', 'next-line'):
		fatal("backend.modest.%s: expected 'same-line' or 'next-line', got '%s'" % (name, v))
	return v


def str_stmt_type(x):
	#if atts != []:
	#	return "type %s = %s %s" % (get_id_str(x), ' '.join(atts), str_type(x.original_type))

	if x.hasAttribute('extern'):
		return "type %s" % get_id_str(x)

	return "type %s = %s" % (get_id_str(x), str_type(x.original_type, indent=indent_level))



def str_stmt_def(x, operator='const'):

#	if x.hasAttribute('used'):
#		out("@used\n")
#
#	if x.hasAttribute('unused'):
#		out("@unused\n")
#
#	if x.hasAttribute('extern'):
#		out("@extern\n")
#
#	if hasattr(x, 'section'):
#		out("@section(\"%s\")\n" % x.section)
#
#	if hasattr(x, 'alignment'):
#		out("@alignment(%d)\n" % x.alignment)

	ss = []

	ss.append("%s %s" % (operator, get_id_str(x)))

	if x.written_type != None:
		ss.append(": ")
		ss.append(str_type(x.written_type, indent=indent_level))

	if not (x.init_value.is_undefined() or x.init_value.is_default()):
		ss.append(" = ")
		ss.append(str_value(x.init_value, indent=indent_level))
	return ''.join(ss)



# 'header {' or 'header\n{' — the block that follows a func signature, an
# 'if'/'while' condition or an 'else'
def str_body(block):
	if style_setting('brace_style') == 'next-line':
		return str_nl_indent(1) + str_stmt_block(block)
	return " " + str_stmt_block(block)


def str_stmt_func(x):

#	if x.hasAttribute('inlinehint'):
#		ss.append("@inlinehint\n")
#	if x.hasAttribute('inline'):
#		ss.append("@inline\n")
#	if x.hasAttribute('noinline'):
#		ss.append("@noinline\n")

	func = x.value
	ft = func.type
	ss = []
	ss.append("func ")
	ss.append(get_id_str(func))
	ss.append(" ")
	ss.append(str_type(ft, indent=indent_level))

	# a declaration (prototype) has no body to print
	if x.stmt == None:
		return ''.join(ss)

	ss.append(str_body(x.stmt))
	return ''.join(ss)


def str_stmt_block(s):
	nl_end_e = 1
	ss = []
	ss.append("{")
	indent_up()
	for stmt in s.stmts:
		ss.append(str_stmt(stmt))
	for c in s.end_comments:
		ss.append(str_comment_lead_indent(c.nl))
		ss.append(str_stmt_comment(c, indent=indent_level))
	indent_down()
	ss.append(str_nl_indent(nl_end_e))
	ss.append("}")
	return ''.join(ss)


def str_stmt_if(x):
	ss = []
	ss.append("if ")
	ss.append(str_value(x.cond, indent=indent_level))
	ss.append(str_body(x.then))

	e = x.els
	if e != None:
		ss.append(str_else())
		if e.is_stmt_if():
			ss.append(" ")
			ss.append(str_stmt_if(e))
		else:
			ss.append(str_body(e))
	return ''.join(ss)

# '} else' or '}\nelse'
def str_else():
	if style_setting('else_style') == 'next-line':
		return str_nl_indent(1) + "else"
	return " else"


def str_stmt_while(x):
	return "while %s%s" % (str_value(x.cond, indent=indent_level), str_body(x.stmt))


def str_stmt_return(x):
	ss = []
	ss.append("return")
	rv = x.value
	if rv != None:
		ss.append(" ")
		ss.append(str_value(rv, indent=indent_level))
	return ''.join(ss)


def str_stmt_assign(x):
	return "%s = %s" % (str_value(x.left, indent=indent_level), str_value(x.right, indent=indent_level))


def str_stmt_value(x):
	return str_value(x.value, indent=indent_level)


def str_stmt_break(x):
	return "break"


def str_stmt_again(x):
	return "again"


def str_stmt_assign_op(x):
	return "%s %s= %s" % (str_value(x.left, indent=indent_level), bin_ops[x.op], str_value(x.right, indent=indent_level))


# for str_stmt_asm:
# prints pairs: <specifier> <value>
def print_asm_pairs(args):
	pairs = []
	for arg in args:
		pairs.append("[%s, %s]" % (str_value(arg[0], indent=indent_level), str_value(arg[1], indent=indent_level)))
	return '[%s]' % ', '.join(pairs)


def str_stmt_asm(x):
	ss = []
	ss.append('__asm(')
	ss.append(str_strx(x.text))

	if len(x.outputs) > 0:
		ss.append(', ')
		ss.append(print_asm_pairs(x.outputs))

	if len(x.inputs) > 0:
		ss.append(', ')
		ss.append(print_asm_pairs(x.inputs))

	if len(x.clobbers) > 0:
		ss.append(', [')
		for c in x.clobbers:
			ss.append(str_value(c, indent=indent_level))
		ss.append(']')

	ss.append(")")
	return ''.join(ss)


# what goes before a comment inside a body: its line breaks and the
# indent, or the two spaces when it trails the line before it (nl == 0)
#   i += 1  // no ++
def str_comment_lead_indent(nl):
	if nl > 0:
		return str_nl_indent(nl)
	return "  "


def str_stmt(x):
	assert(isinstance(x, Stmt))

	ss = []
	if x.comment != None:
		ss.append(str_comment_lead_indent(x.comment.nl))
		ss.append(str_stmt_comment(x.comment, indent=indent_level))

	if x.nl > 0:
		ss.append(str_nl_indent(x.nl))
	elif x.is_stmt_comment():
		ss.append(str_comment_lead_indent(0))
	else:
		ss.append("; ")

	ss.append(str_annotations(x, str_nl_indent()))
	ss.append(str_stmt2(x))
	return ''.join(ss)

def str_stmt2(x):
	if x.is_stmt_block(): return str_stmt_block(x)
	elif x.is_stmt_value_expr(): return str_stmt_value(x)
	elif x.is_stmt_assign(): return str_stmt_assign(x)
	elif x.is_stmt_return(): return str_stmt_return(x)
	elif x.is_stmt_if(): return str_stmt_if(x)
	elif x.is_stmt_while(): return str_stmt_while(x)
	elif x.is_stmt_def_var(): return str_stmt_def(x, operator='var')
	elif x.is_stmt_def_const(): return str_stmt_def(x, operator='let')
	elif x.is_stmt_break(): return str_stmt_break(x)
	elif x.is_stmt_again(): return str_stmt_again(x)
	elif x.is_stmt_comment(): return str_stmt_comment(x, indent=indent_level)
	elif x.is_stmt_asm(): return str_stmt_asm(x)
	elif x.is_stmt_def_type(): return str_stmt_type(x)
	elif x.is_stmt_def_func(): return str_stmt_func(x)
	elif x.is_stmt_assign_op(): return str_stmt_assign_op(x)

	return "<stmt %s>" % str(x)



def print_import(x):
	ss = []
	if not x.include:
		ss.append("import \"%s\"" % x.impline)
		# имя без 'as' по умолчанию — basename пути (см. do_import), печатать
		# 'import "libc/stdio" as stdio' незачем
		if x.name != None and x.name != os.path.basename(x.impline):
			ss.append(" as %s" % x.name)
	else:
		if x.is_public:
			ss.append("public ")
		ss.append("include \"%s\"" % x.impline)
	return ''.join(ss)



def print_directive(x):
	if isinstance(x, StmtDirectivePragma):
		name, args = x.name, x.args
	elif isinstance(x, StmtDirectiveCInclude):
		name, args = 'c_include', [x.c_name]
	else:
		return "// directive: %s" % str(x)

	ss = ["pragma ", name]
	if args != []:
		ss.append(" ")
		ss.append(", ".join(str_literal_string([ord(c) for c in a]) for a in args))
	return ''.join(ss)



# what goes before a top-level comment: its line breaks, or — when it
# trails the previous line (nl == 0) — the two spaces of the style guide:
#   include "libc/stdio"  // printf
def str_comment_lead(nl):
	if nl > 0:
		return str_newline(n=nl)
	return "  "


def str_top_level_stmt2(x):
	assert(isinstance(x, Stmt))

	ss = []
	if x.comment != None:
		ss.append(str_comment_lead(x.comment.nl))
		ss.append(str_stmt_comment(x.comment, indent=indent_level))

	# nl == 0: shares the line with the previous definition — a trailing
	# comment, or a definition separated from it by ';'
	if x.nl > 0:
		ss.append(str_newline(n=x.nl))
	elif x.is_stmt_comment():
		ss.append(str_comment_lead(0))
	else:
		ss.append("; ")

	ss.append(str_annotations(x, "\n"))

	if isinstance(x, StmtDef):
		if x.access_level == HLIR_ACCESS_LEVEL_PUBLIC:
			ss.append("public ")

	ss.append(str_top_level_stmt(x))
	str(ss)
	return ''.join(ss)


def str_top_level_stmt(x):
	if x.is_stmt_def_var(): return str_stmt_def(x, operator='var')
	elif x.is_stmt_def_const(): return str_stmt_def(x, operator='const')
	elif x.is_stmt_def_func(): return str_stmt_func(x)
	elif x.is_stmt_def_type(): return str_stmt_type(x)
	elif x.is_stmt_comment(): return str_stmt_comment(x, indent=indent_level)
	elif x.is_stmt_import(): return print_import(x)
	elif x.is_stmt_directive(): return print_directive(x)
	return "<unknown stmt>"



def init(settings):
	pass



def run(module, fname):
	# имена типов из других модулей печатаются через их импорт в этом
	printer.cmodule = module

	ss = []

	# импорты и инклюды печатаются вместе с остальным из defs: там сохранён
	# порядок исходника, настоящий путь ('libc/stdio', а не id модуля 'stdio')
	# и форма 'as'.  module.imports / module.included_modules — те же самые
	# StmtImport, печатать их отдельно значило бы печатать каждый дважды.
	for x in module.defs:
		if x.is_stmt_import() and x.hasAttribute('no_print'):
			continue
		ss.append(str_top_level_stmt2(x))

	# каждый top-level оператор печатает отступ перед собой, поэтому первый
	# из них открывает файл пустыми строками — их срезаем, но запоминаем:
	# после шапки файла они и есть расстояние до первого определения
	nl_first = 0
	if ss != []:
		first = ss[0].lstrip(nl_symbol)
		nl_first = len(ss[0]) - len(first)
		ss[0] = first.removeprefix("; ").lstrip(" ")

	# the module name sets the prefix of public symbols, so dropping it
	# would change the module's ABI
	if module.name != None:
		ss.insert(0, 'module "%s"\n\n' % module.name)
		nl_first = 1

	if module.header_comment != None:
		ss.insert(0, str_stmt_comment(module.header_comment, indent=indent_level) + nl_symbol * max(nl_first, 1))

	dirname = os.path.dirname(fname)
	if dirname != '':
		os.makedirs(dirname, exist_ok=True)
	file = open(fname+'.modest', "w", encoding=get_setting('backend.encoding'))

	for s in ss:
		file.write(s)
	file.write("\n\n")

	file.close()



