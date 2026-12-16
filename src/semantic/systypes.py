# src/semantic/systypes.py
#
# Типы, которые конфиг выбирает за `Int`, `Size`, `Str`, ...: правило
# языка, а не устройство машины.  Строит builtin.init() один раз на весь
# запуск, semantic.init() их не сбрасывает.  Читать через модуль, как и
# state: `from .systypes import Int` скопирует None до init().
#
#   systypes.Int   # Int32 при integer_width = 32
#
# Отдельным модулем, а не в builtin.py: их читает cons/, который сам
# импортируется из builtin.py.

from hlir import *


Word = None
Char = None
Int = None
Float = None
Str = None
Size = None


def init(word_width, char_width, int_width, size_width):
	global Word, Char, Int, Float, Str, Size

	Word = type_word_create(word_width)
	Char = type_select_char(char_width)
	Int = type_select_int(int_width)
	Float = typeFloat64

	Size = type_select_nat(size_width).copy()
	Size.id = builtin_id('Size')

	volume = ValueUndefined(type_select_nat(int_width), ti=None)
	Str = TypePointer(TypeArray(Char, volume))

