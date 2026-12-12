# src/semantic/call.py
#
# Calls, and compile-time evaluation of calls to pure functions.

from hlir import *
from error import *
from value.cons import value_cons, value_cons_implicit_check, value_cons_default
import resolver
from . import state


# проверяет и выполняет приведение при передаче значения
# - при присваивании
# - при передаче аргумента в функцию
# - при возарате значения из функции
def transmission(to_type, value, ti):
	return value_cons_implicit_check(to_type, value)


def do_value_call(x, ctx):
	fn = do_rvalue(x['left'], ctx=ctx)

	if fn.is_bad() or fn.is_undefined():
		return fn

	if fn.is_bad():
		#error("undefined value", fn.ti)
		return ValueBad(ti=x['ti'])

	ftype = fn.type

	# pointer to function?
	if ftype.is_pointer():
		ftype = ftype.to

	# a function with a bad signature: reported at the signature
	if ftype.is_bad():
		return ValueBad(ti=x['ti'])

	if not ftype.is_func():
		error("expected function or pointer to function", x['ti'])
		return ValueBad(ti=x['ti'])

	params = ftype.params

	npars = len(params)
	nargs = len(x['args'])

	if nargs > npars:
		if not ftype.extra_args:
			error("too many arguments", x['ti'])
			return ValueBad(ti=x['ti'])


	def do_arg(param, arg, named=False):
		arg = transmission(param.type, arg, arg.ti)
		ini = Initializer(param.id, arg, named=named, ti=arg.ti, nl=arg.nl)
		return ini


	sorted_args = []

	#
	# process positional args
	#

	# Сперва обработаем позиционные аргументы
	# Для которых существует соотв. параметр
	i = 0
	while i < nargs and i < npars:
		param = params[i]
		#p_id_str = param.id.str
		a = x['args'][i]
		if a['key'] != None:
			break
		av = do_rvalue(a['value'], ctx=ctx)
		arg = do_arg(param, av)
		sorted_args.append(arg)
		i += 1

	# проверим все именованные аргументы на наличие одноименного параметра
	u = 0
	while u < nargs:
		a = x['args'][u]
		if a['key']:
			param_found = False
			for p in params:
				if p.id.str == a['key']['str']:
					param_found = True
					break
			if not param_found:
				error("unknown argument '%s'" % a['key']['str'], a['ti'])
		u += 1

	# для каждого парамерта ищем соотв. именованный аргумент
	# идем по порядку и формируем список передвавемых аргументов

	args_is_ct = True

	#
	# process named args
	#
	j = i
	while j < npars:
		param = params[j]
		p_id_str = param.id.str
		k = i
		found = False
		while k < nargs:
			a = x['args'][k]
			if a['key'] == None:
				error("positional argument follows keyword argument", a['ti'])
				break
			if param.id.str == a['key']['str']:
				found = True
				break
			k += 1


		vx = param.init_value
		if found:
			vx = do_rvalue(a['value'], ctx=ctx)
			if vx.stage != HLIR_VALUE_STAGE_COMPILETIME:
				args_is_ct = False
		else:
			if vx.is_undefined():
				error("unspecified parameter '%s'" % p_id_str, x['ti'])
		arg = do_arg(param, vx, named=True)
		sorted_args.append(arg)
		j += 1


	if len(sorted_args) < npars:
		error("not enough arguments", x['ti'])
		return ValueBad(ti=x['ti'])

	#
	# process extra args
	#

	i = j

	# extra_args rest args
	while i < nargs:
		yy = x['args'][i]
		a = yy['value']
		arg = do_rvalue(a, ctx=ctx)

		if arg.stage != HLIR_VALUE_STAGE_COMPILETIME:
			args_is_ct = False

		if not arg.is_bad():
			# величина размера (sizeof и родня) - тоже generic, но её тип
			# по умолчанию однозначен (Size), поэтому предупреждать не о чем
			if arg.type.is_generic() and not arg.type.is_unsigned():
				warning("extra argument with generic type", a['ti'])
			arg = value_cons_default(arg)

			if arg.is_runtime():
				imm_args = False

			ini = Initializer(None, arg, ti=yy['ti'], nl=yy['nl'])
			sorted_args.append(ini)

		i += 1


	nv = ValueCall(ftype.to, fn, sorted_args, ti=x['ti'])
	nv.stage = HLIR_VALUE_STAGE_RUNTIME

	# вызов чистой функции с аргументами, известными на этапе компиляции,
	# сворачиваем (см. ct_call): узел остается вызовом - modest-бэкенду
	# есть что напечатать, - но получает значение, как свернутый ValueBin
	if all(a.value.is_immediate() for a in sorted_args):
		rv = ct_call(fn, [a.value for a in sorted_args], x['ti'])
		if rv != None:
			if rv.is_bad():
				return rv
			nv.stage = HLIR_VALUE_STAGE_COMPILETIME
			nv.set_asset(rv.asset)

	return nv


# Вычисление вызова чистой функции на этапе компиляции.
# Тело чистой функции - один `return <выражение>` (см. func_is_pure),
# и оно уже разобрано в HLIR: проходим по дереву этого выражения,
# подставляя вместо параметров значения аргументов, и пересобираем
# каждый узел теми же *_op функциями, что строят его при разборе -
# так свертка (ширина, переполнение, деление на ноль, округление
# FloatX) ровно та же, что у обычного константного выражения.
# Возвращает значение вызова (asset - результат), None, если вызов
# вычислить нельзя (тогда он остается вызовом времени исполнения), или
# ValueBad, если при вычислении нашлась ошибка (она уже выдана)
CT_CALL_MAX_DEPTH = 256


ct_call_depth = 0


def ct_call(fn, args, ti):
	global ct_call_depth

	if isinstance(fn, ValueAccessModule):
		fn = fn.value
	if not isinstance(fn, ValueFunc):
		return None
	# whether it is pure is known once its body is resolved:
	#   const c1 = sum(1, c0)   // resolves the body of sum, below
	# an error there (a cycle back to the caller) is reported already, and
	# the call is bad, not a run-time call that the caller rejects again
	errcnt0 = get_errcnt()
	resolver.func_body_on_demand(state.cmodule, fn)
	if not fn.is_pure:
		if get_errcnt() != errcnt0:
			return ValueBad(ti=ti)
		return None

	# пока что только скаляры: свертка записей и массивов - следующий шаг
	if fn.type.to.is_aggregate():
		return None
	for a in args:
		if a.type.is_aggregate() or a.asset == None:
			return None

	if ct_call_depth >= CT_CALL_MAX_DEPTH:
		return None

	# параметр -> значение аргумента (ключ - сам ValueConst параметра,
	# на него и ссылаются узлы тела)
	env = {}
	for pv, a in zip(fn.param_values, args):
		env[id(pv)] = a

	errcnt0 = get_errcnt()
	ct_call_depth += 1
	rv = ct_eval(fn.pure_retval, env)
	ct_call_depth -= 1

	if get_errcnt() != errcnt0:
		info("in compile-time call of '%s'" % fn.id.str, ti)
		return ValueBad(type=fn.type.to, ti=ti)

	if rv == None or rv.is_bad() or not rv.is_immediate() or rv.asset == None:
		return None

	return rv


# Значение выражения `v` из тела чистой функции при параметрах из `env`.
# None - узел вычислить не умеем
def ct_eval(v, env):
	# от параметров не зависит - уже свернуто при разборе тела
	if v.is_immediate():
		return v

	if isinstance(v, ValueConst) and v.is_param():
		return env.get(id(v))

	if v.type.is_aggregate():
		return None

	if isinstance(v, (ValueSubexpr, ValueAccessModule)):
		return ct_eval(v.value, env)

	if isinstance(v, ValueBin):
		l = ct_eval(v.left, env)
		r = ct_eval(v.right, env)
		if l == None or r == None:
			return None
		return do_value_bin_op(v.op, l, r, v.ti, ctx=None)

	if isinstance(v, (ValueShl, ValueShr)):
		l = ct_eval(v.left, env)
		r = ct_eval(v.right, env)
		if l == None or r == None:
			return None
		op = HLIR_VALUE_OP_SHL if isinstance(v, ValueShl) else HLIR_VALUE_OP_SHR
		return do_value_shift_op(op, l, r, v.ti)

	if isinstance(v, (ValueNot, ValueNeg, ValuePos)):
		a = ct_eval(v.value, env)
		if a == None:
			return None
		if isinstance(v, ValueNeg):
			return do_value_neg_op(a, v.ti, ctx=None)
		if isinstance(v, ValuePos):
			return do_value_pos_op(a, v.ti, ctx=None)
		# ValueNot - и `not` над Bool, и `~` над WordX
		if a.type.is_bool():
			return do_value_not_op(a, v.ti, ctx=None)
		return do_value_bitwise_not_op(a, v.ti, ctx=None)

	if isinstance(v, ValueCons):
		a = ct_eval(v.value, env)
		if a == None:
			return None
		method = v.method
		if method == 'default':
			method = 'implicit'
		nv = value_cons(v.type, a, method, v.ti)
		if nv == None:
			return ValueBad(ti=v.ti)
		return nv

	if isinstance(v, ValueCall):
		args = []
		for a in v.args:
			av = ct_eval(a.value, env)
			if av == None:
				return None
			args.append(av)
		return ct_call(v.func, args, v.ti)

	return None


# sibling modules last: see __init__.py
from .ops import (
	do_value_bin_op, do_value_bitwise_not_op, do_value_neg_op, do_value_not_op,
	do_value_pos_op, do_value_shift_op,
)
from .expr import do_rvalue
