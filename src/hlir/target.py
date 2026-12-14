# src/hlir/target.py
#
# The target as HLIR sees it: the pointer width and the pointer types
# built with it (Nil, Ptr).  Filled by init() before anything is
# translated; read through the module, `target.typeNil`.  Imports the
# node classes inside init(): types.py imports this module.


# Ширину указателя задаёт конфиг, до init() её нет. Указатель, созданный
# при импорте, падает на int(None), а не остаётся молча 32-битным:
#   typeFreePointer = TypePointer(to=typeUnit)   # при импорте hlir/defs.py
#   sizeof(Ptr) == 4 при pointer_width = 64
pointer_width = None

# Читать через модуль - `from hlir import *` копирует None:
#   target.typeNil   # *Unit
#   typeNil          # None
# type Nil = Generic(*Unit)
typeNil = None

# type Ptr = *Unit (generic: неявно приводится к любому указателю)
typeFreePointer = None


def init(pwidth):
	global pointer_width, typeNil, typeFreePointer
	from .types import TypePointer
	from .defs import typeUnit

	# до первого TypePointer: его ширина берётся отсюда
	pointer_width = pwidth

	typeNil = TypePointer(to=typeUnit, generic=True)
	typeFreePointer = TypePointer(to=typeUnit, generic=True)
