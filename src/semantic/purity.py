# src/semantic/purity.py
#
# Pure functions: a call whose value depends on its arguments only, and
# so is evaluated at compile time (call.py).  Imports nothing of the
# package, so its names may be imported by name (see semantic/__init__.py).

from hlir import *


# Чистая функция - та, вызов которой с одними и теми же аргументами можно
# вычислить на этапе компиляции: её тип чист (type_is_pure_func), а тело -
# ровно один `return <выражение>`, и само выражение чисто (value_is_pure_expr).
# Функция без тела (внешняя) чистой не бывает: что она делает - неизвестно
def func_is_pure(fn, body):
	if body == None or not fn.type.is_func():
		return False
	if not type_is_pure_func(fn.type):
		return False
	retval = func_pure_retval(body)
	if retval == None:
		return False
	return value_is_pure_expr(retval)


# Выражение под единственным `return` тела, либо None
def func_pure_retval(body):
	stmts = [s for s in body.stmts if not s.is_stmt_comment()]
	if len(stmts) != 1 or not stmts[0].is_stmt_return():
		return None
	return stmts[0].value


# Чистый тип функции: нет переменных аргументов, результат не Unit,
# и ни параметры, ни результат не несут ссылок наружу (см. type_has_ref)
def type_is_pure_func(t):
	if t.extra_args or t.to.is_unit():
		return False
	if type_has_ref(t.to):
		return False
	for param in t.params:
		if type_has_ref(param.type):
			return False
	return True


# Тип несёт ссылку на память вне себя: указатель (в том числе спрятанный
# в поле записи, элементе массива или варианте), функция, va_list,
# @extern тип. Через такую величину функция может читать или менять
# чужое состояние. Рекурсия конечна: тип может сослаться на себя
# только через указатель, а на нём обход останавливается
def type_has_ref(t):
	if t.is_pointer() or t.is_func() or t.is_va_list() or t.is_opaque():
		return True
	if t.is_array():
		return type_has_ref(t.of)
	if t.is_record():
		return any(type_has_ref(f.type) for f in t.fields)
	if t.is_variant():
		return any(type_has_ref(v) for v in t.variants)
	return False


# Выражение чистое, если его значение зависит только от параметров и
# констант: не читает переменных, не касается памяти через ссылки и
# вызывает только чистые функции. Неизвестный вид значения - нечистый.
# (не путать с полем is_pure у ValueFunc - чистота самой функции)
def value_is_pure_expr(v):
	if isinstance(v, ValueCall):
		f = v.func
		if isinstance(f, ValueAccessModule):
			f = f.value
		if not (isinstance(f, ValueFunc) and f.is_pure):
			return False
		if type_has_ref(v.type):
			return False
		return all(value_is_pure_expr(a.value) for a in v.args)

	# ссылка на память - указатель, функция как значение и т.п.;
	# заодно ловит разыменование и указатель, собранный из числа
	if v.type == None or v.is_bad() or type_has_ref(v.type):
		return False

	if isinstance(v, (ValueLiteral, ValueUndefined,
	                  ValueSizeofType, ValueSizeofValue,
	                  ValueLengthofType, ValueLengthofValue,
	                  ValueAlignofType, ValueAlignofValue, ValueOffsetof)):
		# sizeof и родня своего операнда не вычисляют
		return True

	if isinstance(v, ValueArray):
		return all(value_is_pure_expr(x) for x in v.asset if isinstance(x, Value))

	if isinstance(v, ValueRecord):
		return all(value_is_pure_expr(x.value) for x in v.asset)

	if isinstance(v, ValueConst):
		# параметр или константа; локальных констант в теле из одного
		# return не бывает
		return v.is_param() or v.is_global()

	if isinstance(v, (ValueAccessModule, ValueNot, ValueNeg, ValuePos,
	                  ValueSubexpr, ValueCons)):
		return value_is_pure_expr(v.value)

	if isinstance(v, (ValueBin, ValueShl, ValueShr)):
		return value_is_pure_expr(v.left) and value_is_pure_expr(v.right)

	if isinstance(v, ValueAccessRecord):
		return value_is_pure_expr(v.left)

	if isinstance(v, ValueIndex):
		return value_is_pure_expr(v.left) and value_is_pure_expr(v.index)

	if isinstance(v, ValueSlice):
		return all(value_is_pure_expr(x) for x in (v.left, v.index_from, v.index_to))

	# ValueVar (любая переменная), ValueFunc как значение, ValueRef,
	# ValueDeref, ValueNew, va_* и всё, что появится потом
	return False

