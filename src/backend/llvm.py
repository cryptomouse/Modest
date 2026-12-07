
import os
import copy
import re

from hlir import *
from common import get_setting
from error import info, warning, error, fatal
from bits import align_bits_up
from pprint import pprint
from real import str_fractional, pack_float, float_special


f = None


nl_symbol = "\n"
indent_symbol = "\t"

indent_level = 0



def output_open(fname):
	global f
	dirname = os.path.dirname(fname)
	if dirname != '':
		os.makedirs(dirname, exist_ok=True)
	f = open(fname, "w", encoding=get_setting('backend.encoding'))


def output_close():
	global f
	f.close()


def out(s):
	global f
	f.write(str(s))


def indent_up():
	global indent_level
	indent_level = indent_level + 1


def indent_down():
	global indent_level
	indent_level = indent_level - 1


def str_indent():
	global indent_level
	global indent_symbol
	return indent_symbol * indent_level


def print_list_by(items, method, separator=', '):
	i = 0
	while i < len(items):
		if i > 0:
			out(separator)
		item = items[i]
		method(item)
		i = i + 1








cmodule = None

LLVM_TARGET_TRIPLE = ""
LLVM_TARGET_DATALAYOUT = ""
SIZE_WIDTH = 0
INTEGER_WIDTH = 32  # ширина C-шного int цели (integer_width из cfg)


# LLVM не умеет нативно возвращать большие значения
# Для этого есть механизм sret;
# когда первым параметром идет указатель на возвращаемое значение (ABI)
#
# Агрегат значением LLVM разворачивает поэлементно, и на -O0 каждый такой
# параметр или результат - это код на каждый элемент (BUG#143):
#	define i32 @g([4096 x i32] %x)   ->   98 KB машинного кода
# Поэтому массив и запись больше RET_SIZE_MAX идут через память: результат
# через sret, параметр - указателем (см. param_by_pointer).  Тот же порог
# у C ABI x86-64 и AArch64, им же C-компилятор режет struct в C-бэкенде
RET_SIZE_MAX = 16

def is_big_aggregate(t):
	if t.is_sized_array():
		return not t.contains_vla()
	return t.is_record() and t.is_concretic() and t.get_size() > RET_SIZE_MAX


def need_sret(func_type):
	return is_big_aggregate(func_type.to)


# Параметр приходит указателем на значение в памяти вызывающего, и
# вызываемая функция сразу копирует его в свой слот - как C-бэкенд:
#	define i32 @g([4096 x i32]* %__x)   ; memcpy(%x, %__x, 16384)
# Копия нужна: параметр неизменяем, но оригинал может поменяться через
# другой путь, пока функция работает (`f(a, &a)`)
def param_by_pointer(t):
	return is_big_aggregate(t)


# Composite parameters arrive as values, so they have no address — but
# reaching a field or an element goes through a pointer (see 'ass'/'ass2').
# Such a parameter is spilled into a local holder on entry, and the holder
# is what the body works with; the incoming value is named '__<id>'.
# A big one (param_by_pointer) arrives as a pointer instead, and the holder
# is filled from it with memcpy.
#
# Three places must agree on this, or the emitted IR contradicts itself:
# str_func_params() names the incoming value, and print_def_func() both
# marks the parameter as an address in the locals table and allocates the
# holder.
def param_needs_holder(t):
	if t.is_sized_array():
		return True
	# Unit is an empty record: nothing to spill, nothing to index into.
	return t.is_record() and not t.is_empty_record()


# Слоты фиксированного размера - у `var`/`let` и временные слоты выражений -
# выделяются один раз на всю функцию. alloca посреди тела динамическая: она
# выполняется заново при каждом проходе и освобождается только при возврате
# из функции, так что `var` в теле цикла брал бы новый кусок стека на каждой
# итерации (BUG#96).
#
# Поэтому llvm_alloca() в теле функции ничего не печатает, а запоминает слот
# в fctx['temps']; print_temps() выводит их все в блок .temps в конце
# функции - порядок блоков в тексте неважен, а выполняется .temps ровно один
# раз, до тела:
#
#	entry:   ...  br label %.temps
#	.start:  ...  store %Vec2 %6, %Vec2* %.tmp1  ...
#	.temps:  %p = alloca %Point  %.tmp1 = alloca %Vec2  br label %.start
#
# -O2 сливает entry и .temps в один блок, и слоты становятся статическими.
# VLA остаются где были: их размер известен только при выполнении.
#
# Слот `var`/`let` называется по переменной; одинаковые имена из разных
# областей различаются суффиксом: counter, counter.2, ... Безымянные слоты -
# .tmp1, .tmp2, ... Точки в идентификаторах Modest нет, так что ни суффикс,
# ни .tmpN не совпадут с пользовательским именем или безымянным регистром.

# имена меток, которые печатают print_stmt_if() и print_stmt_while()
LABEL_PREFIXES = ('then', 'else', 'endif', 'again', 'break', 'body')


def is_label_name(name):
	prefix, sep, num = name.rpartition('_')
	return sep != '' and prefix in LABEL_PREFIXES and num.isdigit()


def unique_slot_name(id_str, taken):
	name = id_str
	n = 1
	while name in taken or is_label_name(name):
		n = n + 1
		name = '%s.%d' % (id_str, n)
	taken.add(name)
	return name


def print_temps():
	temps = fctx['temps']
	fctx['temps'] = None
	llvm_label(".temps")
	for name, t, alignment in temps:
		llvm_alloca(t, id_str=name, alignment=alignment)
	lo("br label %.start")


INDENT_SYMBOL = "\t"

NL_INDENT = "\n%s" % INDENT_SYMBOL


fctx = None  # current function context

def fctx_push(ctx):
	global fctx
	prev_fctx = fctx
	fctx = ctx
	ctx['prev_fctx'] = prev_fctx

def fctx_pop():
	global fctx
	if fctx != None:
		fctx = fctx['prev_fctx']
	else:
		assert(False)


def is_global_context():
	return fctx == None


llvm_value_num_zero = None

def init(settings):
	global LLVM_TARGET_TRIPLE, LLVM_TARGET_DATALAYOUT, llvm_value_num_zero, SIZE_WIDTH
	global INTEGER_WIDTH
	LLVM_TARGET_TRIPLE = settings['target_triple']
	LLVM_TARGET_DATALAYOUT = settings['target_datalayout']
	SIZE_WIDTH = settings['size_width']
	INTEGER_WIDTH = int(settings['integer_width'])
	llvm_value_num_zero = llvm_value_num(typeInt32, 0)


def indent():
	out(str_indent())


def lo(s):
	out('\n')
	indent()
	out(s)


def locals_push():
	fctx['locals'].append({})

def locals_pop():
	fctx['locals'].pop()

def locals_add(id, llval):
	fctx['locals'][-1][id] = llval

def locals_get(id):
	# идем по стеку контекстов вглубь в поиске id
	i = len(fctx['locals'])
	while i > 0:
		c = fctx['locals'][i - 1]
		if id in c:
			return c[id]
		i = i - 1
	return None



free_reg = 0

def reg_get():
	global fctx
	assert(not is_global_context())  # we can get reg only locally!
	reg = fctx['free_reg']
	fctx['free_reg'] = fctx['free_reg'] + 1
	return str(reg)


def ll_reg_operation(op, type, reg=None):
	if reg == None:
		reg = reg_get()
	lo("%%%s = %s " % (reg, op))
	return llvm_value_reg(reg, type)


def is_global_public(x):
	if hasattr(x, 'definition'):
		if x.definition != None:
			if x.definition.access_level == HLIR_ACCESS_LEVEL_PUBLIC:
				return True
	return False




# тип представляется в виде iXX машинного типа
def is_machine_type(t):
	if not t.is_simple_type():
		return False
	return t.kind in [HLIR_TYPE_KIND_INTEGER, HLIR_TYPE_KIND_WORD, HLIR_TYPE_KIND_INT, HLIR_TYPE_KIND_NAT, HLIR_TYPE_KIND_CHAR, HLIR_TYPE_KIND_FIXED]



# Имя, которое не проходит как голый идентификатор LLVM (например
# "\01_stat" - имя без подчеркивания, которое добавил бы mach-o),
# пишется в кавычках: @"\01_stat"
LLVM_BARE_ID = re.compile(r'^[-a-zA-Z$._][-a-zA-Z$._0-9]*$')

def llvm_quote_id(s):
	if LLVM_BARE_ID.match(s):
		return s
	return '"' + s + '"'


def get_id_str(x):
	if hasattr(x, 'id') and x.id != None:
		# @alias / @extern: имя в выводе задано явно (сначала для LLVM, потом общее)
		if x.id.llvm_alias != None:
			return llvm_quote_id(x.id.llvm_alias)
		if x.id.common != None:
			return llvm_quote_id(x.id.common)
		return x.id.prefix + x.id.llvm
	return None


def get_type_id(t):
	id_str = get_id_str(t)
	if id_str == None:
		return None
	return '%' + id_str


def llvm_value_undef(x):
	error("undefined value in llvm backend", x.ti)
	return {
		'isa': 'll_value',
		'kind': 'undef',
		'type': x.type,
		'is_adr': False
	}


def llvm_value_zero(type):
	return {
		'isa': 'll_value',
		'kind': 'zero',
		'type': type,
		'is_adr': False
	}


def llvm_value_num(type, num):
	return {
		'isa': 'll_value',
		'kind': 'num',
		'type': type,
		'asset': num,
		'is_adr': False
	}


def llvm_value_reg(reg, type):
	return {
		'isa': 'll_value',
		'kind': 'reg',
		'type': type,
		'reg': reg,
		'is_adr': False
	}


def llvm_value_id(id, type):
	return {
		'isa': 'll_value',
		'kind': 'id',
		'type': type,
		'id': id,
		'is_adr': False
	}


def llvm_value_record(items, type):
	return {
		'isa': 'll_value',
		'kind': 'record',
		'type': type,
		'items': items,
		'is_adr': False
	}


def llvm_value_array(items, type):
	return {
		'isa': 'll_value',
		'kind': 'array',
		'type': type,
		'items': items,
		'is_adr': False
	}


def llvm_value_str(strid, _str, type, isz=True):
	length = len(_str)
	if isz:
		length = length + 1
	return {
		'isa': 'll_value',
		'kind': 'str',
		'type': type,
		'id': strid,
		'len': length,
		'str': _str,
		'is_adr': False
	}



def llvm_value_inline_cast(type, value):
	return {
		'isa': 'll_value',
		'kind': 'inline_cast',
		'type': type,
		'value': value,
		'is_adr': False
	}


def llvm_value_inline_gep(result_type, value, indexes, object_type):
	return {
		'isa': 'll_value',
		'kind': 'inline_getelemantptr',
		'object_type': object_type,
		'type': result_type,
		'value': value,
		'indexes': indexes,
		'is_adr': False
	}



def llvm_print_type_value(x, noundef=False):
	assert(x['isa'] == 'll_value')
	print_type(x['type'])
	if x['is_adr']:
		out("* ")
	else:
		out(" ")

	if noundef:
		out(" noundef")

	llvm_print_value(x)


# вставляет значение поля в 'структуру по значению'
def insertvalue(x, v, pos):
	# %5 = insertvalue %Type24 zeroinitializer, %Int32 1, 0
	# %6 = insertvalue %Type24 %5, %Int32 2, 1
	assert(x['isa'] == 'll_value')
	assert(v['isa'] == 'll_value')
	rv = ll_reg_operation('insertvalue', x['type'])
	llvm_print_type_value(x)
	out(", ")
	llvm_print_type_value(v)
	out(", %d" % pos)
	return rv


# возвращает значение поля из 'структуры по значению'
def extractvalue(x, t, pos):
	# %x = extractvalue %Point %p, 0
	# %y = extractvalue %Point %p, 1
	rv = ll_reg_operation('extractvalue', t)
	llvm_print_type_value(x)
	out(', %d' % pos)
	return rv



#"%16 = bitcast i8** %3 to i8*"
#"call void @llvm.va_start(i8* %16)"
def llvm_va_start(x):
	y = llvm_cast('bitcast', x, typeFreePointer)
	lo("call void @llvm.va_start(i8* %%%s)" % y['reg'])
	return llvm_value_zero(typeUnit)


#%44 = va_arg i8** %3, i32
def llvm_va_arg(va_list, typ):
	rv = ll_reg_operation('va_arg', typ)
	llvm_print_type_value(va_list)
	out(", ")
	print_type(typ)
	return rv


#"%96 = bitcast i8** %3 to i8*"
#"call void @llvm.va_end(i8* %96)"
def llvm_va_end(x):
	y = llvm_cast('bitcast', x, typeFreePointer)
	lo("call void @llvm.va_end(i8* %%%s)" % y['reg'])
	return llvm_value_zero(typeUnit)


def llvm_va_copy(dst, src):
	dst = llvm_cast('bitcast', dst, typeFreePointer)
	src = llvm_cast('bitcast', src, typeFreePointer)
	lo("call void @llvm.va_copy(i8* %%%s, i8* %%%s)" % (dst['reg'], src['reg']))
	return llvm_value_zero(typeUnit)



def llvm_inline_cast(op, to_type, val):
	assert(isinstance(to_type, Type))
	assert(val['isa'] == 'll_value')
	out("%s (" % op)
	llvm_print_type_value(val)
	out(" to ")
	print_type(to_type)
	out(")")




def llvm_print_value_array(x):
	items = x['items']

	if len(items) == 0:
		out("zeroinitializer")
		return

	out("[\n")
	indent_up()
	n = len(items)

	nn = (x['type'].volume.asset)
	i = 0
	while i < nn:
		item = None
		if i < n:
			item = items[i]
		else:
			item = do_eval(create_default_value(x['type'].of, ti=x['ti']))

		if i > 0: out(",\n")
		indent()
		llvm_print_type_value(item)
		i = i + 1

	indent_down()
	out("\n"); indent(); out("]")



def llvm_print_value_record(x):
	if len(x['items']) == 0:
		out("zeroinitializer")
		return

	out("{\n")
	indent_up()
	n = len(x['items'])
	i = 0
	while i < n:
		item = x['items'][i]
		if i > 0: out(",\n")
		indent()
		llvm_print_type_value(item['value'])
		i = i + 1
	if x.get('pad', 0) > 0:
		# добивка union до его размера (см. str_type_union)
		out(",\n")
		indent()
		out("[%d x i8] zeroinitializer" % x['pad'])
	indent_down()
	out("\n")
	indent()
	out("}")



def llvm_print_value_str(x):
	string_of = x['type'].to.of
	char_width = string_of.width
	str_len = x['len']

	out("bitcast ([%d x i%d]* @%s to [0 x i%d]*)" % (str_len, char_width, x['id'], char_width))



# У LLVM для бесконечности и NaN десятичной записи нет - только
# шестнадцатеричная, и double-запись он принимает одинаково для half,
# float и double, так что ширина здесь ни при чем.
LLVM_SPECIAL = {
	'inf': '0x7FF0000000000000',
	'-inf': '0xFFF0000000000000',
	'nan': '0x7FF8000000000000',
}


def print_rational(x):
	# число сперва нужно причесать,
	# так, чтобы оно могло быть четко представлено в LLVM float/double
	# иначе LLVM не примет его и сгенерирует ошибку
	asset = x['asset']
	type = x['type']

	# LLVM имеет дурацкую особенность - даже если создаешь float32,
	# ты должен передать ему float64 константу, которую он сам обрежет
	# а float32 литерал он не принимает принципиально.
	# (!) Поэтому сперва округляем до ширины ТИПА, а печатаем в ширине
	# double: иначе напечатанное не будет точно представимо во float32,
	# и LLVM откажется его принимать
	# (у Rational своей ширины нет - он и так едет в double)
	val = pack_float(asset, 64 if type.is_rational() else type.width)

	# бесконечность могла и родиться при этом округлении, а не прийти
	# готовой, поэтому смотрим на результат, а не на исходный asset
	special = float_special(val)
	if special is not None:
		return out(LLVM_SPECIAL[special])

	out(str_fractional(val, 64))


def llvm_print_value_num(x):
	num = x['asset']

	if x['type'].is_pointer():
		if num == 0:
			out("null")
		else:
			v = llvm_value_num(typeNat64, num)
			llvm_inline_cast('inttoptr', x['type'], v)
		return

	if x['type'].is_rational() or x['type'].is_float():
		return print_rational(x)

	out(str(num))




def llvm_print_value_inline_cast(x):
	t = x['type']
	v = x['value']

	# *p от константного указателя: do_eval перетипизировал результат
	# llvm_deref в тип объекта (is_adr), а приводим мы по-прежнему к
	# указателю на него - печатаем `inttoptr (... to T*)`. BUG#127
	if x['is_adr']:
		if v['kind'] == 'num' and v['asset'] == 0:
			out("null")
			return
		opcode = 'inttoptr' if not v['type'].is_pointer() else 'bitcast'
		out("%s (" % opcode)
		llvm_print_type_value(v)
		out(" to ")
		print_type(t)
		out("*)")
		return

	if v['kind'] in ['num']:
		if t.is_pointer():
			# null - только для нуля, любой другой адрес - через inttoptr
			if v['asset'] == 0:
				out("null")
			else:
				llvm_inline_cast('inttoptr', t, v)
		elif t.is_rational() or t.is_float():
			print_rational(v)
		else:
			out("%d" % v['asset'])
		return

	opcode = select_cast_operator(v['type'], t)
	llvm_inline_cast(opcode, t, v)



"ptr getelementptr (i8, ptr @a0, i64 4)"
"%Int32** getelementptr (%Int32**, [5 x %Int32*]* @a1, %Int32 0)"
def llvm_print_value_inline_getelemantptr(x):
	out("getelementptr (")
	print_type(x['object_type'])
	out(", ")
	llvm_print_type_value(x['value'])
	out(", ")
	print_list_with(x['indexes'], llvm_print_type_value)
	out(")")



def llvm_print_ValueZero(x):
	if x['type'].is_aggregate():
		out("zeroinitializer")
	elif x['type'].is_pointer():
		out("null")
	elif x['type'].is_rational():
		out("0.0")
	else:
		out("0")



def llvm_print_value(x):
	assert(x['isa'] == 'll_value')

	k = x['kind']
	#out("/*%s*/" % k)
	if k == 'reg': out('%%%s' % x['reg'])
	elif k == 'id': out('@%s' % x['id'])
	elif k == 'num': llvm_print_value_num(x)
	elif k == 'str': llvm_print_value_str(x)
	elif k == 'array': llvm_print_value_array(x)
	elif k == 'record': llvm_print_value_record(x)
	elif k == 'inline_cast': llvm_print_value_inline_cast(x)
	elif k == 'inline_getelemantptr': llvm_print_value_inline_getelemantptr(x)
	elif k == 'zero': llvm_print_ValueZero(x)
	elif k == 'undef': out("undef")
	else:
		out("<llvm::unknown_value_kind '%s'>" % k)
		info("<llvm::unknown_value_kind '%s'>" % k, x['ti'])

	return




def llvm_eval_binary(op, l, r, x=None):
	assert(l['isa'] == 'll_value')
	assert(r['isa'] == 'll_value')

	result_type = l['type']
	if x != None:
		result_type = x.type

	rv = ll_reg_operation(op, result_type)
	print_type(l['type'])
	out(" ")
	llvm_print_value(l)
	out(", ")
	llvm_print_value(r)
	return rv



def llvm_select(cond, a, b, type):
	assert(cond['isa'] == 'll_value')
	rv = ll_reg_operation('select', type)
	llvm_print_type_value(cond)
	out(", ")
	llvm_print_type_value(a)
	out(", ")
	llvm_print_type_value(b)
	return rv



def llvm_deref(x):
	assert(x['isa'] == 'll_value')
	nv = copy.copy(x)
	nv['is_adr'] = True
	return nv



# индекс не может быть i64 (!) (а только i32)
def llvm_gep(v, object_type, indexes, result_type, et):
	# Есть такой прикол в том что индекс (i) структуры
	# не может быть i64 (!) (а только i32)

	# Индексы должны быть 32-бита,
	# если меньше (например 8) - GEP возвращает херь
	# поэтому приводим все к 32-битам
	indexes32 = []
	for index in indexes:
		if not Type.eq(index['type'], typeInt32):
		#if index['type'].get_size() != 32: #typeFreePointer.get_size():
			index = docast(index, typeNat32)
		indexes32.append(index)

	if is_global_context():
		return llvm_value_inline_gep(result_type, v, indexes32, object_type)

	#rv = ll_reg_operation('getelementptr inbounds', result_type)
	rv = ll_reg_operation('getelementptr', result_type)
	rv['is_adr'] = True
	print_type(et)
	out(", ")
	llvm_print_type_value(v)
	out(", ")
	print_list_with(indexes32, llvm_print_type_value)
	return rv


# возвращает значение поля из 'структуры по значению'
def llvm_extractvalue(x, result_type, indexes):
	# %x = extractvalue %Point %p, 0
	# %y = extractvalue %Point %p, 1
	rv = ll_reg_operation('extractvalue', result_type)
	llvm_print_type_value(x)
	out(", ")
	print_list_with(indexes, llvm_print_value)
	return rv



def llvm_cast(kind, value, to_type):
	rv = ll_reg_operation(kind, to_type)
	llvm_print_type_value(value)
	out(" to ")
	print_type(to_type)
	return rv


# def llvm_2cast(kind, from_type, to_type, value):
# 	rv = ll_reg_operation(kind, to_type)
# 	print_type(from_type)
# 	out(" ")
# 	llvm_print_value(value)
# 	out(" to ")
# 	print_type(to_type)
# 	return rv


def llvm_is_volatile(x):
	return x.get('volatile', False) or x['type'].hasAttribute('volatile')


def llvm_load(x):
	assert(x['isa'] == 'll_value')

	if x['is_adr']:
		op = 'load volatile' if llvm_is_volatile(x) else 'load'
		rv = ll_reg_operation(op, x['type'])
		print_type(x['type'])
		out(", ")
		llvm_print_type_value(x)
		return rv

	return x


# сохр простых значений
def llvm_store(dst, src):
	assert(dst['isa'] == 'll_value')
	assert(src['isa'] == 'll_value')

	if src['type'].is_array():
		do_assign_arrays(dst, src)
		return

	llvm_store_simple(dst, src)


def llvm_store_simple(dst, src):
	lo("store volatile " if llvm_is_volatile(dst) else "store ")
	llvm_print_type_value(src)
	out(", ")
	llvm_print_type_value(dst)



def do_assign_arrays(dst, src):
	#out("\n\t; -- ASSIGN ARRAY --")

	t = src['type']

	if 'items' in src:
		if src['items'] == []:
			#out("\n\t; -- zero fill rest of array")

			if t.is_runtime_sized():
				# элемент сам бывает VLA (`[3][n]T`) - размер целиком
				# считает handleVLA
				handleVLA(t)
				size = trim(t.runtimeSizeBytes, 32)
			else:
				# `size = volume * item_size`
				volume = trim(vla_volume(t), 32)
				item_size = llvm_value_num(typeNat32, t.of.get_size())
				size = llvm_eval_binary('mul', volume, item_size)

			llvm_memzero(dst, size, volatile=False)
			return

	#r = do_reval(src)
	llvm_store_simple(dst, src)



# получает два указателя, и размер
def llvm_memcpy_immsize(dst, src, size, volatile=False):
	#"@llvm.memcpy.p0.p0.i32(i8*, i8*, i32, i1)"
	dst2 = llvm_cast('bitcast', dst, typeFreePointer)
	src2 = llvm_cast('bitcast', src, typeFreePointer)
	out(NL_INDENT)
	out("call void (i8*, i8*, i32, i1) @llvm.memcpy.p0.p0.i32(")
	llvm_print_type_value(dst2)
	out(", "); llvm_print_type_value(src2)
	out(", i32 %d" % size);
	out(", i1 %d)" % volatile)


# получает два указателя, и размер
def llvm_memcpy(dst, src, size, volatile=False):
	#"@llvm.memcpy.p0.p0.i32(i8*, i8*, i32, i1)"
	dst2 = llvm_cast('bitcast', dst, typeFreePointer)
	src2 = llvm_cast('bitcast', src, typeFreePointer)
	out(NL_INDENT)
	out("call void (i8*, i8*, i32, i1) @llvm.memcpy.p0.p0.i32(")
	llvm_print_type_value(dst2)
	out(", "); llvm_print_type_value(src2)
	out(", "); llvm_print_type_value(size)
	out(", i1 %d)" % volatile)


# как llvm_memcpy, но области могут перекрываться
def llvm_memmove(dst, src, size, volatile=False):
	dst2 = llvm_cast('bitcast', dst, typeFreePointer)
	src2 = llvm_cast('bitcast', src, typeFreePointer)
	out(NL_INDENT)
	out("call void (i8*, i8*, i32, i1) @llvm.memmove.p0.p0.i32(")
	llvm_print_type_value(dst2)
	out(", "); llvm_print_type_value(src2)
	out(", "); llvm_print_type_value(size)
	out(", i1 %d)" % volatile)


#declare void @llvm.memset.p0.i32(ptr <dest>, i8 <val>, i32 <len>, i1 <isvolatile>)
def llvm_memzero(dst, size, volatile=False):
	#"@llvm.memcpy.p0.p0.i32(i8*, i8*, i32, i1)"
	dst2 = llvm_cast('bitcast', dst, typeFreePointer)
	out(NL_INDENT)
	out("call void (i8*, i8, i32, i1) @llvm.memset.p0.i32(")
	llvm_print_type_value(dst2)
	out(", i8 0, i32 %d" % size); #llvm_print_type_value(size)
	out(", i1 %d)" % volatile)



# грубо привести тип integer value к ширине width
def trim(int_value, width):
	assert(int_value['isa'] == 'll_value')
	if int_value['type'].width != width:
		return docast(int_value, typeNat32)
	return int_value


def llvm_memzero(dst, size, volatile=False):
	#"@llvm.memcpy.p0.p0.i32(i8*, i8*, i32, i1)"
	dst2 = llvm_cast('bitcast', dst, typeFreePointer)
	out(NL_INDENT)

	out("call void (i8*, i8, i32, i1) @llvm.memset.p0.i32(")
	llvm_print_type_value(dst2)
	out(", i8 0, ")
	llvm_print_type_value(size)
	out(", i1 %d)" % volatile)



# memset with offset from start of dst
def llvm_memzero_off(dst, offset, size, volatile=False):
	ll_off = llvm_value_num(typeInt32, offset)

	# offset pointer
	dst2 = llvm_cast("ptrtoint", dst, typeInt64)
	ll_dst_plus_off = llvm_eval_binary('add', dst2, ll_off)
	dst3 = llvm_cast("inttoptr", ll_dst_plus_off, typeFreePointer)

	# do memzero
	llvm_memzero(dst3, size, volatile=volatile)


# получает два указателя, и размер
# LLVM не имеет интиринсика memcmp поэтому используем свою реализацию
# @param op = [HLIR_VALUE_OP_EQ, HLIR_VALUE_OP_NE]
def llvm_memcmp(op, p0, p1, size):
	_p0 = llvm_cast('bitcast', p0, typeFreePointer)
	_p1 = llvm_cast('bitcast', p1, typeFreePointer)
	rv = ll_reg_operation('call', typeBool)
	out("i1 (i8*, i8*, i64) @memeq(")
	llvm_print_type_value(_p0)
	out(", ")
	llvm_print_type_value(_p1)
	out(", ")
	llvm_print_type_value(size)
	out(")")

	zero = llvm_value_num(typeBool, 0)
	op = 'ne' if op == HLIR_VALUE_OP_EQ else 'eq'

	vvv = ValueUndefined(typeBool)
	rv2 = llvm_eval_binary('icmp %s' % op, rv, zero, vvv)

	return rv2


# Равенство записей и массивов, у которых байты не годятся (BUG#26, см.
# Type.is_compared_bytewise): запись сравнивается по полям, массив - по
# элементам, с заходом внутрь вложенных записей и массивов.
#
# На каждый такой тип - своя функция, одна на модуль, и `==` ее вызывает.
# Функции два вида:
#   rec - запись:            i1 (i8* a, i8* b)
#   arr - массив элементов:  i1 (i8* a, i8* b, i64 n), n - число элементов
# Массив любой вложенности сравнивается функцией своего корневого элемента:
# у [m][n]T между строками дыр нет, и он лежит в памяти ровно как [m*n]T;
# у VLA n просто считается при выполнении.
#
# internal, а не weak - чтобы LLVM мог ее подставить (см. fixed_helpers_impl):
# небольшая запись после подстановки сворачивается в несколько сравнений, а
# большая остается одним вызовом. Тела печатаются после модуля
# (print_eq_helpers): в LLVM все типы, включая локальные (%main.T),
# определены на уровне модуля, так что функция видит любой из них
eq_helpers = []

def eq_helper(kind, t):
	for h in eq_helpers:
		if h['kind'] == kind and Type.eq(h['type'], t):
			return h['name']
	name = '__eq.%s.%d' % (kind, len(eq_helpers))
	eq_helpers.append({'kind': kind, 'type': t, 'name': name, 'printed': False})
	return name


# p0, p1 - адреса сравниваемых значений типа t (is_adr)
def llvm_eval_aggregate_eq(t, p0, p1):
	args = [llvm_cast('bitcast', p0, typeFreePointer), llvm_cast('bitcast', p1, typeFreePointer)]

	if t.is_array():
		name = eq_helper('arr', t.get_array_root())
		args.append(llvm_array_roots(t))
	else:
		name = eq_helper('rec', t)

	rv = ll_reg_operation('call', typeBool)
	out("i1 @%s(" % name)
	print_list_with(args, llvm_print_type_value)
	out(")")
	return rv


# Число корневых элементов массива (i64): произведение объемов всех уровней
def llvm_array_roots(t):
	if t.is_runtime_sized():
		handleVLA(t)
		return docast(t.runtimeSizeRoots, typeInt64)

	n = 1
	while t.is_array():
		n = n * t.volume.asset
		t = t.of
	return llvm_value_num(typeInt64, n)


# i1: равны ли значения типа t по адресам p0 и p1 (is_adr).
# Вызывается внутри функции-сравнения
def llvm_eq_in_place(t, p0, p1):
	if not t.is_aggregate():
		# в т.ч. FloatX: fcmp, а не сравнение байтов
		v0 = llvm_load(p0)
		v1 = llvm_load(p1)
		return llvm_eval_binary(get_bin_opcode(HLIR_VALUE_OP_EQ, t), v0, v1, ValueUndefined(typeBool))

	if t.is_compared_bytewise():
		sz = llvm_value_num(typeInt64, t.get_size())
		return llvm_memcmp(HLIR_VALUE_OP_EQ, p0, p1, sz)

	return llvm_eval_aggregate_eq(t, p0, p1)


# `getelementptr`, индексы - готовые строки вида 'i32 0'
def llvm_eq_gep(p, et, indexes, result_type):
	rv = ll_reg_operation('getelementptr', result_type)
	rv['is_adr'] = True
	print_type(et)
	out(", ")
	llvm_print_type_value(p)
	out(", " + ", ".join(indexes))
	return rv


# i8* %name -> адрес значения типа t
def llvm_eq_param(name, t):
	rv = ll_reg_operation('bitcast', t)
	rv['is_adr'] = True
	out("i8* %%%s to " % name)
	print_type(t)
	out("*")
	return rv


def print_eq_helper(h):
	t = h['type']
	kind = h['kind']

	fctx_push({
		'func': None,
		'if_no': 0,
		'while_no': 0,
		'cur_while_id': 0,
		'free_reg': 0,
		'locals': [],
	})

	params = "i8* %a, i8* %b"
	if kind == 'arr':
		params += ", i64 %n"

	out("\ndefine internal i1 @%s(%s) {" % (h['name'], params))
	out("\nentry:")
	indent_up()

	a = llvm_eq_param('a', t)
	b = llvm_eq_param('b', t)

	if kind == 'rec':
		i = 0
		for field in t.fields:
			index = ['i32 0', 'i32 %d' % field.field_no]
			fa = llvm_eq_gep(a, t, index, field.type)
			fb = llvm_eq_gep(b, t, index, field.type)
			eq = llvm_eq_in_place(field.type, fa, fb)
			label = 'field_%d' % i
			llvm_br(eq, label, 'ne')
			llvm_label(label)
			i = i + 1
		lo("ret i1 1")

	else:
		# for (i = 0; i < n; i++) if (a[i] != b[i]) return 0; return 1
		llvm_jump('head')
		llvm_label('head')
		lo("%i = phi i64 [0, %entry], [%i.next, %next]")
		lo("%more = icmp ult i64 %i, %n")
		lo("br i1 %more, label %body, label %eq")
		llvm_label('body')
		ia = llvm_eq_gep(a, t, ['i64 %i'], t)
		ib = llvm_eq_gep(b, t, ['i64 %i'], t)
		eq = llvm_eq_in_place(t, ia, ib)
		llvm_br(eq, 'next', 'ne')
		llvm_label('next')
		lo("%i.next = add i64 %i, 1")
		lo("br label %head")
		llvm_label('eq')
		lo("ret i1 1")

	llvm_label('ne')
	lo("ret i1 0")

	indent_down()
	lo("}\n")
	fctx_pop()


# Тело функции может попросить функцию для вложенного типа - печатаем,
# пока не кончатся
def print_eq_helpers():
	for h in eq_helpers:
		if not h['printed']:
			h['printed'] = True
			print_eq_helper(h)


def llvm_br(x, then_label, else_label):
	lo("br ")
	llvm_print_type_value(x)
	out(" , label %%%s, label %%%s" % (then_label, else_label))


def llvm_jump(label):
	lo("br label %%%s" % label)


def llvm_label(label):
	out("\n%s:" % label)


def llvm_alloca(typ, id_str=None, size=None, alignment=0):
	# ;%8 = alloca i32, i64 %6, align 4;
	assert(isinstance(typ, Type))

	# в теле функции слот фиксированного размера откладывается в .temps
	# (см. print_temps)
	temps = fctx.get('temps')
	if size == None and temps != None:
		if id_str != None:
			name = unique_slot_name(id_str, fctx['slot_names'])
		else:
			name = '.tmp%d' % (len(temps) + 1)
		temps.append((name, typ, alignment))
		llv = llvm_value_reg(name, typ)
		llv['is_adr'] = True
		return llv

	llv = ll_reg_operation('alloca', typ, reg=id_str)
	llv['is_adr'] = True

	print_type(typ)

	if size != None:
		out(", ")
		llvm_print_type_value(size)

	if alignment != 0:
		out(", align %d" % alignment)

	return llv



def llvm_alloca_store(typ, id_str=None, init_value=None):
	nv = llvm_alloca(typ, id_str=id_str)
	if init_value != None:
		llvm_store(nv, init_value)
	return nv


# получает на вход llvm_value
# и если оно adr то загружает его в регистр
# в любом другом случае просто возвращает исходное значение
def llvm_dold(x):
	assert(x['isa'] == 'll_value')

	if x['is_adr']:
		# It's address of the value, we need to load it
		return llvm_load(x)

	# It is "value by value"
	return x


def print_list_with(lst, method):
	i = 0
	while i < len(lst):
		if i > 0: out(", ")
		method(lst[i])
		i = i + 1


def print_type_enum(t):
	out('i%d' % t.width)


# union в LLVM - как у clang: поле с наибольшим выравниванием плюс
# добивка байтами до размера union. Выравнивание и размер выходят те же,
# что посчитал фронтенд, а все поля лежат с нулевого смещения - к любому
# из них обращаемся по адресу самого union (указатели непрозрачные)
def is_union(t):
	return t.is_record() and t.layout == TYPE_RECORD_LAYOUT_UNION


def union_rep_field(t):
	rep = None
	for field in t.fields:
		if rep == None or field.type.get_align() > rep.type.get_align() or \
				(field.type.get_align() == rep.type.get_align() and \
				field.type.get_size() > rep.type.get_size()):
			rep = field
	return rep


def union_pad(t):
	return t.get_size() - union_rep_field(t).type.get_size()


def str_type_union(t):
	sstr = "{" + str_type(union_rep_field(t).type)
	pad = union_pad(t)
	if pad > 0:
		sstr += ", [%d x i8]" % pad
	return sstr + "}"


# адрес поля union - адрес самого union, но с типом поля
def union_field_adr(u, union_type, field):
	if by_value(u):
		# union пришел значением в регистре: адреса у него нет
		u = dict(u)
		u['type'] = union_type
		u = llvm_alloca_store(union_type, init_value=u)
	rv = dict(u)
	rv['type'] = field.type
	rv['is_adr'] = True
	return rv


def str_type_record(t):
	if is_union(t):
		return str_type_union(t)

	sstr = ''
	packed = t.layout == TYPE_RECORD_LAYOUT_PACKED

	if packed:
		sstr += "<"

	sstr += "{"
	fields = t.fields
	i = 0
	while i < len(fields):
		field = fields[i]

		if i > 0: sstr += ','
		if is_global_context():
			sstr += NL_INDENT

		sstr += str_type(field.type)

		i = i + 1

	if is_global_context():
		sstr += "\n"

	sstr += "}"

	if packed:
		sstr += ">"

	return sstr


def str_type_array(t):
	sz = 0
	if not t.is_vla():
		array_size = t.volume
		if not array_size.is_undefined():
			if not array_size.type.is_incompleted():
				if array_size.is_immediate():
					sz = array_size.asset

	sstr = ''
	sstr += "["
	sstr += "%d x " % sz
	sstr += str_type(t.of)
	sstr += "]"
	return sstr



def str_type_pointer(t):
	if t.is_free_pointer():
		return "i8*"
	return str_type(t.to) + "*"


def str_type_variant(t):
	return "i8"


def print_int_type_for(width):
	out(str_int_type_for(width))

def str_int_type_for(width):
	# Generic int can have width (for example) 6 bit, etc.
	return "i%d" % align_bits_up(width)


# функция может получать только указатель на массив
# если же в CM она получает массив то тут и в СИ она получает
# указатель на него, и потом копирует его во внутренний массив
def print_type(t):
	tt = str_type(t)
	assert(isinstance(tt, str))
	out(tt)

def str_type(t):
	assert(isinstance(t, Type))
	print_aka=True

	# иногда сюда залетают дженерики например в to левое:
	# let p = 0x12345678 to *Nat32
	if t.is_integer():
		return str_int_type_for(t.width)

	# псевдоним @extern типа - тот же тип: в LLVM разные именованные
	# opaque типы несовместимы, поэтому везде пишем исходное имя
	if t.is_opaque():
		return get_type_id(t.origin)

	id_str = get_type_id(t)
	if id_str != None:
		return id_str

	if print_aka:
		# тупой LLVM не умеет делать алиасы структур
		# он типа делает, но потом к переменной с таким типом
		# хрен обратишься... дерьмо
		if t.is_record():
			if hasattr(t, 'id') and t.id != None:
				return "%" + t.id.str

		t_id = get_type_id(t)
		if t_id != None:
			return t_id


	if t.is_func(): return str_type_func(t)
	elif t.is_record(): return str_type_record(t)
	elif t.is_pointer(): return str_type_pointer(t)
	elif t.is_array(): return str_type_array(t)
	elif t.is_variant(): return str_type_variant(t)
	#elif t.is_enum(): print_type_enum(t)

	elif t.is_int():
		print_int_type_for(t.width)

	elif t.is_float():
		if t.width <= 16:
			return "half"
		elif t.width <= 32:
			return "float"
		else:
			return "double"

	elif t.is_char():
		return str_int_type_for(t.width)

	elif t.is_incompleted():
		return 'opaque'

	elif t.is_va_list():
		return "i8*"

	elif t.is_undefined():
		# placeholder element type of an empty array literal `[]`
		# never actually instantiated (zero elements), so any zero-size type is safe
		return "{}"

	return "<<%s>>" % str(t)



def do_reval(x):
	return llvm_dold(do_eval(x))


# Коррекция масштаба у FixedX '*' и '/'. Позиция двоичной точки берется
# из типа и уходит аргументом в хелпер (см. fixed_helpers_impl) - то же
# разделение, что у do_cvalue_fixed_bin в backend/c11.py, только там
# известное на этапе компиляции выражение уходит в макрос, а здесь такое
# выражение до бэкенда не доходит: его свернул value/fixed.py
def llvm_eval_fixed_bin(x, l, r):
	type = x.type
	op = 'mul' if x.op == HLIR_VALUE_OP_MUL else 'div'

	rv = ll_reg_operation('call', type)
	print_type(type)
	out(" (")
	print_type(type)
	out(", ")
	print_type(type)
	out(", i8) @__fixed%d_%s(" % (type.width, op))
	llvm_print_type_value(l)
	out(", ")
	llvm_print_type_value(r)
	out(", i8 %d)" % type.fraction)
	return rv



def do_eval_bin(x):
	if x.is_immediate():
		return do_eval_literal(x)

	op = x.op
	# Composite objects comparison (see below)
	# requires not value, just ADR of value (!)
	l = do_eval(x.left)
	r = do_eval(x.right)

	if x.left.type.is_aggregate():
		if op in [HLIR_VALUE_OP_EQ, HLIR_VALUE_OP_NE]:
			# Composite objects comparison
			# (eq/ne between composite types)

			# ex:
			#  a == b
			#  a == {x=0, y=0}
			#  *pa == *pb

			# В LLVM нет возможности сравнивать композитные значения
			# Единственный вариант - использовать memcmp ()
			# Для этого нам НУЖНЫ НЕ САМИ ЗНАЧЕНИЯ а их АДРЕСА (adr | pointer)
			# Поэтому мы не здесь не вызываем для них llvm_dold

			# НО если левое или правое ещё не является адресом (само
			# значение, литерал, zeroinitializer и т.п.) -
			# выделим под него память на стеке, сохраним его туда,
			# и будем использовать указатель на эту память

			if not l['is_adr']:
				l = llvm_alloca_store(l['type'], id_str=None, init_value=l)

			if not r['is_adr']:
				r = llvm_alloca_store(r['type'], id_str=None, init_value=r)

			t = x.left.type
			if not t.is_compared_bytewise():
				# по полям / по элементам (BUG#26), см. eq_helper
				eq = llvm_eval_aggregate_eq(l['type'], l, r)
				if op == HLIR_VALUE_OP_NE:
					return llvm_eval_binary('icmp eq', eq, llvm_value_num(typeBool, 0))
				return eq

			# Теперь сравниваем значения по указателям и длине (memcmp)
			# (у VLA размер известен только при выполнении)
			if l['type'].is_runtime_sized():
				sz = docast(_eval_sizeof_type(l['type']), typeInt64)
			else:
				sz = llvm_value_num(typeInt64, l['type'].get_size())

			return llvm_memcmp(op, l, r, sz)

		return None

	# working simple objects
	# requires their values as is in register
	l = llvm_dold(l)
	r = llvm_dold(r)

	# (!) у FixedX масштаб не сокращается сам: 'a * b' над хранилищами
	# это не хранилище a*b ('+' и '-' в коррекции не нуждаются)
	if x.type.is_fixed() and op in [HLIR_VALUE_OP_MUL, HLIR_VALUE_OP_DIV]:
		return llvm_eval_fixed_bin(x, l, r)

	if op in [HLIR_VALUE_OP_SHL, HLIR_VALUE_OP_SHR]:
		# LLVM requires the same type for left & right arguments of shift operator
		# cast right to left
		if not r['type'].is_generic():
			r = docast(r, l['type'])

	llvm_opcode = get_bin_opcode(op, x.left.type)
	return llvm_eval_binary(llvm_opcode, l, r, x)


def do_eval_shl(x):
	if x.is_immediate():
		return do_eval_literal(x)

	# Composite objects comparison (see below)
	# requires not value, just ADR of value (!)
	l = do_reval(x.left)
	r = do_reval(x.right)
	r = docast(r, l['type'])

	return llvm_eval_binary('shl', l, r, x)


def do_eval_shr(x):
	if x.is_immediate():
		return do_eval_literal(x)

	# Composite objects comparison (see below)
	# requires not value, just ADR of value (!)
	l = do_reval(x.left)
	r = do_reval(x.right)
	r = docast(r, l['type'])

	opcode = 'ashr' if l['type'].is_signed() else 'lshr'
	return llvm_eval_binary(opcode, l, r, x)



def ll_malloc(res_type, obj_type):
	obj_sz = _eval_sizeof_type(obj_type)
	return ll_malloc_sz(res_type, obj_sz)


def ll_malloc_sz(t, llsz):
	# %1 = call %table_Table* @malloc(%Int32 8)
	lv = ll_reg_operation('call', t)
	print_type(t)
	out(" @malloc(")
	llvm_print_type_value(llsz)
	out(")")
	return lv


def do_eval_new(x):
	lv = ll_malloc(x.type, x.value.type)
	val = do_reval(x.value)
	llvm_store(lv, val)
	return lv


def do_eval_deref(x):
	ptr_val = do_reval(x.value)
	return llvm_deref(ptr_val)


def do_eval_ref(v):
	ve = do_eval(v.value)
	nv = copy.copy(ve)
	nv['is_adr'] = False
	return nv


# аргумент, попавший в `...`, C расширяет сам (default argument promotion):
# float -> double, всё целое уже int -> int. Вызываемая сторона читает его
# через va_arg именно такой ширины, поэтому в IR расширяем явно, как clang
# (BUG#12)
def llvm_promote_variadic_arg(arg, t):
	if t.is_float():
		if t.width < typeFloat64.width:
			return llvm_cast('fpext', arg, typeFloat64)
		return arg

	if t.is_bool():
		return llvm_cast('zext', arg, type_int_create(width=INTEGER_WIDTH))

	if t.is_int() or t.is_nat() or t.is_word() or t.is_char() or t.is_fixed():
		if t.width < INTEGER_WIDTH:
			kind = 'sext' if t.is_signed() else 'zext'
			return llvm_cast(kind, arg, type_int_create(width=INTEGER_WIDTH))

	return arg


def do_eval_call(v):

	if v.is_immediate():
		return do_eval_literal(v)

	func = v.func
	ftype = func.type

	callee_type = ftype.to if ftype.is_pointer() else ftype
	nparams = len(callee_type.params)

	# eval all args
	args = []
	for i, a in enumerate(v.args):
		if i < nparams and param_by_pointer(callee_type.params[i].type):
			arg = eval_arg_by_pointer(a.value, callee_type.params[i].type)
		elif i < nparams:
			arg = do_reval_as(a.value, callee_type.params[i].type)
		else:
			arg = do_reval(a.value)
		if callee_type.extra_args and i >= nparams:
			arg = llvm_promote_variadic_arg(arg, a.value.type)
		args.append(arg)

	# по указателю на функцию - тип самой функции
	sret = need_sret(callee_type)

	sret_retval = False
	if sret:
		out("; alloca memory for return value")
		sret_retval = llvm_alloca(callee_type.to)

	# eval func
	f = do_eval(func)

	if ftype.is_pointer():
		# pointer to array needs additional load
		f = llvm_dold(f)
		ftype = ftype.to

	to_unit = ftype.to.is_unit()


	# do call
	rv = None
	if to_unit or sret:
		lo("call ")
		rv = llvm_value_zero(ftype.to)
	else:
		rv = ll_reg_operation('call', ftype.to)

	if ftype.extra_args:
		out(str_type_func(ftype))
	else:
		if ftype.to.is_unit():
			out("void")
		elif sret:
			out("void")
		else:
			print_type(ftype.to)

	out(" ")
	llvm_print_value(f)

	out("(")
	if sret:
		llvm_print_type_value(sret_retval)#, noundef=True)
		if len(args) > 0:
			out(", ")

	print_list_with(args, llvm_print_type_value)
	out(")")

	if sret:
		return sret_retval

	return rv




# Аргумент для param_by_pointer: адрес значения типа t.  Лежащее в памяти
# отдаем как есть (копию снимет вызываемая функция), литерал и значение в
# регистре кладем во временный слот
def eval_arg_by_pointer(value, t):
	if is_aggregate_literal(value):
		tmp = llvm_alloca(t)
		llvm_store_value(tmp, value, t)
		return tmp

	v = do_eval(value)
	if not v['is_adr']:
		v = llvm_alloca_store(v['type'], init_value=v)

	p = llvm_cast('bitcast', v, TypePointer(t))
	p['type'] = t
	p['is_adr'] = True
	return p


def index(x):
	# сперва массив, затем индекс - порядок записи (BUG#99)

	# разфменовываем указатель на массив по умолчанию сами
	if x.left.type.is_pointer():
		left, indexes = do_reval(x.left), ()
	elif x.left.is_index():
		left, indexes = index(x.left)
	else:
		left, indexes = do_eval(x.left), ()

	i = do_reval(x.index)
	return left, indexes + (i,)



def do_eval_index(x):
	if x.is_immediate():
		return do_eval_literal(x)

	left, indexes = index(x)

	# массив пришел значением в регистре (поле записи, возвращенной по
	# значению): адреса у него нет, а getelementptr нужен адрес (BUG#101)
	if by_value(left) and not is_global_context():
		if all(i.get('kind') == 'num' for i in indexes):
			return llvm_extractvalue(left, x.type, indexes)
		left = llvm_alloca_store(left['type'], init_value=left)

	return ass(left, indexes)



def getET(et):
	if et.is_pointer():
		return et.to
	return et


# GEP !элемент массива на который указываешь!
def ass(left, indexes):
	result_type = left['type']

	# VLA VLA VLA
	# ACCESS TO VLA, SPECIAL WAY
	lt = left['type']
	if lt.is_pointer():
		lt = lt.to

	if lt.is_runtime_sized():
		rootType = lt.get_array_root()
		# получаем полное смещение в единицах - rootType
		# (GEP будет оперировать с шагом sizeof(rootType))
		# Полное смещение - смещение сразу для всех индексов (если их несколько)
		#out("\n\t; -- INDEX VLA --")
		full_offset = llvm_value_zero(vla_size_type())
		i = 0
		while i < len(indexes):
			# шаги посчитаны в Size, индекс приводим к нему же (BUG#108)
			index = vla_size(indexes[i])
			# тип среза с run-time границами через handleVLA не проходил,
			# и шага у его элемента может не быть (BUG#76)
			handleVLA(lt.of)
			step = lt.of.runtimeSizeRoots
			offset = llvm_eval_binary('mul', index, step)
			full_offset = llvm_eval_binary('add', full_offset, offset)
			lt = lt.of
			i += 1

		ep = llvm_gep(left, left['type'], [full_offset], result_type, rootType)
		#out("\n\t; -- END INDEX VLA --")
		return ep

	# classic access through pointer
	et = getET(left['type'])
	indexes = (llvm_value_num_zero,) + indexes
	return llvm_gep(left, left['type'], indexes, result_type, et)



def do_eval_slice(x):
	if x.is_immediate():
		return do_eval_literal(x)

	left = x.left
	if left.type.is_pointer():
		pointer = do_reval(left)
		array_type = pointer['type'].to
		index = do_reval(x.index_from)
		result_type = x.type
		indexes = (llvm_value_num_zero, index)
		et = getET(left.type)
		ptr_to_item = llvm_gep(pointer, array_type, indexes, array_type.of, et)
		out("\n;")

		pnv = llvm_cast("bitcast", ptr_to_item, TypePointer(x.type))
		pnv['is_adr'] = True
		return pnv


	array = do_eval(left)
	array_type = array['type']
	result_type = x.type
	index = do_reval(x.index_from)

	# массив пришел значением в регистре (поле записи, возвращенной по
	# значению): срезу нужен адрес, кладем массив во временный слот (BUG#101)
	if not array['is_adr']:
		array = llvm_alloca_store(array_type, init_value=array)

	indexes = (llvm_value_num_zero, index)
	et = getET(left.type)
	ptr_to_item = llvm_gep(array, array_type, indexes, array_type.of, et)
	pnv = llvm_cast("bitcast", ptr_to_item, TypePointer(x.type))
	pnv['is_adr'] = True
	return pnv



def getET2(et):
	while et.is_pointer():
		et = et.to
	return et



def by_value(x):
	return not (x['is_adr'] or x['type'].is_pointer())


# GEP !элемент массива на который указываешь!
def ass2(left, indexes):
	result_type = left['type']
	et = getET2(left['type'])

	if by_value(left):
		return llvm_extractvalue(left, result_type, indexes)

	# когда обращаемся к структуре через указатель
	# первый индекс GEP должен быть 0
	indexes = [llvm_value_num_zero] + indexes
	return llvm_gep(left, left['type'], indexes, result_type, et)


def access(x):
	i = x.field

	# разфменовываем указатель на массив по умолчанию сами
	if x.left.type.is_pointer():
		ll = do_reval(x.left)
		return (ll, (i,))

	if x.left.is_access_record():
		y, i2 = access(x.left)
		return (y, i2 + (i,))

	return do_eval(x.left), (i,)


# значение, с которого access() начинает цепочку полей
def access_root(x):
	while not x.left.type.is_pointer() and x.left.is_access_record():
		x = x.left
	return x.left



# Поле, которое semantic свернул в значение.  Кроме строки: она известна
# только при линковке, числа у нее нет, и литерал выходил
# `inttoptr (i64 None ...)`.  Такое поле читается из записи - запись-
# константа хранится (is_stored_const)
#   const item: Item = {name = "solo"};  item.name
def is_folded_field(x):
	return x.is_immediate() and x.asset != None


def do_eval_access(x):
	#warning("do_eval_access()", x.ti)
	if is_folded_field(x):
		return do_eval_literal(x)

	left, fields = access(x)
	notype = typeInt32
	indexes = []

	# запись, которой принадлежит очередное поле цепочки
	rec_type = access_root(x).type
	if rec_type.is_pointer():
		rec_type = rec_type.to

	for f in fields:
		if is_union(rec_type):
			# у поля union нет индекса в GEP: доходим до самого union
			# и продолжаем уже от его поля (BUG#43)
			if len(indexes) > 0:
				left = ass2(left, indexes)
				indexes = []
			left = union_field_adr(left, rec_type, f)
		else:
			indexes.append(llvm_value_num(notype, f.field_no))
		rec_type = f.type

	if len(indexes) == 0:
		return left
	return ass2(left, indexes)





'trunc .. to'
'zext .. to'
'sext .. to'
'fptrunc .. to'
'fpext .. to'
'fptoui .. to'
'fptosi .. to'
'uitofp .. to'
'sitofp .. to'
'ptrtoint .. to'
'inttoptr .. to'
'bitcast .. to'
'addrspacecast .. to'

# cast type a to type b
def select_cast_operator(a, b):

	if is_machine_type(a) and is_machine_type(b):
		if align_bits_up(a.width) == align_bits_up(b.width):
			return 'bitcast'

	# FixedX здесь идет как целое: это приведение его СЫРОГО хранилища,
	# без снятия масштаба. Именно оно и нужно для WordX (docs/CHEATSHEET.md),
	# а для IntX/FloatX служит лишь кирпичиком - масштаб снимает
	# do_eval_from_fixed, перехватывая их до docast()
	if a.is_integer() or a.is_int() or a.is_nat() or a.is_char() or a.is_word() or a.is_fixed():

		if b.is_integer() or b.is_rational() or b.is_int() or b.is_nat() or b.is_char() or b.is_bool() or b.is_word() or b.is_fixed():
			# Знак расширяет только знаковый источник: WordX/NatX/Char
			# никогда не отрицательны (BUG#84). А в WordX даже знаковый
			# источник расширяется нулями (docs/CHEATSHEET.md), как и в NatX
			# (там величину до приведения дает abs()), так что sext - только
			# когда знаковые обе стороны. Integer без unsigned может быть < 0
			a_signed = a.is_signed() or (a.is_integer() and not a.is_unsigned())
			signed = a_signed and b.is_signed()

			aw = a.width
			bw = b.width

			if aw < bw:
				return 'sext' if signed else 'zext'

			elif aw > bw:
				return 'trunc'

			else:
				return 'bitcast'

		elif b.is_pointer():
			return 'inttoptr'

		elif b.is_float():
			return 'sitofp' if a.is_signed() else 'uitofp'

	elif a.is_pointer():
		if b.is_pointer():
			return 'bitcast'
		elif b.is_int() or b.is_nat() or b.is_word():
			return 'ptrtoint'

	elif a.is_float():
		# Float -> Integer
		if b.is_int() or b.is_nat():
			return 'fptosi' if b.is_signed() else 'fptoui'

		# Float -> Float
		elif b.is_float():
			if a.width < b.width:
				return 'fpext'
			elif a.width > b.width:
				return 'fptrunc'
			else:
				return 'bitcast'

	elif a.is_bool():
		return 'zext'

	print('backend:llvm:cast <%s -> %s>' % (str(a), str(b)))
	return 'cast'




def is_adr_or_ptr(x):
	assert(x['isa'] == 'll_value')
	return x['is_adr'] or x['type'].is_pointer()


def cons_composite_from_composite(to_type, value, ti):
	#info("cons_composite_from_composite", ti)
	v = do_eval(value)

	if is_global_context():
		# не можем приводить глобально (used!)
		return v

	if not v['is_adr'] and str_type(v['type']) != str_type(to_type):
		# значение пришло в регистре (результат вызова и т.п.) под чужим
		# LLVM-именем: адреса у него нет, так что кладем его во временный
		# слот и дальше идем общим путем через адрес (BUG#47)
		v = llvm_alloca_store(v['type'], init_value=v)

	if v['is_adr']:
		# received not value but it address (formally pointer)
		out("\n; -- cons_composite_from_composite_by_adr --")
		casted_ptr = llvm_cast("bitcast", v, TypePointer(to_type))
		casted_ptr['type'] = to_type
		casted_ptr['is_adr'] = True
		llv = llvm_load(casted_ptr)
		out("\n; -- end cons_composite_from_composite_by_adr --")
		return llv

	# значение в регистре и уже под нужным LLVM-именем
	return v



# Записи с одинаковыми полями, но разной раскладкой (@layout) - разные
# LLVM-структуры (не совпадают побайтово), так что bitcast+load
# (cons_composite_from_composite, ниже) читал бы поля не по тем смещениям
# - см. BUG#73 и do_cvalue_cast_layout в backend/c11.py. Перекладываем
# поля по значению: читаем каждое поле источника по имени и складываем
# литерал целевого типа, а его раскладку в регистре посчитает do_eval_record
def cons_record_repack_layout(to_type, value, ti):
	items = []
	for field_to in to_type.fields:
		field_from = TypeRecord.record_field_get(value.type, field_to.id.str)
		assert(field_from != None)
		access = ValueAccessRecord(field_from.type, value, field_from, ti=ti)
		items.append(Initializer(field_to.id, access, ti=ti))

	nv = ValueRecord(to_type, items, ti=ti)
	return do_eval_record(nv)


def eval_cons_record(x):
	value = x.value
	from_type = value.type
	to_type = x.type

	# Now Unit = empty record
	if to_type.is_empty_record():
		do_eval(value)
		return llvm_value_zero(to_type)

	if x.asset != None:
		return do_eval_literal(x)

	if from_type.is_record() and from_type.is_concretic():
		if from_type.layout != to_type.layout:
			return cons_record_repack_layout(to_type, value, x.ti)

	# Cm имеет структурную систему типов, тогда как llvm - номинативную
	# приведение структуры к структуре по значению не поддерживается LLVM
	# поэтому делаем его специально
	return cons_composite_from_composite(to_type, value, x.ti)



def eval_cons_array(x):
	# asset - уже приведенные элементы (value_array_cons), он бывает
	# и у не-immediate литерала
	if x.asset != None:
		if x.type.is_runtime_sized():
			return do_eval_literal(x.value)
		return do_eval_literal(x)

	if is_array_widening(x):
		return eval_array_widening(x)

	return cons_composite_from_composite(x.type, x.value, x.ti)


# `[N]T a` из более короткого `a: [M]T`: bitcast+load всего [N x T] из
# адреса `a` прочитал бы память за его концом, а extractvalue/insertvalue
# на каждый элемент - это 2*M инструкций.  Собираем во временном слоте
# (он в .temps, см. print_temps) и отдаем его адрес, как у переменной
#	memcpy(%.tmp1, %a, M*sizeof(T)) ; хвост - llvm_fill_default
# Записываемое в память (`var b = [N]T a`) идет мимо слота, сразу в
# приемник (llvm_store_widening из llvm_store_value)
def eval_array_widening(x):
	tmp = llvm_alloca(x.type)
	llvm_store_widening(tmp, x, x.type, may_overlap=False)
	return tmp



def eval_cons_or(x):
	return 1/0


# Тип, в котором считаются размеры VLA
def vla_size_type():
	from semantic import typeSysSize
	return typeSysSize


def vla_size(v):
	sizeType = vla_size_type()
	if v['kind'] == 'num':
		return llvm_value_num(sizeType, v['asset'])
	return docast(v, sizeType)


# Объем массива в Size; у VLA - значение, снятое при объявлении типа,
# если оно было (см. freeze_vla_volumes)
def vla_volume(t):
	if t.frozen_volume != None:
		return t.frozen_volume
	return vla_size(do_reval(t.volume))


# В C, а значит и у нас, границы VLA вычисляются один раз, когда
# выполняется объявление типа, переменной или константы, а дальше
# sizeof, lengthof и индексация берут их оттуда: после
# `type A = [n]Int32; n = 0` размер A не меняется. Здесь значение каждой
# еще не зафиксированной границы считается на месте объявления, и дальше
# handleVLA строит размеры из него. Объявление доминирует над всеми
# использованиями в своей области видимости, так что регистр годится.
# Уровни, уже зафиксированные своим `type` (`var a: A`), не трогаем. BUG#110
def freeze_vla_volumes(t):
	while t.is_array() or t.is_pointer():
		if t.is_pointer():
			t = t.to
			continue
		if t.is_vla() and t.frozen_volume == None:
			t.frozen_volume = vla_size(do_reval(t.volume))
		t = t.of


# Рекурсивно вычисляем itemSizeInRootElements & arraySizeInRootElements
# для каждого типа массива (в цепочке [m][n]...)
# Если встречаем в цепи указатель, перешагиваем и идем дальше
# тк надо обработать все типы-массивы в цепочке
# Ex: *[m]*[n]*[p]Int32
#
# Все три величины считаются в Size: объем приходит в типе своего
# выражения (литерал - в узком Integer, граница среза - в типе границ),
# а sizeof и lengthof и так Size (BUG#108)
#
# Размеры пересчитываются при каждом обращении, а не кэшируются в типе:
# регистр, посчитанный при первом использовании внутри `if`, не
# доминирует над использованием после него (BUG#110). Границы при этом
# берутся из frozen_volume, так что пересчет - это только умножения
def handleVLA(t):
	#info("calculate VLA step", t.ti)
	# type size (in VLA chain) in root-items
	runtimeSizeRoots = None
	runtimeSizeBytes = None
	runtimeVolume = None

	sizeType = vla_size_type()

	if t.is_array():
		handleVLA(t.of)
		# Get VLA size
		# размер массива = его объем * объем его элемента
		if t.is_sized_array():
			#out("\n\t; -- HANDLE VLA --")
			volume = vla_volume(t)
			runtimeVolume = volume
			runtimeSizeRoots = llvm_eval_binary('mul', volume, t.of.runtimeSizeRoots)
			#out("\n\t; -- END HANDLE VLA --")
		else:
			# Если это unsized_array
			runtimeSizeRoots = llvm_value_num(sizeType, 1)
			runtimeVolume = llvm_value_num(sizeType, 1)

		runtimeSizeBytes = llvm_eval_binary('mul', runtimeVolume, t.of.runtimeSizeBytes)

	else:
		# Если встретили указатель - перешагиваем и идем дальше
		if t.is_pointer():
			handleVLA(t.to)

		runtimeSizeBytes = llvm_value_num(sizeType, t.get_size())
		runtimeSizeRoots = llvm_value_num(sizeType, 1)
		runtimeVolume = llvm_value_num(sizeType, 1)

	t.runtimeSizeRoots = runtimeSizeRoots
	t.runtimeSizeBytes = runtimeSizeBytes
	t.runtimeVolume = runtimeVolume
	return


def do_eval_cons_pointer_to_array(x):
	value = x.value
	from_type = value.type
	type = x.type

	# Calculate size of VLA value in runtime (!)
	if type.to.is_runtime_sized():
		handleVLA(type.to)

	v = do_reval(value)
	return docast(v, type)


# FixedX хранится как целое, умноженное на 2^fraction, и asset у
# значения с типом FixedX это уже готовое хранилище: масштаб посчитан
# на этапе свертки (см. value/fixed.py), здесь только печатаем число
def do_eval_cons_fixed(x):
	return llvm_value_num(x.type, x.asset)



# Обратная сторона: снимаем масштаб. Рантайм-библиотеки у этого бэкенда
# нет, поэтому то, что в C11 делают __fixedX_to_{int,float}, печатаем
# инструкциями. WordX сюда не попадает - ему нужно сырое хранилище
def do_eval_from_fixed(x):
	from_type = x.value.type
	type = x.type
	v = do_reval(x.value)

	if type.is_float():
		# (!) пивот - Float64, как __fixedX_to_float64 в C11: в узком
		# FloatX не помещается ни масштаб 2^fraction (65536 > 65504, max
		# у binary16), ни само хранилище (1.5 в 16.16 - это 98304), и
		# выходит inf. Деление на точную степень двойки второго
		# округления не добавляет, сужение - отдельным fptrunc
		wide = type
		if type.width < typeFloat64.width:
			wide = typeFloat64
		f = llvm_cast('sitofp', v, wide)
		scale = llvm_value_num(wide, float(1 << from_type.fraction))
		if wide is type:
			return llvm_eval_binary('fdiv', f, scale, x)
		q = llvm_eval_binary('fdiv', f, scale)
		return llvm_cast('fptrunc', q, type)

	# (!) делим в ширине ИСТОЧНИКА: сузить раньше деления - потерять
	# целую часть. sdiv, как и '/' в C, отбрасывает дробь к нулю
	scale = llvm_value_num(from_type, 1 << from_type.fraction)
	if type.is_nat():
		# NatX: abs() от целой части, как у знакового IntY -> NatX.
		# Считаем в ширине источника; после abs() значение неотрицательно
		# (кроме MIN, но и его модуль верен как беззнаковое), и zext
		# при расширении дает то, что нужно
		q = llvm_eval_binary('sdiv', v, scale)
		return docast(llvm_abs(q, from_type), type)

	if type.width == from_type.width:
		return llvm_eval_binary('sdiv', v, scale, x)

	q = llvm_eval_binary('sdiv', v, scale)
	return docast(q, type)



# Модуль знакового v в ширине его типа - abs() из C, без интринсика:
# icmp/sub/select оптимизатор и сам сворачивает в llvm.abs. MIN остается
# MIN, но как беззнаковое это и есть верный модуль (0x80 у Int8 -> 128).
# FloatX - то же на fcmp/fsub (знак нуля потерять не страшно: дальше
# только fptoui)
def llvm_abs(v, type):
	if type.is_float():
		zero = llvm_value_num(type, 0.0)
		neg = llvm_eval_binary('fcmp olt', v, zero, ValueUndefined(typeBool))
		nv = llvm_eval_binary('fsub', zero, v)
		return llvm_select(neg, nv, v, type)
	zero = llvm_value_num(type, 0)
	neg = llvm_eval_binary('icmp slt', v, zero, ValueUndefined(typeBool))
	nv = llvm_eval_binary('sub', zero, v)
	return llvm_select(neg, nv, v, type)



# Округление к ближайшему, половина - от нуля: прибавляем половину
# младшего разряда ДО отбрасывания дроби. Знак половины берем по знаку
# операнда, иначе у отрицательных округление уедет к минус бесконечности
def llvm_bias_half_away(v, type, half):
	zero = llvm_value_num(type, 0.0 if type.is_float() else 0)
	cmp_op = 'fcmp olt' if type.is_float() else 'icmp slt'
	neg = llvm_eval_binary(cmp_op, v, zero, ValueUndefined(typeBool))
	bias = llvm_select(neg,
		llvm_value_num(type, -half),
		llvm_value_num(type, half), type)
	add_op = 'fadd' if type.is_float() else 'add'
	return llvm_eval_binary(add_op, v, bias)



# Перенос двоичной точки между разными @fraction - то, что в C11 делает
# __fixed_rescale
def do_eval_fixed_rescale(v, from_type, type, x):
	if type.fraction == from_type.fraction:
		# точка на месте, остается только ширина
		return docast(v, type)

	if type.fraction > from_type.fraction:
		# точный сдвиг влево, округлять нечего. Ширину меняем ДО
		# него, иначе старшие биты уедут еще до расширения
		iv = v if type.width == from_type.width else docast(v, type)
		k = llvm_value_num(type, 1 << (type.fraction - from_type.fraction))
		return llvm_eval_binary('mul', iv, k, x)

	# (!) сужение считаем в ширине ИСТОЧНИКА: урезать до переноса
	# точки нельзя, целая часть уедет
	d = 1 << (from_type.fraction - type.fraction)
	biased = llvm_bias_half_away(v, from_type, d // 2)
	q = llvm_eval_binary('sdiv', biased, llvm_value_num(from_type, d))

	if type.width == from_type.width:
		return q
	return docast(q, type)



# Зеркало do_eval_from_fixed: накладываем масштаб. То, что в C11 делают
# __fixedX_from_* и __fixed_rescale, здесь печатается инструкциями.
# WordX сюда не попадает - он отдает сырое хранилище как есть
def do_eval_to_fixed(x):
	from_type = x.value.type
	type = x.type
	v = do_reval(x.value)

	if from_type.is_fixed():
		return do_eval_fixed_rescale(v, from_type, type, x)

	if from_type.is_float():
		# масштабируем во float и отбрасываем дробь к нулю - ровно то,
		# что делает макрос FIXED*() в C11.
		# (!) считаем в Float64, как __fixedX_from_float64 в C11: масштаб
		# 2^fraction в узкий FloatX может не влезть (65536 > 65504, max
		# у binary16 - получится inf), а +0.5 у больших значений в нем
		# теряется
		wide = from_type
		if from_type.width < typeFloat64.width:
			wide = typeFloat64
			v = llvm_cast('fpext', v, wide)
		scale = llvm_value_num(wide, float(1 << type.fraction))
		f = llvm_eval_binary('fmul', v, scale)
		f = llvm_bias_half_away(f, wide, 0.5)
		return llvm_cast('fptosi', f, type)

	# целое: дробной части нет, масштаб - точное умножение.
	# Ширину опять же меняем первой
	iv = v if type.width == from_type.width else docast(v, type)
	scale = llvm_value_num(type, 1 << type.fraction)
	return llvm_eval_binary('mul', iv, scale, x)



# FloatY <-> WordX: биты, а не число (docs/lang/value/cons.md). bitcast
# ходит только между равными ширинами, поэтому ширину меняем на стороне
# WordX - обычным WordY -> WordX (zext или trunc)
def do_eval_float_bits(x):
	if x.is_immediate():
		return do_eval_literal(x)

	v = do_reval(x.value)
	if x.type.is_word():
		bits = llvm_cast('bitcast', v, type_word_create(x.value.type.width))
		if bits['type'].width == x.type.width:
			return bits
		return docast(bits, x.type)

	if v['type'].width != x.type.width:
		v = docast(v, type_word_create(x.type.width))
	return llvm_cast('bitcast', v, x.type)



def do_eval_cons(x):
	#info("do_eval_cons", x.ti)
	value = x.value
	from_type = value.type
	type = x.type

	if (from_type.is_float() and type.is_word()) or (from_type.is_word() and type.is_float()):
		return do_eval_float_bits(x)

	# (!) WARNING (!)
	# - in C  int32(-1) -> uint64 => 0xffffffffffffffff
	# - in Cm int32(-1) -> uint64 => 0x00000000ffffffff
	# required: (uint64_t)((uint32)int32_value)
	if type.is_word():
		if from_type.is_int() or from_type.is_integer():
			# свернутая константа остается константой: zext в регистр
			# нельзя вставить в константное выражение (*T WordX 0x23)
			if x.is_immediate() and x.asset != None:
				return do_eval_literal(x)
			v = do_reval(value)
			return docast(v, type)

	# IntY -> NatX - это abs(), а не биты (docs/CHEATSHEET.md), как
	# (uint32_t)abs(i) в C11. Модуль - в ширине ИСТОЧНИКА, а уж потом
	# zext/trunc/bitcast из select_cast_operator
	if type.is_nat() and from_type.is_int():
		if x.is_immediate() and x.asset != None:
			return do_eval_literal(x)
		v = do_reval(value)
		return docast(llvm_abs(v, from_type), type)

	# FloatY -> NatX - тоже модуль (дробь к нулю), но берем его ДО
	# fptoui, во float: fptosi в ширине источника переполнился бы на
	# верхней половине NatX
	#   Nat32 (Float32 3e9):  fptosi float -> i32  =  poison
	if type.is_nat() and from_type.is_float():
		if x.is_immediate() and x.asset != None:
			return do_eval_literal(x)
		v = do_reval(value)
		return docast(llvm_abs(v, from_type), type)

	# (!) до общей ветки scalar: у FixedX приведение несет в себе масштаб,
	# отдавать вместо него исходное значение нельзя - ни в ту сторону,
	# ни в обратную (под узлом лежит сырое хранилище, а не значение)
	if type.is_fixed():
		if x.is_immediate():
			return do_eval_cons_fixed(x)

		# (!) WordX не здесь: он отдает сырое хранилище как есть
		if from_type.is_float() or from_type.is_int() \
				or from_type.is_nat() or from_type.is_fixed():
			return do_eval_to_fixed(x)

	if from_type.is_fixed():
		if x.is_immediate():
			return do_eval_literal(x)

		if type.is_float() or type.is_int() or type.is_nat():
			return do_eval_from_fixed(x)

	if type.is_scalar():
		if from_type.is_integer() or from_type.is_rational():
			if type.width == from_type.width:
				# свернутое значение - литералом: под cons может лежать не
				# литерал, а выражение, и его вычисление - это регистр
				#   var g: Int32 = -2147483648  // Integer 32 бит: sub i32 0, ...
				if x.is_immediate() and x.asset != None and from_type.is_integer():
					return do_eval_literal(x)
				return do_reval(value)


	# skipping cast to THE SAME type
	if id(value.type) == id(type):
		return do_reval(value)

	if from_type.is_va_list():
		# приведение объекта типа va_list в CM особенное
		# оно дает доступ к следующему элементу списка
		rv = do_eval(value)
		return llvm_va_arg(rv, type)

	if type.is_pointer():
		if from_type.is_pointer():
			# skipping cast pointer to pointer of the same type
			if id(type.to) == id(from_type.to):
				return do_reval(value)

			if type.to.is_sized_array():
				if from_type.to.is_array():
					return do_eval_cons_pointer_to_array(x)


		elif from_type.is_string():
			# *Str8 "A"
			if type.to.is_array_of_char():
				string_of = type.to.of
				char_pow = string_of.width
				iszstr = True #x.hasAttribute3('zarray')
				return llvm_value_str(x.strid, x.strdata, x.type, isz=iszstr)

	elif type.is_array():
		return eval_cons_array(x)

	elif type.is_record():
		return eval_cons_record(x)

	elif type.is_char():
		if value.type.is_string():
			return do_eval_literal(x)

	elif type.is_unit():
		# Now Unit = empty record, see eval_cons_record;
		# this branch is never reached.
		do_eval(value)
		return llvm_value_zero(type)

	elif type.is_variant():
		return eval_cons_or(x)
	# anyNonZeroValue to Bool  ==  true  (!)
	# (the same as in C)
#	elif type.is_bool():
#		v = do_reval(value)
#		zero = llvm_value_num(v.type, 0)
#		return llvm_eval_binary('icmp ne', v, zero, x)


	if value.is_immediate():
		# (!) не 'if x.asset:' - свернутый ноль (0, -0.0) в Python ложен
		if x.asset != None:
			# В случае Nat32 &x у нас занчение immediate
			# но нет asset тк это поздний imm
			if not type.is_pointer():
				if type.is_float() and x.asset == 0 and value.is_negated_zero():
					return llvm_value_num(type, -0.0)
				return do_eval_literal(x)

	v = do_reval(value)


	if is_global_context():
		return v

	# Приводим immediate значение прямо по месту
	if value.is_immediate():
		return llvm_value_inline_cast(type, v)

	return docast(v, type)



def docast(v, to_type):
	if is_global_context():
		return llvm_value_inline_cast(to_type, v)

	from_type = v['type']

	# если это приведение по сути к одному и тому же типу, LLVM такого не терпит
	# поэтому просто печатаем значение; Так же тут могут быть Integer c width например 29
	# поэтому align_bits_up() обязателен!
#	if is_machine_type(from_type) and is_machine_type(to_type):
#		if align_bits_up(from_type.width) == align_bits_up(to_type.width):
#			return v

	opcode = select_cast_operator(from_type, to_type)
	return llvm_cast(opcode, v, to_type)



bin_ops = [
	HLIR_VALUE_OP_LOGIC_OR, HLIR_VALUE_OP_LOGIC_AND,
	HLIR_VALUE_OP_BITWISE_OR, HLIR_VALUE_OP_BITWISE_XOR, HLIR_VALUE_OP_BITWISE_AND,
	HLIR_VALUE_OP_SHL, HLIR_VALUE_OP_SHR,
	HLIR_VALUE_OP_EQ, HLIR_VALUE_OP_NE, HLIR_VALUE_OP_LT, HLIR_VALUE_OP_GT, HLIR_VALUE_OP_LE, HLIR_VALUE_OP_GE,
	HLIR_VALUE_OP_ADD, HLIR_VALUE_OP_SUB, HLIR_VALUE_OP_MUL, HLIR_VALUE_OP_DIV, HLIR_VALUE_OP_REM,
]


def do_eval_string(x):
	info("do_eval_string??", x.ti)
	1/0



def do_eval_array(v):
	if is_global_context():
		return do_eval_array_global(v)
	return do_eval_array_local(v)



def do_eval_array_global(v):
	#print("LWD<LAW<DLA<WLD<AWL<DLAW<DLWD")
	# сперва вычисляем все элементы массива в регистры
	# (кроме констант, они едут до последнего)
	items = []
	if not v.is_zero():
		for item in v.asset:
			iv = do_reval(item)
			items.append(iv)

	return llvm_value_array(items, v.type)



def do_eval_array_local(v):
	# если мы локальны то создадим иммутабельную структуру
	# с массивом (insertvalue):
	# %5 = insertvalue %Type24 zeroinitializer, %Int32 1, 0
	xv = llvm_value_array([], v.type)

	# набиваем массив
	items = []
	i = 0
	while i < len(v.asset):
		item = v.asset[i]
		# нет смысла засовывать в 'массив по значению' нулевые элементы
		# тк он порождается из zeroinitializer и zero filled by default
		if not item.is_zero():
			lliv = do_reval_as(item, v.type.of)
			xv = insertvalue(xv, lliv, i)
		i = i + 1

	return xv



# вычисляем значение-запись по месту
# просто высичлим все его элементы и завернем все в 'll_value'/'record'
def do_eval_record(v):
	# сперва вычисляем все иницифлизаторы поелей структуры в регистры
	# (кроме констант, ведь они едут до последнего)
	rec_type = v.type

	if is_union(rec_type):
		return do_eval_union(v)

	if is_global_context():
		items = []
		for initializer in v.asset:
			if not initializer.value.is_undefined():
				iv = do_reval(initializer.value)
				items.append({'id': initializer.id, 'value': iv})
		return llvm_value_record(items, rec_type)

	# local context

	xv = llvm_value_record([], rec_type)

	# набиваем структуру
	for initializer in v.asset:
		# нет смысла засовывать в структуру по значению нулевые элементы
		# тк она порождается из zeroinitializer и по умолчанию заполнена нулями
		if not (initializer.value.is_zero() or initializer.value.is_undefined()):
			field = TypeRecord.record_field_get(rec_type, initializer.id.str)
			iv = do_reval_as(initializer.value, field.type)
			xv = insertvalue(xv, iv, field.field_no)

	return xv



# Литерал union задает ровно одно поле - то, что названо в самом литерале.
# Значения по умолчанию остальных полей в него не попадают: они легли бы
# в ту же память поверх названного (см. c11 do_cvalue_cons_record_literal_from_cons_asset)
def union_initializer(v):
	named = v.asset
	if v.is_cons() and v.value.is_record():
		named = v.value.asset
	for initializer in named:
		if not initializer.value.is_undefined():
			for own in v.asset:
				if own.id.str == initializer.id.str:
					return own
			return initializer
	return None


def do_eval_union(v):
	rec_type = v.type
	initializer = union_initializer(v)
	if initializer == None:
		return llvm_value_zero(rec_type)

	field = TypeRecord.record_field_get(rec_type, initializer.id.str)
	rep = union_rep_field(rec_type)

	if is_global_context():
		if field is not rep:
			error("LLVM backend: a global union initialised through a field "
				"other than its most aligned one is not supported yet",
				v.ti)
		iv = do_reval(initializer.value)
		rv = llvm_value_record([{'id': initializer.id, 'value': iv}], rec_type)
		rv['pad'] = union_pad(rec_type)
		return rv

	iv = do_reval(initializer.value)
	if field is rep:
		return insertvalue(llvm_value_zero(rec_type), iv, 0)

	# поле не совпадает с тем, что стоит в типе: пишем его через память
	slot = llvm_alloca_store(rec_type, init_value=llvm_value_zero(rec_type))
	llvm_store(union_field_adr(slot, rec_type, field), iv)
	return llvm_load(slot)



def do_eval_func(x):
	return llvm_value_id(get_id_str(x), x.type)


def do_eval_var(x):
	id_str = get_id_str(x)

	if x.storage_class in (HLIR_VALUE_STORAGE_CLASS_LOCAL, HLIR_VALUE_STORAGE_CLASS_PARAM):
		y = locals_get(id_str)
	else:
		y = llvm_value_id(id_str, x.type)

	y['is_adr'] = True
	return y



def do_eval_const(x):
	if x.storage_class in (HLIR_VALUE_STORAGE_CLASS_LOCAL, HLIR_VALUE_STORAGE_CLASS_PARAM):
		localname = get_id_str(x)
		y = locals_get(localname)
		return y

	# Хранимая константа (массив, запись) в функции берется по адресу, как
	# глобальная переменная; то, что известно при компиляции (`tbl[2]`,
	# `box.x`), semantic уже свернул.  В инициализаторе глобала нужно само
	# значение
	if not is_global_context() and is_stored_const(x):
		rv = llvm_value_id(get_id_str(x), x.type)
		rv['is_adr'] = True
		return rv

	return do_eval(x.init_value)


def do_eval_bool(x):
	return llvm_value_num(x.type, 1 if x.asset else 0)


def do_eval_literal(x):
	xt = x.type
	if xt.is_integer(): return llvm_value_num(xt, x.asset)
	elif xt.is_rational(): return llvm_value_num(xt, x.asset)  #TODO: FIXIT!
	elif xt.is_int() or xt.is_nat(): return llvm_value_num(xt, x.asset)
	elif xt.is_float(): return llvm_value_num(xt, x.asset)
	elif xt.is_fixed(): return llvm_value_num(xt, x.asset)
	elif xt.is_record(): return do_eval_record(x)
	elif xt.is_array(): return do_eval_array(x)
	elif xt.is_bool(): return do_eval_bool(x)
	elif xt.is_free_pointer(): return llvm_value_num(xt, x.asset)
	elif xt.is_pointer(): return do_eval_pointer(x)
	elif xt.is_char(): return llvm_value_num(xt, x.asset)
	elif xt.is_word(): return llvm_value_num(xt, x.asset)
	elif xt.is_string(): return do_eval_string(x)
	#elif xt.is_enum(): return llvm_value_num(xt, x.asset)
	else:
		error("do_eval_literal: unknown literal", x.ti)
		Value.print(x)
		exit(1)


def do_eval_pointer(x):
	return llvm_value_num(x.type, x.asset)


def do_eval_va_start(x):
	va_list = do_eval(x.va_list)
	return llvm_va_start(va_list)


def do_eval_va_arg(x):
	va_list = do_eval(x.va_list)
	return llvm_va_arg(va_list, x.type)


def do_eval_va_end(x):
	va_list = do_eval(x.va_list)
	return llvm_va_end(va_list)


def do_eval_va_copy(x):
	dst = do_eval(x.dst)
	src = do_eval(x.src)
	return llvm_va_copy(dst, src)


def do_eval_not2(v, xor_msk):
	#%10 = xor i32 %9, -1
	# or
	#%10 = xor i32 %9, 1
	ve = do_reval(v.value)
	minus_one = llvm_value_num(v.type, xor_msk)
	return llvm_eval_binary('xor', ve, minus_one, v)


def do_eval_not(x):
	if x.value.type.is_bool():
		return do_eval_not2(x, xor_msk=1)
	# is word
	return do_eval_not2(x, xor_msk=-1)


def do_eval_neg(v):
	#%10 = sub i32 0, %9
	ve = do_reval(v.value)

	# FloatX: fneg, а не fsub 0.0, x - вычитание из +0.0 теряет знак
	# нуля (0.0 - 0.0 = +0.0), а -(+0.0) обязан быть -0.0
	if v.type.is_float():
		rv = ll_reg_operation('fneg', v.type)
		print_type(ve['type'])
		out(" ")
		llvm_print_value(ve)
		return rv

	zero = llvm_value_num(v.type, 0)
	return llvm_eval_binary('sub', zero, ve, v)


def do_eval_pos(v):
	return do_reval(v.value)


def _eval_sizeof_type(t):
	if t.is_runtime_sized():
		handleVLA(t)

		return t.runtimeSizeBytes
		# size = VLA_volume * sizeof(VLA_rootType)
		rs = t.get_array_root().get_size()
		rootSize = llvm_value_num(typeInt32, rs)
		size = llvm_eval_binary('mul', t.runtimeSizeRoots, rootSize)
		return size

	return llvm_value_num(typeInt32, t.get_size())


def do_eval_sizeof_value(x):
	return _eval_sizeof_type(x.ofvalue.type)

def do_eval_sizeof_type(x):
	return _eval_sizeof_type(x.oftype)




# Значения, уже вычисленные на месте: у `left op= right` адрес lvalue
# берется один раз (print_stmt_assign_op), и узел lvalue внутри
# `left op right` отдает этот адрес, а не вычисляется заново. Ключ - id()
# узла HLIR
eval_override = {}



# Место (lvalue) volatile, если volatile его собственный тип или тип
# агрегата, в котором оно лежит (как в C: поле volatile-структуры само
# volatile). Через указатель смотрим только на тип ДАННЫХ: @volatile *T -
# volatile сам указатель, а не то, на что он указывает
def is_volatile_place(x):
	if x.type.hasAttribute('volatile'):
		return True

	if x.is_access_record() or x.is_index():
		container = x.left
		if container.type.is_pointer():
			return container.type.to.hasAttribute('volatile')
		return is_volatile_place(container)

	return False


def do_eval(x):
	assert(isinstance(x, Value))

	if id(x) in eval_override:
		return eval_override[id(x)]

	y = None
	if x.is_undefined(): y = llvm_value_undef(x)
	elif x.is_literal(): y = do_eval_literal(x)
	elif x.is_array(): y = do_eval_array(x)
	elif x.is_record(): y = do_eval_record(x)
	elif x.is_bin(): y = do_eval_bin(x)
	elif x.is_shl(): y = do_eval_shl(x)
	elif x.is_shr(): y = do_eval_shr(x)
	elif x.is_cons(): y = do_eval_cons(x)
	elif x.is_ref(): y = do_eval_ref(x)
	elif x.is_deref(): y = do_eval_deref(x)
	elif x.is_const(): y = do_eval_const(x)
	elif x.is_func(): y = do_eval_func(x)
	elif x.is_var(): y = do_eval_var(x)
	elif x.is_call(): y = do_eval_call(x)
	elif x.is_index(): y = do_eval_index(x)
	elif x.is_access_module(): y = do_eval(x.value)
	elif x.is_access_record():
		# поле константной записи semantic уже свернул (acc): берем литерал
		# поля, а не адресуем поле у литерала всей записи
		if is_folded_field(x) and not x.left.type.is_pointer():
			y = do_eval_literal(x)
		else:
			y = do_eval_access(x)
	elif x.is_slice(): y = do_eval_slice(x)
	elif x.is_subexpr(): y = do_eval(x.value)
	elif x.is_not(): y = do_eval_not(x)
	elif x.is_neg(): y = do_eval_neg(x)
	elif x.is_pos(): y = do_eval_pos(x)
	elif x.is_new(): y = do_eval_new(x)
	elif x.is_sizeof_value(): y = do_eval_sizeof_value(x)
	elif x.is_sizeof_type(): y = do_eval_sizeof_type(x)
	elif x.is_lengthof_value(): y = do_eval_lengthof_value(x)
	elif x.is_lengthof_type(): y = do_eval_lengthof_type(x)
	elif x.is_alignof_type(): y = do_eval_literal(x)
	elif x.is_alignof_value(): y = do_eval_literal(x)
	elif x.is_offsetof(): y = do_eval_literal(x)
	elif x.is_va_start(): y = do_eval_va_start(x)
	elif x.is_va_arg(): y = do_eval_va_arg(x)
	elif x.is_va_end(): y = do_eval_va_end(x)
	elif x.is_va_copy(): y = do_eval_va_copy(x)
	else:
		out("<??>")

	if y == None:
		error("llvm do_eval cannot eval (%s) value" % 'k', x.ti)
		print(x)
		Value.print(x)
		Type.print(x.type)
		1 / 0
		return llvm_value_zero(x.type)

	y['proto'] = x
	y['type'] = x.type
	y['ti'] = x.ti
	if y['is_adr'] and (x.is_access_record() or x.is_index()):
		y['volatile'] = is_volatile_place(x)

	return y



def do_eval_lengthof_type(x):
	t = x.oftype
	if t.is_vla():
		handleVLA(t)
		return t.runtimeVolume

	return llvm_value_num(typeInt32, t.volume.asset)


def do_eval_lengthof_value(x):
	t = x.value.type
	if t.is_vla():
		handleVLA(t)
		return t.runtimeVolume

	return llvm_value_num(typeInt32, t.volume.asset)




#
#
#

# Срез с границами времени исполнения в LLVM - `[0 x T]`, и load такого
# значения не читает ничего.  В приемник фиксированного размера его читаем
# типом приемника - C-бэкенд так же копирует sizeof приемника:
#   %q = bitcast [0 x i32]* %p to [3 x i32]* ; load [3 x i32], [3 x i32]* %q
# Приемник переменного размера копирует is_vla_copy
def do_reval_as(value, t):
	if t.is_runtime_sized() or not value.type.is_runtime_sized():
		return do_reval(value)
	p = do_eval(value)
	q = llvm_cast('bitcast', p, TypePointer(t))
	q['type'] = t
	q['is_adr'] = True
	return llvm_load(q)


# Агрегат с размером, известным при компиляции: массив без VLA или
# запись (кроме пустой - копировать нечего)
def is_memory_copy_type(t):
	if t.is_sized_array():
		return not t.contains_vla()
	return t.is_record() and t.is_concretic() and not t.is_empty_record()


# Массив или запись, лежащие в памяти (переменная, временный слот),
# копируем по адресу, а не через регистр: на -O0 агрегат в регистре
# разворачивается в машинном коде поэлементно
#	%1 = load [4096 x i32], %a ; store %1, %b   ->   memcpy(%b, %a, 16384)
# may_overlap - приемник мог уже существовать и совпасть с источником
# (`a = a`, поля union), тогда memmove
def llvm_store_value(dst, value, t, may_overlap=False):
	if is_aggregate_literal_store(dst, value, t):
		llvm_store_literal(dst, value, t, may_overlap)
		return

	# без временного слота, сразу в приемник
	if is_array_widening(value) and not llvm_is_volatile(dst) and value.type.get_size() == t.get_size():
		llvm_store_widening(dst, value, t, may_overlap)
		return

	vt = value.type
	if not (is_memory_copy_type(t) and is_memory_copy_type(vt) and vt.get_size() == t.get_size()):
		llvm_store(dst, do_reval_as(value, t))
		return

	src = do_eval(value)
	if not src['is_adr']:
		llvm_store(dst, src)
		return

	volatile = llvm_is_volatile(src) or llvm_is_volatile(dst)
	size = llvm_value_num(typeNat32, t.get_size())
	if may_overlap:
		llvm_memmove(dst, src, size, volatile=volatile)
	else:
		llvm_memcpy(dst, src, size, volatile=volatile)


# Литерал массива или записи собирается в регистре из zeroinitializer
# (do_eval_array_local, do_eval_record), и на -O0 store такого агрегата
# разворачивается в запись каждого элемента, нулевого тоже:
#	var b: [4096]Int32 = [k]   ->   4096 x `str` в машинном коде
# Литерал, который пишется в память, кладем туда сами, по элементам, а
# пропущенные нули накрывает один memset
#	memset(%b, 0, 16384) ; store %k, gep %b, 0, 0
def is_aggregate_literal_store(dst, value, t):
	if not is_aggregate_literal(value) or llvm_is_volatile(dst):
		return False
	return value.type.get_size() == t.get_size()


# Литерал массива или записи (сам по себе или приведенный: у cons
# приведенные элементы лежат в asset), который do_eval собрал бы
# поэлементно
def is_aggregate_literal(x):
	t = x.type
	if not is_memory_copy_type(t) or is_union(t) or t.is_generic():
		return False
	if not isinstance(x.asset, list):
		return False
	return x.is_cons() or x.is_literal() or x.is_array() or x.is_record()


# Элементы вычисляются до memset: приемник может быть и источником
#	a = [a[1], a[0]]
# Если литерал задает все элементы, обнулять нечего: padding записи
# остается неопределенным, как и у store значения (побайтово такие
# записи не сравниваются, см. is_compared_bytewise)
def llvm_store_literal(dst, x, t, may_overlap):
	stores = []
	complete = collect_literal_stores(x, t, [], stores, may_overlap)
	if not complete:
		llvm_memzero(dst, llvm_value_num(typeNat32, t.get_size()))
	for path, item_type, v in stores:
		p = llvm_literal_item_ptr(dst, t, path)
		if isinstance(v, tuple):
			# хвост значений по умолчанию (см. collect_literal_stores)
			count, ti = v
			llvm_fill_default(p, item_type, count, ti)
		elif v['is_adr']:
			size = llvm_value_num(typeNat32, item_type.get_size())
			llvm_memcpy(p, v, size, volatile=llvm_is_volatile(v))
		else:
			llvm_store(p, v)


# path - цепочка (индекс, тип) от приемника до элемента.  Возвращает,
# задал ли литерал все элементы (иначе приемник надо обнулить):
#	[4]Int32 [k]  -  хвост не задан;   {x = k, y = 0}  -  y пропущен
def collect_literal_stores(x, t, path, stores, may_overlap):
	items = []
	if t.is_array():
		complete = len(x.asset) == t.volume.asset
		# хвост ненулевых значений по умолчанию - одним заполнением
		# (llvm_fill_default); нулевые и так накроет memset
		tail = default_tail_start(x.asset, t.of)
		count = len(x.asset) - tail
		if count < 2 or x.asset[tail].is_zero():
			tail = len(x.asset)
		else:
			stores.append((path + [(tail, t.of)], t.of, (count, x.asset[tail].ti)))
		i = 0
		for item in x.asset[:tail]:
			items.append((i, t.of, item))
			i = i + 1
	else:
		given = 0
		for initializer in x.asset:
			if initializer.value.is_undefined():
				continue
			field = TypeRecord.record_field_get(t, initializer.id.str)
			items.append((field.field_no, field.type, initializer.value))
			given = given + 1
		complete = given == len(t.fields)

	for index, item_type, item in items:
		if item.is_zero():
			complete = False
			continue
		item_path = path + [(index, item_type)]
		if is_aggregate_literal(item) and Type.eq(item.type, item_type):
			if not collect_literal_stores(item, item_type, item_path, stores, may_overlap):
				complete = False
			continue
		stores.append((item_path, item_type, eval_literal_item(item, item_type, may_overlap)))

	return complete


# Адрес элемента литерала по его path (см. collect_literal_stores)
def llvm_literal_item_ptr(dst, t, path):
	p = dst
	pt = t
	for index, next_type in path:
		p = llvm_gep(p, pt, [llvm_value_num_zero, llvm_value_num(typeInt32, index)], next_type, pt)
		pt = next_type
	return p


# Значение элемента по умолчанию - тот же литерал, что фронтенд строит для
# `T {}` / `T []` (create_default_value): cons от пустого литерала.  Так же
# выглядит и написанный руками `{}`, и значит он то же самое
def is_default_literal(x, t):
	if not (x.is_cons() and Type.eq(x.type, t)):
		return False
	v = x.value
	return (v.is_record() or v.is_array()) and v.asset == []


# Хвост массива из значений по умолчанию: фронтенд дописывает их к
# литералу до полной длины (value_array_cons), по одному на элемент
#	[4096]Cell [{m = k}]  ->  [{n = 7, m = k}, Cell {}, Cell {}, ...]
# Возвращает, с какого элемента он начинается
def default_tail_start(items, et):
	i = len(items)
	while i > 0 and is_default_literal(items[i - 1], et):
		i = i - 1
	return i


# count элементов типа et с адреса p - значением et по умолчанию.  Ненулевое
# собираем один раз в p[0] и размножаем его (llvm_memfill)
def llvm_fill_default(p, et, count, ti):
	es = et.get_size()
	default = create_default_value(et, ti)
	if default.is_zero():
		llvm_memzero(p, llvm_value_num(typeNat32, count * es))
		return
	llvm_store_value(p, default, et)
	if count > 1:
		llvm_memfill(p, es, count)


# Элемент в p[0] размножается на count элементов по size байт: удвоением,
# за log2(count) memcpy - каждый копирует уже заполненную голову за нее
#	[a] -> [a a] -> [a a a a] -> [a a a a a a a a] ...
# Хелпер один на модуль, печатается после него (print_memfill_helper)
memfill_used = False

def llvm_memfill(p, size, count):
	global memfill_used
	memfill_used = True
	p2 = llvm_cast('bitcast', p, typeFreePointer)
	lo("call void @__memfill(")
	llvm_print_type_value(p2)
	out(", i32 %d, i32 %d)" % (size, count))


memfill_impl = """
define internal void @__memfill(i8* %dst, i32 %size, i32 %count) {
entry:
	%total = mul i32 %size, %count
	%start = icmp ult i32 %size, %total
	br i1 %start, label %loop, label %done
loop:
	%filled = phi i32 [%size, %entry], [%next, %loop]
	%rest = sub i32 %total, %filled
	%less = icmp ult i32 %filled, %rest
	%n = select i1 %less, i32 %filled, i32 %rest
	%to = getelementptr i8, i8* %dst, i32 %filled
	call void @llvm.memcpy.p0.p0.i32(i8* %to, i8* %dst, i32 %n, i1 0)
	%next = add i32 %filled, %n
	%more = icmp ult i32 %next, %total
	br i1 %more, label %loop, label %done
done:
	ret void
}
"""

def print_memfill_helper():
	if memfill_used:
		out(memfill_impl)


# `[N]T a` прямо в приемник: голова - копия `a`, хвост - значения по
# умолчанию.  Голову копируем первой: `a` может лежать в самом приемнике
# (`a = [8]Int32 a[2:6]`), и хвост ее тогда уже не испортит
def llvm_store_widening(dst, x, t, may_overlap):
	from_type = x.value.type
	src = do_eval(x.value)
	if not src['is_adr']:
		# значение без адреса (результат вызова и т.п.)
		src = llvm_alloca_store(from_type, init_value=src)

	size = llvm_value_num(typeNat32, from_type.get_size())
	volatile = llvm_is_volatile(src)
	if may_overlap:
		llvm_memmove(dst, src, size, volatile=volatile)
	else:
		llvm_memcpy(dst, src, size, volatile=volatile)

	m = from_type.volume.asset
	n = t.volume.asset
	if n > m:
		p = llvm_gep(dst, t, [llvm_value_num_zero, llvm_value_num(typeInt32, m)], t.of, t)
		llvm_fill_default(p, t.of, n - m, x.ti)


# Агрегат с адресом копируем memcpy уже после memset, но только если он
# не может лежать в самом приемнике; иначе читаем его в регистр заранее
def eval_literal_item(item, t, may_overlap):
	if not may_overlap and is_memory_copy_type(t) and Type.eq(item.type, t):
		return do_eval(item)
	return do_reval_as(item, t)


def print_stmt_assign(x):
	l = do_eval(x.left)
	if is_vla_copy(x.left.type, x.right):
		llvm_copy_vla(l, x.left.type, x.right, may_overlap=True)
		return
	if vla_literal_type(x.left.type, x.right) != None:
		llvm_copy_vla_literal(l, x.left.type, x.right)
		return
	llvm_store_value(l, x.right, x.left.type, may_overlap=True)


# VLA и срез с границами времени исполнения копируются memcpy по адресу
# источника: в регистре их значение - `[0 x T]` (размер LLVM неизвестен),
# и load/store такого значения не копирует ничего. Литерал (`= []`) идет
# своим путем (vla_literal_type)
def is_vla_copy(to, value):
	if not (to.is_runtime_sized() and value.type.is_runtime_sized()):
		return False
	# у `let`, заданной литералом, asset тоже есть, но живет она в памяти
	return value.asset == None or value.is_const()


# Копируется размер приемника, как и в C-бэкенде (QUESTION#7).
# may_overlap - см. llvm_store_value: `a[i:i+n] = a[j:j+n]`
def llvm_copy_vla(dst, t, value, may_overlap=False):
	src = do_eval(value)
	handleVLA(t)
	size = trim(t.runtimeSizeBytes, 32)
	if may_overlap:
		llvm_memmove(dst, src, size)
	else:
		llvm_memcpy(dst, src, size)


# Литерал в VLA (см. vla_literal_type) собираем своей длины во временном
# слоте (он в .temps, так что цикл не растит стек), приемник обнуляем и
# копируем в него литерал построчно
def llvm_copy_vla_literal(dst, t, value):
	lt = vla_literal_type(t, value)
	tmp = llvm_alloca(lt)
	llvm_store(tmp, do_reval(vla_literal_as(value, t, lt)))

	handleVLA(t)
	llvm_memzero(dst, trim(t.runtimeSizeBytes, 32))
	llvm_copy_vla_literal_rows(dst, tmp, t, lt, None)


# Элементы value_array_cons уже привел к типу элемента; do_eval ставит
# результату тип значения, так что тип своей длины - у копии, и у копий
# строк на уровнях с длиной времени исполнения
def vla_literal_as(v, t, lt):
	nv = copy.copy(v)
	nv.type = lt
	if t.of.is_runtime_sized():
		nv.asset = [vla_literal_as(item, t.of, lt.of) for item in v.asset]
	return nv


# Строка литерала за концом VLA копирует 0 байт: guard - условие `i < n`
# по всем VLA-уровням над ней.  Адрес такой строки за концом приемника,
# но memcpy нулевой длины его не трогает
def llvm_copy_vla_literal_rows(dst, src, t, lt, guard):
	if not t.of.is_runtime_sized():
		n = trim(vla_volume(t), 32)
		length = llvm_value_num(typeNat32, lt.volume.asset)
		less = llvm_eval_binary('icmp ult', n, length, ValueUndefined(typeBool))
		count = llvm_select(less, n, length, typeNat32)
		if guard != None:
			count = llvm_select(guard, count, llvm_value_num(typeNat32, 0), typeNat32)
		size = llvm_eval_binary('mul', count, llvm_value_num(typeNat32, t.of.get_size()))
		llvm_memcpy(dst, src, size)
		return

	rows = lt.volume.asset
	if not t.is_vla():
		rows = min(rows, t.volume.asset)

	size_type = vla_size_type()
	i = 0
	while i < rows:
		row_guard = guard
		if t.is_vla():
			row_guard = llvm_eval_binary('icmp ult', llvm_value_num(size_type, i), vla_volume(t), ValueUndefined(typeBool))
			if guard != None:
				row_guard = llvm_eval_binary('and', guard, row_guard)
		handleVLA(t.of)
		dst_offset = llvm_eval_binary('mul', llvm_value_num(size_type, i), t.of.runtimeSizeBytes)
		src_offset = llvm_value_num(size_type, i * lt.of.get_size())
		row_dst = llvm_ptr_offset(dst, dst_offset)
		row_src = llvm_ptr_offset(src, src_offset)
		llvm_copy_vla_literal_rows(row_dst, row_src, t.of, lt.of, row_guard)
		i += 1


def llvm_ptr_offset(ptr, offset):
	p = llvm_cast("ptrtoint", ptr, offset['type'])
	p = llvm_eval_binary('add', p, offset)
	return llvm_cast("inttoptr", p, typeFreePointer)


def print_stmt_if(x):
	global fctx
	if_id = fctx['if_no']
	fctx['if_no'] = fctx['if_no'] + 1
	out("\n; if_%d" % if_id)
	cv = do_reval(x.cond)

	then_label = 'then_%d' % if_id
	else_label = 'else_%d' % if_id
	endif_label = 'endif_%d' % if_id

	if x.els == None:
		else_label = endif_label

	llvm_br(cv, then_label, else_label)

	# then block
	llvm_label(then_label)
	print_stmt(x.then)
	llvm_jump(endif_label)

	# else block
	if x.els != None:
		llvm_label(else_label)
		print_stmt(x.els)
		llvm_jump(endif_label)

	# endif label
	llvm_label(endif_label)


def print_stmt_while(x):
	global fctx
	old_while_id = fctx['cur_while_id']
	fctx['while_no'] = fctx['while_no'] + 1
	cur_while_id = fctx['while_no']
	fctx['cur_while_id'] = cur_while_id

	again_label = 'again_%d' % cur_while_id
	break_label = 'break_%d' % cur_while_id
	body_label = 'body_%d' % cur_while_id

	out("\n; while_%d" % cur_while_id)
	llvm_jump(again_label)
	llvm_label(again_label)
	cv = do_reval(x.cond)
	llvm_br(cv, body_label, break_label)
	llvm_label(body_label)

	# A VLA's alloca stays where it is declared, so the stack it takes
	# must be given back on every exit from the body, or it piles up:
	#   body_1:  %sp = stacksave ; ... alloca %Int32, %Size %n ...
	#            stackrestore(%sp) ; br label %again_1
	# The mark is taken per iteration, so restoring it also frees VLAs of
	# nested blocks and runtime-sized temporaries of the body.
	if fctx['func'].hasAttribute('stacksave'):
		sp = llvm_alloca(typeFreePointer)
		stacksave(sp)
		fctx['loop_stackptr'][cur_while_id] = sp

	if x.stmt.is_stmt_block():
		print_stmt_block(x.stmt, own_stack=False)
	else:
		print_stmt(x.stmt)
	loop_stack_release()
	llvm_jump(again_label)
	llvm_label(break_label)
	fctx['cur_while_id'] = old_while_id


# stack of a VLA in the body of the current loop (see print_stmt_while)
def loop_stack_release():
	sp = fctx['loop_stackptr'].get(fctx['cur_while_id'])
	if sp != None:
		stackrestore(sp)


def print_stmt_again(x):
	global fctx
	cur_while_id = fctx['cur_while_id']
	loop_stack_release()
	llvm_jump('again_%d' % cur_while_id)
	reg_get()  # for LLVM


def print_stmt_break(x):
	global fctx
	cur_while_id = fctx['cur_while_id']
	loop_stack_release()
	llvm_jump('break_%d' % cur_while_id)
	reg_get()  # for LLVM


def print_stmt_return(x):
	# VLA stack needs no stackrestore here: `ret` frees the whole frame
	if x.value != None and not x.value.type.is_unit():
		to = fctx['func'].type.to
		if not need_sret(fctx['func'].type):
			v = do_reval_as(x.value, to)
			lo("ret ")
			llvm_print_type_value(v)
			reg_get()  # for LLVM
			return None

		# return via sret; буфер вызывающего может оказаться источником
		p2retval = llvm_value_reg("0", TypePointer(to))
		llvm_store_value(p2retval, x.value, to, may_overlap=True)

	lo("ret void")
	reg_get()  # for LLVM
	return None



# Локальный `type`: печатать нечего, но границы VLA снимаются здесь.
# x.type - копия original_type, сделанная до freeze (Type.update), и
# frozen_volume верхнего уровня ей нужно передать самим; уровни глубже
# у них общие
def print_stmt_def_type(x):
	t = x.original_type
	freeze_vla_volumes(t)
	if x.type.is_array() and t.is_array():
		x.type.frozen_volume = t.frozen_volume


def print_stmt_var(x):
	var = x.value
	t = var.type
	id_str = get_id_str(var)

	freeze_vla_volumes(t)

	if not t.contains_vla():
		alignment = t.get_align()
		# @alignment(N) - как написано, даже меньше естественного
		if x.hasAttribute('alignment'):
			alignment = x.getAttribute('alignment').asset
		left = llvm_alloca(t, id_str=id_str, alignment=alignment)
	else:
		# размер VLA известен только при выполнении
		handleVLA(t)
		sz = t.runtimeSizeRoots
		if t.is_runtime_sized():
			t = t.get_array_root()
		block_stack_mark()
		left = llvm_alloca(t, size=sz, alignment=t.get_align())

	locals_add(id_str, left)

	init_value = x.init_value
	if is_vla_copy(var.type, init_value):
		llvm_copy_vla(left, var.type, init_value)
	elif vla_literal_type(var.type, init_value) != None:
		llvm_copy_vla_literal(left, var.type, init_value)
	elif not init_value.is_undefined():
		llvm_store_value(left, init_value, var.type)

	return None



def print_stmt_const(x):
	id_str = get_id_str(x)
	iv = x.init_value

	if iv.type.is_string():
		return None

	if iv.is_call():
		if need_sret(iv.func.type):
			v = do_eval_call(iv)
			locals_add(id_str, v)
			return None

	freeze_vla_volumes(x.value.type)

	# `let b = a` с VLA: своя копия на стеке, как у `var`
	is_literal = vla_literal_type(x.value.type, iv) != None
	if is_vla_copy(x.value.type, iv) or is_literal:
		t = x.value.type
		handleVLA(t)
		block_stack_mark()
		v = llvm_alloca(t.get_array_root(), size=t.runtimeSizeRoots, alignment=t.get_align())
		if is_literal:
			llvm_copy_vla_literal(v, t, iv)
		else:
			llvm_copy_vla(v, t, iv)
		locals_add(id_str, v)
		return None

	# Константному generic-значению слот не нужен: каждое использование
	# заново собирает литерал с типом места (`f64 = f` -> store double 1.5),
	# а индексировать generic-массив в рантайме семантика не даёт.
	# Слот же требует LLVM-типа, которого нет у generic дробного (BUG#138):
	#   let f = [1.5, 2]   ->   %f = alloca [2 x ???]
	t = x.value.type
	if t.is_generic() and iv.is_immediate():
		return None

	# массив или запись без VLA - в именованный слот
	if not t.contains_vla() and (t.is_sized_array() or t.is_record()):
		slot = llvm_alloca(t, id_str=id_str)
		llvm_store_value(slot, iv, t)
		locals_add(id_str, slot)
		return None

	v = do_reval(iv)
	t = x.value.type

	# VLA VLA VLA
	# Calculate size of VLA value in runtime (!)
	if t.contains_vla():
		handleVLA(t)
		sz = t.runtimeSizeRoots
	if t.is_runtime_sized():
		t = t.get_array_root()
	# VLA VLA VLA

	# для let-массивов выделяем память (alloca)
	# поскольку их могут индексировать переменной
	# а массив-значение в "регистре" невозможно индексировать переменной
	if t.is_sized_array() or t.is_record():
		v = llvm_alloca_store(t, id_str=None, init_value=v)

	locals_add(id_str, v)
	return None


# own_stack=False: the stack of the block's VLAs is given back by its
# owner - the loop (see print_stmt_while) or `ret` of the function
def print_stmt_block(s, own_stack=True):
	locals_push()
	mark = {'own': own_stack, 'sp': None}
	fctx['block_marks'].append(mark)

	for stmt in s.stmts:
		print_stmt(stmt)

	fctx['block_marks'].pop()
	if mark['sp'] != None:
		stackrestore(mark['sp'])

	locals_pop()


# Called before a VLA's alloca.  A block takes its stack mark on its
# first VLA, so the block end frees all of them and the peak is
# max, not sum, of sibling blocks:
#   if a { %sp = stacksave ; alloca x ... stackrestore(%sp) }
#   if b { %sp = stacksave ; alloca y ... stackrestore(%sp) }
# A statement of the block runs before every later one, so the mark is
# taken on every path that reaches the block end.  `again`, `break` and
# `return` leave the block past its end and free it by an outer mark.
def block_stack_mark():
	mark = fctx['block_marks'][-1]
	if mark['own'] and mark['sp'] == None:
		sp = llvm_alloca(typeFreePointer)
		stacksave(sp)
		mark['sp'] = sp



def print_comment(x):
	out("\n" * x.nl)
	if isinstance(x, StmtCommentLine):
		print_comment_line(x)
	elif isinstance(x, StmtCommentBlock):
		print_comment_block(x)


def print_comment_block(x):
	out(";%s" % x.text.replace('\n', '\n;'))


def print_comment_line(x):
	lines = x.lines
	i = 0
	n = len(lines)
	while i < n:
		line = lines[i]
		#if need_indent:
		indent()
		out(";%s" % line)
		i = i + 1
		if i < n:
			out("\n")


"""
%12 = call { i64, i64 } asm sideeffect "add $0, $2, $3\0A\09add $0, $0, $4\0A\09add $1, $0, $4\0A\09", "=r,=r,r,r,r,~{w0},~{cc}"(i64 %9, i64 %10, i64 %11)
"""
"store i64 %13, i64* %7, align 8"
def print_stmt_asm(x):
	asm_text = x.text.asset
	asm_text = asm_text.replace("\n", "\\0A")
	asm_text = asm_text.replace("%", "$")

	specs = [] # list of spec & clobber strings
	outs = []  # llvm values ti output

	lo('')
	reg = '00'  # '00' - bad reg
	if len(x.outputs) > 0:
		# у нас есть output значит будет возврат значения
		reg = reg_get()
		out("%%%s = " % (reg))

		for pair in x.outputs:
			specs.append(pair[0].asset)
			arg = do_eval(pair[1])
			outs.append(arg)

	args = []
	if len(x.inputs) > 0:
		for pair in x.inputs:
			specs.append(pair[0].asset)
			arg = do_eval(pair[1])
			args.append(arg)

	for clobber in x.clobbers:
		specs.append("~{%s}" % clobber.asset)

	out('call ')

	rv = None
	if len(outs) == 0:
		out("void")
	elif len(outs) == 1:
		# если возврат один он идет как есть
		rt = outs[0]['type']
		rv = llvm_value_reg(reg, rt)
		print_type(rt)
	else:
		# если возвратов несколько
		# они возвращаются завернутые в структуру
		fields = []
		for o in outs:
			field_type = o['type']
			id = Id('<noname>')
			f = Field(id, field_type, init_value=ValueUndefined(field_type), ti=x.ti)
			fields.append(f)

		rt = TypeRecord(fields)
		rv = llvm_value_reg(reg, rt)
		print_type(rt)

	out(' asm sideeffect "')
	out(asm_text)
	out('", "')

	# separator=',' WITHOUT SPACE
	print_list_by(specs, out, separator=',')

	out('" (')
	print_list_by(args, llvm_print_type_value)
	out(")")

	if len(outs) == 1:
		llvm_store(outs[0], rv)
	elif len(outs) > 1:
		n = 0
		for o in outs:
			extracted_rv = extractvalue(rv, o['type'], n)
			llvm_store(o, extracted_rv)
			n = n + 1
		pass



def print_stmt(x):
	assert(isinstance(x, Stmt))
	if x.is_stmt_block(): print_stmt_block(x)
	elif x.is_stmt_value_expr(): do_eval(x.value)
	elif x.is_stmt_assign(): print_stmt_assign(x)
	elif x.is_stmt_return(): print_stmt_return(x)
	elif x.is_stmt_if(): print_stmt_if(x)
	elif x.is_stmt_while(): print_stmt_while(x)
	elif x.is_stmt_def_var(): print_stmt_var(x)
	elif x.is_stmt_def_const(): print_stmt_const(x)
	elif x.is_stmt_break(): print_stmt_break(x)
	elif x.is_stmt_again(): print_stmt_again(x)
	elif x.is_stmt_comment(): print_comment(x)
	elif x.is_stmt_asm(): print_stmt_asm(x)
	elif x.is_stmt_def_type(): print_stmt_def_type(x)
	elif x.is_stmt_def_func(): pass
	elif x.is_stmt_assign_op(): return print_stmt_assign_op(x)
	else: lo("<stmt %s>" % str(x))



# `left op= right`: адрес left вычисляется один раз, а `left op right`
# считается обычным do_eval - со всеми его особенностями (FixedX, знак,
# сдвиги), только left внутри него уже не вычисляется, а читается по
# этому адресу
def print_stmt_assign_op(x):
	adr = do_eval(x.left)
	eval_override[id(x.left)] = adr
	try:
		rv = do_reval(x.value)
	finally:
		del eval_override[id(x.left)]
	llvm_store(adr, rv)


def str_func_params(ftype, only_types=False, with_attributes=True):
	sstr = ''
	# here can be a pointer to function
	if ftype.is_pointer():
		ftype = ftype.to

	params = ftype.params
	to = ftype.to

	if need_sret(ftype):
		# %struct.Sre* noalias sret(%struct.Sre) align 1 %0
		sstr += str_type(to)

		"""if with_attributes:
			out("* noalias sret(")
		else:
			out("*")

		if with_attributes:
			print_type(to)
			out(")")"""

		sstr += "*"

		if not only_types:
			sstr += " %0"

		if len(params) > 0:
			sstr += ", "


#	def str_param_type(param):
#		return str_type(param['type'])
#
#	def str_param_w_id(param, id):
#		sstr = ''
#		sstr += str_type(param['type'])
#		#out(' noundef')
#		sstr += " %%%s" % get_id_str(param)
#		return sstr
#
#	method = print_param_w_id
#	if only_types:
#		method = print_param_type

	i = 0
	while i < len(params):
		param = params[i]
		has_holder = param_needs_holder(param.type)

		if i > 0:
			sstr += ", "

		sstr += str_type(param.type)
		if param_by_pointer(param.type):
			sstr += "*"

		if not only_types:
			if has_holder:
				sstr += " %%__%s" % get_id_str(param)
			else:
				sstr += " %%%s" % get_id_str(param)

		i = i + 1


	if ftype.extra_args:
		sstr += ", ..."

	return sstr



def str_type_func(t):
	sstr = ''
	if t.to.is_unit() or need_sret(t):
		sstr += "void"
	else:
		sstr += str_type(t.to)

	sstr += " ("
	sstr += str_func_params(t, only_types=True)
	sstr += ")"
	return sstr


def print_func_signature(ftype, idStr):
	out(str_func_signature(ftype, idStr))

def str_func_signature(ftype, idStr):
	sstr = ''
	if ftype.to.is_unit() or need_sret(ftype):
		sstr += "void"
	else:
		sstr += str_type(ftype.to)

	sstr += " @%s(" % idStr
	sstr += str_func_params(ftype)
	sstr += ")"
	return sstr




def is_private(x):
	if isinstance(x, StmtDef):
		return x.access_level == HLIR_ACCESS_LEVEL_PRIVATE
	return False


#['private', 'internal', 'weak', 'external'] # etc..
def get_linkage(x, is_decl=False):
	# Слабая ссылка: символа может не оказаться вовсе, тогда его адрес - null
	#   @extern @weak func hook () -> Unit  ->  declare extern_weak void @hook()
	if x.hasAttribute('extern'):
		if x.hasAttribute('weak'):
			return "extern_weak"
		return "external"
	# a declaration has no body/initializer, so it can never be 'internal'
	# — that linkage requires a definition in this module, which LLVM
	# rejects otherwise
	if is_decl:
		return ""
	# Слабое определение видно снаружи, даже закрытое: его смысл в том,
	# что сильное из другого модуля его заменит (internal не заменить)
	if x.hasAttribute('weak'):
		return "weak"
	if is_private(x):
		if not x.hasAttribute('nonstatic'):
			return "internal"
	return ""


def print_linkage(x, is_decl=False):
	linkage = get_linkage(x, is_decl=is_decl)
	if linkage != "":
		out("%s " % linkage)




# Имена функций, у которых в выводе есть тело, и уже объявленные.
# Несколько Modest-имен могут указывать на один символ (@alias + @extern):
# C это переносит, а LLVM считает повторный declare/define ошибкой.
# Тела печатаются только у функций самого модуля: включенные и
# импортированные модули выводятся одними декларациями
defined_funcs = set()
declared_funcs = set()

# Определения с атрибутом `used` (`__attribute__((used))` в C): в LLVM у
# символа такой пометки нет, вместо нее - один на модуль массив @llvm.used
# с указателями на все такие символы. Определить его можно только один
# раз, поэтому символы копятся здесь по ходу печати, а сам массив
# печатает print_llvm_used в конце модуля.
# Элемент - (тип символа, его имя); тип нужен для bitcast в i8*
used_symbols = []

def note_used(x, symtype, idStr):
	if x.hasAttribute('used') and not x.hasAttribute('extern'):
		used_symbols.append((symtype, idStr))

def print_llvm_used():
	if used_symbols == []:
		return
	items = ["i8* bitcast (%s* @%s to i8*)" % (t, i) for t, i in used_symbols]
	out("\n@llvm.used = appending global [%d x i8*] [%s], section \"llvm.metadata\"\n" % (len(items), ", ".join(items)))

def collect_defined_funcs(m):
	for x in m.defs:
		if x.is_stmt_def_func() and x.stmt != None:
			defined_funcs.add(get_id_str(x.value))


def print_decl_func(x):
	fn = x.value
	str = get_id_str(fn)
	if str in defined_funcs or str in declared_funcs:
		return
	declared_funcs.add(str)

	out("\ndeclare ")
	print_linkage(x, is_decl=True)
	print_func_signature(fn.type, str)



def print_def_func(x):
	fn = x.value
	ftype = fn.type

	if x.stmt == None:
		return print_decl_func(x)

	note_used(x, str_type_func(ftype), get_id_str(fn))

	# print local typedefs
	# Они печатаются на уровне модуля как %<func>.<name>, и одноименные
	# типы из разных блоков функции различаем суффиксом, как и слоты:
	# main.T, main.T.2, ... Имя хранит id, общий у определения и самого
	# типа, так что его подхватят и все упоминания типа (BUG#113)
	taken = set()
	for typedef in fn.typedefs:
		typedef.id.llvm = unique_slot_name(typedef.id.llvm, taken)
		print_def_type(typedef)

	for funcdef in fn.funcs:
		print_def_func(funcdef)

	fctx = {
		'func': fn,  # cfunc

		'if_no': 0,
		'while_no': 0,
		'cur_while_id': 0,

		'free_reg': 0,

		# map for local lets & vars
		# <id> => <llvm_value>
		'locals': [],

		# while id => slot with the stack mark taken on entering its body
		# (see print_stmt_while)
		'loop_stackptr': {},

		# a mark per open block, innermost last (see block_stack_mark)
		'block_marks': [],

		# имена, уже занятые слотами и параметрами (see unique_slot_name)
		'slot_names': set(),
	}

	fctx_push(fctx)
	locals_push()

	out("\ndefine ")
	print_linkage(x)
	print_func_signature(ftype, get_id_str(fn))

	if need_sret(ftype):
		reg_get()  # get %0 reg for retval


	if x.hasAttribute('inlinehint'):
		out(" inlinehint")
	if x.hasAttribute('inline'):
		out(" alwaysinline")
	if x.hasAttribute('noinline'):
		out(" noinline")

	# после атрибутов функции, перед телом:
	#   define internal %Int32 @f() noinline section ".fast" align 16 {
	if x.hasAttribute('section'):
		out(" section \"%s\"" % x.getAttribute('section').asset)
	if x.hasAttribute('alignment'):
		out(" align %d" % x.getAttribute('alignment').asset)

	#
	# Добавляем параметры в локальную таблицу
	#

	params = ftype.params
	for param in params:
		param_id = get_id_str(param)

		if param.type.is_va_list():
			# see: p216
			continue

		localObject = llvm_value_reg(param_id, param.type)

		# The body sees the holder allocated below, which is an address —
		# not the incoming value.
		if param_needs_holder(param.type):
			localObject['is_adr'] = True

		locals_add(param_id, localObject)


	# 0, 1, 2 - params; 3 - entry label, 4 - first free register
	entry_label = reg_get()  # should be here (!)

	out(" {")
	indent_up()

	for param in params:
		fctx['slot_names'].add(get_id_str(param))
		fctx['slot_names'].add('__' + param.id.str)

	# for any composite parameter print local holder value
	for param in params:
		ptype = param.type
		if param_needs_holder(ptype):
			paramId = get_id_str(param)

			reg = '__' + param.id.str
			loadedParam = llvm_value_reg(reg, ptype)


			# Выделяем память под значение
			pholder = llvm_alloca(ptype, id_str=paramId)
			# сохраняем переданное по значению составное значение в выделенный
			# выше "регистр" - теперь это локальная копия, и далее работать
			# будем только с ней (у нее, в отличие от параметра, есть адрес)
			if param_by_pointer(ptype):
				loadedParam['is_adr'] = True
				size = llvm_value_num(typeNat32, ptype.get_size())
				llvm_memcpy(pholder, loadedParam, size)
			else:
				llvm_store(pholder, loadedParam)

	if len(params) > 0:
		last_param = params[-1]
		if last_param.type.is_va_list():
			# :p216
			# В LLVM va_arg принимает параметром указатель на укзаатель на __VA_List!
			# Но тк мы получаем просто указатель на va_list,
			# создадим локальную переменную сохраним в нее его,
			# и будем передавать va_arg указатель на эту локальную переменную

			# 1. создаем лок переменную для *va_arg
			va_list_srorage = llvm_alloca(typeFreePointer)

			# 2. сохраняем в нее полученный (параметр) *va_arg
			va_list_param_id = get_id_str(param)

			lo("store ")
			print_type(last_param.type)
			out(" %%%s" % va_list_param_id)
			out(", ")
			llvm_print_type_value(va_list_srorage)

			# 3. добваляем в локалы именно указатель на эту переменную
			# но называем ее именем самого параметра
			# чтобы при обращении __va_arg va (будто к параметру va)
			# генерировался %2 = va_arg i8** %1, i32 (обращ. к указ. на лок. перем.)
			locals_add(va_list_param_id, va_list_srorage)

	lo("br label %.temps")
	llvm_label(".start")
	fctx['temps'] = []

	print_stmt_block(x.stmt, own_stack=False)

	def return_default_value():
		from hlir.types import create_default_value
		print_stmt_return(StmtReturn(create_default_value(ftype.to, ti=x.ti), ti=x.ti))

	if len(x.stmt.stmts) > 0:
		if not x.stmt.stmts[-1].is_stmt_return():
			return_default_value()
	else:
		return_default_value()

	print_temps()

	indent_down()
	lo("}\n")

	fctx_pop()



#def print_decl_type(x):
#	out("\n%%%s = type opaque" % get_id_str(x))


# напечатанные определения типов: имя -> тело. LLVM не разрешает
# определять тип дважды, а одно и то же имя приходит несколько раз:
# несколько @extern типов называют один внешний тип (@extern("FILE")),
# а один и тот же тип определяют два включенных модуля (BUG#105:
# `UIDT` в libc/ctypes64 и libc/stat). Совпадающее определение
# печатаем один раз; несовпадающее печатаем как есть - пусть LLVM
# сообщит о конфликте
printed_types = {}

def print_def_type(x):
	xtype = x.original_type
	if xtype.is_opaque():
		# псевдоним @extern типа, см. str_type
		if x.type.origin is not x.type:
			return
	id_str = get_id_str(x.type)
	tt = None
	if xtype.is_opaque():
		# @extern type: устройство неизвестно
		tt = "opaque"
	elif xtype.is_record():
		# не печатаем имя а печатаем саму структуру
		# тк LLVM дает ошибку на запись вида
		# %Struct1 = type %Struct2; Error, wtf?
		tt = str_type_record(xtype)
	else:
		tt = str_type(xtype)
	tt += ";"
	if xtype.is_record():
		tt += "\n"

	if printed_types.get(id_str) == tt:
		return
	printed_types[id_str] = tt

	out("\n%%%s = type " % id_str)
	out(tt)



def print_def_var(x, as_extern=False):
	is_extern = x.hasAttribute('extern') or as_extern

	#mods = ['global', 'constant']
	mod = 'global'

	var = x.value
	if not is_extern:
		note_used(x, str_type(var.type), get_id_str(var))
	out("\n@%s = " % get_id_str(var))
	if as_extern:
		# у глобала без инициализатора линковка обязательно 'external':
		# `@x = global T` без значения LLVM не принимает
		out("external ")
	else:
		print_linkage(x)
	out(mod + ' ')
	print_type(var.type)

	if not is_extern:
		if not x.init_value.is_undefined():
			out(" ")
			llvm_print_value(do_eval(x.init_value))
		else:
			out(" zeroinitializer")

	print_placement(x, as_extern)


# `, section "..."` и `, align N` после значения глобала (var или const)
def print_placement(x, as_extern):
	# секция - свойство определения, а не ссылки на чужой символ
	if x.hasAttribute('section') and not as_extern:
		section = x.getAttribute('section')
		out(", section \"%s\"" % section.asset)

	if x.hasAttribute('alignment'):
		alignment = x.getAttribute('alignment')
		out(", align %d" % alignment.asset)

	return



# Глобальная константа хранится в объектнике своего модуля, если она
# агрегат: массив (даже generic) или запись конкретного типа - к ним
# бывает доступ во время исполнения (`tbl[i]`, `box.a[i]`, копия целиком).
# Скаляр и generic-значение подставляются по месту и символа не имеют.
# Константа `*StrX` хранится самой строкой, см. const_string
# (docs/lang/def/const.md, "Storage")
def is_stored_const(v):
	if v.init_value == None:
		return False
	if v.init_value.type.is_array():
		return True
	return v.type.is_record() and v.type.is_concretic()


# Строка, которой задана константа `*StrX`, или None.  Ее данные и есть
# символ константы, как у `const char m_msg[]` в C:
#   const msg: *Str8 = "hi"  ->  @m_msg = constant [3 x i8] [...]
def const_string(v):
	iv = v.init_value
	if iv != None and hasattr(iv, 'strdata'):
		return iv
	return None


# Строки внутри значения (поле `*Str8` записи, элемент массива).  У
# литерала и у конструкции элементы лежат в asset (у конструкции - уже
# приведенные, их и печатает do_eval_literal), у записи - инициализаторы
def collect_strings(v, acc):
	if hasattr(v, 'strdata'):
		acc.append(v)
		return acc

	if isinstance(v.asset, list):
		for item in v.asset:
			if isinstance(item, Value):
				collect_strings(item, acc)
			elif isinstance(getattr(item, 'value', None), Value):
				collect_strings(item.value, acc)

	if v.is_cons() or v.is_subexpr() or v.is_access_module():
		collect_strings(v.value, acc)
	elif v.is_const() and v.init_value != None:
		collect_strings(v.init_value, acc)
	return acc


# Строки внутри публичной константы - тоже ее данные: у них общее имя,
# чтобы импортер, свернув `lib.items[1].name`, получил тот же адрес, что
# и прочитав его из `@lib_items` (иначе сравнение указателей зависело бы
# от уровня оптимизации).  Порядок обхода в модуле и в импортере один -
# дерево значения то же самое:
#   @lib_items.str1 = constant [4 x i8] c"one\00"
def const_inner_strings(x):
	return [(s, '%s.str%d' % (get_id_str(x.value), n + 1))
		for n, s in enumerate(collect_strings(x.init_value, []))]


# В своем модуле константа определена, а импортеру отдается вместе со
# значением: available_externally не создает символа (ссылка уходит к
# определению), но дает LLVM свернуть обращение, как в самом модуле:
#   @m_tbl = available_externally constant [3 x i32] [...]   ; tbl[2] -> 9 (-O2)
# С `external constant` (без значения) `tbl[2]` остался бы загрузкой
def print_def_const(x, as_extern=False):
	v = x.value
	id_str = get_id_str(v)

	string = const_string(v)
	if string != None:
		if as_extern:
			linkage = 'available_externally'
		else:
			linkage = get_linkage(x) or None
		width = string.type.to.of.width
		string.strid = id_str
		print_string_as_array(id_str, string, width, linkage=linkage)
		print_placement(x, as_extern)
		if not as_extern:
			note_used(x, "[%d x i%d]" % (len(string.strdata) + 1, width), id_str)
		return

	if not (is_stored_const(v) or x.needs_symbol()):
		return

	if as_extern:
		for string, name in const_inner_strings(x):
			string.strid = name
			print_string_as_array(name, string, string.type.to.of.width, linkage='available_externally')

	out("\n@%s = " % id_str)
	if as_extern:
		out("available_externally ")
	else:
		print_linkage(x)
	out("constant ")

	if x.init_value.type.is_array():
		llvm_print_type_value(do_eval(x.init_value))
	else:
		print_type(v.type)
		out(" ")
		llvm_print_value(do_eval(x.init_value))

	print_placement(x, as_extern)
	if not as_extern:
		note_used(x, str_type(v.type), id_str)



# Публичные var и const-агрегат импортированного модуля определены в нем
# самом, здесь их надо только объявить: `@m_x = external global T`.
# Один модуль может прийти сюда несколькими путями (напрямую и через
# другой импорт), а повторное объявление глобала LLVM не примет
declared_globals = set()

def print_decl_global(x):
	name = get_id_str(x.value)
	if name in declared_globals:
		return
	declared_globals.add(name)

	if x.is_stmt_def_var():
		print_def_var(x, as_extern=True)
	else:
		print_def_const(x, as_extern=True)




def code_to_char(cc):
	if cc < 0x20:
		if cc == 0x07: return "\\07"    # bell
		elif cc == 0x08: return "\\08"  # backspace
		elif cc == 0x09: return "\\09"  # horizontal tab
		elif cc == 0x0A: return "\\0A"  # line feed
		elif cc == 0x0B: return "\\0B"  # vertical tab
		elif cc == 0x0C: return "\\0C"  # form feed
		elif cc == 0x0D: return "\\0D"  # carriage return
		elif cc == 0x1B: return "\\1B"  # escape
		else: return "\\%02X" % cc

	elif cc <= 0x7E :
		sym = chr(cc)
		if sym == '\\': return '\\\\'
		elif sym == '"': return '\\"'
		else: return sym

	elif cc != 0:
		return chr(cc)



# linkage: None - общая строка (`@m_msg = constant`), по умолчанию -
# анонимная, видная только в своем модуле
def print_string_as_array(strid, string, char_width, linkage='private'):
	slen = len(string.strdata)

	if True: #string.hasAttribute3('zarray'):
		slen = slen + 1

	prefix = '' if linkage == None else linkage + ' '
	lo("@%s = %sconstant [%d x i%d] [" % (strid, prefix, slen, char_width))
	i = 0
	for char in string.strdata:
		char_code = char.asset
		if i > 0:
			out(", ")
		print_int_type_for(char_width)
		out(" %d" % char_code)
		i = i + 1

	if True: #string.hasAttribute3('zarray'):
		if slen > 1:
			out(", ")
		print_int_type_for(char_width)
		out(" 0")

	out("]")



# const_names: id(строки) -> (имя, печатать ли здесь) для строк констант.
# Строку, которой задана константа `*StrX`, печатает print_def_const;
# строку внутри публичной константы - здесь, общей (const_inner_strings)
def print_strings(strings, const_names={}):
	out("\n; -- strings --")
	strno = 0
	for string in strings:
		if id(string) in const_names:
			name, print_here = const_names[id(string)]
			string.strid = name
			if print_here:
				print_string_as_array(name, string, string.type.to.of.width, linkage=None)
			continue

		strid = None
		if string.id:
			# it is named constant
			strid = get_id_str(string)
		else:
			# it is anonymous string
			strno = strno + 1
			strid = '.str%d' % strno

		char_width = string.type.to.of.width

		string.strid = strid

		print_string_as_array(strid, string, char_width)
	out("\n; -- endstrings --")
	return


printed = []

def een(defs, decl_only=False):
	isa_prev = None
	for x in defs:

		if x.is_stmt_comment():
			print_comment(x)
			continue

		if x.is_stmt_directive():
			continue

		if x.hasAttribute('no_print') or x.hasAttribute('ll_no_print'):
			continue

		if hasattr(x, 'id'):
			# Тупейшая Защита от повторного определения
			# (А они происходят тк импорты и инклуюды сложно сплетены и повтор.)
			uid = x.module.id + '.' + x.id.str

			if uid in printed:
				continue

			printed.append(uid)


		if x.is_stmt_def_var():
			print_def_var(x, as_extern=decl_only)

		elif x.is_stmt_def_const():
			print_def_const(x, as_extern=decl_only)

		elif x.is_stmt_def_func():
			if not decl_only:
				print_def_func(x)
			else:
				print_decl_func(x)

		elif x.is_stmt_def_type():
			print_def_type(x)

		elif x.is_stmt_comment():
			print_comment(x)


# защита от повторного включения
already_in = []

def print_included(m):

	if isinstance(m, Stmt):
		if m.is_stmt_import():
			m = m.module

	for inc in m.included_modules:
		# защита от повторного включения
		if inc.id not in already_in:
			already_in.append(inc.id)
			print_included(inc)

			out("\n; from included %s" % inc.id)

			for d in inc.defs:
				if is_private(d) and not d.is_stmt_def_type():
					continue

				if d.is_stmt_def_type():
					print_def_type(d)
				elif d.is_stmt_def_func():
					print_decl_func(d)
				#elif d['isa'] == 'def_const':
				#	print_decl_const(x)



already_imported = []

def print_imports(imports):
	for imp_id in imports:
		imp = imports[imp_id]

		# Защита от повторной распечатки импорта
		if imp.name in already_imported:
			continue
		already_imported.append(imp.name)

		print_included(imp)
		print_imports(imp.module.imports)

		out("\n\n; from import \"%s\"" % imp.name)

		for d in imp.module.defs:
			if is_private(d) and not d.is_stmt_def_type():
				continue

			if d.is_stmt_def_type():
				print_def_type(d)
			elif d.is_stmt_def_func():
				print_decl_func(d)
			elif d.is_stmt_def_var() or d.is_stmt_def_const():
				print_decl_global(d)

		out("\n\n; end from import \"%s\"" % imp.name)



separatorLine = "\n; " + '-' * 77
# список имен модулей распечатанных в текущей сброке
#printed_modules = []

def print_module(m):
	#if m['source_info']['path'] in printed_modules:
	#	return

	out("; MODULE: %s\n" % m.id)

#	out("\n; -- print lldeps --")
#	for d in cmodule.lldeps:
#		out("; -- %s" % get_id_str(d))
#	out("\n; -- end print lldeps --")

	out("\n; -- print includes --")
	print_included(m)
	out("\n; -- end print includes --")

	out("\n; -- print imports '%s' --" % m.id)
	print_imports(m.imports)
	out("\n; -- end print imports '%s' --" % m.id)

	# печатаем декларации
	# из экспортируемой части импортированных модулей
	"""for imported_module_id in m['imports']:
		imp = m['imports'][imported_module_id]
		out(separatorLine)
		out("\n; declarations from: %s" % (imported_module_id))
		out(separatorLine)
		een(imp.defs)
		out("\n\n")"""

	const_names = {}
	for d in m.defs:
		if not d.is_stmt_def_const():
			continue
		if const_string(d.value) != None:
			const_names[id(const_string(d.value))] = (get_id_str(d.value), False)
		elif is_stored_const(d.value) and not is_private(d):
			for string, name in const_inner_strings(d):
				const_names[id(string)] = (name, True)
	print_strings(m.strings, const_names)

	een(m.defs)

	out("\n\n")
	return



def run(module, outname):
	global cmodule, eq_helpers, used_symbols
	cmodule = module
	eq_helpers = []
	used_symbols = []
	collect_defined_funcs(module)
	outname = outname + '.ll'
	output_open(outname)

	out('\ntarget datalayout = "%s"' % LLVM_TARGET_DATALAYOUT)
	out('\ntarget triple = "%s"\n\n' % LLVM_TARGET_TRIPLE)

	lo("%Unit = type i1")
	lo("%Bool = type i1")
	lo("%Byte = type i8")
	lo("%Word8 = type i8")
	lo("%Word16 = type i16")
	lo("%Word32 = type i32")
	lo("%Word64 = type i64")
	lo("%Word128 = type i128")
	lo("%Char8 = type i8")
	lo("%Char16 = type i16")
	lo("%Char32 = type i32")
	lo("%Int8 = type i8")
	lo("%Int16 = type i16")
	lo("%Int32 = type i32")
	lo("%Int64 = type i64")
	lo("%Int128 = type i128")
	lo("%Nat8 = type i8")
	lo("%Nat16 = type i16")
	lo("%Nat32 = type i32")
	lo("%Nat64 = type i64")
	lo("%Nat128 = type i128")
	lo("%Float16 = type half")
	lo("%Float32 = type float")
	lo("%Float64 = type double")
	lo("%Fixed32 = type i32")
	lo("%Fixed64 = type i64")
	lo("%%Size = type i%d" % SIZE_WIDTH)
	lo("%Str8 = type [0 x %Char8]")
	lo("%Str16 = type [0 x %Char16]")
	lo("%Str32 = type [0 x %Char32]")
	lo("%__VA_List = type i8*")

	if module.hasAttribute('use_va_arg'):
		lo("declare void @llvm.va_start(i8*)")
		lo("declare void @llvm.va_copy(i8*, i8*)")
		lo("declare void @llvm.va_end(i8*)")

	if 'use_malloc' in module.helpers:
		lo("declare i8* @malloc(i32)")

	lo("declare void @llvm.memcpy.p0.p0.i32(i8*, i8*, i32, i1)")
	lo("declare void @llvm.memmove.p0.p0.i32(i8*, i8*, i32, i1)")
	lo("declare void @llvm.memset.p0.i32(i8*, i8, i32, i1)\n")

	lo("declare i8* @llvm.stacksave()\n")
	lo("declare void @llvm.stackrestore(i8*)\n")
	lo("\n")

	#lo("declare i32 @memcmp(i8* %ptr1, i8* %ptr2, i64 %len)\n")
	if 'use_memcmp' in module.helpers:
		out(memeq_impl)

	if 'use_fixed_point' in module.helpers:
		out(fixed_helpers_impl)

	print_module(module)
	print_eq_helpers()
	print_memfill_helper()
	print_llvm_used()
	output_close()



REL_OPS = [HLIR_VALUE_OP_EQ, HLIR_VALUE_OP_NE, HLIR_VALUE_OP_LT, HLIR_VALUE_OP_GT, HLIR_VALUE_OP_LE, HLIR_VALUE_OP_GE]


def get_bin_opcode(op, t):
	# ["icmp slt", "icmp ult", x]
	def select_bin_opcode_su(sop, uop, t):
		if t.is_unsigned():
			return uop
		return sop

	# ["sdiv", "udiv", "fdiv", x]
	def select_bin_opcode_f(op, fop, t):
		if t.is_float():
			return fop
		return op

	# ["sdiv", "udiv", "fdiv", x]
	def select_bin_opcode_suf(sop, uop, fop, t):
		if t.is_float():
			return fop
		return select_bin_opcode_su(sop, uop, t)

	opmap = {
		HLIR_VALUE_OP_LOGIC_AND: 'and',
		HLIR_VALUE_OP_LOGIC_OR: 'or',
		HLIR_VALUE_OP_BITWISE_AND: 'and',
		HLIR_VALUE_OP_BITWISE_OR: 'or',
		HLIR_VALUE_OP_BITWISE_XOR: 'xor',
		HLIR_VALUE_OP_ADD: 'add',
	}

	opcode = "<unknown opcode '%s'>" % op
	if op in [HLIR_VALUE_OP_EQ, HLIR_VALUE_OP_NE]:
		# NaN не равен ничему, даже себе: == - упорядоченное (oeq, на NaN
		# false), а != - его отрицание, неупорядоченное (une, на NaN true).
		# 'one' здесь ошибка: на NaN он тоже false. Так же делает и C
		if op == HLIR_VALUE_OP_EQ:
			opcode = select_bin_opcode_f('icmp eq', 'fcmp oeq', t)
		else:
			opcode = select_bin_opcode_f('icmp ne', 'fcmp une', t)
	elif op in [HLIR_VALUE_OP_ADD, HLIR_VALUE_OP_SUB, HLIR_VALUE_OP_MUL]:
		_op = '?'
		if op == HLIR_VALUE_OP_ADD:
			_op = 'add'
		elif op == HLIR_VALUE_OP_SUB:
			_op = 'sub'
		elif op == HLIR_VALUE_OP_MUL:
			_op = 'mul'
		opcode = select_bin_opcode_f(_op, 'f' + _op, t)
	elif op in [HLIR_VALUE_OP_LOGIC_AND, HLIR_VALUE_OP_LOGIC_OR, HLIR_VALUE_OP_SHL, HLIR_VALUE_OP_BITWISE_AND, HLIR_VALUE_OP_BITWISE_OR, HLIR_VALUE_OP_BITWISE_XOR]:
		opcode = opmap[op]
	elif op in [HLIR_VALUE_OP_DIV, HLIR_VALUE_OP_REM]:
		_op = '?'
		if op == HLIR_VALUE_OP_DIV:
			_op = 'div'
		elif op == HLIR_VALUE_OP_REM:
			_op = 'rem'
		opcode = select_bin_opcode_suf('s' + _op, 'u' + _op, 'f' + _op, t)
	elif op in [HLIR_VALUE_OP_LT, HLIR_VALUE_OP_GT, HLIR_VALUE_OP_LE, HLIR_VALUE_OP_GE]:
		_op = '?'
		if op == HLIR_VALUE_OP_LT:
			_op = 'lt'
		elif op == HLIR_VALUE_OP_GT:
			_op = 'gt'
		elif op == HLIR_VALUE_OP_LE:
			_op = 'le'
		elif op == HLIR_VALUE_OP_GE:
			_op = 'ge'
		opcode = select_bin_opcode_suf('icmp s' + _op, 'icmp u' + _op, 'fcmp o' + _op, t)

	return opcode




memeq_impl = """
%CPU.Word = type i64
define weak i1 @memeq(i8* %mem0, i8* %mem1, i64 %len) {
	%1 = udiv i64 %len, 8
	%2 = bitcast i8* %mem0 to [0 x %CPU.Word]*
	%3 = bitcast i8* %mem1 to [0 x %CPU.Word]*
	%4 = alloca i64
	store i64 0, i64* %4
	br label %again_1
again_1:
	%5 = load i64, i64* %4
	%6 = icmp ult i64 %5, %1
	br i1 %6 , label %body_1, label %break_1
body_1:
	%7 = load i64, i64* %4
	%8 = getelementptr inbounds [0 x %CPU.Word], [0 x %CPU.Word]* %2, i32 0, i64 %7
	%9 = load %CPU.Word, %CPU.Word* %8
	%10 = load i64, i64* %4
	%11 = getelementptr inbounds [0 x %CPU.Word], [0 x %CPU.Word]* %3, i32 0, i64 %10
	%12 = load %CPU.Word, %CPU.Word* %11
	%13 = icmp ne %CPU.Word %9, %12
	br i1 %13 , label %then_0, label %endif_0
then_0:
	ret i1 0
	br label %endif_0
endif_0:
	%15 = load i64, i64* %4
	%16 = add i64 %15, 1
	store i64 %16, i64* %4
	br label %again_1
break_1:
	%17 = urem i64 %len, 8
	%18 = load i64, i64* %4
	%19 = getelementptr inbounds [0 x %CPU.Word], [0 x %CPU.Word]* %2, i32 0, i64 %18
	%20 = bitcast %CPU.Word* %19 to [0 x i8]*
	%21 = load i64, i64* %4
	%22 = getelementptr inbounds [0 x %CPU.Word], [0 x %CPU.Word]* %3, i32 0, i64 %21
	%23 = bitcast %CPU.Word* %22 to [0 x i8]*
	store i64 0, i64* %4
	br label %again_2
again_2:
	%24 = load i64, i64* %4
	%25 = icmp ult i64 %24, %17
	br i1 %25 , label %body_2, label %break_2
body_2:
	%26 = load i64, i64* %4
	%27 = getelementptr inbounds [0 x i8], [0 x i8]* %20, i32 0, i64 %26
	%28 = load i8, i8* %27
	%29 = load i64, i64* %4
	%30 = getelementptr inbounds [0 x i8], [0 x i8]* %23, i32 0, i64 %29
	%31 = load i8, i8* %30
	%32 = icmp ne i8 %28, %31
	br i1 %32 , label %then_1, label %endif_1
then_1:
	ret i1 0
	br label %endif_1
endif_1:
	%34 = load i64, i64* %4
	%35 = add i64 %34, 1
	store i64 %35, i64* %4
	br label %again_2
break_2:
	ret i1 1
}

"""


# Зеркало __fixedX_mul/__fixedX_div из backend/c11.py: те же имена, та же
# арифметика, только напечатанная инструкциями - рантайм-библиотеки у этого
# бэкенда нет. Округление к ближайшему, половина - от нуля, чтобы результат
# совпал со сверткой констант (см. value/fixed.py).
#
# Делим, а не сдвигаем: sdiv у отрицательных отбрасывает дробь к нулю, а
# ashr - к минус бесконечности, и половина ушла бы вниз, а не от нуля.
# Промежуток вдвое шире хранилища: i64 у Fixed32, i128 у Fixed64 - в IR
# оба родные, гарда вроде сишного __SIZEOF_INT128__ здесь не нужна.
#
# internal, а не weak: weak-функцию LLVM инлайнить не станет (определение
# могут подменить на линковке), а internal он на -O1 и выше подставляет сам -
# fraction в точке вызова константа, и тело сворачивается в несколько
# инструкций. Просить alwaysinline не за чем: на -O1+ разницы нет вовсе, а
# на -O0 у модуля с десятками умножений это только раздувает код (замер:
# 90 точек вызова, -O0, 7584 против 2964 байт __text). То же поведение, что
# у static inline в C11.
#
# fraction идет параметром - как и в C11, это дает по две функции на ширину
# вместо развертки по каждому @fraction(N)
fixed_helpers_impl = """
define internal %Fixed32 @__fixed32_mul(%Fixed32 %a, %Fixed32 %b, i8 %f) {
	%1 = sext %Fixed32 %a to i64
	%2 = sext %Fixed32 %b to i64
	%3 = mul i64 %1, %2
	%4 = zext i8 %f to i64
	%5 = shl i64 1, %4
	%6 = lshr i64 %5, 1
	%7 = icmp slt i64 %3, 0
	%8 = sub i64 %3, %6
	%9 = add i64 %3, %6
	%10 = select i1 %7, i64 %8, i64 %9
	%11 = sdiv i64 %10, %5
	%12 = trunc i64 %11 to %Fixed32
	ret %Fixed32 %12
}

define internal %Fixed32 @__fixed32_div(%Fixed32 %a, %Fixed32 %b, i8 %f) {
	%1 = sext %Fixed32 %a to i64
	%2 = sext %Fixed32 %b to i64
	%3 = zext i8 %f to i64
	%4 = shl i64 1, %3
	%5 = mul i64 %1, %4
	%6 = sdiv i64 %2, 2
	%7 = icmp slt i64 %1, 0
	%8 = icmp slt i64 %2, 0
	%9 = icmp eq i1 %7, %8
	%10 = add i64 %5, %6
	%11 = sub i64 %5, %6
	%12 = select i1 %9, i64 %10, i64 %11
	%13 = sdiv i64 %12, %2
	%14 = trunc i64 %13 to %Fixed32
	ret %Fixed32 %14
}

define internal %Fixed64 @__fixed64_mul(%Fixed64 %a, %Fixed64 %b, i8 %f) {
	%1 = sext %Fixed64 %a to i128
	%2 = sext %Fixed64 %b to i128
	%3 = mul i128 %1, %2
	%4 = zext i8 %f to i128
	%5 = shl i128 1, %4
	%6 = lshr i128 %5, 1
	%7 = icmp slt i128 %3, 0
	%8 = sub i128 %3, %6
	%9 = add i128 %3, %6
	%10 = select i1 %7, i128 %8, i128 %9
	%11 = sdiv i128 %10, %5
	%12 = trunc i128 %11 to %Fixed64
	ret %Fixed64 %12
}

define internal %Fixed64 @__fixed64_div(%Fixed64 %a, %Fixed64 %b, i8 %f) {
	%1 = sext %Fixed64 %a to i128
	%2 = sext %Fixed64 %b to i128
	%3 = zext i8 %f to i128
	%4 = shl i128 1, %3
	%5 = mul i128 %1, %4
	%6 = sdiv i128 %2, 2
	%7 = icmp slt i128 %1, 0
	%8 = icmp slt i128 %2, 0
	%9 = icmp eq i1 %7, %8
	%10 = add i128 %5, %6
	%11 = sub i128 %5, %6
	%12 = select i1 %9, i128 %10, i128 %11
	%13 = sdiv i128 %12, %2
	%14 = trunc i128 %13 to %Fixed64
	ret %Fixed64 %14
}

"""


def stackrestore(sptr):
	r = llvm_dold(sptr)
	lo("call void @llvm.stackrestore(")
	llvm_print_type_value(r)
	out(")")
	return r


def stacksave(sptr):
	r = ll_reg_operation("call i8* @llvm.stacksave()", type=sptr['type'])
	llvm_store(sptr, r)
	return sptr





#def print_str_literal(char_codes):
#	out('"')
#
#	i = 0
#	while i < len(char_codes):
#		cc = ord(char_codes[i])
#
#		# skip all after 0 if there's none non zero after
#		if cc == 0:
#			i_before = i
#			while i < len(x.asset):
#				_cc = asset[i]
#				if _cc != 0:
#					i = i_before
#					break
#				i = i + 1
#			out("\"")
#			return
#
#		out(code_to_char(cc))
#
#		i = i + 1
#
#	out('"')
#
#
#def print_string_ascii(strid, string):
#	ss = ""
#
#	for c in string.asset:
#		ss = ss + chr(c.asset)
#
#	slen = len(bytes(ss, 'utf-8'))  #+ 1 # +1 (zero)
#
#	if True: #string.hasAttribute3('zarray'):
#		slen = slen + 1
#
#	ss = ss.replace("\a", "\\07")
#	ss = ss.replace("\b", "\\08")
#	#ss = ss.replace("\e", "\\1B")
#	ss = ss.replace("\t", "\\09")
#	ss = ss.replace("\n", "\\0A")
#	ss = ss.replace("\v", "\\0B")
#	ss = ss.replace("\r", "\\0D")
#	ss = ss.replace("\"", "\\22")
#	ss = ss.replace("\'", "\\27")
#
#	#ex: @str_1 = private constant [4 x i8] c"Hi!\00"
#	lo("@%s = private constant [%d x i8] c\"%s\\00\"" % (strid, slen, ss))
#
