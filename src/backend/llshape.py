# llshape - дерево LLVM IR, которое строит бэкенд llvm.py и печатает render().
#
# Текст, который бэкенд еще пишет сам (out()), попадает в дерево как LRaw:
# пустые строки между частями модуля и готовые хелперы (memeq_impl, ...)


class LRaw:
	def __init__(self, text):
		self.text = text

	def render(self):
		return self.text


class LBlock:
	# label None - entry-блок без метки (идет сразу за `{`)
	def __init__(self, label=None):
		self.label = label
		self.items = []

	def add(self, item):
		self.items.append(item)

	def render(self):
		s = ''
		if self.label != None:
			s = '\n%s:' % self.label
		return s + ''.join(x.render() for x in self.items)



#
# Operands
#

# Операнд пока готовым текстом: тип и значение (шаг 4 заменит их узлами)
#   LOp('%Int32*', '%5').typed()  ->  '%Int32* %5'
class LOp:
	def __init__(self, type, value):
		self.type = type
		self.value = value

	def typed(self):
		return '%s %s' % (self.type, self.value)


def typed_list(ops):
	return ', '.join(x.typed() for x in ops)


#
# Instructions
#

INDENT = '\t'


class LInstr:
	def render(self):
		return '\n' + INDENT + self.text()


# Инструкция с результатом: res - имя регистра без '%'
class LInstrReg(LInstr):
	def render(self):
		return '\n%s%%%s = %s' % (INDENT, self.res, self.text())


class LBr(LInstr):
	def __init__(self, label):
		self.label = label

	def text(self):
		return 'br label %%%s' % self.label


class LCondBr(LInstr):
	def __init__(self, cond, then_label, else_label):
		self.cond = cond
		self.then_label = then_label
		self.else_label = else_label

	def text(self):
		return 'br %s, label %%%s, label %%%s' % (self.cond.typed(), self.then_label, self.else_label)


class LStore(LInstr):
	def __init__(self, value, ptr, volatile=False):
		self.value = value
		self.ptr = ptr
		self.volatile = volatile

	def text(self):
		op = 'store volatile' if self.volatile else 'store'
		return '%s %s, %s' % (op, self.value.typed(), self.ptr.typed())


class LLoad(LInstrReg):
	def __init__(self, res, type, ptr, volatile=False):
		self.res = res
		self.type = type
		self.ptr = ptr
		self.volatile = volatile

	def text(self):
		op = 'load volatile' if self.volatile else 'load'
		return '%s %s, %s' % (op, self.type, self.ptr.typed())


class LAlloca(LInstrReg):
	def __init__(self, res, type, size=None, alignment=0):
		self.res = res
		self.type = type
		self.size = size
		self.alignment = alignment

	def text(self):
		s = 'alloca %s' % self.type
		if self.size != None:
			s = s + ', ' + self.size.typed()
		if self.alignment != 0:
			s = s + ', align %d' % self.alignment
		return s


class LGEP(LInstrReg):
	def __init__(self, res, type, ptr, indexes):
		self.res = res
		self.type = type
		self.ptr = ptr
		self.indexes = indexes

	def text(self):
		return 'getelementptr %s, %s, %s' % (self.type, self.ptr.typed(), typed_list(self.indexes))


# op: 'add', 'icmp slt', 'fcmp olt', ...; оба операнда типа type
class LBin(LInstrReg):
	def __init__(self, res, op, type, left, right):
		self.res = res
		self.op = op
		self.type = type
		self.left = left
		self.right = right

	def text(self):
		return '%s %s %s, %s' % (self.op, self.type, self.left.value, self.right.value)


# kind: 'bitcast', 'zext', 'ptrtoint', ...
class LCast(LInstrReg):
	def __init__(self, res, kind, value, to):
		self.res = res
		self.kind = kind
		self.value = value
		self.to = to

	def text(self):
		return '%s %s to %s' % (self.kind, self.value.typed(), self.to)


class LSelect(LInstrReg):
	def __init__(self, res, cond, a, b):
		self.res = res
		self.cond = cond
		self.a = a
		self.b = b

	def text(self):
		return 'select %s' % typed_list([self.cond, self.a, self.b])


# indexes - строки: ['0', '1']
class LExtractValue(LInstrReg):
	def __init__(self, res, agg, indexes):
		self.res = res
		self.agg = agg
		self.indexes = indexes

	def text(self):
		return 'extractvalue %s, %s' % (self.agg.typed(), ', '.join(self.indexes))


class LInsertValue(LInstrReg):
	def __init__(self, res, agg, value, pos):
		self.res = res
		self.agg = agg
		self.value = value
		self.pos = pos

	def text(self):
		return 'insertvalue %s, %s, %d' % (self.agg.typed(), self.value.typed(), self.pos)


class LVaArg(LInstrReg):
	def __init__(self, res, va_list, type):
		self.res = res
		self.va_list = va_list
		self.type = type

	def text(self):
		return 'va_arg %s, %s' % (self.va_list.typed(), self.type)


class LFNeg(LInstrReg):
	def __init__(self, res, value):
		self.res = res
		self.value = value

	def text(self):
		return 'fneg %s' % self.value.typed()


# incoming: [(LOp, label), ...]; тип берется у первого
#   %i = phi i64 [0, %entry], [%i.next, %next]
class LPhi(LInstrReg):
	def __init__(self, res, type, incoming):
		self.res = res
		self.type = type
		self.incoming = incoming

	def text(self):
		items = ', '.join('[%s, %%%s]' % (v.value, label) for v, label in self.incoming)
		return 'phi %s %s' % (self.type, items)


# res None - результат не нужен (void или sret)
# ret - тип результата; у variadic и интринсиков с ним идет сигнатура:
#   call void (i8*, i8*, i32, i1) @llvm.memcpy.p0.p0.i32(...)
class LCall(LInstr):
	def __init__(self, res, ret, callee, args):
		self.res = res
		self.ret = ret
		self.callee = callee
		self.args = args

	def render(self):
		s = ''
		if self.res != None:
			s = '%%%s = ' % self.res
		return '\n%s%s%s' % (INDENT, s, self.text())

	def text(self):
		return 'call %s %s(%s)' % (self.ret, self.callee, typed_list(self.args))


# value None - `ret void`
class LRet(LInstr):
	def __init__(self, value=None):
		self.value = value

	def text(self):
		if self.value == None:
			return 'ret void'
		return 'ret %s' % self.value.typed()


# res None - у asm нет выходов (ret 'void')
#   %5 = call i64 asm sideeffect "add $0, $1, $2", "=r,r,r" (i64 %3, i64 %4)
class LAsm(LCall):
	def __init__(self, res, ret, text, constraints, args):
		self.res = res
		self.ret = ret
		self.asm_text = text
		self.constraints = constraints
		self.args = args

	def text(self):
		return 'call %s asm sideeffect "%s", "%s" (%s)' % (
			self.ret, self.asm_text, ','.join(self.constraints), typed_list(self.args))


# комментарий готовым текстом, с переводами строк и ';':
#   LComment('\n; if_0')
class LComment:
	def __init__(self, text):
		self.text = text

	def render(self):
		return self.text



#
# Module level
#

# define [linkage] <signature> [attrs] {
#   LFunction: linkage 'internal', signature 'i1 @eq(i8* %a)', attrs ['noinline']
class LFunction:
	def __init__(self):
		self.linkage = ''
		self.signature = ''
		self.attrs = []
		self.blocks = []

	# в текущий (последний) блок
	def add(self, item):
		self.blocks[-1].add(item)

	def add_block(self, label=None):
		block = LBlock(label)
		self.blocks.append(block)
		return block

	def render(self):
		s = '\ndefine '
		if self.linkage != '':
			s = s + self.linkage + ' '
		s = s + self.signature + ''.join(' ' + a for a in self.attrs) + ' {'
		s = s + ''.join(b.render() for b in self.blocks)
		return s + '\n}\n'


class LDeclare:
	def __init__(self, linkage, signature):
		self.linkage = linkage
		self.signature = signature

	def render(self):
		s = '\ndeclare '
		if self.linkage != '':
			s = s + self.linkage + ' '
		return s + self.signature


# body - тело типа текстом (шаг 4b заменит его на LType)
class LTypeDef:
	def __init__(self, name, body):
		self.name = name
		self.body = body

	def render(self):
		return '\n%%%s = type %s' % (self.name, self.body)


# @name = [linkage] global|constant <type> [init][, section "s"][, align n]
# init None - без инициализатора (external)
class LGlobal:
	def __init__(self, name, linkage, kind, type, init=None, section=None, alignment=0):
		self.name = name
		self.linkage = linkage
		self.kind = kind
		self.type = type
		self.init = init
		self.section = section
		self.alignment = alignment

	def render(self):
		s = '\n@%s = ' % self.name
		if self.linkage != '':
			s = s + self.linkage + ' '
		s = s + '%s %s' % (self.kind, self.type)
		if self.init != None:
			s = s + ' ' + self.init
		if self.section != None:
			s = s + ', section "%s"' % self.section
		if self.alignment != 0:
			s = s + ', align %d' % self.alignment
		return s


class LModule:
	def __init__(self, datalayout, triple):
		self.datalayout = datalayout
		self.triple = triple
		self.items = []

	def add(self, item):
		self.items.append(item)

	def render(self):
		s = '\ntarget datalayout = "%s"' % self.datalayout
		s = s + '\ntarget triple = "%s"\n\n' % self.triple
		return s + ''.join(x.render() for x in self.items)

