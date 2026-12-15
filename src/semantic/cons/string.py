
from hlir import *


# String - тип только литералов, в него конструируется лишь более
# короткая строка: "ab" в String(3) да, "abc" в String(2) нет
def value_string_can(to, from_type, method, ti):
	return from_type.is_string() and from_type.length <= to.length


# Строка в более длинный String - то же значение с другим типом, а не
# узел ValueCons: бэкенды печатают строку по ее узлу (литерал, константа)
#   ["ab", "abcd"]:  "ab": String(2)  ->  "ab": String(4)
def value_string_cons(t, v, method, ti):
	nv = v.copy()
	nv.type = t
	return nv


def value_string_concat(l, r, ti):
	asset = l.asset + r.asset
	max_char_width = max(l.type.width, r.type.width)
	#type_result = type_string_create(max_char_width, len(asset), ti)
	type_result = type_string_create(max_char_width, len(asset), ti)
	nv = ValueBin(type_result, HLIR_VALUE_OP_STRCAT, l, r, ti=ti)
	nv.set_asset(asset)
	nv.stage = HLIR_VALUE_STAGE_COMPILETIME
	return nv

