# llshape - дерево LLVM IR, которое строит codegen.py и печатает render().
#
# Текст, который бэкенд еще пишет сам (out()), попадает в дерево как LLRaw:
# пустые строки между частями модуля и готовые хелперы (memeq_impl, ...)


INDENT = '\t'


class LLRaw:
	def __init__(self, text):
		self.text = text

	def render(self):
		return self.text


# Блоки всегда безымянные: номер (num) дает LLFunction.render, и метки не
# делят имена со слотами. hint - только комментарий строкой ниже метки.
# Entry-блок идет сразу за `{` без метки:
#   	br i1 %4, label %5, label %8
#   5:
#   	; then_0
# Инструкции, ссылающиеся на блок (br, phi), хранят сам LLBlock - см. LLInstr.blocks().
class LLBlock:
	def __init__(self, hint=None):
		self.hint = hint
		self.num = None
		self.items = []

	# операнд перехода
	def ref(self):
		return '%%%d' % self.num

	def add(self, item):
		self.items.append(item)

	def is_terminated(self):
		for x in reversed(self.items):
			if isinstance(x, LLInstr):
				return x.terminator
		return False

	def render(self, entry=False):
		s = ''
		if not entry:
			s = '\n%d:' % self.num
		if self.hint != None:
			s = s + '\n' + INDENT + '; ' + self.hint
		return s + ''.join(x.render() for x in self.items)



#
# Types
#

class LLType:
	def __str__(self):
		return self.render()


#   LLTypeNamed('Int32')  ->  %Int32
class LLTypeNamed(LLType):
	def __init__(self, name):
		self.name = name

	def render(self):
		return '%' + self.name


class LLTypeInt(LLType):
	def __init__(self, width):
		self.width = width

	def render(self):
		return 'i%d' % self.width


# kind: 'half', 'float', 'double'
class LLTypeFloat(LLType):
	def __init__(self, kind):
		self.kind = kind

	def render(self):
		return self.kind


class LLTypeVoid(LLType):
	def render(self):
		return 'void'


class LLTypeOpaque(LLType):
	def render(self):
		return 'opaque'


# Указатели в LLVM непрозрачные - все пишутся `ptr`. to - тип объекта
# (None - нетипизированный указатель), в выводе его нет
class LLTypePtr(LLType):
	def __init__(self, to=None):
		self.to = to

	def render(self):
		return 'ptr'


class LLTypeArray(LLType):
	def __init__(self, size, of):
		self.size = size
		self.of = of

	def render(self):
		return '[%d x %s]' % (self.size, self.of.render())


#   {%Int32, %Int8}
# multiline - поле на строку (так печатается тело в LLTypeDef):
#   {
#   	%Int32,
#   	%Int8
#   }
class LLTypeStruct(LLType):
	def __init__(self, fields, packed=False):
		self.fields = fields
		self.packed = packed

	def render(self, multiline=False):
		if multiline:
			s = '{' + ','.join('\n' + INDENT + f.render() for f in self.fields) + '\n}'
		else:
			s = '{' + ', '.join(f.render() for f in self.fields) + '}'
		if self.packed:
			s = '<' + s + '>'
		return s


#   LLTypeFunc(LLTypeVoid(), [LLTypePtr()], variadic=True)  ->  void (ptr, ...)
class LLTypeFunc(LLType):
	def __init__(self, ret, params, variadic=False):
		self.ret = ret
		self.params = params
		self.variadic = variadic

	def render(self):
		return '%s (%s)' % (self.ret.render(), params_list(self.params, self.variadic))


def params_list(params, variadic):
	s = ', '.join(p if isinstance(p, str) else p.render() for p in params)
	if variadic:
		s = s + ', ...'
	return s


# тип, которого LLVM-бэкенд не знает: печатается как есть
class LLTypeBad(LLType):
	def __init__(self, text):
		self.text = text

	def render(self):
		return self.text



#
# Operands
#

# Операнд - тип и значение:
#   LLOp(LLTypePtr(LLTypeNamed('Int32')), LLValueReg('5')).typed()  ->  '%Int32* %5'
# ll_attrs - атрибуты аргумента вызова:  %Int8 signext %5
class LLOp:
	def __init__(self, type, value, ll_attrs=''):
		assert(isinstance(type, LLType))
		assert(isinstance(value, LLValue))
		self.type = type
		self.value = value
		self.ll_attrs = ll_attrs

	def typed(self):
		return '%s %s' % (with_ll_attrs(self.type.render(), self.ll_attrs), self.value.render())


# with_ll_attrs('ptr', 'sret(%Big)')  ->  'ptr sret(%Big)'
def with_ll_attrs(type_text, ll_attrs):
	return '%s %s' % (type_text, ll_attrs) if ll_attrs else type_text


def typed_list(ops):
	return ', '.join(x.typed() for x in ops)


# хвост-ссылка на отладочную информацию; пусто без -g
#   render_dbg(15, ', ')  ->  ', !dbg !15'     (инструкция)
#   render_dbg(6, ' ')    ->  ' !dbg !6'       (define)
def render_dbg(n, sep):
	if n == None:
		return ''
	return '%s!dbg !%d' % (sep, n)


class LLValue:
	def __str__(self):
		return self.render()


# name None - безымянный регистр: номер (num) дает LLFunction.render
class LLValueReg(LLValue):
	def __init__(self, name=None):
		self.name = name
		self.num = None

	def render(self):
		if self.name != None:
			return '%' + self.name
		assert(self.num != None)
		return '%%%d' % self.num


# глобальный символ: @name
class LLValueSym(LLValue):
	def __init__(self, name):
		self.name = name

	def render(self):
		return '@' + self.name


class LLValueInt(LLValue):
	def __init__(self, num):
		self.num = num

	def render(self):
		return str(self.num)


# text - готовая запись: '1.5', '0x7FF0000000000000'
class LLValueFloat(LLValue):
	def __init__(self, text):
		self.text = text

	def render(self):
		return self.text


class LLValueNull(LLValue):
	def render(self):
		return 'null'


class LLValueZero(LLValue):
	def render(self):
		return 'zeroinitializer'


class LLValueUndef(LLValue):
	def render(self):
		return 'undef'


# значение, которого LLVM-бэкенд не знает: печатается как есть
class LLValueBad(LLValue):
	def __init__(self, text):
		self.text = text

	def render(self):
		return self.text


#   LLValueInlineCast('inttoptr', LLOp(%Nat64, 16), %Int32*)  ->  inttoptr (%Nat64 16 to %Int32*)
class LLValueInlineCast(LLValue):
	def __init__(self, op, value, to):
		self.op = op
		self.value = value
		self.to = to

	def render(self):
		return '%s (%s to %s)' % (self.op, self.value.typed(), self.to.render())


#   LLValueInlineGEP(%S, LLOp(ptr, @g), [...])  ->  getelementptr (%S, ptr @g, i32 0, i32 1)
class LLValueInlineGEP(LLValue):
	def __init__(self, type, ptr, indexes):
		self.type = type
		self.ptr = ptr
		self.indexes = indexes

	def render(self):
		return 'getelementptr (%s, %s, %s)' % (self.type.render(), self.ptr.typed(), typed_list(self.indexes))


# Элемент на строку; level - отступ скобок, элементы на уровень глубже:
#   <
#   	%Int32 1,
#   	%Int32 2
#   >
# level None - в одну строку: [i8 72, i8 0]
class LLValueAggregate(LLValue):
	brackets = '<>'

	def __init__(self, items, level=None):
		self.items = items
		self.level = level

	def render(self):
		if self.level == None:
			return '%s%s%s' % (self.brackets[0], typed_list(self.items), self.brackets[1])
		inner = INDENT * (self.level + 1)
		s = ',\n'.join(inner + x.typed() for x in self.items)
		return '%s\n%s\n%s%s' % (self.brackets[0], s, INDENT * self.level, self.brackets[1])


class LLValueArray(LLValueAggregate):
	brackets = '[]'


class LLValueStruct(LLValueAggregate):
	brackets = '{}'



#
# Instructions
#


# res - LLValueReg результата; None - результата нет (br, store, call void)
# terminator - завершает блок (br, ret)
# blocks() - блоки, на которые ссылается: цели br и предшественники phi
# dbg_loc - номер !DILocation строки исходника, из которой инструкция
# (ставит LLFunction.add, только под -g):
#   %3 = add i32 %1, %2, !dbg !17
class LLInstr:
	terminator = False
	res = None
	dbg_loc = None

	def blocks(self):
		return []

	def render(self):
		s = ''
		if self.res != None:
			s = self.res.render() + ' = '
		return '\n%s%s%s%s' % (INDENT, s, self.text(), render_dbg(self.dbg_loc, ', '))


class LLInstrBr(LLInstr):
	terminator = True

	def __init__(self, target):
		self.target = target  # LLBlock

	def blocks(self):
		return [self.target]

	def text(self):
		return 'br label %s' % self.target.ref()


class LLInstrCondBr(LLInstr):
	terminator = True

	def __init__(self, cond, then_block, else_block):
		self.cond = cond
		self.then_block = then_block
		self.else_block = else_block

	def blocks(self):
		return [self.then_block, self.else_block]

	def text(self):
		return 'br %s, label %s, label %s' % (self.cond.typed(), self.then_block.ref(), self.else_block.ref())


class LLInstrStore(LLInstr):
	def __init__(self, value, ptr, volatile=False):
		self.value = value
		self.ptr = ptr
		self.volatile = volatile

	def text(self):
		op = 'store volatile' if self.volatile else 'store'
		return '%s %s, %s' % (op, self.value.typed(), self.ptr.typed())


class LLInstrLoad(LLInstr):
	def __init__(self, res, type, ptr, volatile=False):
		self.res = res
		self.type = type
		self.ptr = ptr
		self.volatile = volatile

	def text(self):
		op = 'load volatile' if self.volatile else 'load'
		return '%s %s, %s' % (op, self.type.render(), self.ptr.typed())


class LLInstrAlloca(LLInstr):
	def __init__(self, res, type, size=None, alignment=0):
		self.res = res
		self.type = type
		self.size = size
		self.alignment = alignment

	def text(self):
		s = 'alloca %s' % self.type.render()
		if self.size != None:
			s = s + ', ' + self.size.typed()
		if self.alignment != 0:
			s = s + ', align %d' % self.alignment
		return s


class LLInstrGEP(LLInstr):
	def __init__(self, res, type, ptr, indexes):
		self.res = res
		self.type = type
		self.ptr = ptr
		self.indexes = indexes

	def text(self):
		return 'getelementptr %s, %s, %s' % (self.type.render(), self.ptr.typed(), typed_list(self.indexes))


# op: 'add', 'icmp slt', 'fcmp olt', ...; оба операнда типа type
class LLInstrBin(LLInstr):
	def __init__(self, res, op, type, left, right):
		self.res = res
		self.op = op
		self.type = type
		self.left = left
		self.right = right

	def text(self):
		return '%s %s %s, %s' % (self.op, self.type.render(), self.left.value.render(), self.right.value.render())


# kind: 'bitcast', 'zext', 'ptrtoint', ...
class LLInstrCast(LLInstr):
	def __init__(self, res, kind, value, to):
		self.res = res
		self.kind = kind
		self.value = value
		self.to = to

	def text(self):
		return '%s %s to %s' % (self.kind, self.value.typed(), self.to.render())


class LLInstrSelect(LLInstr):
	def __init__(self, res, cond, a, b):
		self.res = res
		self.cond = cond
		self.a = a
		self.b = b

	def text(self):
		return 'select %s' % typed_list([self.cond, self.a, self.b])


# indexes - константы, не операнды (в отличие от GEP): [0, 1] → '..., 0, 1'
class LLInstrExtractValue(LLInstr):
	def __init__(self, res, agg, indexes: list[int]):
		self.res = res
		self.agg = agg
		self.indexes = indexes

	def text(self):
		return 'extractvalue %s, %s' % (self.agg.typed(), ', '.join(str(i) for i in self.indexes))


# indexes - как у LLInstrExtractValue
class LLInstrInsertValue(LLInstr):
	def __init__(self, res, agg, value, indexes: list[int]):
		self.res = res
		self.agg = agg
		self.value = value
		self.indexes = indexes

	def text(self):
		return 'insertvalue %s, %s, %s' % (self.agg.typed(), self.value.typed(), ', '.join(str(i) for i in self.indexes))


class LLInstrVaArg(LLInstr):
	def __init__(self, res, va_list, type):
		self.res = res
		self.va_list = va_list
		self.type = type

	def text(self):
		return 'va_arg %s, %s' % (self.va_list.typed(), self.type.render())


class LLInstrFNeg(LLInstr):
	def __init__(self, res, value):
		self.res = res
		self.value = value

	def text(self):
		return 'fneg %s' % self.value.typed()


# incoming: [(LLOp, LLBlock), ...]
#   %i = phi i64 [0, %entry], [%i.next, %next]
class LLInstrPhi(LLInstr):
	def __init__(self, res, type, incoming):
		self.res = res
		self.type = type
		self.incoming = incoming

	def blocks(self):
		return [block for v, block in self.incoming]

	def text(self):
		items = ', '.join('[%s, %s]' % (v.value.render(), block.ref()) for v, block in self.incoming)
		return 'phi %s %s' % (self.type.render(), items)


# res None - результат не нужен (void или sret)
# ret - тип результата; у variadic и интринсиков с ним идет сигнатура:
#   call void (ptr, ptr, i32, i1) @llvm.memcpy.p0.p0.i32(...)
# ret_ll_attrs - атрибуты результата:  call signext %Int8 @f()
class LLInstrCall(LLInstr):
	def __init__(self, res, ret, callee, args, ret_ll_attrs=''):
		self.res = res
		self.ret = ret
		self.callee = callee
		self.args = args
		self.ret_ll_attrs = ret_ll_attrs

	def text(self):
		ret = self.ret.render()
		if self.ret_ll_attrs:
			ret = '%s %s' % (self.ret_ll_attrs, ret)
		return 'call %s %s(%s)' % (ret, self.callee.render(), typed_list(self.args))


# value None - `ret void`
class LLInstrRet(LLInstr):
	terminator = True

	def __init__(self, value=None):
		self.value = value

	def text(self):
		if self.value == None:
			return 'ret void'
		return 'ret %s' % self.value.typed()


# res None - у asm нет выходов (ret 'void')
#   %5 = call i64 asm sideeffect "add $0, $1, $2", "=r,r,r" (i64 %3, i64 %4)
class LLInstrAsm(LLInstrCall):
	def __init__(self, res, ret, text, constraints, args):
		self.res = res
		self.ret = ret
		self.asm_text = text
		self.constraints = constraints
		self.args = args

	def text(self):
		return 'call %s asm sideeffect "%s", "%s" (%s)' % (
			self.ret.render(), self.asm_text, ','.join(self.constraints), typed_list(self.args))


# переменная var (номер !DILocalVariable) живет по адресу ptr - для
# отладчика, только под -g:
#   call void @llvm.dbg.declare(metadata ptr %x, metadata !12, metadata !DIExpression())
class LLInstrDbgDeclare(LLInstr):
	def __init__(self, ptr, var):
		self.ptr = ptr
		self.var = var

	def text(self):
		return 'call void @llvm.dbg.declare(metadata %s, metadata !%d, metadata !DIExpression())' % (
			self.ptr.typed(), self.var)


# переменная var (номер !DILocalVariable) равна значению op - у нее нет
# слота, только под -g:
#   call void @llvm.dbg.value(metadata i64 5, metadata !12, metadata !DIExpression())
class LLInstrDbgValue(LLInstr):
	def __init__(self, op, var):
		self.op = op
		self.var = var

	def text(self):
		return 'call void @llvm.dbg.value(metadata %s, metadata !%d, metadata !DIExpression())' % (
			self.op.typed(), self.var)


# комментарий готовым текстом, с переводами строк и ';':
#   LLComment('\n; if_0')
class LLComment:
	def __init__(self, text):
		self.text = text

	def render(self):
		return self.text



#
# Module level
#

# define [linkage] <signature> [ll_attrs] {
#   LLFunction: linkage 'internal', signature 'i1 @eq(ptr %a)', ll_attrs ['noinline']
class LLFunction:
	def __init__(self):
		self.linkage = ''
		self.signature = None  # LLSignature
		self.ll_attrs = []
		self.blocks = []
		# под -g, dbg_* - номера узлов метаданных (!N); dbg_loc - строка
		# оператора, который сейчас печатается: ее получит каждая
		# добавленная инструкция
		self.dbg_subprogram = None  # !DISubprogram функции
		self.dbg_loc = None         # !DILocation
		self.dbg_scope = None       # !DISubprogram или !DILexicalBlock текущего блока

	# в текущий (последний) блок; инструкция после терминатора открывает
	# новый безымянный блок
	def add(self, item):
		if isinstance(item, LLInstr):
			if self.blocks[-1].is_terminated():
				self.add_block()
			if item.dbg_loc == None:
				item.dbg_loc = self.dbg_loc
		self.blocks[-1].add(item)

	# Блок, на который переходят раньше, чем он начинается, создается
	# заранее и ставится на место позже:
	#   endif = fn.new_block('endif_0')
	#   fn.add(LLInstrBr(endif))     ; br label %endif_0
	#   fn.place(endif)        ; endif_0:
	def new_block(self, hint=None):
		return LLBlock(hint)

	def place(self, block):
		assert block not in self.blocks, 'block placed twice'
		self.blocks.append(block)
		return block

	def add_block(self, hint=None):
		return self.place(self.new_block(hint))

	def render(self):
		s = '\ndefine '
		if self.linkage != '':
			s = s + self.linkage + ' '
		self.number()
		self.check_blocks()
		s = s + self.signature.render() + ''.join(' ' + a for a in self.ll_attrs)
		s = s + render_dbg(self.dbg_subprogram, ' ') + ' {'
		s = s + ''.join(b.render(entry=(i == 0)) for i, b in enumerate(self.blocks))
		return s + '\n}\n'

	# Номера безымянному - подряд, в порядке определения, как требует LLVM:
	# параметры, блоки (все, entry тоже), результаты инструкций
	#   define void @f(%T* %0) {    ; %0 - sret, %1 - entry-блок
	#   	%2 = load ...
	def number(self):
		n = 0
		for t, name in self.signature.params:
			if isinstance(name, LLValueReg) and name.name == None:
				name.num = n
				n = n + 1
		for b in self.blocks:
			b.num = n
			n = n + 1
			for x in b.items:
				res = getattr(x, 'res', None)
				if res != None and res.name == None:
					res.num = n
					n = n + 1


	# переход в блок, который так и не поставили, - ошибка бэкенда,
	# а не текст `br label %None` для llc
	def check_blocks(self):
		placed = set(self.blocks)
		for b in self.blocks:
			for x in b.items:
				if isinstance(x, LLInstr):
					for t in x.blocks():
						assert t in placed, 'jump to a block not placed in the function'


class LLDeclare:
	def __init__(self, linkage, signature):
		self.linkage = linkage
		self.signature = signature

	def render(self):
		s = '\ndeclare '
		if self.linkage != '':
			s = s + self.linkage + ' '
		return s + self.signature.render()


# тело-запись - поле на строку и пустая строка после
class LLTypeDef:
	def __init__(self, name, type):
		self.name = name
		self.type = type

	def render(self):
		if isinstance(self.type, LLTypeStruct):
			return '\n%%%s = type %s\n' % (self.name, self.type.render(multiline=True))
		return '\n%%%s = type %s' % (self.name, self.type.render())


class LLBlank:
	def render(self):
		return '\n'


# @name = [linkage] global|constant <type> [init][, section "s"][, align n][, !dbg !N]
# init None - без инициализатора (external); dbg_var - номер
# !DIGlobalVariableExpression (под -g)
class LLGlobal:
	def __init__(self, name, linkage, kind, type, init=None, section=None, alignment=0):
		self.name = name
		self.linkage = linkage
		self.kind = kind
		self.type = type
		self.init = init
		self.section = section
		self.alignment = alignment
		self.dbg_var = None

	def render(self):
		s = '\n@%s = ' % self.name
		if self.linkage != '':
			s = s + self.linkage + ' '
		s = s + '%s %s' % (self.kind, self.type.render())
		if self.init != None:
			s = s + ' ' + self.init.render()
		if self.section != None:
			s = s + ', section "%s"' % self.section
		if self.alignment != 0:
			s = s + ', align %d' % self.alignment
		return s + render_dbg(self.dbg_var, ', ')


# metadata - узлы !N в конце модуля (отладочная информация), named -
# именованные (!llvm.dbg.cu = !{!0}). Одинаковый текст - один узел,
# кроме distinct:
#   md('!DIFile(...)') -> 1  ...  !1 = !DIFile(...)
class LLModule:
	def __init__(self, datalayout, triple):
		self.datalayout = datalayout
		self.triple = triple
		self.items = []
		self.metadata = []        # ["xxx", "yyy", "zzz"] -> !0 = xxx; !1 = yyy; !2 = zzz
		self.metadata_ids = {}    # текст узла -> номер, чтобы md() не создал дубль
		self.named_metadata = []  # [(имя, [номера])]: !llvm.dbg.cu = !{!1}

	def add(self, item):
		self.items.append(item)

	def md(self, text, distinct=False):
		if distinct:
			self.metadata.append('distinct ' + text)
			return len(self.metadata) - 1
		n = self.metadata_ids.get(text)
		if n == None:
			n = len(self.metadata)
			self.metadata.append(text)
			self.metadata_ids[text] = n
		return n

	# номер под узел, текст которого станет известен позже: запись, что
	# через указатель ссылается сама на себя
	#   n = md_reserve() ... md_set(n, '!DICompositeType(... !%d ...)' % n)
	def md_reserve(self):
		self.metadata.append(None)
		return len(self.metadata) - 1

	def md_set(self, n, text, distinct=False):
		if distinct:
			text = 'distinct ' + text
		self.metadata[n] = text

	def md_named(self, name, nums):
		self.named_metadata.append((name, nums))

	# файл кончается одним переводом строки
	def render(self):
		s = 'target datalayout = "%s"' % self.datalayout
		s = s + '\ntarget triple = "%s"\n' % self.triple
		s = s + ''.join(x.render() for x in self.items)
		return s.rstrip('\n') + '\n' + self.render_metadata()

	# после кода, отделены пустой строкой:
	#   !llvm.dbg.cu = !{!1}
	#   !0 = !DIFile(...)
	def render_metadata(self):
		if self.metadata == [] and self.named_metadata == []:
			return ''
		s = '\n'
		for name, nums in self.named_metadata:
			s = s + '!%s = !{%s}\n' % (name, ', '.join('!%d' % n for n in nums))
		for i, text in enumerate(self.metadata):
			s = s + '!%d = %s\n' % (i, text)
		return s


# <ret> @name(<params>); params: [(LLType, имя без '%', LLValueReg или None)]
#   LLSignature(LLTypeInt(1), 'eq', [(LLTypePtr(), 'a')])  ->  i1 @eq(ptr %a)
# param_ll_attrs - атрибуты по одному на параметр, ret_ll_attrs - результата:
#   signext %Int8 @f(%Int8 signext %x)
class LLSignature:
	def __init__(self, ret, name, params, variadic=False, param_ll_attrs=None, ret_ll_attrs=''):
		self.ret = ret
		self.name = name
		self.params = params
		self.variadic = variadic
		self.param_ll_attrs = param_ll_attrs or [''] * len(params)
		self.ret_ll_attrs = ret_ll_attrs

	def render(self):
		ps = []
		for (t, name), ll_attrs in zip(self.params, self.param_ll_attrs):
			type_text = with_ll_attrs(t.render(), ll_attrs)
			if name == None:
				ps.append(type_text)
			elif isinstance(name, LLValueReg):
				ps.append('%s %s' % (type_text, name.render()))
			else:
				ps.append('%s %%%s' % (type_text, name))
		ret = self.ret.render()
		if self.ret_ll_attrs:
			ret = '%s %s' % (self.ret_ll_attrs, ret)
		return '%s @%s(%s)' % (ret, self.name, params_list(ps, self.variadic))

