# src/semantic/stmt.py
#
# Statements inside function bodies.

from hlir import *
from error import *
from annotations import (
	ast_annos_to_attributes, ast_annos_not_allowed, reject_unknown_annos,
)
from symtab import Symtab
from . import state


def do_stmt_let(x, ast_annos):
	if id_already_used(x['id']['str'], shallow=True):
		error("redefinition of '%s'" % x['id']['str'], x['id']['ti'])

	df = def_const_common(x, ast_annos)

	if df.is_stmt_bad():
		return df

	#if df.init_value.is_undefined():
	#	error("undefined constant initializer value", x['ti'])

	df.value.storage_class = HLIR_VALUE_STORAGE_CLASS_LOCAL

	ast_annos_to_attributes(df.value, ast_annos, ('cbyvalue',))

	return df


def do_stmt_const(x, ast_annos):
	return do_stmt_let(x, ast_annos=ast_annos)


def do_stmt_var(x, ast_annos):
	#info("do_stmt_var", x['ti'])

	if id_already_used(x['id']['str'], shallow=True):
		error("redefinition of '%s'" % x['id']['str'], x['id']['ti'])

	# Секция - свойство символа в объектном файле, у локальной переменной
	# его нет (clang: "'section' attribute only applies to functions,
	# global variables...")
	ast_annos_not_allowed(ast_annos, ('section', 'weak'), 'local variable')

	df = def_var_common(x, ast_annos=ast_annos)

	if df.is_stmt_bad():
		return df

	df.value.storage_class = HLIR_VALUE_STORAGE_CLASS_LOCAL

	ast_annos_to_attributes(df, ast_annos, ('static',))

	return df


def do_stmt_if(x):
	cond = do_rvalue_bool(x['cond'], ctx=None)
	if cond.is_bad():
		return StmtBad(x['ti'])

	_then = do_stmt(x['then'])

	if _then.is_stmt_bad():
		return StmtBad(x['ti'])

	_else = None
	if x['else'] != None:
		_else = do_stmt(x['else'])
		if _else.is_stmt_bad():
			return StmtBad(x['ti'])

	return StmtIf(cond, _then, _else, ti=x['ti'])


def do_stmt_while(x):
	cond = do_rvalue_bool(x['cond'], ctx=None)
	if cond.is_bad():
		return StmtBad(x['ti'])

	state.loop_depth += 1
	block = do_stmt(x['stmt'])
	state.loop_depth -= 1

	if block.is_stmt_bad():
		return StmtBad(x['ti'])

	return StmtWhile(cond, block, ti=x['ti'])


def do_stmt_return(x):

	func_ret_type = state.cfunc.type.to

	# (!) in return statement retval can be None (!)
	retval = None
	if x['value'] != None:
		rv = do_rvalue(x['value'], ctx=None)
		retval = transmission(func_ret_type, rv, rv.ti)
	elif not func_ret_type.is_unit():
		error("expected return value", x['ti'])

	return StmtReturn(retval, ti=x['ti'])


def do_stmt_type(x):

	if x['is_decl']:
		error("type declaration is allowed only at the top level, with @extern", x['ti'])
		return StmtBad(x['ti'])

	nt = Type(x['ti'])
	definition = new_def_type(x, nt)
	nt.id = definition.id
	df = def_type_common(x, nt)
	if df == None or df.is_stmt_bad():
		# плохой тип тоже регистрируем, иначе `var a: L` ниже - еще
		# одна ошибка "undefined type"
		if nt.is_bad():
			state.csymtab.type_add(x['id']['str'], nt, is_public=False)
		return StmtBad(x['ti'])
	df.id.llvm = state.cfunc.id.str + '.' + df.id.str
	state.csymtab.type_add(df.id.str, nt, is_public=False)

	state.cfunc.typedefs.append(df)
	return df


def do_stmt_func(x):
	symtab_before = state.csymtab
	state.csymtab = state.cmodule.symtab
	df = def_func2(x, ast_annos=[])
	state.csymtab = symtab_before
	state.cfunc.funcs.append(df)
	return df


def do_stmt_again(x):
	if state.loop_depth == 0:
		error("`again` outside of a loop", x['ti'])
		return StmtBad(x['ti'])
	return StmtAgain(x['ti'])


def do_stmt_break(x):
	if state.loop_depth == 0:
		error("`break` outside of a loop", x['ti'])
		return StmtBad(x['ti'])
	return StmtBreak(x['ti'])


def do_stmt_assign(x):
	l = do_value(x['left'], ctx=None)
	r = do_rvalue(x['right'], ctx=None)

	if l.is_bad() or r.is_bad():
		return StmtBad(x['ti'])

	if not l.isLvalue():
		error("expected lvalue", l.ti)
		return StmtBad(x['ti'])

	if l.is_immutable():
		error("expected mutable value", l.ti)
		return StmtBad(x['ti'])

	if l.is_var():
		l.is_initialized = True
	elif l.is_index() or l.is_access_record() or l.is_slice():
		# FIXIT: Пока считаем что если мы присвоили что то элементу массива или записи
		# значит их (массив/запись) можно считать инициализированными, но это конечно полуправда
		value_lvalue_root(l).is_initialized = True

	r = transmission(l.type, r, x['ti'])
	return StmtAssign(l, r, ti=x['ti'])


# `x op= y` is checked as `x = x op y`, with the diagnostics of both: the
# left side has to be assignable, and the operator has to take both sides.
# The `x op y` stays in the statement, and its left operand is the lvalue
# itself - backends read the place they write through it, once
def do_stmt_assign_op(x):
	op = hlir_op_of_ast[x['op']]
	l = do_value(x['left'], ctx=None)
	r = do_rvalue(x['right'], ctx=None)

	if l.is_bad() or r.is_bad():
		return StmtBad(x['ti'])

	if not l.isLvalue():
		error("expected lvalue", l.ti)
		return StmtBad(x['ti'])

	if l.is_immutable():
		error("expected mutable value", l.ti)
		return StmtBad(x['ti'])

	if not l.is_initialized:
		error("attempt to use an uninitialized value", l.ti)
		return StmtBad(x['ti'])

	# `+` on arrays is a compile-time concat: nothing to accumulate in place
	if l.type.is_array():
		error("unsuitable value type '%s' for '%s' operation" % (l.type.to_str(), op), l.ti)
		return StmtBad(x['ti'])

	if op in [HLIR_VALUE_OP_SHL, HLIR_VALUE_OP_SHR]:
		v = do_value_shift_op(op, l, r, x['ti'])
	else:
		v = do_value_bin_op(op, l, r, x['ti'], ctx=None)

	if v.is_bad():
		return StmtBad(x['ti'])

	# the operator has to leave the left side as it is: no construction
	# around it, and a result of its own type
	if v.left is not l or not Type.eq(v.type, l.type, []):
		error("cannot assign '%s' to '%s'" % (v.type.to_str(), l.type.to_str()), x['ti'])
		return StmtBad(x['ti'])

	return StmtAssignOp(op, l, v.right, v, ti=x['ti'])


def do_stmt_value(x):
	v = do_rvalue(x['value'], ctx=None)

	if v.is_bad():
		return StmtBad(x['ti'])

	if not v.type.is_unit():
		if not v.type.hasAttribute('unused'):
			#warning("unused result of %s expression" % x['value']['kind'], v.ti)
			pass

	return StmtValueExpression(v, ti=x['ti'])


def do_stmt_comment(x):
	if x['kind'] == 'comment-line':
		return do_stmt_comment_line(x)
	elif x['kind'] == 'comment-block':
		return do_stmt_comment_block(x)
	return None


def do_stmt_comment_line(x):
	lines = []
	for xl in x['lines']:
		lines.append(xl)
	return StmtCommentLine(lines, ti=x['ti'], nl=x['nl'])


def do_stmt_comment_block(x):
	return StmtCommentBlock(x['text'], ti=x['ti'], nl=x['nl'])


def do_stmt_asm(x):
	# asm реализован как вызов функции:
	# __asm(
	#	"add %0, %1, %2",       // asm text
	#	[["=r", sum]],          // outputs
	#	[["r", a], ["r", b]],   // inputs
	#	["cc"]                  // clobbers
	# )
	#
	xargs = x['args']
	ti = x['ti']

	asm_text = do_rvalue(xargs[0]['value'], ctx=None)

	outputs = []
	inputs = []
	clobbers = []

	if len(xargs) > 1:
		for c in xargs[1]['value']['items']:
			items = c['value']['items']
			spec = do_rvalue(items[0]['value'], ctx=None)
			val = do_value(items[1]['value'], ctx=None)
			value_lvalue_root(val).is_initialized = True
			pair = (spec, val)
			outputs.append(pair)

	if len(xargs) > 2:
		for c in xargs[2]['value']['items']:
			items = c['value']['items']
			spec = do_rvalue(items[0]['value'], ctx=None)
			val = do_rvalue(items[1]['value'], ctx=None)
			pair = (spec, val)
			inputs.append(pair)

	if len(xargs) > 3:
		for c in xargs[3]['value']['items']:
			spec = do_rvalue(c['value'], ctx=None)
			clobbers.append(spec)

	return StmtAsm(asm_text, outputs, inputs, clobbers, ti)


def do_stmt(x):
	s = None

	ast_annos = x['annos'].copy()

	k = x['kind']
	if k == 'value': s = do_stmt_value(x)
	elif k == 'assign': s = do_stmt_assign(x)
	elif k == 'assign_op': s = do_stmt_assign_op(x)
	elif k == 'let': s = do_stmt_let(x, ast_annos=ast_annos)
	elif k == 'var': s = do_stmt_var(x, ast_annos=ast_annos)
	elif k == 'block': s = do_stmt_block(x)
	elif k == 'if': s = do_stmt_if(x)
	elif k == 'while': s = do_stmt_while(x)
	elif k == 'return': s = do_stmt_return(x)
	elif k == 'comment-line': s = do_stmt_comment_line(x)
	elif k == 'comment-block': s = do_stmt_comment_block(x)
	elif k == 'again': s = do_stmt_again(x)
	elif k == 'break': s = do_stmt_break(x)
	elif k == 'type': s = do_stmt_type(x)
	elif k == 'func': s = do_stmt_func(x)
	elif k == 'const': s = do_stmt_const(x, ast_annos=ast_annos)
	elif k == 'asm': s = do_stmt_asm(x)
	# a kind the parser makes and nobody handles here would otherwise
	# vanish from the program without a word
	else: assert False, "unhandled statement kind '%s'" % k

	reject_unknown_annos(ast_annos)

	assert(s != None)
	s.nl = x['nl']
	if isinstance(s, StmtDef):
		s.annotations = x['annos']

	if 'comment' in x and x['comment'] != None:
		s.comment = do_stmt_comment(x['comment'])


	#for a in x['annos']:
	#	if x['kind'] == 'static':

	return s


def do_stmt_block(x):

	state.csymtab = Symtab(parent=state.csymtab)

	block = StmtBlock([], ti=x['ti'])

	stmts = []
	for stmt in x['stmts']:
		s = do_stmt(stmt)
		if not s.is_stmt_bad():
			block.stmts.append(s)

	for c in x.get('end_comments', []):
		block.end_comments.append(do_stmt_comment(c))

	state.csymtab = state.csymtab.parent_get()

	return block


# sibling modules last: see __init__.py
from .util import id_already_used, value_lvalue_root
from .ops import do_value_bin_op, do_value_shift_op
from .expr import do_rvalue, do_rvalue_bool, do_value, hlir_op_of_ast
from .call import transmission
from .definition import (
	def_const_common, def_func2, def_type_common, def_var_common, new_def_type,
)
