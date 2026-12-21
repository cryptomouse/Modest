# src/backend/llvm/abi.py
#
# Как значение типа t переходит из функции в функцию.  Решает только этот
# модуль; codegen.py спрашивает его и печатает решение в IR:
#
#	param_passing(Int8)         PASSING_SIGNEXT      %Int8 signext %x
#	param_passing([256]Int32)   PASSING_INDIRECT     ptr %__x
#	param_passing(I3)           PASSING_RECORD_REGS  %I3.regs %__x      ; [2 x i64]
#	result_passing(Big)         PASSING_SRET         void @f(ptr sret(%Big) %0, ...)
#	result_passing([4]Int32)    PASSING_ARRAY_OUT    ptr @f(..., ptr %0)
#
# C-бэкенд сюда не ходит: записи и числа за него раскладывает компилятор C.

from collections import namedtuple

from hlir import TYPE_RECORD_LAYOUT_UNION
import layout


# параметр и результат
PASSING_DIRECT = 'direct'         # значением, как есть
PASSING_SIGNEXT = 'signext'       # значением, расширенным до int знаком
PASSING_ZEROEXT = 'zeroext'       # ... нулями
# запись: ее байты едут в регистрах, каких - говорит record_regs()
PASSING_RECORD_REGS = 'record_regs'

# только параметр
# указатель на значение лежащее в памяти вызывающего.
# Вызываемая функция сразу копирует его к себе: параметр неизменяем,
# но оригинал может поменяться через другой путь, пока она работает (`f(a, &a)`).
# Запись копирует и вызывающий: C-функция вправе писать прямо в нее
#	int64_t f(Big v) { v.a = 100; ... }   // по указателю, который ей дали
PASSING_INDIRECT = 'indirect'

# только результат
PASSING_NOVALUE = 'novalue'       # значения нет (функция возвращает void)
PASSING_SRET = 'sret'             # возврат больших C структур
PASSING_ARRAY_OUT = 'array_out'   # массив: в буфер после объявленных параметров, и
                                  # функция возвращает его адрес


# Агрегат значением LLVM разворачивает поэлементно, и на -O0 каждый такой
# параметр или результат - это код на каждый элемент (BUG#143):
#	define i32 @g([4096 x i32] %x)   ->   98 KB машинного кода
# Поэтому через память идут запись больше этого порога (он же у C ABI x86-64
# и AArch64) и массив любого размера, кроме VLA: [2]Int8 тоже
MAX_DIRECT_RECORD_SIZE = 16

# Регистр, в котором едет часть записи: вид и ширина в битах
Reg = namedtuple('Reg', 'kind bits')
REG_INT = 'int'
REG_FLOAT = 'float'

_int_width = None  # ширина C-шного int цели
_arch = None       # 'aarch64', 'x86_64', ...


# Что у цели одно на всю компиляцию; задает бэкенд в своем init
def init(int_width, arch):
	global _int_width, _arch
	_int_width = int_width
	_arch = arch


def param_passing(param_type):
	if record_regs(param_type) != None:
		return PASSING_RECORD_REGS
	if _is_passed_in_memory(param_type):
		return PASSING_INDIRECT
	return _by_value(param_type)


# Массив C по значению не возвращает, и правило для него наше, одно на все
# цели и оба бэкенда, чтобы их объекты линковались:
#	int32_t *f(int32_t k, int32_t *__out)   <->   define ptr @f(%Int32 %k, ptr %0)
def result_passing(ret_type):
	if ret_type.is_unit():
		return PASSING_NOVALUE
	if record_regs(ret_type) != None:
		return PASSING_RECORD_REGS
	if _is_passed_in_memory(ret_type):
		return PASSING_ARRAY_OUT if ret_type.is_array() else PASSING_SRET
	return _by_value(ret_type)


# результат пишется по указателю, который дает вызывающий
def is_result_passed_by_pointer(ret_type):
	return result_passing(ret_type) in (PASSING_SRET, PASSING_ARRAY_OUT)


# Место этого указателя среди параметров функции:
#	PASSING_SRET      - первым:                       void @f(ptr sret(%Big) %0, %Int32 %k)
#	PASSING_ARRAY_OUT - после объявленных, до `...`:  ptr @f(%Int32 %k, ptr %0, ...)
def result_ptr_param_position(ftype):
	return len(ftype.params) if result_passing(ftype.to) == PASSING_ARRAY_OUT else 0


# Регистры, в которых едет запись, или None, если она едет иначе.  Байты
# записи лежат в них подряд, хвост последнего не определен (AArch64):
#	{Int8, Int8}         [int 64]
#	{Int32 x 3}          [int 64, int 64]
#	{Int128}             [int 128]               выравнивание 16: пара x0-x1
#	{Float64 x 3}        [float 64 x 3]          поля одного float типа, до 4
#	{Int64 x 3}          None                    больше 16 байт - через память
# Для остальных целей правил пока нет (BUG#151)
def record_regs(t):
	if _arch != 'aarch64' or not t.is_record() or t.is_generic():
		return None
	if layout.size_of(t) == 0:
		return None
	return _same_float_regs(t) or _int_regs(t)


# То же для чтения записи из `...`: там и float лежат байтами подряд
#	{Float32 x 3}  ->  [int 64, int 64]
# Так у Apple; в Linux список аргументов устроен иначе
def variadic_record_regs(t):
	if record_regs(t) == None:
		return None
	return _int_regs(t, limit=None)


def _int_regs(t, limit=MAX_DIRECT_RECORD_SIZE):
	size = layout.size_of(t)
	if limit != None and size > limit:
		return None
	bits = 128 if layout.align_of(t) == 16 else 64
	nbytes = bits // 8
	return [Reg(REG_INT, bits)] * ((size + nbytes - 1) // nbytes)


# HFA: запись, в которой, если раскрыть вложенные записи и массивы, от
# одного до четырех полей одного float типа
def _same_float_regs(t):
	floats = _count_floats(t)
	if floats == None:
		return None
	bits, count = floats
	if count > 4 or count * bits != layout.size_of(t) * 8:
		return None
	return [Reg(REG_FLOAT, bits)] * count


# (ширина, сколько их) или None, если тип не из одних float одной ширины
def _count_floats(t):
	if t.is_float():
		return t.width, 1

	if t.is_array():
		item = _count_floats(t.of)
		if item == None or layout.size_of(t.of) == 0:
			return None
		return item[0], item[1] * (layout.size_of(t) // layout.size_of(t.of))

	if t.is_record():
		fields = [_count_floats(field.type) for field in t.fields]
		if fields == [] or None in fields or len({bits for bits, count in fields}) != 1:
			return None
		counts = [count for bits, count in fields]
		is_union = t.layout == TYPE_RECORD_LAYOUT_UNION
		return fields[0][0], max(counts) if is_union else sum(counts)

	return None


# Целое уже int C-сторона вправе считать расширенным до int, а без
# атрибута старшие биты регистра - мусор:
#	call %Int32 @f(%Int8 %x)           ; в w0 может прийти 200 вместо -56
#	call %Int32 @f(%Int8 signext %x)   ; -56
def _by_value(t):
	if t.is_bool():
		return PASSING_ZEROEXT
	if t.is_int() or t.is_nat() or t.is_word() or t.is_char() or t.is_fixed():
		if t.width < _int_width:
			return PASSING_SIGNEXT if t.is_signed() else PASSING_ZEROEXT
	return PASSING_DIRECT


def _is_passed_in_memory(t):
	if t.is_sized_array():
		return not t.contains_vla()
	return t.is_record() and t.is_concretic() and layout.size_of(t) > MAX_DIRECT_RECORD_SIZE

