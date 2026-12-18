# src/semantic/define.py
#
# Definitions: type, const, var and func, and the checks of their interface.

import re

from hlir import *
from printer import str_type
from error import *
from parser import AST_VALUE_STRING, AST_VALUE_UNDEFINED
from settings import get_setting
from . import (
	annotations, attributes, expr, purity, resolver, state, statement,
	typeexpr, util,
)
from .cons import value_cons_implicit, value_cons_default, info_number_into_word
from .symtab import Symtab


def def_type_proto(x):
	# Имя встроенного типа (Bool, Size, Int32, ...) занято: LLVM-бэкенд
	# выдает глобальные типы под их собственным именем, и `%Size` столкнулся
	# бы с прелюдией. Word/Int/Nat (модуль builtin) переопределять можно:
	# libc/ctypes* делает их C-алиасами.
	id_str = x['id']['str']
	if state.builtinSymtab.type_get(id_str) != None:
		error("redefinition of builtin type `%s`" % id_str, x['id']['ti'])

	is_public = get_access_level(x) == HLIR_ACCESS_LEVEL_PUBLIC
	t = Type(x['ti'])  # Incomplete type (!)
	definition = new_def_type(x, t)
	state.csymtab.type_add(x['id']['str'], t, is_public=is_public)
	t.id = definition.id
	return definition


def def_type_common(x, nt):

	ctx = None

	if x['type'] == None:
		return StmtBad(x['ti'])  # the parser has already reported it

	# StmtDefType уже создан при декларации типа (def_type_proto)
	definition = nt.definition
	id = definition.id

	prev_cdef = state.cdef
	state.cdef = definition

	ty = typeexpr.do_type(x['type'], ctx=ctx)

	# an alias of a type still resolving is the cycle itself:
	#   type A = B
	#   type B = A   ->   'A' depends on itself: A -> B -> A
	if ty.is_incompleted():
		resolver.error_incompleted_type(state.csem.resolver, ty, x['type']['ti'])
		ty = TypeBad(x['ti'])

	if ty.is_record():
		# 'default' -> 'private' &
		# 'default' -> 'public' for @public record
		for f in ty.fields:
			if f.access_level == HLIR_ACCESS_LEVEL_UNDEFINED:
				if ty.hasAttribute("public"): #or is_local_context():
					f.access_level = HLIR_ACCESS_LEVEL_PUBLIC
				else:
					f.access_level = HLIR_ACCESS_LEVEL_PRIVATE

	# правая часть плохая - имя становится плохим типом, а не остается
	# недоопределенным: иначе каждое его использование - еще одна ошибка,
	# а из другого модуля - падение (BUG#130)
	#	type A = Zzz   // error: undefined type
	#	var a: A       // молча, как с ValueBad
	# definition сохраняем: по нему проверяется доступ (a.T приватный?)
	if ty.is_bad():
		nt.update(TypeBad(x['ti']))
		nt.definition = definition
		nt.module = state.csem.hlir
		state.cdef = prev_cdef
		return StmtBad(x['ti'])

	if definition.access_level == HLIR_ACCESS_LEVEL_PUBLIC:
		pi = check_public_interface(ty, x['type']['ti'])
		if pi != None:
			error_private_in_public("type", definition.id.str, pi)

	definition.original_type = ty

	# поскольку этот тип здесь связывается с идентификатором
	# он уже не анонимный
	if ty in state.csem.hlir.anon_types:
		state.csem.hlir.anon_types.remove(ty)

	# Замещаем внутренности undefined типа на тип справа
	# расширяем атрибуты
	nt.update(ty)


	nt.definition = definition
	nt.module = state.csem.hlir

	if nt.is_record() and nt.layout == TYPE_RECORD_LAYOUT_UNKNOWN:
		nt.layout = TYPE_RECORD_LAYOUT_EXACT

	assert(nt.definition != None)

	state.cdef = prev_cdef

	return definition


# Аннотации, общие для всех глобальных определений (attributes.def_set_common).
# Аннотации глобальных определений разбираются и ставятся на определение
# в фазе C, на прототипах (toplevel.annotate)
COMMON_ANNOS = ('alias', 'extern', 'used', 'unused', 'c_no_print', 'deprecated')

TYPE_ANNOS = COMMON_ANNOS
CONST_ANNOS = COMMON_ANNOS + ('section', 'alignment', 'cbyvalue')
VAR_ANNOS = COMMON_ANNOS + ('section', 'alignment', 'nonstatic', 'weak')
# @runtime: функция не считается чистой, и ее вызов никогда не
# сворачивается на этапе компиляции (см. func_is_pure, ct_call)
FUNC_ANNOS = COMMON_ANNOS + (
	'section', 'alignment',
	'noinline', 'inlinehint', 'inline', 'nonstatic', 'runtime', 'weak',
)

# У локальных символа нет: ни секции, ни @weak, ни имени в выводе
#   clang: 'section' attribute only applies to functions, global variables...
LOCAL_CONST_ANNOS = ('cbyvalue',)
LOCAL_VAR_ANNOS = ('alignment', 'nonstatic', 'static')
LOCAL_FUNC_ANNOS = ()


def def_type_global(x):
	# глобальный тип уже был задекларирован при первом проходе,
	# теперь доопределяем его
	nt = state.csymtab.type_get(x['id']['str'])
	if not nt.is_incompleted():
		error("type redefinition", x['ti'])
		return StmtBad(x['ti'])

	if x['is_decl']:
		return def_type_extern(x, nt)
	return def_type_common(x, nt)


# Значение @extern типа завести нельзя: размер его неизвестен
def error_extern_type_value(t, ti):
	error("value of extern type '%s', use a pointer" % str_type(t), ti)


# `@extern type T` - тип определен снаружи: известно только имя.
# Сам @extern (выходное имя) разбирает attributes.def_set_extern
def def_type_extern(x, nt):
	ast_annos = x['annos']
	if not any(a['kind'] == 'extern' for a in ast_annos):
		error("type declaration without @extern, expected '='", x['ti'])
		return StmtBad(x['ti'])

	# имя уходит в C как есть: только typedef, не `struct tag`
	for a in ast_annos:
		if a['kind'] != 'extern' or a['args'] == []:
			continue
		v = a['args'][0]['value']
		if v['kind'] == AST_VALUE_STRING and not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', v['str']):
			error("@extern on a type takes a typedef name, like \"FILE\"", v['ti'])

	definition = nt.definition
	nt.update(TypeOpaque(x['ti']))
	nt.origin = nt
	nt.definition = definition
	nt.module = state.csem.hlir
	definition.original_type = nt
	return definition


# Returns (type, init value, the type as written or None if inferred).
# The written one is kept apart: a holed type is replaced by the
# initializer's, `var a: []Int32 = [1, 2]` -> [2]Int32
def process_field_common(x, allow_cons_default=False, *, ctx):

	var_type = None
	if x['type'] != None:
		var_type = typeexpr.do_type(x['type'], ctx=ctx)
	written_type = var_type

	init_value = expr.do_rvalue(x['init_value'], ctx=ctx)
	if var_type != None:
		init_value = value_cons_implicit(var_type, init_value)
		if var_type.is_holed():
			var_type = init_value.type

	else: # var_type == None:
		if init_value.is_undefined():
			# ERROR: type & value are undefined!
			nv = ValueBad(ti=x['ti'])
			state.csymtab.value_add(x['id']['str'], nv, is_public=get_access_level(x) == HLIR_ACCESS_LEVEL_PUBLIC)
			return nv.type, nv, None

		if allow_cons_default:
			init_value = value_cons_default(init_value)
		var_type = Type.copy(init_value.type)

	if not Type.eq(var_type, init_value.type):
		error("type mismatch %s & %s" % (str_type(var_type), str_type(init_value.type)), x['ti'])
		info_number_into_word(var_type, init_value.type, init_value.ti)

	return var_type, init_value, written_type


# `m.x` names something m has but does not export: either m's own private
# definition, or one m took in with a plain (not `public`) include
def error_not_exported(kind, module, ns, name, x, ti):
	definition = getattr(x, 'definition', None)
	if definition == None or getattr(definition, 'module', None) in [None, module]:
		error("access to private %s `%s.%s`" % (kind, ns, name), ti)
	else:
		error("%s `%s.%s` is not exported: `%s` includes it without `public`" % (kind, ns, name, ns), ti)


# Ошибка ставится на упоминание private типа (поле/параметр-виновник),
# а текст называет публичное определение, которое его раскрывает.
def error_private_in_public(kind, name, pi):
	pt, ti = pi
	error("public %s `%s` exposes private type `%s`" % (kind, name, str_type(pt)), ti)


# x - a global definition whose name a value above it has taken (or an
# include, a builtin): only the first one gets defined
def error_redefinition(x):
	name = x['id']['str']
	error("redefinition of '%s'" % name, x['id']['ti'])
	info("previous definition was here", state.csymtab.value_get(name).ti)


# Ищет private тип в интерфейсе типа t (тип public сущности).
# Возвращает (первый найденный private тип, позиция его упоминания)
# или None.
# На именованном типе спуск останавливается: его собственное
# определение проверяется отдельно, при его объявлении
# (это же защищает от зацикливания на рекурсивных типах).
# Private поля записи в интерфейс не входят.
#
# Позиция: именованный тип - общий объект из таблицы символов, и его
# ti - позиция определения, а не упоминания. Поэтому позицию берем
# у ближайшего поля/параметра, а выше них - ti из AST, который
# передает вызывающий (ti).
def check_public_interface(t, ti):
	if t.definition != None:
		if t.definition.access_level == HLIR_ACCESS_LEVEL_PRIVATE:
			return (t, ti)
		return None

	if t.is_pointer():
		return check_public_interface(t.to, ti)

	if t.is_array():
		return check_public_interface(t.of, ti)

	if t.is_record():
		for f in t.fields:
			if f.access_level != HLIR_ACCESS_LEVEL_PRIVATE:
				pi = check_public_interface(f.type, f.ti)
				if pi != None:
					return pi
		return None

	if t.is_func():
		for p in t.params:
			pi = check_public_interface(p.type, p.ti)
			if pi != None:
				return pi
		return check_public_interface(t.to, ti)

	if t.is_variant():
		for v in t.variants:
			pi = check_public_interface(v, ti)
			if pi != None:
				return pi
		return None

	return None


# common method for global & local consts
# Глобальной константе definition приходит готовым (прототип фазы C), и
# аннотации на нем уже стоят (toplevel.annotate); локальная заводит все здесь
def def_const_common(x, is_global=False, definition=None):

	ctx = None

	if definition == None:
		definition = new_def_const(x)
	id = definition.id

	prev_cdef = state.cdef
	state.cdef = definition

	# пока cdef - сама константа: ссылка из аргумента становится зависимостью
	if not is_global:
		annos = annotations.do_annotations(x['annos'], LOCAL_CONST_ANNOS, 'local constant')
		attributes.set_flags(definition, annos, ('cbyvalue',))

	const_type, init_value, definition.written_type = process_field_common(x, ctx=ctx)
	if init_value.is_bad():
		# осознанно пропускаем ошибку, чтобы не плодить кучу ошибок дальше; это ок
		pass

	if const_type.is_opaque():
		error_extern_type_value(const_type, x['ti'])
	elif typeexpr.is_forbidden_const(const_type):
		error("unsuitable type", x['ti'])

	if definition.access_level == HLIR_ACCESS_LEVEL_PUBLIC:
		# generic public const разрешена: в .h она уходит макросом со значением
		#   public const msInSecond = 1000  ->  #define M_MS_IN_SECOND 1000
		#if const_type.is_generic():
		#	error("public constant must have a non-generic type", x['ti'])
		pi = check_public_interface(const_type, x['type']['ti'] if x['type'] != None else x['ti'])
		if pi != None:
			error_private_in_public("constant", id.str, pi)

	const_value = ValueConst(const_type, id, init_value=init_value, ti=id.ti)
	const_value.is_initialized = True  #not init_value.is_undefined()
	const_value.stage = init_value.stage
	state.csymtab.value_add(id.str, const_value, is_public=get_access_level(x) == HLIR_ACCESS_LEVEL_PUBLIC)

	if init_value.is_immediate():
		Value.cp_immediate(const_value, init_value)

	#definition = StmtDefConst(id, const_value, init_value, x['ti'])
	definition.value = const_value
	definition.init_value = init_value
	const_value.definition = definition

	state.cdef = prev_cdef
	return definition


# Как def_const_common: глобальной definition приходит готовым, с аннотациями
def def_var_common(x, definition=None):

	if definition == None:
		definition = new_def_var(x)
	id = definition.id

	prev_cdef = state.cdef
	state.cdef = definition

	# пока cdef - сама переменная: ссылка из аргумента становится зависимостью
	if util.is_local_context():
		annos = annotations.do_annotations(x['annos'], LOCAL_VAR_ANNOS, 'local variable')
		attributes.def_set_placement(definition, annos)
		attributes.set_flags(definition, annos, ('nonstatic', 'static'))

	var_type, init_value, definition.written_type = process_field_common(x, allow_cons_default=True, ctx=None)

	if init_value.is_bad():
		# осознанно пропускаем ошибку, чтобы не плодить кучу ошибок дальше; это ок
		pass

	if definition.access_level == HLIR_ACCESS_LEVEL_PUBLIC:
		if get_setting('public_vars_forbidden'):
			error("public variables are forbidden", x['ti'])
		else:
			pi = check_public_interface(var_type, x['type']['ti'] if x['type'] != None else x['ti'])
			if pi != None:
				error_private_in_public("variable", id.str, pi)

	if var_type.is_opaque():
		error_extern_type_value(var_type, x['ti'])
	elif typeexpr.is_forbidden_var(var_type):
		error("unsuitable type", x['ti'])

	# аннотации навешиваются уже после def_var_common, поэтому смотрим в AST;
	# extern бывает только у глобала, у него размер массива приходит извне
	# mass
	is_extern = any(a['kind'] == 'extern' for a in x['annos'])
	if is_extern:
		if not init_value.is_undefined():
			error("initializer in extern variable definition", init_value.ti)
		# only the outer length may come from outside:
		#   []Int32    ->  extern int32_t a[];       // ok
		#   [2][]Int32 ->  extern int32_t a[2][];    // incomplete element type
		if var_type.is_array() and var_type.of.is_holed():
			error("extern variable of array of unsized arrays type", x['ti'])
	else:
		# [2][]Int32 needs the initializer too: it gives the rows their length
		if var_type.is_holed() and init_value.is_undefined():
			error("variable of unsized array type requires an initializer", x['ti'])

	if init_value.is_undefined():
		init_value = zero_default_value(var_type)

	var_value = ValueVar(var_type, id, init_value=init_value, ti=id.ti)
	var_value.is_initialized = not init_value.is_undefined()
	var_value.stage = HLIR_VALUE_STAGE_RUNTIME
	state.csymtab.value_add(id.str, var_value, is_public=get_access_level(x) == HLIR_ACCESS_LEVEL_PUBLIC)

	definition.value = var_value
	definition.init_value = init_value
	var_value.definition = definition

	state.cdef = prev_cdef

	return definition



# TODO: centity -> instead cmodule/cfunc;
# rm Value#module -> tree instead


# Константа не говорит, как хранится, но размещение - требование извне
# программы (секция, выравнивание, символ для C или отладчика) - делает
# глобальную константу символом модуля, скаляр тоже:
#   @used const version: Nat32 = 0x0102  ->  @version = internal constant i32 258
# Константа с @extern уже символ, только чужого модуля
CONST_SYMBOL_ANNOTATIONS = ('section', 'alignment', 'used')


def const_requires_symbol(df):
	if df.hasAttribute('extern'):
		return False
	return any(df.hasAttribute(a) for a in CONST_SYMBOL_ANNOTATIONS)


# proto - прототип фазы C, с аннотациями. Его нет, если имя уже было
# занято: тогда это ошибка, а аннотации ставятся здесь (annos)
def def_const_global(x, annos, proto):

	if proto == None and util.id_already_used(x['id']['str']):
		error_redefinition(x)
		return StmtBad(x['ti'])

	df = def_const_common(x, is_global=True, definition=proto)
	if proto == None:
		attributes.def_set_global(df, annos, x)
	if df.is_stmt_bad():
		return df

	df.value.storage_class = HLIR_VALUE_STORAGE_CLASS_GLOBAL

	iv = df.init_value
	if not iv.is_undefined():
		if iv.is_runtime():
			error("expected immediate value", iv.ti)

	# у символа должен быть тип, а generic-константа его обретает только
	# на месте использования:
	#   @section(".rodata") const k = 4         // Int32? Nat8?
	#   @section(".rodata") const k: Int32 = 4
	if df.value.type.is_generic():
		for a in x.get('annos') or []:
			if a['kind'] in CONST_SYMBOL_ANNOTATIONS:
				error("@%s needs a constant of a concrete type, like `const k: Int32 = 4`" % a['kind'], a['ti'])
				break

	return df


def def_var_global(x, annos, proto):

	if proto == None and util.id_already_used(x['id']['str']):
		error_redefinition(x)
		return StmtBad(x['ti'])

	df = def_var_common(x, definition=proto)
	if proto == None:
		attributes.def_set_global(df, annos, x)
	if df.is_stmt_bad():
		return df

	df.value.storage_class = HLIR_VALUE_STORAGE_CLASS_GLOBAL
	df.value.is_initialized = True

	# the value of a variable is not a constant, its address is:
	#   var a: Int32 = v   // C: static int32_t a = v;  - clang refuses
	#   var p = &v
	iv = df.init_value
	if not iv.is_undefined() and not iv.is_bad() and iv.is_runtime():
		error("a global initializer must be a compile-time expression", iv.ti)

	return df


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


def def_func_proto(x):
	is_public = get_access_level(x) == HLIR_ACCESS_LEVEL_PUBLIC

	if util.id_already_used(x['id']['str'], shallow=True):
		error_redefinition(x)

	# Create function value with incomplete type
	t = Type(x['ti'])  # Incomplete type (!)
	v = ValueFunc(t, util.do_id(x['id']), x['ti'])

	definition = new_def_func(x, v)

	state.csymtab.value_add(x['id']['str'], v, is_public=is_public)
	v.storage_class = HLIR_VALUE_STORAGE_CLASS_GLOBAL

	return definition


# Аннотации глобальной функции уже стоят на ее прототипе (toplevel.annotate);
# вложенной они не положены
def def_func_full(x):

	if util.is_local_context():
		# this is a nested function
		def_func_proto(x)

	# значение функции уже существует, (возможно - undefined)
	# тк мы ранее сделали проход
	fn = state.csymtab.value_get(x['id']['str'])

	prev_cdef = state.cdef
	df = fn.definition
	state.cdef = df

	if util.is_local_context():
		annotations.do_annotations(x['annos'], LOCAL_FUNC_ANNOS, 'local function')

	# a global function has its signature built already (define_item);
	# a nested one is built here
	if fn.type.is_incompleted():
		build_func_type(x, fn)
		if fn.type.is_incompleted():
			state.cdef = prev_cdef
			return StmtBad(x['ti'])

	if state.cdef.access_level == HLIR_ACCESS_LEVEL_PUBLIC:
		# позиция для возвращаемого типа (параметры несут свою)
		xt = x['type']
		pi = check_public_interface(fn.type, xt['to']['ti'] if xt['kind'] == 'func' else xt['ti'])
		if pi != None:
			error_private_in_public("func", df.id.str, pi)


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
		check_block(stmt)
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


# Параметр, к которому тело ни разу не обратилось - warning.
# Намеренно неиспользуемый параметр помечается `x: @unused T`.
# Функции без тела (объявления) сюда не попадают.
def check_unused_params(fn):
	for p in fn.param_values:
		if id(p) not in state.used_params and not p.type.hasAttribute('unused'):
			warning("parameter '%s' is not used" % p.id.str, p.ti)


# check block for unused vars
def check_block(block):
	for stmt in block.stmts:
	#	check_stmt(stmt)
		pass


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


def get_access_level(x, default=HLIR_ACCESS_LEVEL_PRIVATE):
	if util.is_local_context():
		return HLIR_ACCESS_LEVEL_LOCAL

	if x['access_modifier'] == HLIR_ACCESS_LEVEL_UNDEFINED:
		return default
	return x['access_modifier']


def new_def_type(x, nt):
	definition = StmtDefType(util.do_id(x['id']), nt, None, x['ti'])
	definition.module = state.csem.hlir
	definition.access_level = get_access_level(x)
	definition.nl = x['nl']
	nt.definition = definition
	return definition


def new_def_const(x):
	definition = StmtDefConst(util.do_id(x['id']), const_value=None, init_value=None, ti=x['ti'])
	definition.module = state.csem.hlir
	definition.access_level = get_access_level(x)
	definition.nl = x['nl']
	return definition


def new_def_var(x):
	definition = StmtDefVar(util.do_id(x['id']), var_value=None, init_value=None, ti=x['ti'])
	definition.module = state.csem.hlir
	definition.access_level = get_access_level(x)
	definition.nl = x['nl']
	return definition


def new_def_func(x, v):
	definition = StmtDefFunc(v.id, v, None, x['ti'])
	definition.module = state.csem.hlir
	definition.access_level = get_access_level(x)
	definition.nl = x['nl']
	v.definition = definition
	return definition


# Прототип глобальной const/var (фаза C): определение и значение с
# неполным типом под ее именем. Найдя его, поиск разбирает определение
# по требованию, а def_const_global/def_var_global заменяют его
# настоящим значением:
#   const b = a + 1   // a - прототип: разбирается здесь
#   const a = 1
def def_value_proto(x):
	if x['kind'] == 'const':
		definition = new_def_const(x)
		cls = ValueConst
	else:
		definition = new_def_var(x)
		cls = ValueVar
	t = Type(x['ti'])  # Incomplete type (!)
	v = cls(t, definition.id, init_value=ValueUndefined(t, x['ti']), ti=x['ti'])
	v.definition = definition
	definition.value = v
	is_public = get_access_level(x) == HLIR_ACCESS_LEVEL_PUBLIC
	state.csymtab.value_add(x['id']['str'], v, is_public=is_public)
	return definition

