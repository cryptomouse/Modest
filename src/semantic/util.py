# src/semantic/util.py
#
# Small helpers shared by the whole pass: ctx, the current module, integer division.

from hlir import *
from error import *
from . import state


# сущность из текущего модуля
def is_local_entity(x):
	if hasattr(x, 'definition') and x.definition != None:
		return x.definition.module == state.cmodule
	return True


def is_local_context():
	return state.cfunc != None



# Контекст обхода (ctx) — dict ключ -> значение, None == пустой контекст.
# Хелперы НЕ мутируют переданный ctx, а возвращают новый:
# ctx разделяется между соседними узлами (напр. полями одной записи),
# и изменение в одной ветке не должно протекать в другие.


def ctxAppend(ctx, key, value):
	assert(not (ctx != None and key in ctx))
	new_ctx = dict(ctx) if ctx != None else {}
	new_ctx[key] = value
	return new_ctx


def ctxGet(ctx, key, default=None):
	if ctx == None:
		return default
	return ctx.get(key, default)


def ctxRemove(ctx, key):
	if ctx == None or key not in ctx:
		return ctx
	new_ctx = dict(ctx)
	del new_ctx[key]
	return new_ctx if len(new_ctx) > 0 else None


def ctxModify(ctx, key, value):
	assert(ctx != None and key in ctx)
	new_ctx = dict(ctx)
	new_ctx[key] = value
	return new_ctx


def ctxCheck(ctx, key, value):
	return ctx != None and key in ctx and ctx[key] == value


from value.cons import value_cons, value_cons_implicit, value_cons_implicit_check, value_cons_explicit, value_cons_default


from symtab import Symtab
import resolver
from bits import nbits_for_num, nbytes_for_bits
from real import float_max, float_overflows, str_fractional


# У питона свое видение того как следует делить целые числа
# аргументы аннотаций - константные выражения (annotations.AnnoArgs)
import annotations


# У питона свое видение того как следует делить целые числа
def python_div(a, b):
	# Целочисленное деление с усечением к нулю
	if (a < 0) != (b < 0):
		return -(-a // b)
	else:
		return a // b


# Целочисленное деление с усечением к нулю и остаток от него
def python_rem(op, a, b):
	q = python_div(a, b)
	return a - (q * b)


def cmodule_use(x):
	#print("USE: " + str(x))
	if not x in state.cmodule.helpers:
		state.cmodule.helpers.append(x)


def is_unsafe_mode():
	return state.unsafe_mode


# тепреь вызывается только из конструктора строки (value)
def cmodule_strings_add(v):
	state.cmodule.strings.append(v)


def id_already_used(id_str, shallow=False):
	return state.csymtab.value_get(id_str, shallow=shallow) != None


def cmodule_feature_add(s):
	state.cmodule.addAttribute(s)


def do_id(x):
	return Id(x['str'], ti=x['ti'])


def value_lvalue_root(v):
	# Спускаемся по цепочке доступа (a.b[i].c) к переменной, из которой она читает.
	# Флаг is_initialized живёт на самой переменной, а узлы доступа создаются заново
	# на каждое обращение, поэтому помечать нужно именно корень.
	while v.is_index() or v.is_access_record() or v.is_slice():
		v = v.left
	return v


def check_deprecated(entity, what, ti):
	if not entity.hasAttribute('deprecated'):
		return
	msg = entity.getAttribute('deprecated')
	if msg != None:
		warning("using a deprecated %s: %s" % (what, msg), ti)
	else:
		warning("using a deprecated %s" % what, ti)


