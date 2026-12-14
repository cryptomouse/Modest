# src/semantic/typeexpr.py
#
# Type expressions: AST type -> HLIR Type.

import copy

from hlir import *
from error import *
from . import annotations, attributes, define, expr, resolver, state, statement, util


# pos - position no
# offset - real offset (address inside container struct)
def do_field(x, ctx, default_access_level=HLIR_ACCESS_LEVEL_PRIVATE):
	id = util.do_id(x['id'])
	field_type, init_value, _ = define.process_field_common(x, ctx=ctx)
	if field_type.is_opaque():
		define.error_extern_type_value(field_type, x['ti'])
	elif is_forbidden_field(field_type):
		error("unsuitable type", x['ti'])

	if field_type.is_incompleted():
		resolver.error_incompleted_type(state.cmodule, field_type, x['type']['ti'] if x['type'] != None else x['ti'])
		field_type = TypeBad(x['ti'])

	# get_access_level тут не подходит: в локальном контексте он вернет
	# LOCAL, затерев явный модификатор поля
	access_level = x['access_modifier']
	if access_level == HLIR_ACCESS_LEVEL_UNDEFINED:
		access_level = default_access_level
	f = Field(id, field_type, init_value=init_value, access_level = access_level, ti=x['ti'])
	ast_annos = x['annos'].copy()
	attributes.field_set_alias(f, ast_annos)
	f.add_atts(ast_annos)
	f.nl = x['nl']
	return f




# Использовался для сквозного доступа по вложенным импортам
# но я принял решения запретить сквозной импорт тк это создает много проблем
# Если что то нужно - импортируй явно
#def get_module_by_path(path):
#	global cmodule
#	mod = cmodule
#	with_private=True
#	for id in path:
#		if isinstance(id, Id):
#			id_str = id.str
#		else:
#			id_str = id['str']
#		imp = mod.get_import(id_str, with_private=True)
#		with_private=False
#		if imp == None:
#			#error("module '%s' not found" % id_str, id.ti)
#			return None  # not found
#		mod = imp.module
#	return mod


def do_type_named(x, anno, ctx, on_demand=True):
	id = x['id']
	id_str = id['str']

	t = None
	if 'module_path' in x:
		if len(x['module_path']) > 1:
			error("via import is forbidden", x['ti'])
			return TypeBad(x['ti'])

		left_id_str = x['module_path'][0]['str']
		imp = state.cmodule.get_import(left_id_str, with_private=True)
		if imp == None:
			error("module '%s' not found" % left_id_str, x['ti'])
			return TypeBad(x['ti'])

		module = imp.module #get_module_by_path(x['module_path'])

		if module == None:
			error("unknown namespace", x['ti'])
			return TypeBad(x['ti'])

		t = module.public_type_get(id_str)

		if t == None:
			pt = module.private_type_get(id_str)
			if pt != None:
				define.error_not_exported("type", module, left_id_str, id_str, pt, x['ti'])
			else:
				error("undefined type2", x['ti'])
			return TypeBad(x['ti'])

		# импорт уже разобран целиком (рекурсивный запрещен), а плохой
		# алиас в нем - TypeBad: недоопределенным тип отсюда не приходит
		assert not t.is_incompleted()

	else:
		if id_str in ['Char16', 'Char32', 'Str16', 'Str32']:
			# включаем в модуле поддержку unicode
			util.cmodule_use('use_unicode')
		elif id_str in ['Fixed32', 'Fixed64']:
			# (!) не только операции, но и само УПОМИНАНИЕ типа требует
			# хелпера: в C имя типа это __fixedX, и без typedef объявление
			# не соберется (var x: Fixed32 без единой операции над ним)
			util.cmodule_use('use_fixed_point')

		t = state.csymtab.type_get(id_str)

	if t == None:
		error("undefined type", x['ti'])
		return TypeBad(x['ti'])

	# если дело происходит не в определении типа и пришел undefined тип
	if state.cdef != None and t.is_incompleted():
		state.cdef.deps.append(t)

	if on_demand:
		resolver.type_on_demand(state.cmodule, t)

	definition = getattr(t, 'definition', None)
	if definition != None:
		util.check_deprecated(definition, "type", x['ti'])

	return t


def change_type_layout(t, layout, ti):
	if not layout in [TYPE_RECORD_LAYOUT_UNKNOWN, TYPE_RECORD_LAYOUT_EXACT, TYPE_RECORD_LAYOUT_PACKED, TYPE_RECORD_LAYOUT_UNION]:
		error("unsupported layout", ti)

	# раскладку записи считает calc_record_size_align, а она
	# отработала в TypeRecord.__init__ - до того, как атрибут
	# вообще стало откуда взять; пересчитываем её здесь.
	# Поля при этом копируем: copy() поверхностный, а смещение
	# живёт в самом поле - иначе packed-копия сдвинет поля
	# исходному типу
	if t.is_record():
		t.fields = [copy.copy(f) for f in t.fields]
		t.size, t.align = calc_record_size_align(t.fields, layout)

		if t.layout != layout:
			# copy() перед вызовом (do_type) - поверхностный и
			# сохраняет uid исходной записи, а раскладка - её часть: две
			# записи с одинаковыми полями, но разными смещениями/размером -
			# это разные C-структуры, и бэкенды используют uid именно
			# чтобы это различать (см. rec_uid) - иначе `Packed.uid ==
			# Record.uid` при разных @layout, и приведение между ними
			# бэкенд принимает за отождествление одной и той же структуры
			t.uid = get_record_uid()

	t.layout = layout
	return t


def do_type_pointer(x, anno, ctx):
	# a pointer needs no more than the prototype, and resolving the type
	# behind it would make a cycle out of nothing:
	#   type L = {head: *M}   // M -> L, while L is resolving
	#   type M = {l: L}
	to = do_type(x['to'], ctx=ctx, on_demand=False)
	return TypePointer(to, ti=x['ti'])


def do_type_array(x, anno, ctx):
	of = do_type(x['of'], ctx=ctx)

	if of.is_incompleted():
		resolver.error_incompleted_type(state.cmodule, of, x['of']['ti'])
		return TypeBad(x['ti'])
	elif of.is_opaque():
		error("array of an extern type, use a pointer", x['of']['ti'])

	volume = expr.do_rvalue_integral(x['size'], ctx=ctx)

	# размер не вычислился - сам тип плохой: массив с bad-размером считался
	# бы sized (volume не undefined), а volume.asset у него None
	#	var a: [zz]Int32
	#	a = [1, 2]   // дополнение нулями до None -> падение компилятора
	if volume.is_bad():
		return TypeBad(x['ti'])

	if not volume.is_undefined():
		if volume.is_runtime():
			if util.is_local_context():
				state.cfunc.addAttribute('stacksave')
			else:
				error("non local VLA are forbidden", x['ti'])

	nt = TypeArray(of, volume, ti=x['ti'])

	# [][] разрешено создавать, но они отольются в [] в backend, и чтобы снмим работать нужно привести явно к [n][m] (!)
	#if nt.is_unsized_array() and of.is_unsized_array():
	#	error("unsized arrays of unsized arrays are forbidden", of.ti)
	return nt


# Нужен для анонимных структур
# и чтобы отличать копии типа структура от реально другой структуры (C)
rec_uid = 0


def get_record_uid():
	global rec_uid
	x = rec_uid
	rec_uid += 1
	return x


# Метка @branded-типа: у каждого свой номер, и Type.eq различает по нему
# типы одного устройства.  0 - не branded (Type.brand по умолчанию)
brand_cnt = 0


def get_brand():
	global brand_cnt
	brand_cnt += 1
	return brand_cnt


var_uid = 0


def get_var_uid():
	global var_uid
	x = var_uid
	var_uid += 1
	return x


def do_type_record(x, anno, ctx):
	fields = []

	uid = get_record_uid()

	for ast_field in x['fields']:
		field = do_field(ast_field, ctx=ctx, default_access_level=HLIR_ACCESS_LEVEL_UNDEFINED)

		# redefinition?
		field_id_str = field.id.str
		field_already_exist = get_item_by_id(fields, field_id_str)
		if field_already_exist != None:
			error("redefinition of '%s' field" % field_id_str, field.ti)
			continue

		#if 'comments' in field:
		for comment in ast_field['comments']:
			field.comments.append(statement.do_stmt_comment(comment))

		if ast_field['line_comment']:
			field.line_comment = statement.do_stmt_comment(ast_field['line_comment'])

		check_no_vla(field.type, "a record field", field.ti)

		fields.append(field)

	t = TypeRecord(fields, ti=x['ti'])

	t.uid = uid

	return t


# VLA бывает только типом самой переменной, константы или локального
# типа (и значения: конструирование, sizeof) - там его границы снимаются
# при объявлении. Внутри поля записи, параметра или варианта их снять
# негде, и размер такого типа не определен. Вне функции VLA уже отверг
# do_type_array, второй раз об этом не говорим
def check_no_vla(t, where, ti):
	if util.is_local_context() and t.contains_vla():
		error("VLA in %s is forbidden" % where, ti)


def do_type_variant(x, anno, ctx):
	#info("variant type", x['ti'])
	uid = get_var_uid()
	variants = [do_type(v, ctx=ctx) for v in x['variants']]
	for v, ast_v in zip(variants, x['variants']):
		check_no_vla(v, "a variant", ast_v['ti'])
	t = TypeVariant(variants=variants, ti=x['ti'])
	t.uid = uid
	return t


def do_type_func(x, anno, func_id="_", *, ctx):
	params = []
	for _param in x['params']:
		param = do_field(_param, ctx=ctx)
		# @extern type уже отловил do_field
		if is_forbidden_param(param.type) and not param.type.is_opaque():
			error("forbidden param type", param.ti)
		check_no_vla(param.type, "a function type", param.ti)
		if param != None:
			params.append(param)

	to = do_type(x['to'], ctx=ctx)
	check_no_vla(to, "a function type", x['to']['ti'])

	if to.is_incompleted():
		resolver.error_incompleted_type(state.cmodule, to, x['to']['ti'])

	if to.is_opaque():
		define.error_extern_type_value(to, x['to']['ti'])
	elif is_forbidden_retval(to):
		error("forbidden retval type", x['to']['ti'])

	return TypeFunc(params, to, x['arghack'], ti=x['ti'])


# on_demand=False: a named type stays a prototype if it is not resolved
# yet (see do_type_pointer)
def do_type(x, ctx, on_demand=True):
	t = None

	ast_annos = copy.copy(x['annos'])

	k = x['kind']
	if k == 'named': t = do_type_named(x, ast_annos, ctx=ctx, on_demand=on_demand)
	elif k == 'func': t = do_type_func(x, ast_annos, ctx=ctx)
	elif k == 'pointer': t = do_type_pointer(x, ast_annos, ctx=ctx)
	elif k == 'array': t = do_type_array(x, ast_annos, ctx=ctx)
	elif k == 'record': t = do_type_record(x, ast_annos, ctx=ctx)
	elif k == 'variant': t = do_type_variant(x, ast_annos, ctx=ctx)
	else: t = TypeBad(x['ti'])

	t = append_common_type_annos(t, ast_annos)

	t.ast_annotations = x['annos']  # FIXME: портим глобальный обьект типа локальными аннотациями

	if k == 'record' and not t.is_unit():
		# кароч прикол такой:
		# тк t.add_atts вызывается здесь и создает НОВЫЙ тип то в таблице cmodule.anon_recs
		# оказывается оригинальная структура, а при поиске для удаления ее оттуда ищется новая (обернутая)
		# поэтому этот костыль тут а не в do_type_record где ему казалось бы - место
		t.c_anon_id = anon_c_tag('struct')
		state.cmodule.anon_recs.append(t)

	if k == 'variant':
		t.c_anon_id = anon_c_tag('variant')
		state.cmodule.anon_vars.append(t)

	return t


# C-имя анонимного типа. Не uid: тот сквозной на весь процесс, и модуль,
# разобранный при импорте, получил бы другие номера, чем при собственной
# сборке - а имя должно совпасть в его .h и в .c импортирующего.
# Отсюда префикс модуля и счетчик внутри него
def anon_c_tag(kind):
	n = state.cmodule.anon_count
	state.cmodule.anon_count += 1
	return '%s_anonymous_%s_%d' % (state.global_prefix, kind, n)


def append_common_type_annos(t, ast_annos):
	if ast_annos != []:
		# аннотированный тип - новый тип, а не имя исходного: копия не
		# должна отвечать за чужое определение (is_local_entity, getModule)
		t = t.copy()
		t.definition = None

		layout_anno = annotations.pop_anno(ast_annos, 'layout', keys=(None,))
		if layout_anno != None:
			layout = layout_anno.str()
			if layout != None:
				t = change_type_layout(t, layout, ti=layout_anno.ti)

		branded_anno = annotations.pop_anno(ast_annos, 'branded')
		if branded_anno:
			t.brand = get_brand()

		fraction_anno = annotations.pop_anno(ast_annos, 'fraction', keys=(None,))
		if fraction_anno:
			fraction = fraction_anno.int()
			if fraction != None:
				t.fraction = fraction

		# N пока теряется (BUG#71), но без него @alignment не пишут
		alignment_anno = annotations.pop_anno(ast_annos, 'alignment', keys=(None,))
		if alignment_anno and alignment_anno.int_value() != None:
			t.addAttribute('alignment', {})

		allowed_annotations = (
			'unused',
			'public',
			'register',
			'restrict',
			'volatile'
		)
		annotations.ast_annos_to_attributes(t, ast_annos, allowed_annotations)

	annotations.reject_unknown_annos(ast_annos)

	return t




# Где тип может стоять: поле, параметр, результат, переменная, константа.
# Функция и @extern type не хранятся нигде, только за указателем; Unit
# должен бы тоже, но эта проверка отключена (BUG#102)
def is_forbidden_any(t):
	if t.is_func(): return True
	if t.is_opaque(): return True
	#if t.is_unit(): return True
	return False


def is_forbidden_field(t):
	if t.is_func(): return True
	if t.is_opaque(): return True
	#if t.is_unit(): return True
	# [2][]Int32 has no size either, not just []Int32
	if t.is_holed(): return True
	# a zero length at any level, a flexible tail included:
	#   a: [0]Int32   ->   struct r r = {0};   // clang: no elements
	# the tail may come back once something needs it
	if t.has_empty_level(): return True
	return False


def is_forbidden_param(t):
	return is_forbidden_field(t)


def is_forbidden_retval(t):
	if t.is_func():
		return True
	if t.is_opaque():
		return True
	if t.is_array():
		if is_forbidden_any(t.of): return True
		if t.is_holed(): return True
		if t.has_empty_level(): return True
	return False


def is_forbidden_var(t):
	if is_forbidden_any(t):
		return True

	if t.is_array():
		if is_forbidden_any(t.of):
			return True
		# [0]Int32, [2][0]Int32, [][0]Int32: nothing to store;
		# C refuses `int32_t a[2][0] = {0};` outright
		if t.has_empty_level():
			return True
		if t.is_unsized_array():
			# размер даёт инициализатор либо @extern;
			# это решает def_var_common, у него есть аннотации
			return False

	return False


def is_forbidden_const(t):
	return is_forbidden_var(t)


