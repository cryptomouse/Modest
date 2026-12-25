
import os
import copy
import re
from dataclasses import dataclass

from hlir import *
from backend.common import is_compared_bytewise, is_array_widening, vla_literal_type
from settings import get_setting
from error import info, warning, error, fatal
import printer
import layout
from utils.bits import align_bits_up
from utils.unicode import utf32_chars_to_utfx_cc
from pprint import pprint
from utils.real import str_fractional, pack_float, float_special
from .llshape import *
from . import abi
from . import debug


VOID = LTypeVoid()
PTR8 = LTypePtr()  # бывший i8*
I1 = LTypeInt(1)
I8 = LTypeInt(8)
I32 = LTypeInt(32)
I64 = LTypeInt(64)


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


# текст копится в дереве: в функции - в ее блоке (fctx['ir']), вне ее -
# в модуле (ir_module); дерево печатается целиком в конце run()
def out(s):
	if fctx != None and 'ir' in fctx:
		fctx['ir'].add(LRaw(str(s)))
	else:
		ir_module.add(LRaw(str(s)))


ir_module = None

def module_add(item):
	ir_module.add(item)


# Что модулю понадобилось из пролога (malloc, memeq, __fixedX_*): метку
# ставит место, что зовет хелпер, а пролог встает на свое место в начале
# модуля, когда тот уже собран (run)
#   call ptr @malloc(...)  ->  use('use_malloc')  ->  declare ptr @malloc(i32)
uses = []


def use(x):
	if not x in uses:
		uses.append(x)


# ll_value -> операнд узла
#   %Int32* %x  ->  LOp(LTypePtr(LTypeNamed('Int32')), LValueReg('x'))
def lop(x: LLValue, level=None) -> LOp:
	assert(isinstance(x, LLValue))
	t = ltype(x.type)
	if x.is_adr:
		t = LTypePtr(t)
	return LOp(t, lval(x, level))


def instr_add(instr):
	fctx['ir'].add(instr)


def comment(text):
	if fctx != None and 'ir' in fctx:
		instr_add(LComment(text))
	else:
		module_add(LComment(text))


# регистр под результат узла
def reg_new(type: Type, is_adr=False) -> LLValue:
	rv = LLValue.register(LValueReg(), type, is_adr)
	return rv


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








cmodule = None

LLVM_TARGET_TRIPLE = ""
LLVM_TARGET_DATALAYOUT = ""
SIZE_WIDTH = 0
INTEGER_WIDTH = 32  # ширина C-шного int цели (integer_width из cfg)
debug_enabled = False


# Composite parameters arrive as values, so they have no address — but
# reaching a field or an element goes through a pointer (see 'ass'/'field_get').
# Such a parameter is spilled into a local holder on entry, and the holder
# is what the body works with; the incoming value is named '__<id>'.
# A big one (abi.PASSING_INDIRECT) arrives as a pointer instead, and the holder
# is filled from it with memcpy.
#
# Three places must agree on this, or the emitted IR contradicts itself:
# func_params() names the incoming value, and print_def_func() both
# marks the parameter as an address in the locals table and allocates the
# holder.
def param_needs_holder(t):
	if t.is_sized_array():
		return True
	return t.is_record()


# Слоты фиксированного размера - у `var`/`let` и временные слоты выражений -
# выделяются один раз на всю функцию. alloca посреди тела динамическая: она
# выполняется заново при каждом проходе и освобождается только при возврате
# из функции, так что `var` в теле цикла брал бы новый кусок стека на каждой
# итерации (BUG#96).
#
# Поэтому llvm_alloca() в теле функции не выдает alloca на месте, а
# запоминает его в fctx['temps']; place_temps() в конце функции ставит их
# все в начало entry-блока, где они статические уже при -O0:
#
#	define void @f() {
#		%p = alloca %Point
#		%.tmp1 = alloca %Vec2
#		...  store %Vec2 %6, %Vec2* %.tmp1  ...
#
# VLA остаются где были: их размер известен только при выполнении.
#
# Слот `var`/`let` называется по переменной; одинаковые имена из разных
# областей различаются суффиксом: counter, counter.2, ... Безымянные слоты -
# .tmp1, .tmp2, ... Точки в идентификаторах Modest нет, так что ни суффикс,
# ни .tmpN не совпадут с пользовательским именем или безымянным регистром.

def unique_slot_name(id_str, taken):
	name = id_str
	n = 1
	while name in taken:
		n = n + 1
		name = '%s.%d' % (id_str, n)
	taken.add(name)
	return name


# Регистр `let` называется по переменной, как и слот `var`:
#   let b = x + a   ->   %b = add i32 %x, 5   (а не %1)
# Уже именованный не трогаем: `let c = b` - это тот же %b, а не новый регистр
def name_reg(v: LLValue, id_str):
	if v.kind == 'reg' and v.reg.name == None:
		v.reg.name = unique_slot_name(id_str, fctx['slot_names'])


# Слоты фиксированного размера - в начало entry-блока: такие alloca
# статические уже при -O0, а не только после слияния блоков на -O2
# Комментарий-хвост (без перевода строки) остается на своей строке:
#   define i32 @f() {	; trails the header
#   	%x = alloca i32
def place_temps():
	entry = fctx['ir'].blocks[0]
	i = 0
	while i < len(entry.items) and is_trailing_comment(entry.items[i]):
		i = i + 1
	entry.items[i:i] = fctx['temps']
	fctx['temps'] = None


def is_trailing_comment(x):
	return isinstance(x, LComment) and not x.text.startswith('\n')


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

# Тип, в котором считаются размеры VLA: печатается как %Size, typedef
# которого бэкенд выводит сам (LTypeDef("Size", ...))
typeSize = None

def init(settings):
	global LLVM_TARGET_TRIPLE, LLVM_TARGET_DATALAYOUT, llvm_value_num_zero, SIZE_WIDTH
	global typeSize
	global INTEGER_WIDTH
	global debug_enabled
	debug_enabled = bool(settings.get('debug', False))  # -g, see debug.py
	LLVM_TARGET_TRIPLE = settings['target_triple']
	LLVM_TARGET_DATALAYOUT = settings['target_datalayout']
	SIZE_WIDTH = settings['size_width']
	INTEGER_WIDTH = int(settings['integer_width'])
	abi.init(int_width=INTEGER_WIDTH, arch=settings['arch'])
	llvm_value_num_zero = LLValue.num(typeInt32, 0)
	typeSize = type_select_nat(int(SIZE_WIDTH)).copy()
	typeSize.id = builtin_id('Size')


def locals_push():
	fctx['locals'].append({})

def locals_pop():
	fctx['locals'].pop()

def locals_add(id, llval: LLValue):
	fctx['locals'][-1][id] = llval

def locals_get(id) -> LLValue | None:
	# идем по стеку контекстов вглубь в поиске id
	i = len(fctx['locals'])
	while i > 0:
		c = fctx['locals'][i - 1]
		if id in c:
			return c[id]
		i = i - 1
	return None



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

def quote_id(s):
	if LLVM_BARE_ID.match(s):
		return s
	return '"' + s + '"'


# У встроенных типов имя в LLVM - их же имя (%Word32), кроме этих
LLVM_BUILTIN_NAMES = {'Unit': 'void', 'va_list': '__VA_List'}

# Локальные типы печатаются на уровне модуля как %<func>.<name>, а
# одноименные из разных блоков различает суффикс (print_def_func):
# id(Id) -> имя.  Id общий у определения и самого типа (BUG#113)
local_type_names = {}


def llvm_name(x):
	if id(x.id) in local_type_names:
		return local_type_names[id(x.id)]
	if x.id.is_builtin and x.id.str in LLVM_BUILTIN_NAMES:
		return LLVM_BUILTIN_NAMES[x.id.str]
	return x.id.str


def get_id_str(x):
	if hasattr(x, 'id') and x.id != None:
		# @alias / @extern: имя в выводе задано явно (сначала для LLVM, потом общее)
		if x.id.llvm_alias != None:
			return quote_id(x.id.llvm_alias)
		if x.id.common != None:
			return quote_id(x.id.common)
		return x.id.prefix + llvm_name(x)
	return None


# Значение, вычисленное бэкендом: что лежит в регистре/символе/константе
# и какого оно типа. is_adr - лежит не само значение, а его адрес:
#   %x = alloca i32  ->  LLValue('reg', Int32, reg=%x, is_adr=True)
# Поля после is_adr заполнены только у своих kind (reg - у 'reg' и т.д.)
@dataclass
class LLValue:
	kind: str  # reg id num str zero undef array record inline_cast inline_getelementptr
	type: Type
	is_adr: bool = False
	ti: TextInfo | None = None
	volatile: bool = False
	reg: LValueReg | None = None
	id: str | None = None
	asset: object = None
	items: list | None = None  # array: [LLValue], record: [{'id', 'value'}]
	pad: int = 0  # record (union): байт добивки до размера union
	value: LLValue | None = None
	indexes: list[LLValue] | None = None
	object_type: Type | None = None

	@classmethod
	def zero(cls, type):
		return cls('zero', type)

	@classmethod
	def num(cls, type, num):
		return cls('num', type, asset=num)

	# reg - LValueReg или имя регистра
	@classmethod
	def register(cls, reg, type, is_adr=False):
		if isinstance(reg, str):
			reg = LValueReg(reg)
		return cls('reg', type, is_adr=is_adr, reg=reg)

	@classmethod
	def symbol(cls, id, type):
		return cls('id', type, id=id)

	@classmethod
	def record(cls, items, type):
		return cls('record', type, items=items)

	@classmethod
	def array(cls, items, type):
		return cls('array', type, items=items)

	@classmethod
	def string(cls, strid, type):
		return cls('str', type, id=strid)

	@classmethod
	def inline_cast(cls, type, value):
		return cls('inline_cast', type, value=value)

	@classmethod
	def inline_gep(cls, result_type, value, indexes, object_type):
		return cls('inline_getelementptr', result_type, value=value, indexes=indexes, object_type=object_type)


def value_undef(x: Value) -> LLValue:
	error("undefined value in llvm backend", x.ti)
	return LLValue('undef', x.type)


# вставляет значение поля в 'структуру по значению'
def insertvalue(x: LLValue, v: LLValue, pos) -> LLValue:
	# %5 = insertvalue %Type24 zeroinitializer, %Int32 1, 0
	# %6 = insertvalue %Type24 %5, %Int32 2, 1
	assert(isinstance(x, LLValue))
	assert(isinstance(v, LLValue))
	rv = reg_new(x.type)
	instr_add(LInstrInsertValue(rv.reg, lop(x), lop(v), [pos]))
	return rv


# возвращает значение поля из 'структуры по значению'
def extractvalue(x: LLValue, t: Type, pos) -> LLValue:
	# %x = extractvalue %Point %p, 0
	# %y = extractvalue %Point %p, 1
	rv = reg_new(t)
	instr_add(LInstrExtractValue(rv.reg, lop(x), [pos]))
	return rv



#"call void @llvm.va_start(ptr %3)"
def llvm_va_start(x: LLValue) -> LLValue:
	y = llvm_cast('bitcast', x, typeFreePointer)
	instr_add(LInstrCall(None, VOID, LValueSym('llvm.va_start'), [lop(y)]))
	return LLValue.zero(typeUnit)


#%44 = va_arg ptr %3, i32
def llvm_va_arg(va_list: LLValue, typ: Type) -> LLValue:
	passing = abi.param_passing(typ)
	if passing == abi.PASSING_RECORD_REGS:
		return llvm_va_arg_record(va_list, typ)

	if passing == abi.PASSING_INDIRECT:
		rv = llvm_va_arg(va_list, typeFreePointer)
		rv.type = typ
		rv.is_adr = True
		return rv

	rv = reg_new(typ)
	instr_add(LInstrVaArg(rv.reg, lop(va_list), ltype(typ)))
	return rv


# На агрегате va_arg роняет llc, читаем по регистру:
#	%1 = va_arg ptr %va, i64
#	store i64 %1, ptr %.tmp1        ; и так же второй, по смещению
#	%3 = load %I3, ptr %.tmp1
def llvm_va_arg_record(va_list: LLValue, t: Type) -> LLValue:
	regs = abi.variadic_record_regs(t)
	slot = llvm_alloca(regs_type(regs))
	for i, reg in enumerate(regs):
		reg_type = regs_type([reg])
		part = llvm_va_arg(va_list, reg_type)
		p = reg_new(reg_type, is_adr=True)
		instr_add(LInstrGEP(p.reg, ltype(reg_type), lop(slot), [LOp(I64, LValueInt(i))]))
		llvm_store(p, part)
	return llvm_load(slot_as(slot, t))


#"call void @llvm.va_end(ptr %3)"
def llvm_va_end(x: LLValue) -> LLValue:
	y = llvm_cast('bitcast', x, typeFreePointer)
	instr_add(LInstrCall(None, VOID, LValueSym('llvm.va_end'), [lop(y)]))
	return LLValue.zero(typeUnit)


def llvm_va_copy(dst: LLValue, src: LLValue) -> LLValue:
	dst = llvm_cast('bitcast', dst, typeFreePointer)
	src = llvm_cast('bitcast', src, typeFreePointer)
	instr_add(LInstrCall(None, VOID, LValueSym('llvm.va_copy'), [lop(dst), lop(src)]))
	return LLValue.zero(typeUnit)



# У LLVM для бесконечности и NaN десятичной записи нет - только
# шестнадцатеричная, и double-запись он принимает одинаково для half,
# float и double, так что ширина здесь ни при чем.
LLVM_SPECIAL = {
	'inf': '0x7FF0000000000000',
	'-inf': '0xFFF0000000000000',
	'nan': '0x7FF8000000000000',
}


def str_rational(x: LLValue):
	# число сперва нужно причесать,
	# так, чтобы оно могло быть четко представлено в LLVM float/double
	# иначе LLVM не примет его и сгенерирует ошибку
	asset = x.asset
	type = x.type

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
		return LLVM_SPECIAL[special]

	return str_fractional(val, 64)


# ll_value -> узел значения. level - отступ скобок агрегата (LValueArray):
# по умолчанию текущий, внутри функции он на уровень глубже
def lval(x: LLValue, level=None) -> LValue:
	assert(isinstance(x, LLValue))
	if level == None:
		level = indent_level

	k = x.kind
	if k == 'reg': return x.reg
	elif k == 'id': return LValueSym(x.id)
	elif k == 'num': return lval_num(x, level)
	elif k == 'str': return lval_str(x)
	elif k == 'array': return lval_array(x, level)
	elif k == 'record': return lval_record(x, level)
	elif k == 'inline_cast': return lval_inline_cast(x, level)
	elif k == 'inline_getelementptr': return lval_inline_gep(x, level)
	elif k == 'zero': return lval_zero(x)
	elif k == 'undef': return LValueUndef()

	info("<llvm::unknown_value_kind '%s'>" % k, x.ti)
	return LValueBad("<llvm::unknown_value_kind '%s'>" % k)


def lval_num(x: LLValue, level) -> LValue:
	num = x.asset

	if x.type.is_pointer():
		if num == 0:
			return LValueNull()
		v = LLValue.num(typeNat64, num)
		return LValueInlineCast('inttoptr', lop(v, level), ltype(x.type))

	if x.type.is_rational() or x.type.is_float():
		return LValueFloat(str_rational(x))

	return LValueInt(num)


# адрес строки - сам ее символ: @.str1
def lval_str(x: LLValue) -> LValue:
	return LValueSym(x.id)


def lval_array(x: LLValue, level) -> LValue:
	items = x.items
	if len(items) == 0:
		return LValueZero()

	litems = []
	i = 0
	while i < x.type.volume.asset:
		if i < len(items):
			item = items[i]
		else:
			item = do_eval(create_default_value(x.type.of, ti=x.ti))
		litems.append(lop(item, level + 1))
		i = i + 1

	return LValueArray(litems, level)


def lval_record(x: LLValue, level) -> LValue:
	if len(x.items) == 0:
		return LValueZero()

	litems = [lop(item['value'], level + 1) for item in x.items]
	if x.pad > 0:
		# добивка union до его размера (см. ltype_union)
		litems.append(LOp(LTypeArray(x.pad, I8), LValueZero()))

	return LValueStruct(litems, level)


def lval_inline_cast(x: LLValue, level) -> LValue:
	t = x.type
	v = x.value

	# *p от константного указателя: do_eval перетипизировал результат
	# deref в тип объекта (is_adr), а приводим мы по-прежнему к
	# указателю на него - печатаем `inttoptr (... to T*)`. BUG#127
	if x.is_adr:
		if v.kind == 'num' and v.asset == 0:
			return LValueNull()
		return const_cast('inttoptr' if not v.type.is_pointer() else 'bitcast', lop(v, level), LTypePtr(ltype(t)))

	if v.kind in ['num']:
		if t.is_pointer():
			# null - только для нуля, любой другой адрес - через inttoptr
			if v.asset == 0:
				return LValueNull()
			return LValueInlineCast('inttoptr', lop(v, level), ltype(t))
		elif t.is_rational() or t.is_float():
			return LValueFloat(str_rational(v))
		return LValueInt(int(v.asset))

	return const_cast(select_cast_operator(v.type, t), lop(v, level), ltype(t))


def const_cast(op, operand, to):
	if op == 'bitcast' and is_ptr_cast(operand.type, to):
		# теперь везде ptr значит указатели больше приводить не надо
		return operand.value
	return LValueInlineCast(op, operand, to)


# getelementptr (%Int32*, [5 x %Int32*]* @a1, %Int32 0)
def lval_inline_gep(x, level):
	indexes = [lop(i, level) for i in x.indexes]
	return LValueInlineGEP(ltype(x.object_type), lop(x.value, level), indexes)


def lval_zero(x: LLValue) -> LValue:
	if x.type.is_aggregate():
		return LValueZero()
	elif x.type.is_pointer():
		return LValueNull()
	elif x.type.is_rational():
		return LValueFloat("0.0")
	return LValueInt(0)




def llvm_eval_binary(op, l: LLValue, r: LLValue, x: Value | None = None) -> LLValue:
	assert(isinstance(l, LLValue))
	assert(isinstance(r, LLValue))

	result_type = l.type
	if x != None:
		result_type = x.type

	rv = reg_new(result_type)
	instr_add(LInstrBin(rv.reg, op, ltype(l.type), lop(l), lop(r)))
	return rv



def llvm_select(cond: LLValue, a: LLValue, b: LLValue, type: Type) -> LLValue:
	assert(isinstance(cond, LLValue))
	rv = reg_new(type)
	instr_add(LInstrSelect(rv.reg, lop(cond), lop(a), lop(b)))
	return rv



def deref(x: LLValue) -> LLValue:
	assert(isinstance(x, LLValue))
	nv = copy.copy(x)
	nv.is_adr = True
	return nv



# индекс не может быть i64 (!) (а только i32)
def llvm_gep(v: LLValue, object_type: Type, indexes, result_type: Type, et: Type) -> LLValue:
	# Есть такой прикол в том что индекс (i) структуры
	# не может быть i64 (!) (а только i32)

	# Индексы должны быть 32-бита,
	# если меньше (например 8) - GEP возвращает херь
	# поэтому приводим все к 32-битам
	indexes32 = []
	for index in indexes:
		if not Type.eq(index.type, typeInt32):
		#if index.type.get_size() != 32: #typeFreePointer.get_size():
			index = docast(index, typeNat32)
		indexes32.append(index)

	# an address, as the register below is; without the flag the next field
	# of a global took it for a record by value (BUG#154):
	#   var p = &recs[1].x   ->   extractvalue outside a function
	if is_global_context():
		gep = LLValue.inline_gep(result_type, v, indexes32, object_type)
		gep.is_adr = True
		return gep

	rv = reg_new(result_type, is_adr=True)
	instr_add(LInstrGEP(rv.reg, ltype(et), lop(v), [lop(i) for i in indexes32]))
	return rv


# возвращает значение поля из 'структуры по значению'
def llvm_extractvalue(x: LLValue, result_type: Type, indexes: list[int]) -> LLValue:
	# %x = extractvalue %Point %p, 0
	# %y = extractvalue %Point %p, 1
	rv = reg_new(result_type)
	instr_add(LInstrExtractValue(rv.reg, lop(x), indexes))
	return rv



def llvm_cast(kind, value: LLValue, to_type: Type) -> LLValue:
	operand = lop(value)
	lt = ltype(to_type)
	# указатель - и его псевдоним: %RowPtr = type ptr
	from_ptr = isinstance(operand.type, LTypePtr) or value.type.is_pointer()
	to_ptr = isinstance(lt, LTypePtr) or to_type.is_pointer()
	if kind == 'bitcast' and from_ptr and to_ptr:
		# указатели непрозрачные: то же значение, только тип другой
		rv = copy.copy(value)
		rv.volatile = False
		rv.type = to_type
		rv.is_adr = False
		return rv
	rv = reg_new(to_type)
	instr_add(LInstrCast(rv.reg, kind, operand, lt))
	return rv


# bitcast указателя в указатель ничего не делает:
#   bitcast ptr %x to ptr  ->  %x
def is_ptr_cast(from_ltype, to_ltype):
	return isinstance(from_ltype, LTypePtr) and isinstance(to_ltype, LTypePtr)


# def llvm_2cast(kind, from_type, to_type, value):
# 	rv = ll_reg_operation(kind, to_type)
# 	print_type(from_type)
# 	out(" ")
# 	llvm_print_value(value)
# 	out(" to ")
# 	print_type(to_type)
# 	return rv


def is_volatile(x: LLValue):
	return x.volatile or x.type.hasAttribute('volatile')


def llvm_load(x: LLValue) -> LLValue:
	assert(isinstance(x, LLValue))

	if x.is_adr:
		rv = reg_new(x.type)
		instr_add(LInstrLoad(rv.reg, ltype(x.type), lop(x), is_volatile(x)))
		return rv

	return x


# сохр простых значений
def llvm_store(dst: LLValue, src: LLValue):
	assert(isinstance(dst, LLValue))
	assert(isinstance(src, LLValue))

	if src.type.is_array():
		do_assign_arrays(dst, src)
		return

	llvm_store_simple(dst, src)


def llvm_store_simple(dst: LLValue, src: LLValue):
	instr_add(LInstrStore(lop(src), lop(dst), is_volatile(dst)))



def do_assign_arrays(dst: LLValue, src: LLValue):
	#out("\n\t; -- ASSIGN ARRAY --")

	t = src.type

	if src.items is not None:
		if src.items == []:
			#out("\n\t; -- zero fill rest of array")

			if t.is_runtime_sized():
				# элемент сам бывает VLA (`[3][n]T`) - размер целиком
				# считает handleVLA
				handleVLA(t)
				size = trim(t.runtimeSizeBytes, 32)
			else:
				# `size = volume * item_size`
				volume = trim(vla_volume(t), 32)
				item_size = LLValue.num(typeNat32, layout.size_of(t.of))
				size = llvm_eval_binary('mul', volume, item_size)

			llvm_memzero(dst, size, volatile=False)
			return

	#r = do_reval(src)
	llvm_store_simple(dst, src)



# получает два указателя, и размер
def llvm_memcpy_immsize(dst, src, size, volatile=False):
	#"@llvm.memcpy.p0.p0.i32(ptr, ptr, i32, i1)"
	dst2 = llvm_cast('bitcast', dst, typeFreePointer)
	src2 = llvm_cast('bitcast', src, typeFreePointer)
	instr_add(LInstrCall(None, LTypeFunc(VOID, [PTR8, PTR8, I32, I1]), LValueSym('llvm.memcpy.p0.p0.i32'),
		[lop(dst2), lop(src2), LOp(I32, LValueInt(size)), LOp(I1, LValueInt(int(volatile)))]))


# получает два указателя, и размер
def llvm_memcpy(dst: LLValue, src: LLValue, size: LLValue, volatile=False):
	#"@llvm.memcpy.p0.p0.i32(ptr, ptr, i32, i1)"
	dst2 = llvm_cast('bitcast', dst, typeFreePointer)
	src2 = llvm_cast('bitcast', src, typeFreePointer)
	instr_add(LInstrCall(None, LTypeFunc(VOID, [PTR8, PTR8, I32, I1]), LValueSym('llvm.memcpy.p0.p0.i32'),
		[lop(dst2), lop(src2), lop(size), LOp(I1, LValueInt(int(volatile)))]))


# как llvm_memcpy, но области могут перекрываться
def llvm_memmove(dst: LLValue, src: LLValue, size: LLValue, volatile=False):
	dst2 = llvm_cast('bitcast', dst, typeFreePointer)
	src2 = llvm_cast('bitcast', src, typeFreePointer)
	instr_add(LInstrCall(None, LTypeFunc(VOID, [PTR8, PTR8, I32, I1]), LValueSym('llvm.memmove.p0.p0.i32'),
		[lop(dst2), lop(src2), lop(size), LOp(I1, LValueInt(int(volatile)))]))


# грубо привести тип integer value к ширине width
def trim(int_value: LLValue, width) -> LLValue:
	assert(isinstance(int_value, LLValue))
	if int_value.type.width != width:
		return docast(int_value, typeNat32)
	return int_value


#declare void @llvm.memset.p0.i32(ptr <dest>, i8 <val>, i32 <len>, i1 <isvolatile>)
def llvm_memzero(dst: LLValue, size: LLValue, volatile=False):
	#"@llvm.memcpy.p0.p0.i32(ptr, ptr, i32, i1)"
	dst2 = llvm_cast('bitcast', dst, typeFreePointer)
	instr_add(LInstrCall(None, LTypeFunc(VOID, [PTR8, I8, I32, I1]), LValueSym('llvm.memset.p0.i32'),
		[lop(dst2), LOp(I8, LValueInt(0)), lop(size), LOp(I1, LValueInt(int(volatile)))]))



# memset with offset from start of dst
def llvm_memzero_off(dst, offset, size, volatile=False):
	ll_off = LLValue.num(typeInt32, offset)

	# offset pointer
	dst2 = llvm_cast("ptrtoint", dst, typeInt64)
	ll_dst_plus_off = llvm_eval_binary('add', dst2, ll_off)
	dst3 = llvm_cast("inttoptr", ll_dst_plus_off, typeFreePointer)

	# do memzero
	llvm_memzero(dst3, size, volatile=volatile)


# получает два указателя, и размер
# LLVM не имеет интиринсика memcmp поэтому используем свою реализацию
# @param op = [HLIR_VALUE_OP_EQ, HLIR_VALUE_OP_NE]
def llvm_memcmp(op, p0: LLValue, p1: LLValue, size: LLValue) -> LLValue:
	_p0 = llvm_cast('bitcast', p0, typeFreePointer)
	_p1 = llvm_cast('bitcast', p1, typeFreePointer)
	rv = reg_new(typeBool)
	use('use_memcmp')
	memeq_type = LTypeFunc(I1, [PTR8, PTR8, I64])
	instr_add(LInstrCall(rv.reg, memeq_type, LValueSym('memeq'), [lop(_p0), lop(_p1), lop(size)]))

	zero = LLValue.num(typeBool, 0)
	op = 'ne' if op == HLIR_VALUE_OP_EQ else 'eq'

	vvv = ValueUndefined(typeBool)
	rv2 = llvm_eval_binary('icmp %s' % op, rv, zero, vvv)

	return rv2


# Равенство записей и массивов, у которых байты не годятся (BUG#26, см.
# is_compared_bytewise в backend/common.py): запись сравнивается по
# полям, массив - по элементам, с заходом внутрь вложенных записей и
# массивов.
#
# На каждый такой тип - своя функция, одна на модуль, и `==` ее вызывает.
# Функции два вида:
#   rec - запись:            i1 (ptr a, ptr b)
#   arr - массив элементов:  i1 (ptr a, ptr b, i64 n), n - число элементов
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
def llvm_eval_aggregate_eq(t: Type, p0: LLValue, p1: LLValue) -> LLValue:
	args = [llvm_cast('bitcast', p0, typeFreePointer), llvm_cast('bitcast', p1, typeFreePointer)]

	if t.is_array():
		name = eq_helper('arr', t.get_array_root())
		args.append(llvm_array_roots(t))
	else:
		name = eq_helper('rec', t)

	rv = reg_new(typeBool)
	instr_add(LInstrCall(rv.reg, I1, LValueSym(name), [lop(a) for a in args]))
	return rv


# Число корневых элементов массива (i64): произведение объемов всех уровней
def llvm_array_roots(t: Type) -> LLValue:
	if t.is_runtime_sized():
		handleVLA(t)
		return docast(t.runtimeSizeRoots, typeInt64)

	n = 1
	while t.is_array():
		n = n * t.volume.asset
		t = t.of
	return LLValue.num(typeInt64, n)


# i1: равны ли значения типа t по адресам p0 и p1 (is_adr).
# Вызывается внутри функции-сравнения
def llvm_eq_in_place(t: Type, p0: LLValue, p1: LLValue) -> LLValue:
	if not t.is_aggregate():
		# в т.ч. FloatX: fcmp, а не сравнение байтов
		v0 = llvm_load(p0)
		v1 = llvm_load(p1)
		return llvm_eval_binary(get_bin_opcode(HLIR_VALUE_OP_EQ, t), v0, v1, ValueUndefined(typeBool))

	if is_compared_bytewise(t):
		sz = LLValue.num(typeInt64, layout.size_of(t))
		return llvm_memcmp(HLIR_VALUE_OP_EQ, p0, p1, sz)

	return llvm_eval_aggregate_eq(t, p0, p1)


# `getelementptr`, индексы - готовые LOp
def llvm_eq_gep(p: LLValue, et: Type, indexes, result_type: Type) -> LLValue:
	rv = reg_new(result_type, is_adr=True)
	instr_add(LInstrGEP(rv.reg, ltype(et), lop(p), indexes))
	return rv


# ptr %name -> адрес значения типа t
def eq_param(name, t: Type) -> LLValue:
	rv = LLValue.register(name, t, is_adr=True)
	return rv


def print_eq_helper(h):
	t = h['type']
	kind = h['kind']

	fctx_push({
		'func': None,
		'if_no': 0,
		'while_no': 0,
		'cur_while_id': 0,
		'locals': [],
		'ir': LFunction(),
	})

	params = [(PTR8, 'a'), (PTR8, 'b')]
	if kind == 'arr':
		params.append((ltype(typeInt64), 'n'))

	fctx['ir'].linkage = 'internal'
	fctx['ir'].signature = LSignature(I1, h['name'], params)
	entry = fctx['ir'].add_block('entry')
	ne = block_new('ne')
	indent_up()

	a = eq_param('a', t)
	b = eq_param('b', t)

	if kind == 'rec':
		i = 0
		for field in t.fields:
			index = [LOp(I32, LValueInt(0)), LOp(I32, LValueInt(field.field_no))]
			fa = llvm_eq_gep(a, t, index, field.type)
			fb = llvm_eq_gep(b, t, index, field.type)
			eq = llvm_eq_in_place(field.type, fa, fb)
			next_field = block_new('field_%d' % i)
			llvm_br(eq, next_field, ne)
			llvm_label(next_field)
			i = i + 1
		instr_add(LInstrRet(LOp(I1, LValueInt(1))))

	else:
		# for (i = 0; i < n; i++) if (a[i] != b[i]) return 0; return 1
		# i.next именованный: phi ссылается на него до определения
		#   %i = phi i64 [0, %entry], [%i.next, %next]
		n = LLValue.register('n', typeInt64)
		i = LLValue.register('i', typeInt64)
		i_next = LLValue.register('i.next', typeInt64)
		head = block_new('head')
		body = block_new('body')
		next_ = block_new('next')
		done = block_new('eq')
		llvm_jump(head)
		llvm_label(head)
		instr_add(LInstrPhi(i.reg, ltype(i.type), [(lop(LLValue.num(typeInt64, 0)), entry), (lop(i_next), next_)]))
		more = llvm_eval_binary('icmp ult', i, n, ValueUndefined(typeBool))
		llvm_br(more, body, done)
		llvm_label(body)
		ia = llvm_eq_gep(a, t, [lop(i)], t)
		ib = llvm_eq_gep(b, t, [lop(i)], t)
		eq = llvm_eq_in_place(t, ia, ib)
		llvm_br(eq, next_, ne)
		llvm_label(next_)
		instr_add(LInstrBin(i_next.reg, 'add', ltype(i.type), lop(i), lop(LLValue.num(typeInt64, 1))))
		llvm_jump(head)
		llvm_label(done)
		instr_add(LInstrRet(LOp(I1, LValueInt(1))))

	llvm_label(ne)
	instr_add(LInstrRet(LOp(I1, LValueInt(0))))

	indent_down()
	print_function()


# Тело функции может попросить функцию для вложенного типа - печатаем,
# пока не кончатся
def print_eq_helpers():
	for h in eq_helpers:
		if not h['printed']:
			h['printed'] = True
			print_eq_helper(h)


# Блоки создаются заранее (block_new), чтобы на них можно было перейти
# до того, как они начнутся, и ставятся на место llvm_label()
def block_new(hint=None) -> LBlock:
	return fctx['ir'].new_block(hint)


def llvm_br(x: LLValue, then_block: LBlock, else_block: LBlock):
	instr_add(LInstrCondBr(lop(x), then_block, else_block))


def llvm_jump(block: LBlock):
	instr_add(LInstrBr(block))


def llvm_label(block: LBlock):
	fctx['ir'].place(block)


# закрывает функцию, открытую в fctx_push(... 'ir': LFunction() ...),
# и кладет ее дерево в модуль
def print_function():
	ir = fctx['ir']
	fctx_pop()
	module_add(ir)



def llvm_alloca(typ: Type, id_str=None, size: LLValue | None = None, alignment=0) -> LLValue:
	# ;%8 = alloca i32, i64 %6, align 4;
	assert(isinstance(typ, Type))

	# в теле функции слот фиксированного размера откладывается в entry-блок
	# (см. place_temps)
	temps = fctx.get('temps')
	if size == None and temps != None:
		if id_str != None:
			name = unique_slot_name(id_str, fctx['slot_names'])
		else:
			name = '.tmp%d' % (len(temps) + 1)
		llv = LLValue.register(name, typ, is_adr=True)
		temps.append(LInstrAlloca(llv.reg, ltype(typ), None, alignment))
		return llv

	llv = LLValue.register(LValueReg(id_str), typ, is_adr=True)
	lsize = lop(size) if size != None else None
	instr_add(LInstrAlloca(llv.reg, ltype(typ), lsize, alignment))
	return llv



def llvm_alloca_store(typ: Type, id_str=None, init_value: LLValue | None = None) -> LLValue:
	nv = llvm_alloca(typ, id_str=id_str)
	if init_value != None:
		llvm_store(nv, init_value)
	return nv


# получает на вход llvm_value
# и если оно adr то загружает его в регистр
# в любом другом случае просто возвращает исходное значение
def llvm_dold(x: LLValue) -> LLValue:
	assert(isinstance(x, LLValue))

	if x.is_adr:
		# It's address of the value, we need to load it
		return llvm_load(x)

	# It is "value by value"
	return x


# union в LLVM - как у clang: поле с наибольшим выравниванием плюс
# добивка байтами до размера union. Выравнивание и размер выходят те же,
# что посчитал фронтенд, а все поля лежат с нулевого смещения - к любому
# из них обращаемся по адресу самого union (указатели непрозрачные)
def is_union(t):
	return t.is_record() and t.layout == TYPE_RECORD_LAYOUT_UNION


def union_rep_field(t):
	rep = None
	for field in t.fields:
		if rep == None:
			rep = field
			continue

		field_align = layout.align_of(field.type)
		rep_align = layout.align_of(rep.type)
		is_more_aligned = field_align > rep_align
		is_same_align_but_larger = field_align == rep_align and \
			layout.size_of(field.type) > layout.size_of(rep.type)

		if is_more_aligned or is_same_align_but_larger:
			rep = field
	return rep


def union_pad(t):
	return layout.size_of(t) - layout.size_of(union_rep_field(t).type)


def ltype_union(t):
	fields = [ltype(union_rep_field(t).type)]
	pad = union_pad(t)
	if pad > 0:
		fields.append(LTypeArray(pad, LTypeInt(8)))
	return LTypeStruct(fields)


# адрес поля union - адрес самого union, но с типом поля
def union_field_adr(u: LLValue, union_type: Type, field) -> LLValue:
	if by_value(u):
		# union пришел значением в регистре: адреса у него нет
		u = copy.copy(u)
		u.type = union_type
		u = llvm_alloca_store(union_type, init_value=u)
	rv = copy.copy(u)
	rv.type = field.type
	rv.is_adr = True
	return rv


def ltype_record(t):
	if is_union(t):
		return ltype_union(t)

	packed = t.layout == TYPE_RECORD_LAYOUT_PACKED
	fields = [ltype(field.type) for field in t.fields]
	return LTypeStruct(fields, packed=packed)


def ltype_array(t):
	sz = 0
	if not t.is_vla():
		array_size = t.volume
		if not array_size.is_undefined():
			if not array_size.type.is_incompleted():
				if array_size.is_immediate():
					sz = array_size.asset

	return LTypeArray(sz, ltype(t.of))



def ltype_pointer(t):
	if t.is_free_pointer():
		return LTypePtr()
	return LTypePtr(ltype(t.to))


def str_type(t):
	return ltype(t).render()


def ltype(t):
	assert(isinstance(t, Type))

	# иногда сюда залетают дженерики например в to левое:
	# let p = 0x12345678 to *Nat32
	if t.is_integer() or t.is_generic_word():
		return LTypeInt(align_bits_up(t.width))

	# generic-строка в памяти (элемент хранимой константы) - указатель
	# на ее данные, как строковый литерал в C, см. do_eval_string
	if t.is_string():
		return LTypePtr()

	# псевдоним @extern типа - тот же тип: в LLVM разные именованные
	# opaque типы несовместимы, поэтому везде пишем исходное имя
	if t.is_opaque():
		return LTypeNamed(get_id_str(t.origin))

	id_str = get_id_str(t)
	if id_str != None:
		return LTypeNamed(id_str)

	# тупой LLVM не умеет делать алиасы структур
	# он типа делает, но потом к переменной с таким типом
	# хрен обратишься... дерьмо
	if t.is_record():
		if hasattr(t, 'id') and t.id != None:
			return LTypeNamed(t.id.str)

	if t.is_func(): return ltype_func(t)
	elif t.is_record(): return ltype_record(t)
	elif t.is_pointer(): return ltype_pointer(t)
	elif t.is_array(): return ltype_array(t)
	elif t.is_variant(): return LTypeInt(8)

	elif t.is_int() or t.is_char():
		return LTypeInt(align_bits_up(t.width))

	elif t.is_float():
		if t.width <= 16:
			return LTypeFloat("half")
		elif t.width <= 32:
			return LTypeFloat("float")
		else:
			return LTypeFloat("double")

	elif t.is_incompleted():
		return LTypeOpaque()

	elif t.is_va_list():
		return LTypePtr()

	elif t.is_undefined():
		# placeholder element type of an empty array literal `[]`
		# never actually instantiated (zero elements), so any zero-size type is safe
		return LTypeStruct([])

	return LTypeBad("<<%s>>" % str(t))



def do_reval(x: Value) -> LLValue:
	return llvm_dold(do_eval(x))


# Коррекция масштаба у FixedX '*' и '/'. Позиция двоичной точки берется
# из типа и уходит аргументом в хелпер (см. fixed_helpers_impl) - то же
# разделение, что у do_cvalue_fixed_bin в backend/c11.py, только там
# известное на этапе компиляции выражение уходит в макрос, а здесь такое
# выражение до бэкенда не доходит: его свернул semantic/ops.py
def llvm_eval_fixed_bin(x: Value, l: LLValue, r: LLValue) -> LLValue:
	type = x.type
	op = 'mul' if x.op == HLIR_VALUE_OP_MUL else 'div'

	use('use_fixed_point')
	rv = reg_new(type)
	t = ltype(type)
	instr_add(LInstrCall(rv.reg, LTypeFunc(t, [t, t, I8]), LValueSym('__fixed%d_%s' % (type.width, op)),
		[lop(l), lop(r), LOp(I8, LValueInt(type.fraction))]))
	return rv



def do_eval_bin(x: Value) -> LLValue | None:
	if x.is_immediate():
		return do_eval_literal(x)

	op = x.op

	if x.left.type.is_aggregate():
		if op in [HLIR_VALUE_OP_EQ, HLIR_VALUE_OP_NE]:
			return do_eval_aggregate_eq(x)
		return None

	# working simple objects
	# requires their values as is in register
	l = do_reval(x.left)
	r = do_reval(x.right)

	# (!) у FixedX масштаб не сокращается сам: 'a * b' над хранилищами
	# это не хранилище a*b ('+' и '-' в коррекции не нуждаются)
	if x.type.is_fixed() and op in [HLIR_VALUE_OP_MUL, HLIR_VALUE_OP_DIV]:
		return llvm_eval_fixed_bin(x, l, r)

	if op in [HLIR_VALUE_OP_SHL, HLIR_VALUE_OP_SHR]:
		# LLVM requires the same type for left & right arguments of shift operator
		# cast right to left
		if not r.type.is_generic():
			r = docast(r, l.type)

	llvm_opcode = get_bin_opcode(op, x.left.type)
	return llvm_eval_binary(llvm_opcode, l, r, x)


# Composite objects comparison
# (eq/ne between composite types)

# ex:
#  a == b
#  a == {x=0, y=0}
#  *pa == *pb
def do_eval_aggregate_eq(x: Value) -> LLValue:
	op = x.op

	# В LLVM нет возможности сравнивать композитные значения
	# Единственный вариант - использовать memcmp ()
	# Для этого нам НУЖНЫ НЕ САМИ ЗНАЧЕНИЯ а их АДРЕСА (adr | pointer)
	# Поэтому здесь мы не вызываем для них llvm_dold
	l = do_eval(x.left)
	r = do_eval(x.right)

	# НО если левое или правое ещё не является адресом (само
	# значение, литерал, zeroinitializer и т.п.) -
	# выделим под него память на стеке, сохраним его туда,
	# и будем использовать указатель на эту память

	if not l.is_adr:
		l = llvm_alloca_store(l.type, id_str=None, init_value=l)

	if not r.is_adr:
		r = llvm_alloca_store(r.type, id_str=None, init_value=r)

	t = x.left.type
	if not is_compared_bytewise(t):
		# по полям / по элементам (BUG#26), см. eq_helper
		eq = llvm_eval_aggregate_eq(l.type, l, r)
		if op == HLIR_VALUE_OP_NE:
			return llvm_eval_binary('icmp eq', eq, LLValue.num(typeBool, 0))
		return eq

	# Теперь сравниваем значения по указателям и длине (memcmp)
	# (у VLA размер известен только при выполнении)
	if l.type.is_runtime_sized():
		sz = docast(_eval_sizeof_type(l.type), typeInt64)
	else:
		sz = LLValue.num(typeInt64, layout.size_of(l.type))

	return llvm_memcmp(op, l, r, sz)


def do_eval_shl(x: Value) -> LLValue:
	if x.is_immediate():
		return do_eval_literal(x)

	# Composite objects comparison (see below)
	# requires not value, just ADR of value (!)
	l = do_reval(x.left)
	r = do_reval(x.right)
	r = docast(r, l.type)

	return llvm_eval_binary('shl', l, r, x)


def do_eval_shr(x: Value) -> LLValue:
	if x.is_immediate():
		return do_eval_literal(x)

	# Composite objects comparison (see below)
	# requires not value, just ADR of value (!)
	l = do_reval(x.left)
	r = do_reval(x.right)
	r = docast(r, l.type)

	opcode = 'ashr' if l.type.is_signed() else 'lshr'
	return llvm_eval_binary(opcode, l, r, x)



def ll_malloc(res_type: Type, obj_type: Type) -> LLValue:
	obj_sz = _eval_sizeof_type(obj_type)
	return ll_malloc_sz(res_type, obj_sz)


def ll_malloc_sz(t: Type, llsz: LLValue) -> LLValue:
	use('use_malloc')
	# %1 = call %table_Table* @malloc(%Int32 8)
	lv = reg_new(t)
	instr_add(LInstrCall(lv.reg, ltype(t), LValueSym('malloc'), [lop(llsz)]))
	return lv


def do_eval_new(x):
	lv = ll_malloc(x.type, x.value.type)
	val = do_reval(x.value)
	llvm_store(lv, val)
	return lv


def do_eval_deref(x: Value) -> LLValue:
	ptr_val = do_reval(x.value)
	return deref(ptr_val)


def do_eval_ref(v: Value) -> LLValue:
	ve = do_eval(v.value)
	nv = copy.copy(ve)
	nv.is_adr = False
	return nv


# аргумент, попавший в `...`, C расширяет сам (default argument promotion):
# float -> double, всё целое уже int -> int. Вызываемая сторона читает его
# через va_arg именно такой ширины, поэтому в IR расширяем явно, как clang
# (BUG#12)
def llvm_promote_variadic_arg(arg: LLValue, t: Type) -> LLValue:
	if t.is_float():
		if t.width < typeFloat64.width:
			return llvm_cast('fpext', arg, typeFloat64)
		return arg

	kind = {abi.PASSING_SIGNEXT: 'sext', abi.PASSING_ZEROEXT: 'zext'}.get(abi.param_passing(t))
	if kind != None:
		return llvm_cast(kind, arg, type_int_create(width=INTEGER_WIDTH))

	return arg


# Аргумент в том виде, в каком его ждет вызываемая функция
def eval_arg(value: Value, t: Type) -> LLValue:
	passing = abi.param_passing(t)
	if passing == abi.PASSING_INDIRECT:
		return eval_arg_by_pointer(value, t)
	arg = do_reval_as(value, t)
	if passing == abi.PASSING_RECORD_REGS:
		return record_to_regs(arg, t)
	return arg


# Запись, которая едет в регистрах (abi.PASSING_RECORD_REGS), меняет вид через
# слот в памяти: другого способа переложить ее байты у LLVM нет
#	store %I3 %v, ptr %.tmp1
#	%1 = load %I3.regs, ptr %.tmp1
# Слот - типа регистров: он не меньше записи и выровнен не хуже
#	%p = alloca %I3               ; 12 байт, а store %I3.regs пишет 16
def record_to_regs(v: LLValue, t: Type) -> LLValue:
	slot = llvm_alloca(record_regs_type(t))
	llvm_store(slot, v)
	return llvm_load(slot)


# Возвращает слот: к полям обращаются прямо в нем, как в обычной записи
#	store %I3.regs %v, ptr %p
#	%1 = getelementptr %I3, ptr %p, i32 0, i32 1
def regs_to_record(v: LLValue, t: Type, id_str=None) -> LLValue:
	slot = llvm_alloca(v.type, id_str=id_str)
	llvm_store(slot, v)
	return slot_as(slot, t)


# тот же слот, будто в нем значение типа t
def slot_as(slot: LLValue, t: Type) -> LLValue:
	p = copy.copy(slot)
	p.type = t
	return p


# Тип, в котором запись t едет через вызов.  У именованной записи он тоже
# с именем, чтобы в сигнатуре было видно, что это за запись:
#	%I3.regs = type [2 x %Nat64]
#	define %Int32 @f(%I3.regs %__v)
# Определение печатаем перед первой функцией, которой оно нужно
def record_regs_type(t: Type) -> Type:
	rt = regs_type(abi.record_regs(t))
	record_name = get_id_str(t)
	if record_name == None:
		return rt

	name = quote_id(record_name.strip('"') + '.regs')
	if name not in printed_regs_types:
		printed_regs_types.add(name)
		module_add(LTypeDef(name, ltype(rt)))
	rt.id = Id(name)
	rt.id.llvm_alias = name.strip('"')
	return rt


# Тип значения, которое LLVM разложит ровно по этим регистрам:
#	[int 64]            ->  i64
#	[int 64, int 64]    ->  [2 x i64]
#	[float 32 x 3]      ->  [3 x float]
#	[float 32]          ->  [1 x float]     ; голый float в `...` LLVM на -O2 теряет
def regs_type(regs) -> Type:
	reg = regs[0]
	if reg.kind == abi.REG_INT and len(regs) == 1:
		return type_nat_create(width=reg.bits)

	if reg.kind == abi.REG_FLOAT:
		t = type_float_create(width=reg.bits)
	else:
		t = type_nat_create(width=reg.bits)
	return TypeArray(t, volume=value_integer_create(len(regs)))


def do_eval_call(v: Value) -> LLValue:

	if v.is_immediate():
		return do_eval_literal(v)

	func = v.func
	ftype = func.type

	callee_type = ftype.to if ftype.is_pointer() else ftype
	nparams = len(callee_type.params)

	# eval all args
	args = []
	for i, a in enumerate(v.args):
		if i < nparams:
			arg = eval_arg(a.value, callee_type.params[i].type)
		else:
			arg = llvm_promote_variadic_arg(eval_arg(a.value, a.value.type), a.value.type)
		args.append(arg)

	# по указателю на функцию - тип самой функции
	ret_by_ptr = abi.is_result_passed_by_pointer(callee_type.to)

	result_slot = None
	if ret_by_ptr:
		comment("; alloca memory for return value")
		result_slot = llvm_alloca(callee_type.to)

	# eval func
	f = do_eval(func)

	if ftype.is_pointer():
		# pointer to array needs additional load
		f = llvm_dold(f)
		ftype = ftype.to

	to_unit = ftype.to.is_unit()


	# do call
	res = None
	ret_passing = abi.result_passing(ftype.to)
	if ret_passing == abi.PASSING_ARRAY_OUT:
		# адрес буфера известен и так, но номер результату нужен
		res = reg_new(TypePointer(ftype.to)).reg
	elif to_unit or ret_by_ptr:
		rv = LLValue.zero(ftype.to)
	else:
		rv = reg_new(passed_type(ftype.to, ret_passing))
		res = rv.reg

	if ftype.extra_args:
		ret = ltype_func(ftype)
	else:
		ret = ltype_func_ret(ftype)

	largs = [lop(a) for a in args]
	if ret_by_ptr:
		largs.insert(abi.result_ptr_param_position(callee_type), lop(result_slot))

	# у аргументов, попавших в `...`, атрибутов нет: zip их не достает
	for larg, ll_attrs in zip(largs, func_param_ll_attrs(callee_type)):
		larg.ll_attrs = ll_attrs

	instr_add(LInstrCall(res, ret, lval(f), largs, ret_ll_attrs=func_ret_ll_attrs(callee_type)))

	if ret_by_ptr:
		return result_slot

	if ret_passing == abi.PASSING_RECORD_REGS:
		return regs_to_record(rv, ftype.to)

	return rv




# Аргумент для abi.PASSING_INDIRECT: адрес значения типа t.  Литерал и
# значение в регистре кладем во временный слот.  Лежащий в памяти массив
# отдаем как есть (копию снимет вызываемая функция), а запись копируем:
# C-функция вправе писать прямо в нее
def eval_arg_by_pointer(value: Value, t: Type) -> LLValue:
	if is_aggregate_literal(value):
		tmp = llvm_alloca(t)
		llvm_store_value(tmp, value, t)
		return tmp

	# у результата вызова слот и так свой
	if t.is_record() and not value.is_call():
		tmp = llvm_alloca(t)
		llvm_store_value(tmp, value, t)
		return tmp

	v = do_eval(value)
	if not v.is_adr:
		v = llvm_alloca_store(v.type, init_value=v)

	p = llvm_cast('bitcast', v, TypePointer(t))
	p.type = t
	p.is_adr = True
	return p


def do_eval_index(x: Value) -> LLValue:
	if x.is_immediate():
		return do_eval_literal(x)

	left, indexes = _eval_index_chain(x)

	# массив пришел значением в регистре (поле записи, возвращенной по
	# значению): адреса у него нет, а getelementptr нужен адрес (BUG#101)
	if by_value(left): #and not is_global_context():
		# индексы extractvalue - только константы: 'extractvalue %T %a, %5' - невалидный IR
		if all(i.kind == 'num' for i in indexes):
			return llvm_extractvalue(left, x.type, [int(i.asset) for i in indexes])
		left = llvm_alloca_store(left.type, init_value=left)

	# GEP - адрес элемента массива, на который указываешь
	et = _element_type(left.type)
	if et.is_runtime_sized():
		return do_eval_index_vla(left, et, indexes)

	indexes = (llvm_value_num_zero,) + indexes
	return llvm_gep(left, left.type, indexes, left.type, et)



# Индексы VLA сводятся в одно смещение в единицах корневого типа массива
# (GEP шагает по sizeof(rootType)):
#   a[i][j]  ->  gep rootType, ptr %a, (i * step0 + j * step1)
def do_eval_index_vla(left: LLValue, array_type: Type, indexes) -> LLValue:
	root_type = array_type.get_array_root()

	full_offset = LLValue.zero(vla_size_type())
	for i in indexes:
		# шаги посчитаны в Size, индекс приводим к нему же (BUG#108)
		step_index = vla_size(i)
		# тип среза с run-time границами через handleVLA не проходил,
		# и шага у его элемента может не быть (BUG#76)
		handleVLA(array_type.of)
		step = array_type.of.runtimeSizeRoots
		offset = llvm_eval_binary('mul', step_index, step)
		full_offset = llvm_eval_binary('add', full_offset, offset)
		array_type = array_type.of

	return llvm_gep(left, left.type, [full_offset], left.type, root_type)


def do_eval_slice(x: Value) -> LLValue:
	if x.is_immediate():
		return do_eval_literal(x)

	array = do_eval(x.left)
	array_type = array.type
	if array_type.is_pointer():
		array = llvm_dold(array)
		array_type = array_type.to
	else:
		# массив в регистре - кладем его в память, тк срезу нужен адрес его первого элемента:
		# `f().items[1:3]`, f возвращает запись по значению (BUG#101)
		if not array.is_adr:
			array = llvm_alloca_store(array_type, init_value=array)

	# границы - после left: `get()[at(1, 2):at(2, 4)]` вызывает get первой
	index_from = do_reval(x.index_from)
	index_to = do_reval(x.index_to)

	# Каждая граница вычисляется ровно один раз, и длина берется из их
	# значений, а не из выражения `to - from` в x.type.volume, которое
	# иначе пересчитывалось бы при каждом обращении к длине (BUG#100):
	#   row[at(1, 2):at(2, 4)] = v   // было: 1 3 4 2 1 2 1, нужно: 1 2 3 4
	if x.type.is_vla():
		volume = llvm_eval_binary('sub', vla_size(index_to), vla_size(index_from))
		frozen_vla_volumes[id(x.type)] = volume

	indexes = (llvm_value_num_zero, index_from)
	ptr_to_item = llvm_gep(array, array_type, indexes, array_type.of, array_type)
	pnv = llvm_cast("bitcast", ptr_to_item, TypePointer(x.type))
	pnv.is_adr = True
	return pnv


def by_value(x: LLValue):
	return not (x.is_adr or x.type.is_pointer())


# поле записи по цепочке номеров полей: [1, 0] → rec.b.a
# запись по значению - extractvalue, по адресу - GEP
def field_get(left: LLValue, indexes: list[int]) -> LLValue:
	result_type = left.type
	et = _element_type(left.type)

	if by_value(left):
		return llvm_extractvalue(left, result_type, indexes)

	# когда обращаемся к структуре через указатель
	# первый индекс GEP должен быть 0
	gep_indexes = [llvm_value_num_zero] + [LLValue.num(typeInt32, i) for i in indexes]
	return llvm_gep(left, left.type, gep_indexes, result_type, et)


def access(x: Value):
	i = x.field

	# разыменовываем указатель на массив по умолчанию сами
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


def do_eval_access(x: Value) -> LLValue:
	#warning("do_eval_access()", x.ti)
	if is_folded_field(x):
		return do_eval_literal(x)

	left, fields = access(x)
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
				left = field_get(left, indexes)
				indexes = []
			left = union_field_adr(left, rec_type, f)
		else:
			indexes.append(f.field_no)
		rec_type = f.type

	if len(indexes) == 0:
		return left
	return field_get(left, indexes)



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
	assert(isinstance(x, LLValue))
	return x.is_adr or x.type.is_pointer()


def cons_composite_from_composite(to_type: Type, value: Value, ti) -> LLValue:
	#info("cons_composite_from_composite", ti)
	v = do_eval(value)

	if is_global_context():
		# не можем приводить глобально (used!)
		return v

	if not v.is_adr and str_type(v.type) != str_type(to_type):
		# значение пришло в регистре (результат вызова и т.п.) под чужим
		# LLVM-именем: адреса у него нет, так что кладем его во временный
		# слот и дальше идем общим путем через адрес (BUG#47)
		v = llvm_alloca_store(v.type, init_value=v)

	if v.is_adr:
		# received not value but it address (formally pointer)
		comment("\n; -- cons_composite_from_composite_by_adr --")
		casted_ptr = llvm_cast("bitcast", v, TypePointer(to_type))
		casted_ptr.type = to_type
		casted_ptr.is_adr = True
		llv = llvm_load(casted_ptr)
		comment("\n; -- end cons_composite_from_composite_by_adr --")
		return llv

	# значение в регистре и уже под нужным LLVM-именем
	return v



# Записи с одинаковыми полями, но разной раскладкой (@layout) - разные
# LLVM-структуры (не совпадают побайтово), так что bitcast+load
# (cons_composite_from_composite, ниже) читал бы поля не по тем смещениям
# - см. BUG#73 и do_cvalue_cast_layout в backend/c11.py. Перекладываем
# поля по значению: читаем каждое поле источника по имени и складываем
# литерал целевого типа, а его раскладку в регистре посчитает do_eval_record
def cons_record_repack_layout(to_type: Type, value: Value, ti) -> LLValue:
	items = []
	for field_to in to_type.fields:
		field_from = TypeRecord.record_field_get(value.type, field_to.id.str)
		assert(field_from != None)
		access = ValueAccessRecord(field_from.type, value, field_from, ti=ti)
		items.append(Initializer(field_to.id, access, ti=ti))

	nv = ValueRecord(to_type, items, ti=ti)
	return do_eval_record(nv)


def eval_cons_record(x: Value) -> LLValue:
	value = x.value
	from_type = value.type
	to_type = x.type

	if x.asset != None:
		return do_eval_literal(x)

	if from_type.is_record() and from_type.is_concretic():
		if from_type.layout != to_type.layout:
			return cons_record_repack_layout(to_type, value, x.ti)

	# Cm имеет структурную систему типов, тогда как llvm - номинативную
	# приведение структуры к структуре по значению не поддерживается LLVM
	# поэтому делаем его специально
	return cons_composite_from_composite(to_type, value, x.ti)



def eval_cons_array(x: Value) -> LLValue:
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
# (он в entry-блоке, см. place_temps) и отдаем его адрес, как у переменной
#	memcpy(%.tmp1, %a, M*sizeof(T)) ; хвост - llvm_fill_default
# Записываемое в память (`var b = [N]T a`) идет мимо слота, сразу в
# приемник (llvm_store_widening из llvm_store_value)
def eval_array_widening(x: Value) -> LLValue:
	tmp = llvm_alloca(x.type)
	llvm_store_widening(tmp, x, x.type, may_overlap=False)
	return tmp



def eval_cons_or(x):
	return 1/0


def vla_size_type():
	return typeSize


def vla_size(v: LLValue) -> LLValue:
	sizeType = vla_size_type()
	if v.kind == 'num':
		return LLValue.num(sizeType, v.asset)
	return docast(v, sizeType)


# Границы VLA, снятые на месте объявления (_freeze_vla_volumes):
# id(TypeArray) -> регистр.  По объекту типа: у `type A = [n]Int32`
# и у `var a: A` уровень один и тот же. Сюда же срез кладет свою длину,
# посчитанную один раз из границ (do_eval_slice)
frozen_vla_volumes = {}


# Объем массива в Size; у VLA - значение, снятое при объявлении типа,
# если оно было (см. _freeze_vla_volumes)
def vla_volume(t: Type) -> LLValue:
	if id(t) in frozen_vla_volumes:
		return frozen_vla_volumes[id(t)]
	return vla_size(do_reval(t.volume))


# В C, а значит и у нас, границы VLA вычисляются один раз, когда
# выполняется объявление типа, переменной или константы, а дальше
# sizeof, lengthof и индексация берут их оттуда: после
# `type A = [n]Int32; n = 0` размер A не меняется. Здесь значение каждой
# еще не зафиксированной границы считается на месте объявления, и дальше
# handleVLA строит размеры из него. Объявление доминирует над всеми
# использованиями в своей области видимости, так что регистр годится.
# Уровни, уже зафиксированные своим `type` (`var a: A`), не трогаем. BUG#110
def _freeze_vla_volumes(t):
	while t.is_array() or t.is_pointer():
		if t.is_pointer():
			t = t.to
			continue
		if t.is_vla() and not id(t) in frozen_vla_volumes:
			frozen_vla_volumes[id(t)] = vla_size(do_reval(t.volume))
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
# берутся из frozen_vla_volumes, так что пересчет - это только умножения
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
			runtimeSizeRoots = LLValue.num(sizeType, 1)
			runtimeVolume = LLValue.num(sizeType, 1)

		runtimeSizeBytes = llvm_eval_binary('mul', runtimeVolume, t.of.runtimeSizeBytes)

	else:
		# Если встретили указатель - перешагиваем и идем дальше
		if t.is_pointer():
			handleVLA(t.to)

		runtimeSizeBytes = LLValue.num(sizeType, layout.size_of(t))
		runtimeSizeRoots = LLValue.num(sizeType, 1)
		runtimeVolume = LLValue.num(sizeType, 1)

	t.runtimeSizeRoots = runtimeSizeRoots
	t.runtimeSizeBytes = runtimeSizeBytes
	t.runtimeVolume = runtimeVolume
	return


def do_eval_cons_pointer_to_array(x: Value) -> LLValue:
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
# на этапе свертки (см. semantic/cons/fixed.py), здесь только печатаем число
def do_eval_cons_fixed(x: Value) -> LLValue:
	return LLValue.num(x.type, x.asset)



# Обратная сторона: снимаем масштаб. Рантайм-библиотеки у этого бэкенда
# нет, поэтому то, что в C11 делают __fixedX_to_{int,float}, печатаем
# инструкциями. WordX сюда не попадает - ему нужно сырое хранилище
def do_eval_from_fixed(x: Value) -> LLValue:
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
		scale = LLValue.num(wide, float(1 << from_type.fraction))
		if wide is type:
			return llvm_eval_binary('fdiv', f, scale, x)
		q = llvm_eval_binary('fdiv', f, scale)
		return llvm_cast('fptrunc', q, type)

	# (!) делим в ширине ИСТОЧНИКА: сузить раньше деления - потерять
	# целую часть. sdiv, как и '/' в C, отбрасывает дробь к нулю
	scale = LLValue.num(from_type, 1 << from_type.fraction)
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
def llvm_abs(v: LLValue, type: Type) -> LLValue:
	if type.is_float():
		zero = LLValue.num(type, 0.0)
		neg = llvm_eval_binary('fcmp olt', v, zero, ValueUndefined(typeBool))
		nv = llvm_eval_binary('fsub', zero, v)
		return llvm_select(neg, nv, v, type)
	zero = LLValue.num(type, 0)
	neg = llvm_eval_binary('icmp slt', v, zero, ValueUndefined(typeBool))
	nv = llvm_eval_binary('sub', zero, v)
	return llvm_select(neg, nv, v, type)



# Округление к ближайшему, половина - от нуля: прибавляем половину
# младшего разряда ДО отбрасывания дроби. Знак половины берем по знаку
# операнда, иначе у отрицательных округление уедет к минус бесконечности
def llvm_bias_half_away(v: LLValue, type: Type, half) -> LLValue:
	zero = LLValue.num(type, 0.0 if type.is_float() else 0)
	cmp_op = 'fcmp olt' if type.is_float() else 'icmp slt'
	neg = llvm_eval_binary(cmp_op, v, zero, ValueUndefined(typeBool))
	bias = llvm_select(neg,
		LLValue.num(type, -half),
		LLValue.num(type, half), type)
	add_op = 'fadd' if type.is_float() else 'add'
	return llvm_eval_binary(add_op, v, bias)



# Перенос двоичной точки между разными @fraction - то, что в C11 делает
# __fixed_rescale
def do_eval_fixed_rescale(v: LLValue, from_type: Type, type: Type, x: Value) -> LLValue:
	if type.fraction == from_type.fraction:
		# точка на месте, остается только ширина
		return docast(v, type)

	if type.fraction > from_type.fraction:
		# точный сдвиг влево, округлять нечего. Ширину меняем ДО
		# него, иначе старшие биты уедут еще до расширения
		iv = v if type.width == from_type.width else docast(v, type)
		k = LLValue.num(type, 1 << (type.fraction - from_type.fraction))
		return llvm_eval_binary('mul', iv, k, x)

	# (!) сужение считаем в ширине ИСТОЧНИКА: урезать до переноса
	# точки нельзя, целая часть уедет
	d = 1 << (from_type.fraction - type.fraction)
	biased = llvm_bias_half_away(v, from_type, d // 2)
	q = llvm_eval_binary('sdiv', biased, LLValue.num(from_type, d))

	if type.width == from_type.width:
		return q
	return docast(q, type)



# Зеркало do_eval_from_fixed: накладываем масштаб. То, что в C11 делают
# __fixedX_from_* и __fixed_rescale, здесь печатается инструкциями.
# WordX сюда не попадает - он отдает сырое хранилище как есть
def do_eval_to_fixed(x: Value) -> LLValue:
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
		scale = LLValue.num(wide, float(1 << type.fraction))
		f = llvm_eval_binary('fmul', v, scale)
		f = llvm_bias_half_away(f, wide, 0.5)
		return llvm_cast('fptosi', f, type)

	# целое: дробной части нет, масштаб - точное умножение.
	# Ширину опять же меняем первой
	iv = v if type.width == from_type.width else docast(v, type)
	scale = LLValue.num(type, 1 << type.fraction)
	return llvm_eval_binary('mul', iv, scale, x)



# FloatY <-> WordX: биты, а не число (docs/lang/value/cons.md). bitcast
# ходит только между равными ширинами, поэтому ширину меняем на стороне
# WordX - обычным WordY -> WordX (zext или trunc)
def do_eval_float_bits(x: Value) -> LLValue:
	if x.is_immediate():
		return do_eval_literal(x)

	v = do_reval(x.value)
	if x.type.is_word():
		bits = llvm_cast('bitcast', v, type_word_create(x.value.type.width))
		if bits.type.width == x.type.width:
			return bits
		return docast(bits, x.type)

	if v.type.width != x.type.width:
		v = docast(v, type_word_create(x.type.width))
	return llvm_cast('bitcast', v, x.type)



def do_eval_cons(x: Value) -> LLValue:
	#info("do_eval_cons", x.ti)
	value = x.value
	from_type = value.type
	type = x.type

	# свернутое значение hex-литерала - литералом цели:  Word8 0x000F
	if from_type.is_generic_word() and x.is_immediate() and x.asset != None:
		return do_eval_literal(x)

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
				return LLValue.string(string_id(x), x.type)

	elif type.is_array():
		return eval_cons_array(x)

	elif type.is_record():
		return eval_cons_record(x)

	elif type.is_char():
		if value.type.is_string():
			return do_eval_literal(x)

	elif type.is_unit():
		eval_discarded(value)
		return LLValue.zero(type)

	elif type.is_variant():
		return eval_cons_or(x)
	# anyNonZeroValue to Bool  ==  true  (!)
	# (the same as in C)
#	elif type.is_bool():
#		v = do_reval(value)
#		zero = LLValue.num(v.type, 0)
#		return llvm_eval_binary('icmp ne', v, zero, x)


	if value.is_immediate():
		# (!) не 'if x.asset:' - свернутый ноль (0, -0.0) в Python ложен
		if x.asset != None:
			# В случае Nat32 &x у нас занчение immediate
			# но нет asset тк это поздний imm
			if not type.is_pointer():
				return do_eval_literal(x)

	v = do_reval(value)


	if is_global_context():
		return v

	# Приводим immediate значение прямо по месту
	if value.is_immediate():
		return LLValue.inline_cast(type, v)

	return docast(v, type)



def docast(v: LLValue, to_type: Type) -> LLValue:
	if is_global_context():
		return LLValue.inline_cast(to_type, v)

	from_type = v.type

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


# Generic-строка доходит до бэкенда только элементом хранимой константы
# (do_eval_literal для прочих строк не зовется: их конструируют в *StrX).
# В памяти она - указатель на свои данные, как "ab" в C:
#   const words = ["ab", "x"]  ->  @words = constant [2 x ptr] [ptr @.str1, ptr @.str2]
def do_eval_string(x):
	global string_count
	key = id(x)
	if key not in string_ids:
		string_count += 1
		strid = '.str%d' % string_count
		string_ids[key] = strid
		width = align_bits_up(max(x.type.width, 8))
		codes = utf32_chars_to_utfx_cc(x.asset, width)
		string_globals.append(string_global_codes(strid, codes, width))
	return LLValue.string(string_ids[key], x.type)



def do_eval_array(v: Value) -> LLValue:
	if is_global_context():
		return do_eval_array_global(v)
	return do_eval_array_local(v)



def do_eval_array_global(v: Value) -> LLValue:
	#print("LWD<LAW<DLA<WLD<AWL<DLAW<DLWD")
	# сперва вычисляем все элементы массива в регистры
	# (кроме констант, они едут до последнего)
	items = []
	if not v.is_zero_bits():
		for item in v.asset:
			iv = do_reval(item)
			items.append(iv)

	return LLValue.array(items, v.type)



def do_eval_array_local(v: Value) -> LLValue:
	# если мы локальны то создадим иммутабельную структуру
	# с массивом (insertvalue):
	# %5 = insertvalue %Type24 zeroinitializer, %Int32 1, 0
	xv = LLValue.array([], v.type)

	# набиваем массив
	items = []
	i = 0
	while i < len(v.asset):
		item = v.asset[i]
		# нет смысла засовывать в 'массив по значению' нулевые элементы
		# тк он порождается из zeroinitializer и zero filled by default
		if not item.is_zero_bits():
			lliv = do_reval_as(item, v.type.of)
			xv = insertvalue(xv, lliv, i)
		i = i + 1

	return xv



# вычисляем значение-запись по месту
# просто высичлим все его элементы и завернем все в 'll_value'/'record'
def do_eval_record(v: Value) -> LLValue:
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
		return LLValue.record(items, rec_type)

	# local context

	xv = LLValue.record([], rec_type)

	# набиваем структуру
	for initializer in v.asset:
		# нет смысла засовывать в структуру по значению нулевые элементы
		# тк она порождается из zeroinitializer и по умолчанию заполнена нулями
		if not (initializer.value.is_zero_bits() or initializer.value.is_undefined()):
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


def do_eval_union(v: Value) -> LLValue:
	rec_type = v.type
	initializer = union_initializer(v)
	if initializer == None:
		return LLValue.zero(rec_type)

	field = TypeRecord.record_field_get(rec_type, initializer.id.str)
	rep = union_rep_field(rec_type)

	if is_global_context():
		if field is not rep:
			error("LLVM backend: a global union initialised through a field "
				"other than its most aligned one is not supported yet",
				v.ti)
		iv = do_reval(initializer.value)
		rv = LLValue.record([{'id': initializer.id, 'value': iv}], rec_type)
		rv.pad = union_pad(rec_type)
		return rv

	iv = do_reval(initializer.value)
	if field is rep:
		return insertvalue(LLValue.zero(rec_type), iv, 0)

	# поле не совпадает с тем, что стоит в типе: пишем его через память
	slot = llvm_alloca_store(rec_type, init_value=LLValue.zero(rec_type))
	llvm_store(union_field_adr(slot, rec_type, field), iv)
	return llvm_load(slot)



def do_eval_func(x: Value) -> LLValue:
	return LLValue.symbol(get_id_str(x), x.type)


def do_eval_var(x: Value) -> LLValue:
	id_str = get_id_str(x)

	if x.storage_class in (HLIR_VALUE_STORAGE_CLASS_LOCAL, HLIR_VALUE_STORAGE_CLASS_PARAM):
		y = locals_get(id_str)
	else:
		y = LLValue.symbol(id_str, x.type)

	y.is_adr = True
	return y



def do_eval_const(x: Value) -> LLValue:
	if x.storage_class in (HLIR_VALUE_STORAGE_CLASS_LOCAL, HLIR_VALUE_STORAGE_CLASS_PARAM):
		localname = get_id_str(x)
		y = locals_get(localname)
		return y

	# Хранимая константа (массив, запись) в функции берется по адресу, как
	# глобальная переменная; то, что известно при компиляции (`tbl[2]`,
	# `box.x`), semantic уже свернул.  В инициализаторе глобала нужно само
	# значение
	if not is_global_context() and is_stored_const(x):
		rv = LLValue.symbol(get_id_str(x), x.type)
		rv.is_adr = True
		return rv

	return do_eval(x.init_value)


def do_eval_bool(x: Value) -> LLValue:
	return LLValue.num(x.type, 1 if x.asset else 0)


def do_eval_literal(x: Value) -> LLValue:
	xt = x.type
	if xt.is_integer(): return LLValue.num(xt, x.asset)
	elif xt.is_rational(): return LLValue.num(xt, x.asset)  #TODO: FIXIT!
	elif xt.is_int() or xt.is_nat(): return LLValue.num(xt, x.asset)
	elif xt.is_float(): return LLValue.num(xt, -0.0 if x.is_negated_zero() else x.asset)
	elif xt.is_fixed(): return LLValue.num(xt, x.asset)
	elif xt.is_record(): return do_eval_record(x)
	elif xt.is_array(): return do_eval_array(x)
	elif xt.is_bool(): return do_eval_bool(x)
	elif xt.is_free_pointer(): return LLValue.num(xt, x.asset)
	elif xt.is_pointer(): return do_eval_pointer(x)
	elif xt.is_char(): return LLValue.num(xt, x.asset)
	elif xt.is_word(): return LLValue.num(xt, x.asset)
	elif xt.is_string(): return do_eval_string(x)
	#elif xt.is_enum(): return LLValue.num(xt, x.asset)
	else:
		error("do_eval_literal: unknown literal", x.ti)
		printer.value_dump(x)
		exit(1)


def do_eval_pointer(x: Value) -> LLValue:
	return LLValue.num(x.type, x.asset)


def do_eval_va_start(x: Value) -> LLValue:
	va_list = do_eval(x.va_list)
	return llvm_va_start(va_list)


def do_eval_va_arg(x: Value) -> LLValue:
	va_list = do_eval(x.va_list)
	return llvm_va_arg(va_list, x.type)


def do_eval_va_end(x: Value) -> LLValue:
	va_list = do_eval(x.va_list)
	return llvm_va_end(va_list)


def do_eval_va_copy(x: Value) -> LLValue:
	dst = do_eval(x.dst)
	src = do_eval(x.src)
	return llvm_va_copy(dst, src)


def do_eval_not2(v: Value, xor_msk) -> LLValue:
	#%10 = xor i32 %9, -1
	# or
	#%10 = xor i32 %9, 1
	ve = do_reval(v.value)
	minus_one = LLValue.num(v.type, xor_msk)
	return llvm_eval_binary('xor', ve, minus_one, v)


def do_eval_not(x: Value) -> LLValue:
	if x.value.type.is_bool():
		return do_eval_not2(x, xor_msk=1)
	# is word
	return do_eval_not2(x, xor_msk=-1)


def do_eval_neg(v: Value) -> LLValue:
	#%10 = sub i32 0, %9
	ve = do_reval(v.value)

	# FloatX: fneg, а не fsub 0.0, x - вычитание из +0.0 теряет знак
	# нуля (0.0 - 0.0 = +0.0), а -(+0.0) обязан быть -0.0
	if v.type.is_float():
		rv = reg_new(v.type)
		instr_add(LInstrFNeg(rv.reg, lop(ve)))
		return rv

	zero = LLValue.num(v.type, 0)
	return llvm_eval_binary('sub', zero, ve, v)


def do_eval_pos(v: Value) -> LLValue:
	return do_reval(v.value)


def _eval_sizeof_type(t):
	if t.is_runtime_sized():
		handleVLA(t)

		return t.runtimeSizeBytes
		# size = VLA_volume * sizeof(VLA_rootType)
		rs = layout.size_of(t.get_array_root())
		rootSize = LLValue.num(typeInt32, rs)
		size = llvm_eval_binary('mul', t.runtimeSizeRoots, rootSize)
		return size

	return LLValue.num(typeInt32, layout.size_of(t))


def do_eval_sizeof_value(x: Value) -> LLValue:
	return _eval_sizeof_type(x.ofvalue.type)

def do_eval_sizeof_type(x: Value) -> LLValue:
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


def do_eval(x: Value) -> LLValue:
	assert(isinstance(x, Value))

	if id(x) in eval_override:
		return eval_override[id(x)]

	# у generic-слова нет рантайма: оно всегда свернуто (см. do_value_shift_op)
	if x.type.is_generic_word() and x.is_immediate() and x.asset != None:
		return do_eval_literal(x)

	y = None
	if x.is_undefined(): y = value_undef(x)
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
		printer.value_dump(x)
		print(printer.str_type(x.type), end='')
		1 / 0
		return LLValue.zero(x.type)

	y.type = x.type
	y.ti = x.ti
	if y.is_adr and (x.is_access_record() or x.is_index()):
		y.volatile = is_volatile_place(x)

	return y



def do_eval_lengthof_type(x: Value) -> LLValue:
	t = x.oftype
	if t.is_vla():
		handleVLA(t)
		return t.runtimeVolume

	return LLValue.num(typeInt32, t.volume.asset)


def do_eval_lengthof_value(x: Value) -> LLValue:
	t = x.value.type
	if t.is_vla():
		handleVLA(t)
		return t.runtimeVolume

	return LLValue.num(typeInt32, t.volume.asset)




#
#
#

# Срез с границами времени исполнения в LLVM - `[0 x T]`, и load такого
# значения не читает ничего.  В приемник фиксированного размера его читаем
# типом приемника - C-бэкенд так же копирует sizeof приемника:
#   %q = bitcast [0 x i32]* %p to [3 x i32]* ; load [3 x i32], [3 x i32]* %q
# Приемник переменного размера копирует is_vla_copy
def do_reval_as(value: Value, t: Type) -> LLValue:
	if t.is_runtime_sized() or not value.type.is_runtime_sized():
		return do_reval(value)
	p = do_eval(value)
	q = llvm_cast('bitcast', p, TypePointer(t))
	q.type = t
	q.is_adr = True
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
def llvm_store_value(dst: LLValue, value: Value, t: Type, may_overlap=False):
	if is_aggregate_literal_store(dst, value, t):
		llvm_store_literal(dst, value, t, may_overlap)
		return

	# без временного слота, сразу в приемник
	if is_array_widening(value) and not is_volatile(dst) and layout.size_of(value.type) == layout.size_of(t):
		llvm_store_widening(dst, value, t, may_overlap)
		return

	vt = value.type
	if not (is_memory_copy_type(t) and is_memory_copy_type(vt) and layout.size_of(vt) == layout.size_of(t)):
		llvm_store(dst, do_reval_as(value, t))
		return

	src = do_eval(value)
	if not src.is_adr:
		llvm_store(dst, src)
		return

	volatile = is_volatile(src) or is_volatile(dst)
	size = LLValue.num(typeNat32, layout.size_of(t))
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
def is_aggregate_literal_store(dst: LLValue, value: Value, t: Type):
	if not is_aggregate_literal(value) or is_volatile(dst):
		return False
	return layout.size_of(value.type) == layout.size_of(t)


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
def llvm_store_literal(dst: LLValue, x: Value, t: Type, may_overlap):
	stores = []
	complete = collect_literal_stores(x, t, [], stores, may_overlap)
	if not complete:
		llvm_memzero(dst, LLValue.num(typeNat32, layout.size_of(t)))
	for path, item_type, v in stores:
		p = llvm_literal_item_ptr(dst, t, path)
		if isinstance(v, tuple):
			# хвост значений по умолчанию (см. collect_literal_stores)
			count, ti = v
			llvm_fill_default(p, item_type, count, ti)
		elif v.is_adr:
			size = LLValue.num(typeNat32, layout.size_of(item_type))
			llvm_memcpy(p, v, size, volatile=is_volatile(v))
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
		if count < 2 or x.asset[tail].is_zero_bits():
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
		if item.is_zero_bits():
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
def llvm_literal_item_ptr(dst: LLValue, t: Type, path) -> LLValue:
	p = dst
	pt = t
	for index, next_type in path:
		p = llvm_gep(p, pt, [llvm_value_num_zero, LLValue.num(typeInt32, index)], next_type, pt)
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
def llvm_fill_default(p: LLValue, et: Type, count, ti):
	es = layout.size_of(et)
	default = create_default_value(et, ti)
	if default.is_zero_bits():
		llvm_memzero(p, LLValue.num(typeNat32, count * es))
		return
	llvm_store_value(p, default, et)
	if count > 1:
		llvm_memfill(p, es, count)


# Элемент в p[0] размножается на count элементов по size байт: удвоением,
# за log2(count) memcpy - каждый копирует уже заполненную голову за нее
#	[a] -> [a a] -> [a a a a] -> [a a a a a a a a] ...
# Хелпер один на модуль, печатается после него (print_memfill_helper)
memfill_used = False

def llvm_memfill(p: LLValue, size, count):
	global memfill_used
	memfill_used = True
	p2 = llvm_cast('bitcast', p, typeFreePointer)
	instr_add(LInstrCall(None, VOID, LValueSym('__memfill'), [lop(p2), LOp(I32, LValueInt(size)), LOp(I32, LValueInt(count))]))


memfill_impl = """
define internal void @__memfill(ptr %dst, i32 %size, i32 %count) {
entry:
	%total = mul i32 %size, %count
	%start = icmp ult i32 %size, %total
	br i1 %start, label %loop, label %done
loop:
	%filled = phi i32 [%size, %entry], [%next, %loop]
	%rest = sub i32 %total, %filled
	%less = icmp ult i32 %filled, %rest
	%n = select i1 %less, i32 %filled, i32 %rest
	%to = getelementptr i8, ptr %dst, i32 %filled
	call void @llvm.memcpy.p0.p0.i32(ptr %to, ptr %dst, i32 %n, i1 0)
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
def llvm_store_widening(dst: LLValue, x: Value, t: Type, may_overlap):
	from_type = x.value.type
	src = do_eval(x.value)
	if not src.is_adr:
		# значение без адреса (результат вызова и т.п.)
		src = llvm_alloca_store(from_type, init_value=src)

	size = LLValue.num(typeNat32, layout.size_of(from_type))
	volatile = is_volatile(src)
	if may_overlap:
		llvm_memmove(dst, src, size, volatile=volatile)
	else:
		llvm_memcpy(dst, src, size, volatile=volatile)

	m = from_type.volume.asset
	n = t.volume.asset
	if n > m:
		p = llvm_gep(dst, t, [llvm_value_num_zero, LLValue.num(typeInt32, m)], t.of, t)
		llvm_fill_default(p, t.of, n - m, x.ti)


# Агрегат с адресом копируем memcpy уже после memset, но только если он
# не может лежать в самом приемнике; иначе читаем его в регистр заранее
def eval_literal_item(item: Value, t: Type, may_overlap) -> LLValue:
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
def llvm_copy_vla(dst: LLValue, t: Type, value: Value, may_overlap=False):
	src = do_eval(value)
	handleVLA(t)
	size = trim(t.runtimeSizeBytes, 32)
	if may_overlap:
		llvm_memmove(dst, src, size)
	else:
		llvm_memcpy(dst, src, size)


# Литерал в VLA (см. vla_literal_type) собираем своей длины во временном
# слоте (он в entry-блоке, так что цикл не растит стек), приемник обнуляем и
# копируем в него литерал построчно
def llvm_copy_vla_literal(dst: LLValue, t: Type, value: Value):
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
def llvm_copy_vla_literal_rows(dst: LLValue, src: LLValue, t: Type, lt: Type, guard: LLValue | None):
	if not t.of.is_runtime_sized():
		n = trim(vla_volume(t), 32)
		length = LLValue.num(typeNat32, lt.volume.asset)
		less = llvm_eval_binary('icmp ult', n, length, ValueUndefined(typeBool))
		count = llvm_select(less, n, length, typeNat32)
		if guard != None:
			count = llvm_select(guard, count, LLValue.num(typeNat32, 0), typeNat32)
		size = llvm_eval_binary('mul', count, LLValue.num(typeNat32, layout.size_of(t.of)))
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
			row_guard = llvm_eval_binary('icmp ult', LLValue.num(size_type, i), vla_volume(t), ValueUndefined(typeBool))
			if guard != None:
				row_guard = llvm_eval_binary('and', guard, row_guard)
		handleVLA(t.of)
		dst_offset = llvm_eval_binary('mul', LLValue.num(size_type, i), t.of.runtimeSizeBytes)
		src_offset = LLValue.num(size_type, i * layout.size_of(lt.of))
		row_dst = llvm_ptr_offset(dst, dst_offset)
		row_src = llvm_ptr_offset(src, src_offset)
		llvm_copy_vla_literal_rows(row_dst, row_src, t.of, lt.of, row_guard)
		i += 1


def llvm_ptr_offset(ptr: LLValue, offset: LLValue) -> LLValue:
	p = llvm_cast("ptrtoint", ptr, offset.type)
	p = llvm_eval_binary('add', p, offset)
	return llvm_cast("inttoptr", p, typeFreePointer)


def print_stmt_if(x):
	global fctx
	if_id = fctx['if_no']
	fctx['if_no'] = fctx['if_no'] + 1
	comment("\n; if_%d" % if_id)
	cv = do_reval(x.cond)

	then_block = block_new('then_%d' % if_id)
	endif_block = block_new('endif_%d' % if_id)
	else_block = endif_block
	if x.els != None:
		else_block = block_new('else_%d' % if_id)

	llvm_br(cv, then_block, else_block)

	llvm_label(then_block)
	print_stmt(x.then)
	llvm_jump(endif_block)

	if x.els != None:
		llvm_label(else_block)
		print_stmt(x.els)
		llvm_jump(endif_block)

	llvm_label(endif_block)


def print_stmt_while(x):
	global fctx
	old_while_id = fctx['cur_while_id']
	fctx['while_no'] = fctx['while_no'] + 1
	cur_while_id = fctx['while_no']
	fctx['cur_while_id'] = cur_while_id

	again_block = block_new('again_%d' % cur_while_id)
	break_block = block_new('break_%d' % cur_while_id)
	body_block = block_new('body_%d' % cur_while_id)
	fctx['loop_blocks'][cur_while_id] = (again_block, break_block)

	comment("\n; while_%d" % cur_while_id)
	llvm_jump(again_block)
	llvm_label(again_block)
	cv = do_reval(x.cond)
	llvm_br(cv, body_block, break_block)
	llvm_label(body_block)

	# A VLA's alloca stays where it is declared, so the stack it takes
	# must be given back on every exit from the body, or it piles up:
	#   ; body_1  %sp = stacksave ; ... alloca %Int32, %Size %n ...
	#             stackrestore(%sp) ; br label %<again_1>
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
	llvm_jump(again_block)
	llvm_label(break_block)
	fctx['cur_while_id'] = old_while_id


# stack of a VLA in the body of the current loop (see print_stmt_while)
def loop_stack_release():
	sp = fctx['loop_stackptr'].get(fctx['cur_while_id'])
	if sp != None:
		stackrestore(sp)


def print_stmt_again(x):
	global fctx
	again_block, break_block = fctx['loop_blocks'][fctx['cur_while_id']]
	loop_stack_release()
	llvm_jump(again_block)


def print_stmt_break(x):
	global fctx
	again_block, break_block = fctx['loop_blocks'][fctx['cur_while_id']]
	loop_stack_release()
	llvm_jump(break_block)


def print_stmt_return(x):
	# VLA stack needs no stackrestore here: `ret` frees the whole frame
	if x.value != None and not x.value.type.is_unit():
		to = fctx['func'].type.to
		if not abi.is_result_passed_by_pointer(to):
			v = do_reval_as(x.value, to)
			if abi.result_passing(to) == abi.PASSING_RECORD_REGS:
				v = record_to_regs(v, to)
			instr_add(LInstrRet(lop(v)))
			return None

		# буфер вызывающего может оказаться источником
		p2retval = LLValue.register(fctx['result_ptr'], TypePointer(to))
		llvm_store_value(p2retval, x.value, to, may_overlap=True)
		if abi.result_passing(to) == abi.PASSING_ARRAY_OUT:
			instr_add(LInstrRet(lop(p2retval)))
			return None

	instr_add(LInstrRet())
	return None



# Локальный `type`: печатать нечего, но границы VLA снимаются здесь.
# x.type - копия original_type, сделанная до freeze (Type.update), и
# снятую границу верхнего уровня ей нужно передать самим; уровни глубже
# у них общие
def print_stmt_def_type(x):
	t = x.original_type
	_freeze_vla_volumes(t)
	if x.type.is_array() and id(t) in frozen_vla_volumes:
		frozen_vla_volumes[id(x.type)] = frozen_vla_volumes[id(t)]


def print_stmt_var(x):
	var = x.value
	t = var.type
	id_str = get_id_str(var)

	_freeze_vla_volumes(t)

	if not t.contains_vla():
		alignment = layout.align_of(t)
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
		name = unique_slot_name(id_str, fctx['slot_names'])
		left = llvm_alloca(t, id_str=name, size=sz, alignment=layout.align_of(t))

	locals_add(id_str, left)
	if not t.contains_vla():
		dbg_declare(var.id.str, t, left, x.ti)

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
		if abi.is_result_passed_by_pointer(iv.func.type.to):
			v = do_eval_call(iv)
			# слот результата - свежий .tmpN этого вызова: называем по переменной
			#   %.tmp1 = alloca %Point   ->   %p = alloca %Point
			if v.kind == 'reg' and v.is_adr:
				v.reg.name = unique_slot_name(id_str, fctx['slot_names'])
			locals_add(id_str, v)
			dbg_spill(x.value.id.str, x.value.type, v, x.ti)
			return None

	_freeze_vla_volumes(x.value.type)

	# `let b = a` с VLA: своя копия на стеке, как у `var`
	is_literal = vla_literal_type(x.value.type, iv) != None
	if is_vla_copy(x.value.type, iv) or is_literal:
		t = x.value.type
		handleVLA(t)
		block_stack_mark()
		name = unique_slot_name(id_str, fctx['slot_names'])
		v = llvm_alloca(t.get_array_root(), id_str=name, size=t.runtimeSizeRoots, alignment=layout.align_of(t))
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
		dbg_literal(x.value.id.str, t, iv, x.ti)
		return None

	# массив или запись без VLA - в именованный слот
	if not t.contains_vla() and (t.is_sized_array() or t.is_record()):
		slot = llvm_alloca(t, id_str=id_str)
		llvm_store_value(slot, iv, t)
		locals_add(id_str, slot)
		dbg_declare(x.value.id.str, t, slot, x.ti)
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
		v = llvm_alloca_store(t, id_str=id_str, init_value=v)
	else:
		name_reg(v, id_str)

	locals_add(id_str, v)
	dbg_spill(x.value.id.str, x.value.type, v, x.ti)
	return None


# own_stack=False: the stack of the block's VLAs is given back by its
# owner - the loop (see print_stmt_while) or `ret` of the function
# own_scope=False: тело функции - область видимости самой функции,
# а не вложенный в нее блок (see debug.push_scope)
def print_stmt_block(s, own_stack=True, own_scope=True):
	scope = None
	if own_scope:
		scope = debug.push_scope(fctx['ir'], s.ti)
	locals_push()
	mark = {'own': own_stack, 'sp': None}
	fctx['block_marks'].append(mark)

	for stmt in s.stmts:
		print_stmt(stmt)

	fctx['block_marks'].pop()
	if mark['sp'] != None:
		stackrestore(mark['sp'])

	locals_pop()
	if own_scope:
		debug.pop_scope(fctx['ir'], scope)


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
	text = "\n" * x.nl
	if isinstance(x, StmtCommentLine):
		text += "\n".join(str_indent() + ";" + line for line in x.lines)
	elif isinstance(x, StmtCommentBlock):
		text += ";" + x.text.replace('\n', '\n;')
	comment(text)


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

	reg = None
	if len(x.outputs) > 0:
		# у нас есть output значит будет возврат значения
		reg = LValueReg()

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

	rv = None
	if len(outs) == 0:
		ret = VOID
	elif len(outs) == 1:
		# если возврат один он идет как есть
		rt = outs[0].type
		rv = LLValue.register(reg, rt)
		ret = ltype(rt)
	else:
		# если возвратов несколько
		# они возвращаются завернутые в структуру
		fields = []
		for o in outs:
			field_type = o.type
			id = Id('<noname>')
			f = Field(id, field_type, init_value=ValueUndefined(field_type), ti=x.ti)
			fields.append(f)

		rt = TypeRecord(fields)
		rv = LLValue.register(reg, rt)
		ret = ltype(rt)

	instr_add(LInstrAsm(reg, ret, asm_text, specs, [lop(a) for a in args]))

	if len(outs) == 1:
		llvm_store(outs[0], rv)
	elif len(outs) > 1:
		n = 0
		for o in outs:
			extracted_rv = extractvalue(rv, o.type, n)
			llvm_store(o, extracted_rv)
			n = n + 1
		pass



def print_stmt(x):
	assert(isinstance(x, Stmt))
	if x.is_stmt_block() or x.is_stmt_comment():
		return print_stmt_(x)
	loc = debug.set_loc(fctx['ir'], x.ti)
	print_stmt_(x)
	debug.restore_loc(fctx['ir'], loc)


def print_stmt_(x):
	if x.is_stmt_block(): print_stmt_block(x)
	elif x.is_stmt_value_expr(): eval_discarded(x.value)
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
	else: out("\n%s<stmt %s>" % (str_indent(), str(x)))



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


# параметры функции: [(LType, имя)], с указателем на результат
# (abi.result_ptr_param_position): безымянный регистр result_ptr (%0) или, в декларации, имя '0'
def func_params(ftype, result_ptr=None):
	# here can be a pointer to function
	if ftype.is_pointer():
		ftype = ftype.to

	params = []
	for param in ftype.params:
		passing = abi.param_passing(param.type)
		t = ltype(passed_type(param.type, passing))
		if passing == abi.PASSING_INDIRECT:
			t = LTypePtr(t)
		name = get_id_str(param)
		if param_needs_holder(param.type):
			name = '__' + name
		params.append((t, name))

	if abi.is_result_passed_by_pointer(ftype.to):
		params.insert(abi.result_ptr_param_position(ftype), (LTypePtr(ltype(ftype.to)), result_ptr or '0'))

	return params


# Тип, которым значение типа t проходит через вызов
def passed_type(t, passing):
	if passing == abi.PASSING_RECORD_REGS:
		return record_regs_type(t)
	return t


# Атрибуты параметров, по одному на каждый из func_params()
def func_param_ll_attrs(ftype):
	ll_attrs = [ext_ll_attr(abi.param_passing(param.type)) for param in ftype.params]
	if abi.is_result_passed_by_pointer(ftype.to):
		# C ждет адрес записи-результата в своем регистре (x8 на AArch64), и
		# LLVM кладет его туда только по sret.  Буфер массива - обычный указатель
		is_sret = abi.result_passing(ftype.to) == abi.PASSING_SRET
		attr = 'sret(%s)' % ltype(ftype.to).render() if is_sret else ''
		ll_attrs.insert(abi.result_ptr_param_position(ftype), attr)
	return ll_attrs


def func_ret_ll_attrs(ftype):
	return ext_ll_attr(abi.result_passing(ftype.to))


def ext_ll_attr(passing):
	return {abi.PASSING_SIGNEXT: 'signext', abi.PASSING_ZEROEXT: 'zeroext'}.get(passing, '')


def ltype_func_ret(ftype):
	passing = abi.result_passing(ftype.to)
	if passing == abi.PASSING_ARRAY_OUT:
		return LTypePtr(ltype(ftype.to))
	if passing in (abi.PASSING_NOVALUE, abi.PASSING_SRET):
		return LTypeVoid()
	return ltype(passed_type(ftype.to, passing))


def ltype_func(t):
	params = [pt for pt, name in func_params(t)]
	return LTypeFunc(ltype_func_ret(t), params, t.extra_args)


def str_type_func(t):
	return ltype_func(t).render()


def func_signature(ftype, idStr, result_ptr=None):
	return LSignature(ltype_func_ret(ftype), idStr, func_params(ftype, result_ptr), ftype.extra_args,
		param_ll_attrs=func_param_ll_attrs(ftype), ret_ll_attrs=func_ret_ll_attrs(ftype))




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
# Элемент - имя символа
used_symbols = []

def note_used(x, idStr):
	if x.hasAttribute('used') and not x.hasAttribute('extern'):
		used_symbols.append(idStr)

def print_llvm_used():
	if used_symbols == []:
		return
	items = []
	for name in used_symbols:
		items.append(LOp(PTR8, LValueSym(name)))
	t = LTypeArray(len(items), PTR8)
	module_add(LGlobal("llvm.used", "appending", "global", t, LValueArray(items), "llvm.metadata"))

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

	module_add(LDeclare(get_linkage(x, is_decl=True), func_signature(fn.type, str)))



def print_def_func(x):
	fn = x.value
	ftype = fn.type

	if x.stmt == None:
		return print_decl_func(x)

	note_used(x, get_id_str(fn))

	# print local typedefs
	# Они печатаются на уровне модуля как %<func>.<name>, и одноименные
	# типы из разных блоков функции различаем суффиксом, как и слоты:
	# main.T, main.T.2, ... Имя хранит id, общий у определения и самого
	# типа, так что его подхватят и все упоминания типа (BUG#113)
	taken = set()
	for typedef in fn.typedefs:
		name = fn.id.str + '.' + typedef.id.str
		local_type_names[id(typedef.id)] = unique_slot_name(name, taken)
		print_def_type(typedef)

	for funcdef in fn.funcs:
		print_def_func(funcdef)

	fctx = {
		'func': fn,  # cfunc

		'if_no': 0,
		'while_no': 0,
		'cur_while_id': 0,


		# map for local lets & vars
		# <id> => <llvm_value>
		'locals': [],

		# while id => slot with the stack mark taken on entering its body
		# (see print_stmt_while)
		'loop_stackptr': {},

		# while id => (again, break) - its LBlocks (see print_stmt_while)
		'loop_blocks': {},

		# a mark per open block, innermost last (see block_stack_mark)
		'block_marks': [],

		# имена, уже занятые слотами и параметрами (see unique_slot_name)
		'slot_names': set(),

		# дерево функции (see print_function)
		'ir': LFunction(),
	}

	fctx_push(fctx)
	locals_push()

	ir = fctx['ir']
	ir.linkage = get_linkage(x)
	# адрес результата - один из параметров (see abi.result_ptr_param_position)
	fctx['result_ptr'] = LValueReg() if abi.is_result_passed_by_pointer(ftype.to) else None
	ir.signature = func_signature(ftype, get_id_str(fn), fctx['result_ptr'])
	debug.subprogram(ir, fn.id.str, x.ti, ftype)


	if x.hasAttribute('inlinehint'):
		ir.ll_attrs.append("inlinehint")
	if x.hasAttribute('inline'):
		ir.ll_attrs.append("alwaysinline")
	if x.hasAttribute('noinline'):
		ir.ll_attrs.append("noinline")

	# после атрибутов функции, перед телом:
	#   define internal %Int32 @f() noinline section ".fast" align 16 {
	if x.hasAttribute('section'):
		ir.ll_attrs.append("section \"%s\"" % x.getAttribute('section').asset)
	if x.hasAttribute('alignment'):
		ir.ll_attrs.append("align %d" % x.getAttribute('alignment').asset)

	#
	# Добавляем параметры в локальную таблицу
	#

	params = ftype.params
	for param in params:
		param_id = get_id_str(param)

		if param.type.is_va_list():
			# see: p216
			continue

		localObject = LLValue.register(param_id, param.type)

		# The body sees the holder allocated below, which is an address —
		# not the incoming value.
		if param_needs_holder(param.type):
			localObject.is_adr = True

		locals_add(param_id, localObject)


	fctx['ir'].add_block()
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
			loadedParam = LLValue.register(reg, ptype)


			passing = abi.param_passing(ptype)
			if passing == abi.PASSING_RECORD_REGS:
				loadedParam.type = passed_type(ptype, passing)
				regs_to_record(loadedParam, ptype, id_str=paramId)
				continue

			# Выделяем память под значение
			pholder = llvm_alloca(ptype, id_str=paramId)
			# сохраняем переданное по значению составное значение в выделенный
			# выше "регистр" - теперь это локальная копия, и далее работать
			# будем только с ней (у нее, в отличие от параметра, есть адрес)
			if passing == abi.PASSING_INDIRECT:
				loadedParam.is_adr = True
				size = LLValue.num(typeNat32, layout.size_of(ptype))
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

			va_list_param = LOp(ltype(last_param.type), LValueReg(va_list_param_id))
			instr_add(LInstrStore(va_list_param, lop(va_list_srorage)))

			# 3. добваляем в локалы именно указатель на эту переменную
			# но называем ее именем самого параметра
			# чтобы при обращении __va_arg va (будто к параметру va)
			# генерировался %2 = va_arg i8** %1, i32 (обращ. к указ. на лок. перем.)
			locals_add(va_list_param_id, va_list_srorage)

	# -g: параметры видны отладчику
	for i, param in enumerate(params):
		if not param.type.is_va_list():
			ti = param.ti if param.ti != None else x.ti
			dbg_spill(param.id.str, param.type, locals_get(get_id_str(param)), ti, arg=i + 1)

	fctx['temps'] = []

	print_stmt_block(x.stmt, own_stack=False, own_scope=False)

	# неявный `ret` - на строке `}` тела, как у clang: иначе отладчик в
	# конце функции прыгает назад, на строку ее заголовка
	def return_default_value():
		from hlir.values import create_default_value
		debug.set_loc(fctx['ir'], x.stmt.end_ti)
		print_stmt_return(StmtReturn(create_default_value(ftype.to, ti=x.ti), ti=x.ti))

	if len(x.stmt.stmts) > 0:
		if not x.stmt.stmts[-1].is_stmt_return():
			return_default_value()
	else:
		return_default_value()

	place_temps()

	indent_down()
	print_function()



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

# напечатанные имена из record_regs_type()
printed_regs_types = set()

def print_def_type(x):
	xtype = x.original_type
	if xtype.is_opaque():
		# псевдоним @extern типа, см. str_type
		if x.type.origin is not x.type:
			return
	# псевдоним Unit нигде не хранится, и имя ему не нужно:
	#   type Nothing = Unit   ->   %Nothing = type %void   // LLVM: undefined type
	if xtype.is_unit():
		return
	id_str = get_id_str(x.type)
	if xtype.is_opaque():
		# @extern type: устройство неизвестно
		lt = LTypeOpaque()
	elif xtype.is_record():
		# не печатаем имя а печатаем саму структуру
		# тк LLVM дает ошибку на запись вида
		# %Struct1 = type %Struct2; Error, wtf?
		lt = ltype_record(xtype)
	else:
		lt = ltype(xtype)
	typedef = LTypeDef(id_str, lt)

	tt = typedef.render()
	if printed_types.get(id_str) == tt:
		return
	printed_types[id_str] = tt

	module_add(typedef)



def print_def_var(x, as_extern=False):
	is_extern = x.hasAttribute('extern') or as_extern

	#mods = ['global', 'constant']
	mod = 'global'

	var = x.value
	if not is_extern:
		note_used(x, get_id_str(var))
	if as_extern:
		# у глобала без инициализатора линковка обязательно 'external':
		# `@x = global T` без значения LLVM не принимает
		linkage = "external"
	else:
		linkage = get_linkage(x)

	init = None
	if not is_extern:
		if not x.init_value.is_undefined():
			init = lval(do_eval(x.init_value))
		else:
			init = LValueZero()

	section, alignment = placement(x, as_extern)
	g = LGlobal(get_id_str(var), linkage, mod, ltype(var.type), init, section, alignment)
	if not is_extern:
		debug.global_var(g, var.id.str, var.type, x.ti)
	module_add(g)


# (section, alignment) глобала (var или const): `, section "..."` и
# `, align N` после его значения
def placement(x, as_extern):
	section = None
	alignment = 0

	# секция - свойство определения, а не ссылки на чужой символ
	if x.hasAttribute('section') and not as_extern:
		section = x.getAttribute('section').asset

	if x.hasAttribute('alignment'):
		alignment = x.getAttribute('alignment').asset

	return section, alignment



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
		string_ids[id(string)] = id_str
		section, alignment = placement(x, as_extern)
		g = string_global(id_str, string, width, linkage, section, alignment)
		if not as_extern:
			debug.global_string(g, v.id.str, string.type.to.of, len(string.strdata) + 1, x.ti)
		module_add(g)
		if not as_extern:
			note_used(x, id_str)
		return

	if not (is_stored_const(v) or x.required_symbol):
		return

	if as_extern:
		for string, name in const_inner_strings(x):
			string_ids[id(string)] = name
			print_string_as_array(name, string, string.type.to.of.width, linkage='available_externally')

	if as_extern:
		linkage = "available_externally"
	else:
		linkage = get_linkage(x)

	init = do_eval(x.init_value)
	if x.init_value.type.is_array():
		t = ltype(init.type)
	else:
		t = ltype(v.type)

	section, alignment = placement(x, as_extern)
	g = LGlobal(id_str, linkage, "constant", t, lval(init), section, alignment)
	if not as_extern:
		debug.global_var(g, v.id.str, init.type if x.init_value.type.is_array() else v.type, x.ti)
	module_add(g)
	if not as_extern:
		note_used(x, id_str)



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
def print_string_as_array(strid, string, char_width, linkage='private', section=None, alignment=0):
	module_add(string_global(strid, string, char_width, linkage, section, alignment))


def string_global(strid, string, char_width, linkage='private', section=None, alignment=0):
	codes = [char.asset for char in string.strdata]
	return string_global_codes(strid, codes, char_width, linkage, section, alignment)


def string_global_codes(strid, codes, char_width, linkage='private', section=None, alignment=0):
	# zero-terminated
	codes = codes + [0]
	ct = LTypeInt(align_bits_up(char_width))
	init = LValueArray([LOp(ct, LValueInt(c)) for c in codes])
	t = LTypeArray(len(codes), LTypeInt(char_width))
	return LGlobal(strid, linkage or '', "constant", t, init, section, alignment)


# Строки модуля бэкенд собирает сам, по мере вывода: имя строке дается
# при первом обращении, а ее глобал копится в string_globals и встает
# на место секции строк (print_module).  Строка, до которой вывод не
# дошел (свернутая, мертвая), в модуль не попадает
#   *Str8 "hi"  ->  @.str1 = private constant [3 x i8] [...]
string_ids = {}      # id(строки) -> имя глобала
string_globals = []  # LGlobal строк в порядке первого обращения
# id(строки) -> (имя, печатать ли здесь) для строк констант, заполняет
# print_module.  Строку, которой задана константа `*StrX`, печатает
# print_def_const; строку внутри публичной константы - string_id, общей
# (const_inner_strings)
const_names = {}
string_count = 0


def string_id(string):
	global string_count
	key = id(string)
	if key in string_ids:
		return string_ids[key]

	width = string.type.to.of.width
	if key in const_names:
		name, print_here = const_names[key]
		string_ids[key] = name
		if print_here:
			string_globals.append(string_global(name, string, width, linkage=None))
		return name

	if string.id:
		# it is named constant
		strid = get_id_str(string)
	else:
		# it is anonymous string
		string_count += 1
		strid = '.str%d' % string_count

	string_ids[key] = strid
	string_globals.append(string_global(strid, string, width))
	return strid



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

			comment("\n; from included %s" % inc.id)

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

		comment("\n\n; from import \"%s\"" % imp.name)

		for d in imp.module.defs:
			if is_private(d) and not d.is_stmt_def_type():
				continue

			if d.is_stmt_def_type():
				print_def_type(d)
			elif d.is_stmt_def_func():
				print_decl_func(d)
			elif d.is_stmt_def_var() or d.is_stmt_def_const():
				print_decl_global(d)

		comment("\n\n; end from import \"%s\"" % imp.name)



separatorLine = "\n; " + '-' * 77
# список имен модулей распечатанных в текущей сброке
#printed_modules = []

def print_module(m):
	#if m['source_info']['path'] in printed_modules:
	#	return

	comment("\n; MODULE: %s\n" % m.id)

#	out("\n; -- print lldeps --")
#	for d in cmodule.lldeps:
#		out("; -- %s" % get_id_str(d))
#	out("\n; -- end print lldeps --")

	comment("\n; -- print includes --")
	print_included(m)
	comment("\n; -- end print includes --")

	comment("\n; -- print imports '%s' --" % m.id)
	print_imports(m.imports)
	comment("\n; -- end print imports '%s' --" % m.id)

	# печатаем декларации
	# из экспортируемой части импортированных модулей
	"""for imported_module_id in m['imports']:
		imp = m['imports'][imported_module_id]
		out(separatorLine)
		out("\n; declarations from: %s" % (imported_module_id))
		out(separatorLine)
		een(imp.defs)
		out("\n\n")"""

	const_names.clear()
	for d in m.defs:
		if not d.is_stmt_def_const():
			continue
		if const_string(d.value) != None:
			const_names[id(const_string(d.value))] = (get_id_str(d.value), False)
		elif is_stored_const(d.value) and not is_private(d):
			for string, name in const_inner_strings(d):
				const_names[id(string)] = (name, True)
	comment("\n; -- strings --")
	strings_at = len(ir_module.items)
	comment("\n; -- endstrings --")

	een(m.defs)

	ir_module.items[strings_at:strings_at] = string_globals



# встроенные типы пролога модуля (Size - по ширине из cfg, см. run)
BUILTIN_TYPES = [
	('Unit', LTypeInt(1)),
	('Bool', LTypeInt(1)),
	('Byte', LTypeInt(8)),
	('Word8', LTypeInt(8)),
	('Word16', LTypeInt(16)),
	('Word32', LTypeInt(32)),
	('Word64', LTypeInt(64)),
	('Word128', LTypeInt(128)),
	('Char8', LTypeInt(8)),
	('Char16', LTypeInt(16)),
	('Char32', LTypeInt(32)),
	('Int8', LTypeInt(8)),
	('Int16', LTypeInt(16)),
	('Int32', LTypeInt(32)),
	('Int64', LTypeInt(64)),
	('Int128', LTypeInt(128)),
	('Nat8', LTypeInt(8)),
	('Nat16', LTypeInt(16)),
	('Nat32', LTypeInt(32)),
	('Nat64', LTypeInt(64)),
	('Nat128', LTypeInt(128)),
	('Float16', LTypeFloat('half')),
	('Float32', LTypeFloat('float')),
	('Float64', LTypeFloat('double')),
	('Fixed32', LTypeInt(32)),
	('Fixed64', LTypeInt(64)),
]

BUILTIN_STR_TYPES = [
	('Str8', LTypeArray(0, LTypeNamed('Char8'))),
	('Str16', LTypeArray(0, LTypeNamed('Char16'))),
	('Str32', LTypeArray(0, LTypeNamed('Char32'))),
	('__VA_List', LTypePtr()),
]


def run(module, outname):
	global cmodule, eq_helpers, used_symbols, string_count
	cmodule = module
	string_ids.clear()
	string_globals.clear()
	string_count = 0
	uses.clear()
	frozen_vla_volumes.clear()
	local_type_names.clear()
	printed_regs_types.clear()
	eq_helpers = []
	used_symbols = []
	collect_defined_funcs(module)
	outname = outname + '.ll'

	global ir_module
	ir_module = LModule(LLVM_TARGET_DATALAYOUT, LLVM_TARGET_TRIPLE)

	for name, t in BUILTIN_TYPES:
		module_add(LTypeDef(name, t))
	module_add(LTypeDef("Size", LTypeInt(SIZE_WIDTH)))
	for name, t in BUILTIN_STR_TYPES:
		module_add(LTypeDef(name, t))
	module_add(LBlank())

	def declare(ret, name, params):
		module_add(LDeclare('', LSignature(ret, name, [(t, None) for t in params])))

	if module.hasAttribute('use_va_arg'):
		declare(VOID, "llvm.va_start", [PTR8])
		declare(VOID, "llvm.va_copy", [PTR8, PTR8])
		declare(VOID, "llvm.va_end", [PTR8])

	malloc_at = len(ir_module.items)

	declare(VOID, "llvm.memcpy.p0.p0.i32", [PTR8, PTR8, I32, I1])
	declare(VOID, "llvm.memmove.p0.p0.i32", [PTR8, PTR8, I32, I1])
	declare(VOID, "llvm.memset.p0.i32", [PTR8, I8, I32, I1])
	declare(PTR8, "llvm.stacksave", [])
	declare(VOID, "llvm.stackrestore", [PTR8])
	module_add(LBlank())

	impls_at = len(ir_module.items)

	debug.init(ir_module, module.sourcename, debug_enabled)
	print_module(module)
	print_eq_helpers()
	print_memfill_helper()

	# пролог - когда модуль собран: метки (uses) ставит его вывод
	impls = []
	if 'use_memcmp' in uses:
		impls.append(LRaw(memeq_impl))
	if 'use_fixed_point' in uses:
		impls.append(LRaw(fixed_helpers_impl))
	ir_module.items[impls_at:impls_at] = impls
	if 'use_malloc' in uses:
		ir_module.items.insert(malloc_at,
			LDeclare('', LSignature(PTR8, "malloc", [(I32, None)])))
	print_llvm_used()

	output_open(outname)
	f.write(ir_module.render())
	output_close()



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
define weak i1 @memeq(ptr %mem0, ptr %mem1, i64 %len) {
	%words = udiv i64 %len, 8
	%i = alloca i64
	store i64 0, ptr %i
	br label %again_1
again_1:
	%w = load i64, ptr %i
	%w.more = icmp ult i64 %w, %words
	br i1 %w.more, label %body_1, label %break_1
body_1:
	%w.pa = getelementptr inbounds [0 x %CPU.Word], ptr %mem0, i32 0, i64 %w
	%w.a = load %CPU.Word, ptr %w.pa
	%w.pb = getelementptr inbounds [0 x %CPU.Word], ptr %mem1, i32 0, i64 %w
	%w.b = load %CPU.Word, ptr %w.pb
	%w.ne = icmp ne %CPU.Word %w.a, %w.b
	br i1 %w.ne, label %ne, label %next_1
next_1:
	%w.next = add i64 %w, 1
	store i64 %w.next, ptr %i
	br label %again_1
break_1:
	%rest = urem i64 %len, 8
	%tail0 = getelementptr inbounds [0 x %CPU.Word], ptr %mem0, i32 0, i64 %words
	%tail1 = getelementptr inbounds [0 x %CPU.Word], ptr %mem1, i32 0, i64 %words
	store i64 0, ptr %i
	br label %again_2
again_2:
	%j = load i64, ptr %i
	%j.more = icmp ult i64 %j, %rest
	br i1 %j.more, label %body_2, label %eq
body_2:
	%j.pa = getelementptr inbounds [0 x i8], ptr %tail0, i32 0, i64 %j
	%j.a = load i8, ptr %j.pa
	%j.pb = getelementptr inbounds [0 x i8], ptr %tail1, i32 0, i64 %j
	%j.b = load i8, ptr %j.pb
	%j.ne = icmp ne i8 %j.a, %j.b
	br i1 %j.ne, label %ne, label %next_2
next_2:
	%j.next = add i64 %j, 1
	store i64 %j.next, ptr %i
	br label %again_2
eq:
	ret i1 1
ne:
	ret i1 0
}

"""


# Зеркало __fixedX_mul/__fixedX_div из backend/c11.py: те же имена, та же
# арифметика, только напечатанная инструкциями - рантайм-библиотеки у этого
# бэкенда нет. Округление к ближайшему, половина - от нуля, чтобы результат
# совпал со сверткой констант (см. round_half_away в utils/real.py).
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


def stackrestore(sptr: LLValue) -> LLValue:
	r = llvm_dold(sptr)
	instr_add(LInstrCall(None, VOID, LValueSym('llvm.stackrestore'), [lop(r)]))
	return r


def stacksave(sptr: LLValue) -> LLValue:
	r = reg_new(sptr.type)
	instr_add(LInstrCall(r.reg, PTR8, LValueSym('llvm.stacksave'), []))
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



#
# Debug info (-g): переменные для отладчика, см. debug.py
#

# -g: переменная name видна отладчику по адресу slot (регистр-адрес)
def dbg_declare(name, t: Type, slot: LLValue, ti, arg=0):
	debug.declare(fctx['ir'], name, t, LOp(LTypePtr(), slot.reg), ti, arg)


# -g: generic-литералу (`let k = 5`) слот не завести - у него нет
# LLVM-типа, - и отладчику достается само значение
#   let k = 5   ->   call void @llvm.dbg.value(metadata i64 5, ...)
def dbg_literal(name, t: Type, iv: Value, ti):
	if not debug.enabled(fctx['ir']):
		return
	bits = debug.literal_bits(t, iv.asset)
	if bits == None:
		return
	if bits == 'double':
		op = LOp(LTypeFloat('double'), LValueFloat(str_rational(LLValue.num(typeRational, iv.asset))))
	else:
		op = LOp(LTypeInt(bits), LValueInt(iv.asset))
	debug.value(fctx['ir'], name, t, op, ti)


# -g: значению без адреса (параметр, let) - слот, иначе отладчику не на
# что указать; код при этом читает значение, как и читал
#   let k = n * 2   ->   %.tmp3 = alloca i32 ; store i32 %5, ptr %.tmp3
def dbg_spill(name, t: Type, v: LLValue, ti, arg=0):
	if not debug.enabled(fctx['ir']) or t.is_generic() or t.contains_vla():
		return
	if v.is_adr:
		if v.kind != 'reg':
			return
		slot = v
	else:
		slot = llvm_alloca_store(t, init_value=v)
	dbg_declare(name, t, slot, ti, arg)


# Значение отбрасывают (`Unit x`, `x` отдельной строкой): нужны только его
# побочные эффекты.  Константе вычислять нечего, а у generic-константы нет
# ни слота (print_stmt_const), ни LLVM-типа:
#   let a = 5
#   Unit a                         // locals_get('a') == None
#   Unit {a = tick(), b = 1.5}     // только call @tick(), без %Rational 1.5
def eval_discarded(x: Value) -> None:
	if x.is_immediate():
		return
	if x.is_subexpr() or (x.is_cons() and x.type.is_unit()):
		eval_discarded(x.value)
	elif x.is_record() and x.type.is_generic():
		for initializer in x.asset:
			if not initializer.value.is_undefined():
				eval_discarded(initializer.value)
	elif x.is_array() and x.type.is_generic():
		for item in x.asset:
			eval_discarded(item)
	elif x.is_slice() and x.left.type.is_generic():
		for v in (x.left, x.index_from, x.index_to):
			eval_discarded(v)
	else:
		do_eval(x)


def _eval_index_chain(x: Value):
	# сперва массив, затем индекс - порядок записи (BUG#99)

	# разыменовываем указатель на массив по умолчанию сами
	if x.left.type.is_pointer():
		left, indexes = do_reval(x.left), ()
	elif x.left.is_index():
		left, indexes = _eval_index_chain(x.left)
	else:
		left, indexes = do_eval(x.left), ()

	i = do_reval(x.index)
	return left, indexes + (i,)


def _element_type(t: Type) -> Type:
	if t.is_pointer():
		return t.to
	return t
