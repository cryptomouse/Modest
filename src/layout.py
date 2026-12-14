# src/layout.py
#
# Раскладка типа в памяти цели: размер, выравнивание, смещение поля, в
# байтах.  Это ABI цели, а не IR: ширина в битах (`Int32` - 32 бита) -
# язык и остается в HLIR, а сколько байт займет запись, решает цель:
#   record {p: *Unit, n: Int32}   # 16 байт при pointer_width = 64, 8 при 32
#
# Пока только читает поля, которые HLIR считает в конструкторах типов;
# само вычисление переедет сюда (docs/todo/hlir.md, п. 8).


def size_of(t):
	return t.get_size()


def align_of(t):
	return t.get_align()


def offset_of(field):
	return field.offset

