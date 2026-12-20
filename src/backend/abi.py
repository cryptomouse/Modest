# src/backend/abi.py
#
# Как значение типа t переходит из функции в функцию.  Решает только этот
# модуль; llvm.py спрашивает его и печатает решение в IR:
#
#	param_passing(Int8)         PASSING_SIGNEXT    %Int8 signext %x
#	param_passing([256]Int32)   PASSING_INDIRECT   ptr %__x
#	result_passing(Big)         PASSING_SRET       void @f(ptr sret(%Big) %0, ...)
#	result_passing([4]Int32)    PASSING_ARRAY_OUT  ptr @f(..., ptr %0)
#
# C-бэкенд сюда не ходит: записи и числа за него раскладывает компилятор C.

import layout


# параметр и результат
PASSING_DIRECT = 'direct'         # значением, как есть
PASSING_SIGNEXT = 'signext'       # значением, расширенным до int знаком
PASSING_ZEROEXT = 'zeroext'       # ... нулями

# только параметр
# указатель на значение лежащее в памяти вызывающего.
# Вызываемая функция сразу копирует его к себе: параметр неизменяем,
# но оригинал может поменяться через другой путь, пока она работает (`f(a, &a)`)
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

_int_width = None  # ширина C-шного int цели


# Что у цели одно на всю компиляцию; задает бэкенд в своем init
def init(int_width):
	global _int_width
	_int_width = int_width


def param_passing(param_type):
	if _is_passed_in_memory(param_type):
		return PASSING_INDIRECT
	return _by_value(param_type)


# Массив C по значению не возвращает, и правило для него наше, одно на все
# цели и оба бэкенда, чтобы их объекты линковались:
#	int32_t *f(int32_t k, int32_t *__out)   <->   define ptr @f(%Int32 %k, ptr %0)
def result_passing(ret_type):
	if ret_type.is_unit():
		return PASSING_NOVALUE
	if _is_passed_in_memory(ret_type):
		return PASSING_ARRAY_OUT if ret_type.is_array() else PASSING_SRET
	return _by_value(ret_type)


# результат пишется по указателю, который дает вызывающий
def is_result_passed_by_pointer(ret_type):
	return result_passing(ret_type) in (PASSING_SRET, PASSING_ARRAY_OUT)


# Место этого указателя среди параметров функции:
#	PASSING_SRET      - первым:                       void @f(ptr sret(%Big) %0, %Int32 %k)
#	PASSING_ARRAY_OUT - после объявленных, до `...`:  ptr @f(%Int32 %k, ptr %0, ...)
def result_ptr_position(ftype):
	return len(ftype.params) if result_passing(ftype.to) == PASSING_ARRAY_OUT else 0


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

