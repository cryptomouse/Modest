# src/layout.py
#
# Раскладка типа в памяти цели: размер, выравнивание, смещение поля, в
# байтах.  Ширину в битах знает HLIR (и указателя тоже, из hlir_init),
# а выравнивание и добивка - ABI цели, и правила их собраны здесь:
#   {a: Word8, b: Int32}   # b со смещением 4, размер 8: добивка после a
#
# Считает по запросу, ничего не храня в узлах: запись, чей тип поля
# достроили позже (update), сразу получает верный размер.

from hlir import TYPE_RECORD_LAYOUT_PACKED, TYPE_RECORD_LAYOUT_UNION
from utils.bits import align_to, nbytes_for_bits


# None - размера нет: у generic-типа нет представления в памяти, и любое
# число было бы выдумкой, 0 тоже - это размер пустой записи
#   let a = [1, 2, 3]
#   sizeof(a)          // [3]Integer: None
# Ptr и nil - generic, но размер указателя известен: sizeof(Ptr) == 8
def size_of(t):
	if t.is_array():
		volume = t.volume
		if volume.is_immediate() and volume.asset != None:  # не ValueUndefined
			item_size = size_of(t.of)
			return None if item_size == None else item_size * volume.asset
		return 0

	if t.is_record():
		return record_size_align(t)[0]

	if t.is_generic() and not (t.is_pointer() or t.is_free_pointer()):
		return None

	width = t.width
	if width > 0:
		return nbytes_for_bits(width)
	return 0


# None - как у size_of
def align_of(t):
	if t.is_array():
		return align_of(t.of)

	if t.is_record():
		return record_size_align(t)[1]

	if t.is_generic() and not (t.is_pointer() or t.is_free_pointer()):
		return None

	width = t.width
	if width > 0:
		return nbytes_for_bits(width)
	return 1


def offset_of(record, field):
	offsets = record_layout(record)[2]
	for i, f in enumerate(record.fields):
		if f is field:
			return offsets[i]
	assert False, "field is not in the record"


# Раскладка полей записи. Три вида (@layout):
#   exact  - как в C: каждое поле по своему выравниванию, запись по наибольшему
#   packed - без единого байта добивки: поле начинается там, где кончилось
#            предыдущее, и сама запись ни в чём не нуждается (выравнивание 1)
#   union  - все поля от нуля, друг поверх друга: размер по наибольшему полю
# Возвращает (размер, выравнивание, смещения полей)
def record_layout(t):
	packed = t.layout == TYPE_RECORD_LAYOUT_PACKED
	union = t.layout == TYPE_RECORD_LAYOUT_UNION

	offsets = []
	offset = 0
	size = 0
	record_align = 1

	for field in t.fields:
		field_size = size_of(field.type)
		if field_size == None:
			return None, None, None
		field_align = 1 if packed else align_of(field.type)

		# смещение поля должно быть выровнено
		# по требуемому для него шагу выравнивания
		offset = 0 if union else align_to(offset, field_align)
		offsets.append(offset)
		offset = offset + field_size

		# конец записи - самое дальнее, куда достаёт поле: у union поля
		# идут не подряд, и последнее из них не обязательно самое длинное
		# (в остальных раскладках это ровно offset)
		size = max(size, offset)

		# выравнивание структуры - макс выравнивание в ней
		record_align = max(record_align, field_align)

	# Afterall we need to align record_size to record_align (!)
	record_size = align_to(size, record_align)
	return record_size, record_align, offsets


def record_size_align(t):
	return record_layout(t)[:2]

