
from hlir import *
from error import info, warning, error



# получает на вход список инициализаторов
# конструирует и возвращает GenericRecord value
def value_record_create(t, initializers, ti):
	#info("value_record_create()", ti)

	if t != None:
		empty_record = ValueRecord(t, initializers=initializers, ti=ti)
		return value_record_cons(t, empty_record, 'implicit', ti)

	stage = HLIR_VALUE_STAGE_COMPILETIME

	# сперва пройдемся по инициализаторам
	# и выясним какие поля у нас здесь имеются
	# (для того чтобы сконструировать тип записи)
	type_fields = []
	for initializer in initializers:
		field_id = initializer.id
		init_value = initializer.value
		field_type = init_value.type
		field_ti = init_value.ti

		# если хотя бы один элемент - не immediate
		# -> весь литерал записи - не immediate
		if init_value.is_runtime():
			stage = HLIR_VALUE_STAGE_RUNTIME

		if init_value.is_linktime() and stage == HLIR_VALUE_STAGE_COMPILETIME:
			stage = HLIR_VALUE_STAGE_LINKTIME

		# создаем поле для типа generic record
		field = Field(field_id, field_type, init_value=ValueUndefined(field_type), ti=field_ti)
		type_fields.append(field)

	record_type = TypeRecord(type_fields, ti)
	record_type.generic = True
	nv = ValueRecord(record_type, initializers=initializers, ti=ti)
	nv.stage = stage
	return nv



def value_record_can(to, from_type, method, ti):
	if to.is_unit():
		return (from_type.is_unit()) or method != 'implicit'

	if not from_type.is_record():
		return False

	# Record can be constructed only from generic record
	#if not from_type.is_generic():
	#	return False

	if to.layout == TYPE_RECORD_LAYOUT_UNION and len(from_type.fields) > 1:
		# 'union' record requires only one field
		return False

	# check if all fields present in t
	# and their types are correct
	for field_src in from_type.fields:
		field_dst = TypeRecord.record_field_get(to, field_src.id.str)
		if field_dst == None:
			return False  # No field with that name

		from value.cons import cons_can
		if not cons_can(field_dst.type, field_src.type, method=method, ti=field_src.ti):
			return False  # Field type not equal

	if method == 'implicit':
		if to.layout != from_type.layout:
			if to.layout != TYPE_RECORD_LAYOUT_UNKNOWN and from_type.layout != TYPE_RECORD_LAYOUT_UNKNOWN:
				return False  # Layouts are different
	
	return True



# Источник читается по разу на каждый элемент/поле, так что годится
# только тот, что читается без побочных эффектов: имя, его элемент по
# известному индексу, его поле (строже, чем надо: `r[n + 1]` тоже отвергнет)
#   Cell f()  ->  {n = 7, m = f().m, ...}   // f() - по разу на поле, BUG#74
# Generic-тип не вернуть из функции, так что run-time значение
# generic-типа другим и не бывает.  (Не Value#is_pure_expr: та отвергает
# любую локальную константу - для свертки при компиляции)
def is_side_effect_free(v):
	if v.is_var() or v.is_const():
		return True
	if v.is_index():
		return v.index.is_immediate() and is_side_effect_free(v.left)
	if v.is_access_record():
		return is_side_effect_free(v.left)
	return False


# run-time generic-запись (`let x = {m = k}`) asset-а не имеет, но поля ее
# известны при компиляции: читаем их по одному, как инициализаторы литерала
#   Cell x  ->  Cell {m = x.m}  ->  {n = 7, m = x.m}
# иначе бэкенду достается cons между разными раскладками (BUG#142)
def generic_record_fields_as_asset(v, ti):
	# новый способ получить run-time generic-значение - сюда, а не молча
	# в побайтовое копирование
	assert is_side_effect_free(v), "generic record source with side effects"
	items = []
	for field in v.type.fields:
		access = ValueAccessRecord(field.type, v, field, ti=ti)
		access.is_initialized = v.is_initialized
		access.stage = HLIR_VALUE_STAGE_RUNTIME
		items.append(Initializer(field.id, access, ti=ti))
	return items


def value_record_cons(t, v, method, ti):
	#info("value_record_cons", ti)
	nv = ValueCons(t, t, v, method, ti=ti)

	if t.is_unit():
		nv.set_asset([])
		#stage = HLIR_VALUE_STAGE_COMPILETIME
		return nv

	if not v.type.is_generic(): #and not v.is_immediate():
		if t.uid != v.type.uid or t.brand != v.type.brand:
			# Если это реально разные типы-записи то да нужен будет raw cast (по крайней мере в C)
			from semantic import cmodule_use
			cmodule_use('use_raw_cast')

	# литерал записи всегда имеет тип Generic(Array)
	# это позволяет конструировать из него разные записи

	v_asset = v.asset
	if v_asset == None and v.type.is_generic() and not t.is_generic():
		v_asset = generic_record_fields_as_asset(v, ti)

	if v_asset != None:
		# конструируем запись на основе другой generic записи
		items = []
		for field in t.fields:
			nl = 1
			explicit_initializer = get_item_by_id(v_asset, field.id.str)

			# Поле, которого литерал не назвал, остается неназванным и в
			# промежуточной generic-записи: свое умолчание дает только
			# конечная запись (BUG#146)
			#	[{n = k}, {}]  ->  [2]{n} [{n = k}, {n = 0 implicit}]
			#	[2]Cell ...    ->  [{n = k, m = 0}, {n = 7, m = 0}]
			if explicit_initializer != None and explicit_initializer.implicit:
				explicit_initializer = None

			implicit = False
			iv = None
			if explicit_initializer != None:
				iv = explicit_initializer.value
				nl = explicit_initializer.nl
			elif field.init_value != None:
				iv = field.init_value
				if iv.is_undefined():
					iv = create_default_value(field.type, ti)
				implicit = t.is_generic()
			else:
				iv = create_default_value(field.type, ti)
				implicit = t.is_generic()

			from .cons import value_cons_implicit_check
			iv = value_cons_implicit_check(field.type, iv)
			ni = Initializer(field.id, iv, ti=ti)
			ni.implicit = implicit
			#info(field.id.c, ti)
			ni.nl = nl
			items.append(ni)

		nv.set_asset(items)

	return nv



