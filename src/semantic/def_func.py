# src/semantic/def_func.py
#
# Function definitions: prototype, signature, body.

from hlir import *
from error import *
from . import annotations, attributes, define, purity, state, statement, typeexpr, util
from .symtab import Symtab


# Флаги глобальной функции (сверх общих); вместе с размещением это и есть
# ее аннотации.
# @runtime: функция не считается чистой, и ее вызов никогда не
# сворачивается на этапе компиляции (см. func_is_pure, ct_call)
FUNC_FLAGS = ('noinline', 'inlinehint', 'inline', 'nonstatic', 'runtime', 'weak')
FUNC_ANNOS = attributes.COMMON_ANNOS + attributes.PLACEMENT_ANNOS + FUNC_FLAGS

LOCAL_FUNC_ANNOS = ()


def def_func_proto(x):
	is_public = define.get_access_level(x) == HLIR_ACCESS_LEVEL_PUBLIC

	if util.id_already_used(x['id']['str'], shallow=True):
		define.error_redefinition(x)

	# Create function value with incomplete type
	t = Type(x['ti'])  # Incomplete type (!)
	v = ValueFunc(t, util.do_id(x['id']), x['ti'])

	definition = new_def_func(x, v)

	state.csymtab.value_add(x['id']['str'], v, is_public=is_public)
	v.storage_class = HLIR_VALUE_STORAGE_CLASS_GLOBAL

	return definition


# Прототип, аннотации (toplevel.annotate) и сигнатура (define_item)
# у глобальной функции уже есть
def def_func_global(x):
	fn = state.csymtab.value_get(x['id']['str'])
	return def_func_common(x, fn)


# Вложенная функция: прототип, аннотации и сигнатура - здесь же
def def_func_local(x):
	def_func_proto(x)
	fn = state.csymtab.value_get(x['id']['str'])

	annotations.do_annotations(x['annos'], LOCAL_FUNC_ANNOS, 'local function')

	prev_cdef = state.cdef
	state.cdef = fn.definition
	build_func_type(x, fn)
	state.cdef = prev_cdef
	if fn.type.is_incompleted():
		return StmtBad(x['ti'])

	return def_func_common(x, fn)


def def_func_common(x, fn):
	prev_cdef = state.cdef
	df = fn.definition
	state.cdef = df

	if state.cdef.access_level == HLIR_ACCESS_LEVEL_PUBLIC:
		# позиция для возвращаемого типа (параметры несут свою)
		xt = x['type']
		pi = define.check_public_interface(fn.type, xt['to']['ti'] if xt['kind'] == 'func' else xt['ti'])
		if pi != None:
			define.error_private_in_public("func", df.id.str, pi)


	if fn.type.is_bad():
		state.cdef = prev_cdef
		return df

	if fn.id.str == 'main':
		#fn.id.prefix = None
		state.cdef.addAttribute('nonstatic')
		#fn.id.addAttribute('nodecorate')
		fn.id.addAttribute('entrypoint')

	if x['stmt'] == None:
		state.cdef = prev_cdef
		return df

	# чистота решается после разбора тела (см. func_is_pure); пока тело
	# разбирается, функция нечистая - и рекурсивный вызов делает её такой же
	fn.is_pure = False

	state.csymtab = Symtab(parent=state.csymtab)  # create params csymtab

	prev_cfunc = state.cfunc
	state.cfunc = fn

	# a loop around a nested function's definition is not around its body
	prev_loop_depth = state.loop_depth
	state.loop_depth = 0

	create_params(fn)

	stmt = None

	if x['stmt'] != None:
		stmt = statement.do_stmt_block(x['stmt'])
		check_unused_params(fn)

		# check if return present
		# Если функция возвращает значение, но последний оператор
		# не return - предупреждаем и дописываем возврат значения по
		# умолчанию: иначе каждый бэкенд затыкает эту дыру по-своему.
		# Проверка синтаксическая, не по потоку управления, так что
		# функция, возвращающая на всех путях, тоже получит и warning,
		# и недостижимый return (QUESTION#1)
		if not fn.type.to.is_unit():
			stmts = stmt.stmts
			if len(stmts) == 0 or not stmts[-1].is_stmt_return():
				warning("expected return operator at end", stmt.ti)
				retval = create_default_value(fn.type.to, ti=stmt.ti)
				stmts.append(StmtReturn(retval, ti=stmt.ti))

	df.stmt = stmt
	# тело слабой функции может заменить определение из другого модуля,
	# так что ее вызов нельзя сворачивать по этому телу:
	#   @weak func level () -> Int32 { return 1 }   // level() != 1, если есть сильная
	fn.is_pure = purity.func_is_pure(fn, stmt) and not (df.hasAttribute('runtime') or df.hasAttribute('weak'))
	if fn.is_pure:
		fn.pure_retval = purity.func_pure_retval(stmt)

	state.csymtab = state.csymtab.parent_get()  # remove params symtab

	state.cfunc = prev_cfunc
	state.loop_depth = prev_loop_depth
	state.cdef = prev_cdef

#	if fn.is_pure:
#		info("pure function", x['ti'])

	return df


def build_func_type(x, fn):
	xt = x['type']
	if xt['kind'] == 'func':
		ft = typeexpr.do_type_func(xt, ctx=None)
	else:
		# experimental: `func name: FuncType { ... }` — signature borrowed
		# from a named function type instead of spelled out inline
		ft = typeexpr.do_type(xt, ctx=None)
		if not ft.is_bad() and not ft.is_func():
			error("expected a function type", xt['ti'])
			ft = TypeBad(xt['ti'])
	# a bad parameter or result is reported already; the function is then
	# bad as a whole, and its calls and body stay quiet
	if ft.is_func():
		if ft.to.is_bad() or any(p.type.is_bad() for p in ft.params):
			ft = TypeBad(xt['ti'])
	fn.change_type(ft)


def new_def_func(x, v):
	definition = StmtDefFunc(v.id, v, None, x['ti'])
	definition.module = state.csem.hlir
	definition.access_level = define.get_access_level(x)
	definition.nl = x['nl']
	v.definition = definition
	return definition


def create_params(fn):

	params = fn.type.params
	fn.param_values = []

	i = 0
	while i < len(params):
		param = params[i]
		param_value = ValueConst(param.type, param.id, init_value=ValueUndefined(param.type), ti=param.ti)
		param_value.storage_class = HLIR_VALUE_STORAGE_CLASS_PARAM
		param_value.stage = HLIR_VALUE_STAGE_RUNTIME
		state.csymtab.value_add(param.id.str, param_value, is_public=False)
		fn.param_values.append(param_value)
		i += 1


# Параметр, к которому тело ни разу не обратилось - warning.
# Намеренно неиспользуемый параметр помечается `x: @unused T`.
# Функции без тела (объявления) сюда не попадают.
def check_unused_params(fn):
	for p in fn.param_values:
		if id(p) not in state.used_params and not p.type.hasAttribute('unused'):
			warning("parameter '%s' is not used" % p.id.str, p.ti)
