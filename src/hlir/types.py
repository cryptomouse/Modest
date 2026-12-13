
import copy
from utils.bits import align_to, align_bits_up, nbits_for_num, nbytes_for_bits, pack_int
from utils.real import pack_float


class TokenInfo:
	def __init__(self, source: str, fpos: int, line: int, lpos: int, spaces: int, tabs: int, length: int):
		self.source = source
		self.fpos = fpos  # позиция начала токена в файле
		self.line = line  # номер строки
		self.lpos = lpos  # позиция начала строки с этим токеном в файле
		self.spaces = spaces  # смещение до начала токена (количество символов ' ')
		self.tabs = tabs      # смещение до начала токена (количество символов '\t')
		self.length = length  # длина токена (в символах)


class TextInfo:
	def __init__(self, start: TextInfo | TokenInfo, mid: TextInfo | TokenInfo, end: TextInfo | TokenInfo):
		assert(isinstance(start, TextInfo) or isinstance(start, TokenInfo))
		assert(isinstance(mid, TextInfo) or isinstance(mid, TokenInfo))
		assert(isinstance(end, TextInfo) or isinstance(end, TokenInfo))
		self.start = start
		self.mid = mid
		self.end = end

	def getLeftTokenInfo(self):
		if self.start == None:
			return None
		if isinstance(self.start, TokenInfo):
			return self.start
		return self.start.getLeftTokenInfo()

	def getMidTokenInfo(self):
		if self.mid == None:
			return None
		if isinstance(self.mid, TokenInfo):
			return self.mid
		return self.mid.getLeftTokenInfo()

	def getRightTokenInfo(self):
		if self.end == None:
			return None
		if isinstance(self.end, TokenInfo):
			return self.end
		return self.end.getLeftTokenInfo()


# returns -1 if not found
def get_index_of_item_with_id(_list, id):
	i = 0
	while i < len(_list):
		item = _list[i]
		if item != None:
			if isinstance(item, Initializer) or isinstance(item, Field):
				if item.id.str == id:
					return i
				i = i + 1
				continue
			if item['id'].str == id:
				return i
		i = i + 1
	return -1


def get_item_by_id(_list, id):
	i = get_index_of_item_with_id(_list, id)
	if i < 0:
		return None
	return _list[i]


HLIR_VALUE_OP_LOGIC_OR = 'logical-or'
HLIR_VALUE_OP_LOGIC_AND = 'logical-and'
HLIR_VALUE_OP_LOGIC_NOT = 'logical-not'

HLIR_VALUE_OP_BITWISE_AND = 'bitwise-and'
HLIR_VALUE_OP_BITWISE_XOR = 'bitwise-xor'
HLIR_VALUE_OP_BITWISE_OR = 'bitwise-or'
HLIR_VALUE_OP_BITWISE_NOT = 'bitwise-not'

HLIR_VALUE_OP_SHL = 'shl'
HLIR_VALUE_OP_SHR = 'shr'

HLIR_VALUE_OP_LT = 'lt'
HLIR_VALUE_OP_GT = 'gt'
HLIR_VALUE_OP_LE = 'le'
HLIR_VALUE_OP_GE = 'ge'
HLIR_VALUE_OP_EQ = 'eq'
HLIR_VALUE_OP_NE = 'ne'

HLIR_VALUE_OP_ADD = 'add'
HLIR_VALUE_OP_SUB = 'sub'
HLIR_VALUE_OP_MUL = 'mul'
HLIR_VALUE_OP_DIV = 'div'
HLIR_VALUE_OP_REM = 'rem'
HLIR_VALUE_OP_NEG = 'neg'
HLIR_VALUE_OP_POS = 'pos'

HLIR_VALUE_OP_CONS = 'cons'
HLIR_VALUE_OP_DEREF = 'deref'
HLIR_VALUE_OP_INDEX = 'index'
HLIR_VALUE_OP_ACCESS = 'access'


HLIR_VALUE_OP_STRCAT = 50
HLIR_VALUE_OP_ARRCAT = 51


HLIR_ACCESS_LEVEL_UNDEFINED = 'undefined'
HLIR_ACCESS_LEVEL_PUBLIC = 'public'
HLIR_ACCESS_LEVEL_PRIVATE = 'private'
HLIR_ACCESS_LEVEL_LOCAL = 'local'


HLIR_TYPE_SIGNEDNESS_NONE = 0
HLIR_TYPE_SIGNEDNESS_SIGNED = 1
HLIR_TYPE_SIGNEDNESS_UNSIGNED = 2


TYPE_RECORD_LAYOUT_UNKNOWN = 'unknown'  # layout is not specified (generic record)
TYPE_RECORD_LAYOUT_EXACT = 'exact'
TYPE_RECORD_LAYOUT_PACKED = 'packed'
TYPE_RECORD_LAYOUT_UNION = 'union'


class Entity():
	ti: TextInfo | None

	def __init__(self, ti: TextInfo | None):
		assert((ti == None) or isinstance(ti, TextInfo))
		self.ti = ti
		self.attributes = {}


	def hasAttribute(self, attribute):
		return attribute in self.attributes

	def addAttribute(self, attribute, params=None):
		if not self.hasAttribute(attribute):
			self.attributes[attribute] = params

	def getAttribute(self, attribute):
		if self.hasAttribute(attribute):
			return self.attributes[attribute]
		return None

	def delAttribute(self, a):
		if self.hasAttribute(a):
			self.attributes.pop(a)


	# возвращает модуль в котором сущность определена (или None)
	def getModule(self):
		if hasattr(self, 'module'):
			return self.module
		if hasattr(self, 'definition'):
			definition = self.definition
			if hasattr(definition, 'module'):
				return self.definition.module
		return None


class Module:
	name: str | None
	header_comment: StmtComment | None
	source_abspath: str | None

	def __init__(self, id_str: str, ast: list | None, symtab, defs: list[Stmt], sourcename: str):
		self.id = id_str
		self.name = None    # from `module "..."`; None when the source has none
		# the comment that opens the source, above `module "..."` if any;
		# only -mbackend=modest prints it — a test's header would otherwise
		# land in the C and LLVM output, where its EXPECT-CODE lines would
		# find themselves
		self.header_comment = None
		self.sourcename = sourcename
		self.ast = ast
		#self.prefix = idStr
		self.strings = []   # for LLVM backend
		self.anon_recs = [] # anonymous records for C backend
		self.anon_vars = [] # anonymous variant types for C backend
		self.anon_count = 0 # numbers them for their C names
		self.imports = {}   # '<import_id>' => {'isa': 'module'}
		self.included_modules = []
		self.symtab = symtab
		self.source_abspath = None
		self.defs = defs
		self.entities = []      # Entity (semantic/resolver.py), in source order
		self.entity_table = {}  # name -> its first Entity
		self.resolving = []     # the entities being resolved, the outermost first
		self.outlines_done = False  # phase E: only function bodies are left
		self.attributes = {}
		self.helpers = []  #


	def __str__(self):
		return "`Module(\"%s\")`" % self.id


	def hasAttribute(self, a):
		return a in self.attributes


	def addAttribute(self, a, v=None):
		if not self.hasAttribute(a):
			self.attributes[a] = v

	def delAttribute(self, a):
		if self.hasAttribute(a):
			self.attributes.pop(a)


	def type_add(self, id_str, t, is_public=False):
		self.symtab.type_add(id_str, t, is_public=is_public)


	def value_add(self, id_str, v, is_public=False):
		self.symtab.value_add(id_str, v, is_public=is_public)


	# what an importer sees: `m.x` and `include "m"` look only here
	def public_value_get(self, id_str):
		return self.symtab.public_values.get(id_str)

	def public_type_get(self, id_str):
		return self.symtab.public_types.get(id_str)

	# the module's own scope, without the builtin parent: an importer asks
	# it only to tell "private" from "unknown" in an error
	def private_value_get(self, id_str):
		return self.symtab.value_get(id_str, shallow=True)

	def private_type_get(self, id_str):
		return self.symtab.type_get(id_str, shallow=True)

	def get_import(self, id_str, with_private=False):
		imp = self.imports.get(id_str)
		#if imp == None and with_private:
		#	imp = self.imports.get(id_str)
		if imp != None:
			imp.usecnt += 1
		return imp


class Id(Entity):
	def __init__(self, id_str: str | None, ti: TextInfo | None = None):
		super().__init__(ti)
		self.prefix = ''

		self.str = id_str

		# Каждый принтер всегда использует только свой алиас (!)
		# Такой алиас может быть переопределен без вреда для других принтеров и фронтенда
		self.c = id_str
		self.llvm = id_str
		self.cm = id_str

		self.c_alias = None
		self.llvm_alias = None

		self.common = None


class Field(Entity):
	line_comment: StmtCommentLine | None

	def __init__(self, _id: Id, _type: Type, init_value: Value, access_level: str = HLIR_ACCESS_LEVEL_UNDEFINED, ti: TextInfo | None = None):
		assert(init_value!=None)
		super().__init__(ti)
		self.id = _id
		self.type = _type
		self.init_value = init_value
		self.field_no = 0
		self.offset = 0
		self.access_level = access_level
		self.attributes = {}
		self.nl = 0
		self.comments = []
		self.line_comment = None

	def add_atts(self, atts):
		# @alias разбирает semantic (do_field) до вызова
		for a in atts:
			self.addAttribute(a['kind'])
		return self


class Initializer(Entity):
	def __init__(self, _id: Id | None, value: Value, named: bool = False, ti: TextInfo | None = None, nl: int = 0):
		super().__init__(ti)
		self.id = _id
		self.value = value
		self.nl = nl
		self.attributes = {}
		# этот инициализатор описывает явно именованную сущность? (аргумент)
		# нужно чтобы принтер знал когда стоит печатать аргумент как "key=value"
		self.named = named
		# поле generic-записи, которое литерал не назвал: значение - умолчание
		# generic-типа, а конкретная запись даст полю свое (value_record_cons)
		self.implicit = False


class Stmt(Entity):
	comment: StmtComment | None

	def __init__(self, ti: TextInfo | None = None, nl: int = 1):
		super().__init__(ti)
		self.deps = []
		self.attributes = {}
		self.comment = None
		self.nl = nl

	def is_stmt_bad(self):
		return False

	def is_stmt_def_func(self):
		return isinstance(self, StmtDefFunc)

	def is_stmt_block(self):
		return isinstance(self, StmtBlock)

	def is_stmt_value_expr(self):
		return isinstance(self, StmtValueExpression)

	def is_stmt_assign(self):
		return isinstance(self, StmtAssign)

	def is_stmt_return(self):
		return isinstance(self, StmtReturn)

	def is_stmt_if(self):
		return isinstance(self, StmtIf)

	def is_stmt_while(self):
		return isinstance(self, StmtWhile)

	def is_stmt_def_var(self):
		return isinstance(self, StmtDefVar)

	def is_stmt_def_const(self):
		return isinstance(self, StmtDefConst)

	def is_stmt_def_type(self):
		return isinstance(self, StmtDefType)

	def is_stmt_break(self):
		return isinstance(self, StmtBreak)

	def is_stmt_again(self):
		return isinstance(self, StmtAgain)

	def is_stmt_comment(self):
		return isinstance(self, StmtComment)

	def is_stmt_asm(self):
		return isinstance(self, StmtAsm)

	def is_stmt_directive(self):
		return isinstance(self, StmtDirective)

	def is_stmt_import(self):
		return isinstance(self, StmtImport)

	def is_stmt_assign_op(self):
		return isinstance(self, StmtAssignOp)


class StmtBad(Stmt):
	def __init__(self, ti: TextInfo | None = None, nl: int = 1):
		super().__init__(ti)

	def is_stmt_bad(self):
		return True


class StmtComment(Stmt):
	def __init__(self, ti: TextInfo | None, nl: int):
		super().__init__(ti=ti, nl=nl)


class StmtCommentLine(StmtComment):
	def __init__(self, lines: list[str], ti: TextInfo | None = None, nl: int = 1):
		super().__init__(ti, nl)
		self.lines = lines


class StmtCommentBlock(StmtComment):
	def __init__(self, text: str, ti: TextInfo | None = None, nl: int = 1):
		super().__init__(ti, nl)
		self.text = text


class StmtImport(Stmt):
	def __init__(self, impline: str, name: str | None, module: Module | None, ti: TextInfo | None = None, include: bool = False):
		super().__init__(ti)
		self.impline = impline
		self.include = include
		self.module = module
		self.name = name
		self.usecnt = 0
		# `public include` re-exports the included module's names
		self.is_public = False


class StmtDef(Stmt):
	module: Module

	def __init__(self, id: Id | str, ti: TextInfo | None = None, nl: int = 1):
		super().__init__(ti)
		self.id = id
		self.access_level = HLIR_ACCESS_LEVEL_PRIVATE
		self.nl = nl
		# the annotations written on the definition, raw from the parser:
		# -mbackend=modest prints them back as they were written.  What
		# they mean is in attributes, along with what the compiler adds
		# on its own (`nonstatic` on main) — that must not be printed
		self.annotations = []
		# a global one's Entity (semantic/resolver.py); None for a local one
		self.entity = None


class StmtDefType(StmtDef):
	def __init__(self, id: Id | str, new_type: Type, proto_type: Type | None, ti: TextInfo | None = None, nl: int = 1):
		super().__init__(id, ti, nl)
		self.type = new_type
		self.original_type = proto_type


class StmtDefVar(StmtDef):
	written_type: Type | None

	def __init__(self, id: Id, var_value: ValueVar | None, init_value: Value | None = None, ti: TextInfo | None = None, nl: int = 1):
		super().__init__(id, ti, nl)
		self.value = var_value
		self.init_value = init_value
		# the type as written in the source, None if inferred — what
		# -mbackend=modest prints, not value.type:
		#   let p: Ptr = &gv           // value.type may print otherwise
		#   var a: []Int32 = [1, 2]    // value.type is [2]Int32
		self.written_type = None


class StmtDefConst(StmtDef):
	written_type: Type | None

	def __init__(self, id: Id, const_value: ValueConst | None, init_value: Value | None = None, ti: TextInfo | None = None, nl: int = 1):
		super().__init__(id, ti, nl)
		self.value = const_value
		self.init_value = init_value
		# the type as written in the source, None if inferred — what
		# -mbackend=modest prints, not value.type:
		#   let p: Ptr = &gv           // value.type may print otherwise
		#   var a: []Int32 = [1, 2]    // value.type is [2]Int32
		self.written_type = None

	# A constant has no address, so how it is stored is up to the backend;
	# what makes it a symbol of its module anyway is a demand from outside
	# the program: a section, an alignment, a symbol kept for C or a
	# debugger.  A scalar gets one too:
	#   @used const version: Nat32 = 0x0102  ->  @version = internal constant i32 258
	# An @extern constant is a symbol already, of another module
	def needs_symbol(self):
		if self.hasAttribute('extern'):
			return False
		return any(self.hasAttribute(a) for a in CONST_SYMBOL_ANNOTATIONS)


# annotations that make a global constant a symbol (StmtDefConst.needs_symbol)
CONST_SYMBOL_ANNOTATIONS = ('section', 'alignment', 'used')


class StmtDefFunc(StmtDef):
	def __init__(self, id: Id, funcValue: ValueFunc, stmt: StmtBlock | None, ti: TextInfo | None = None, nl: int = 1):
		super().__init__(id, ti, nl)
		self.value = funcValue
		self.stmt = stmt


class StmtBlock(Stmt):
	def __init__(self, stmts: list[Stmt], ti: TextInfo | None = None, nl: int = 1):
		super().__init__(ti, nl)
		self.stmts = stmts
		# the comments after the last statement, before '}' — kept out of
		# stmts, where the last statement is checked to be a return
		self.end_comments = []


class StmtValueExpression(Stmt):
	def __init__(self, value: Value, ti: TextInfo | None = None, nl: int = 1):
		super().__init__(ti, nl)
		self.value = value


class StmtAssign(Stmt):
	def __init__(self, left: Value, right: Value, ti: TextInfo | None = None, nl: int = 1):
		super().__init__(ti, nl)
		self.left = left
		self.right = right


# `left op= right`: `left = left op right` with `left` evaluated once.
# `value` is that `left op right`, checked and typed like any binary
# value; its own `left` is the same node as `left` here, so a backend
# that reads the place it is about to write takes it from there instead
# of evaluating the lvalue a second time.
class StmtAssignOp(Stmt):
	def __init__(self, op: str, left: Value, right: Value, value: Value, ti: TextInfo | None = None, nl: int = 1):
		super().__init__(ti, nl)
		self.op = op
		self.left = left
		self.right = right
		self.value = value


class StmtIf(Stmt):
	def __init__(self, cond: Value, then: StmtBlock, els: StmtBlock | StmtIf | None = None, ti: TextInfo | None = None, nl: int = 1):
		super().__init__(ti, nl)
		self.cond = cond
		self.then = then
		self.els = els


class StmtWhile(Stmt):
	def __init__(self, cond: Value, stmt: StmtBlock, ti: TextInfo | None = None, nl: int = 1):
		super().__init__(ti, nl=1)
		self.cond = cond
		self.stmt = stmt


class StmtAgain(Stmt):
	def __init__(self, ti: TextInfo | None = None, nl: int = 1):
		super().__init__(ti, nl)


class StmtBreak(Stmt):
	def __init__(self, ti: TextInfo | None = None, nl: int = 1):
		super().__init__(ti, nl)


class StmtReturn(Stmt):
	def __init__(self, value: Value | None = None, ti: TextInfo | None = None, nl: int = 1):
		super().__init__(ti, nl)
		self.value = value


class StmtAsm(Stmt):
	def __init__(self, text: str, outputs, inputs, clobbers, ti: TextInfo | None = None, nl: int = 1):
		super().__init__(ti, nl=1)
		self.text = text
		self.outputs = outputs
		self.inputs = inputs
		self.clobbers = clobbers


class StmtDirective(Stmt):
	def __init__(self, ti: TextInfo | None, nl: int = 1):
		super().__init__(ti, nl)


# a pragma that only switches a module setting — `unsafe`, `prefix`, ...
# The setting itself lives on the module; this node only keeps the pragma
# in its place among the definitions, for -mbackend=modest to print back.
class StmtDirectivePragma(StmtDirective):
	def __init__(self, name: str, args: list[str], ti: TextInfo | None = None, nl: int = 1):
		super().__init__(ti, nl)
		self.name = name
		self.args = args  # the string literal arguments, as text


class StmtDirectiveCInclude(StmtDirective):
	def __init__(self, s: str, ti: TextInfo | None = None, nl: int = 1):
		super().__init__(ti, nl)
		self.c_name = s
		self.is_local = s[0:2] == './'


######################################################################
#                            HLIR TYPE                               #
######################################################################


CONS_OP = (HLIR_VALUE_OP_CONS,)
EQ_OPS = (HLIR_VALUE_OP_EQ, HLIR_VALUE_OP_NE)
RELATIONAL_OPS = (HLIR_VALUE_OP_LT, HLIR_VALUE_OP_GT, HLIR_VALUE_OP_LE, HLIR_VALUE_OP_GE)
ARITHMETICAL_OPS = (HLIR_VALUE_OP_ADD, HLIR_VALUE_OP_SUB, HLIR_VALUE_OP_MUL, HLIR_VALUE_OP_DIV, HLIR_VALUE_OP_NEG, HLIR_VALUE_OP_POS)
REM_OP = (HLIR_VALUE_OP_REM,)
LOGICAL_OPS = (HLIR_VALUE_OP_LOGIC_OR, HLIR_VALUE_OP_LOGIC_AND, HLIR_VALUE_OP_LOGIC_NOT)
BITWISE_OPS = (HLIR_VALUE_OP_BITWISE_OR, HLIR_VALUE_OP_BITWISE_XOR, HLIR_VALUE_OP_BITWISE_AND, HLIR_VALUE_OP_BITWISE_NOT)


UNIT_OPS = CONS_OP
WORD_OPS = CONS_OP + EQ_OPS + BITWISE_OPS
INT_OPS = CONS_OP + EQ_OPS + RELATIONAL_OPS + ARITHMETICAL_OPS + REM_OP
NAT_OPS = CONS_OP + EQ_OPS + RELATIONAL_OPS + ARITHMETICAL_OPS + REM_OP
FLOAT_OPS = CONS_OP + EQ_OPS + RELATIONAL_OPS + ARITHMETICAL_OPS
BOOL_OPS = CONS_OP + EQ_OPS + LOGICAL_OPS
CHAR_OPS = CONS_OP + EQ_OPS
PTR_OPS = CONS_OP + EQ_OPS + (HLIR_VALUE_OP_DEREF,)
ARR_OPS = CONS_OP + EQ_OPS + (HLIR_VALUE_OP_ADD, HLIR_VALUE_OP_INDEX)
REC_OPS = CONS_OP + EQ_OPS + (HLIR_VALUE_OP_ACCESS,)
STRING_OPS = CONS_OP + EQ_OPS + (HLIR_VALUE_OP_ADD,)
# Пара литералов в `&`, `|`, `^` сворачивается в Integer, который потом
# принимает тип того, с чем встретится - как и одиночный литерал (BUG#28).
# `~` инвертирует литерал в его собственной ширине (do_value_bitwise_not)
NUMBER_BITWISE_OPS = BITWISE_OPS
NUMBER_OPS = CONS_OP + EQ_OPS + RELATIONAL_OPS + ARITHMETICAL_OPS + REM_OP + NUMBER_BITWISE_OPS
RATIONAL_OPS = CONS_OP + EQ_OPS + RELATIONAL_OPS + ARITHMETICAL_OPS

# Ширину указателя задаёт конфиг, до init() её нет. Указатель, созданный
# при импорте, падает на int(None), а не остаётся молча 32-битным:
#   typeFreePointer = TypePointer(to=typeUnit)   # при импорте hlir/defs.py
#   sizeof(Ptr) == 4 при pointer_width = 64
pointer_width = None

# Типы цели: их ширины задаёт конфиг, так что появляются они только в
# init(). Читать через модуль - `from hlir import *` копирует None:
#   types.typeSysInt   # Int32 при integer_width = 32
#   typeSysInt         # None
typeSysWord = None
typeSysChar = None
typeSysInt = None
typeSysFloat = None
typeSysStr = None
typeSysSize = None

# type Nil = Generic(*Unit)
typeNil = None

# type Ptr = *Unit (generic: неявно приводится к любому указателю)
typeFreePointer = None


def init(pwidth, word_width, char_width, int_width, size_width):
	global pointer_width
	global typeSysWord, typeSysChar, typeSysInt, typeSysFloat, typeSysStr, typeSysSize
	global typeNil, typeFreePointer
	from .defs import typeUnit, typeFloat64, type_word_create, type_select_char, type_select_int, type_select_nat

	# до первого TypePointer: его ширина берётся отсюда
	pointer_width = pwidth

	typeNil = TypePointer(to=typeUnit, generic=True)
	typeFreePointer = TypePointer(to=typeUnit, generic=True)

	typeSysWord = type_word_create(word_width)
	typeSysChar = type_select_char(char_width)
	typeSysInt = type_select_int(int_width)
	typeSysFloat = typeFloat64

	typeSysSize = type_select_nat(size_width).copy()
	typeSysSize.id = Id('Size')
	typeSysSize.id.c = 'size_t'

	volume = ValueUndefined(type_select_nat(int_width), ti=None)
	typeSysStr = TypePointer(TypeArray(typeSysChar, volume))


HLIR_TYPE_KIND_UNKNOWN = 0
HLIR_TYPE_KIND_INTEGER = 1
HLIR_TYPE_KIND_RATIONAL = 2
HLIR_TYPE_KIND_STRING = 3
HLIR_TYPE_KIND_WORD = 10
HLIR_TYPE_KIND_INT = 11
HLIR_TYPE_KIND_NAT = 12
HLIR_TYPE_KIND_CHAR = 13
HLIR_TYPE_KIND_BOOL = 14
HLIR_TYPE_KIND_FLOAT = 15
HLIR_TYPE_KIND_FIXED = 16


# for @branded types
brand_cnt = 0

def get_brand():
	global brand_cnt
	brand_cnt += 1
	return brand_cnt

class Type(Entity):
	definition: StmtDefType | None

	def __init__(self, generic: bool = False, width: int = 0, ops: tuple[str, ...] | list[str] = [], ti: TextInfo | None = None):
		super().__init__(ti)
		size = 0
		align = 1
		if width > 0:
			size = nbytes_for_bits(width)
			align = size
		self.kind = HLIR_TYPE_KIND_UNKNOWN
		self.generic = generic
		self.width = width

		# Знаковость - собственное свойство типа, а не производная от его вида.
		# У Int*/Nat* она задаётся видом (см. TypeSimple), а generic Integer
		# несёт её в себе: sizeof/lengthof/alignof/offsetof дают беззнаковый
		# Integer, а числовой литерал - Integer без знаковости вообще
		# (он одинаково пригоден и для Int*, и для Nat*)
		self.signed = False
		self.unsigned = False

		self.size = size
		self.align = align
		self.ops = ops
		self.attributes = {}
		# аннотации из AST как они написаны в исходнике (список ast_annotation);
		# нужны бекенду modest чтобы напечатать тип как он был написан -
		# часть аннотаций (@layout, @branded, @fraction) семантика съедает,
		# меняя сам тип, и в attributes их уже нет
		self.ast_annotations = []
		self.incomplete = True
		self.definition = None
		self.uid = 0
		self.fraction = 0  # for Fixed types (here for faster Type.eq(!))
		#self.id = id

		#self.parent_type = None
		# особое поле - если оно ненулевое значит это brand тип
		# такие типы будут признаны неравными если их поля dictinct отличны
		# 0 - зарезервирован для не brand типов (см. @branded аттрибут)
		self.brand = 0


	def to_str(self):
		from backend.modest import str_type
		return str_type(self)

	def get_size(self):
		return self.size

	def get_align(self):
		return self.align

	# Получить список типов от которых данный тип зависит напрямую
	def get_dir_deps(self, deps):
		return deps


	def is_bad(self):
		return isinstance(self, TypeBad)


	def supports(self, operation):
		if self.is_bad():
			# bad type supports any operation to prevent errors
			return True
		return operation in self.ops


	# TypeFunc бывает incomplete
	# то есть все что известно - что это функция,
	# а больше никакой конкретики
	def is_incompleted(self):
		return self.incomplete


	def is_generic(self):
		return self.generic


	def is_concretic(self):
		return not self.is_generic()


	def is_branded(self):
		return self.brand != 0


	def is_empty_record(self):
		return isinstance(self, TypeRecord) and (len(self.fields) == 0)


	def is_undefined(self):
		return isinstance(self, TypeUndefined)


	def is_unit(self):
		return self.is_empty_record()


	def is_bool(self):
		return self.kind == HLIR_TYPE_KIND_BOOL


	def is_string(self):
		return isinstance(self, TypeString)


	def is_record(self):
		return isinstance(self, TypeRecord)


	def is_array(self):
		return isinstance(self, TypeArray)


	def is_word(self):
		return self.kind == HLIR_TYPE_KIND_WORD


	def is_int(self):
		return self.kind == HLIR_TYPE_KIND_INT


	def is_nat(self):
		return self.kind == HLIR_TYPE_KIND_NAT


	def is_float(self):
		return self.kind == HLIR_TYPE_KIND_FLOAT


	def is_fixed(self):
		return self.kind == HLIR_TYPE_KIND_FIXED


	def is_char(self):
		return self.kind == HLIR_TYPE_KIND_CHAR


	# numeric type supports arithmetical operations
	def is_numeric_type(self):
		return self.is_int() or self.is_integer() or self.is_rational() or self.is_float()


	def is_integer(self):
		return isinstance(self, TypeInteger)


	def is_integral(self):
		return self.is_integer() or self.is_int() or self.is_nat()

	def is_fractional(self):
		return self.is_rational() or self.is_float()

	def is_rational(self):
		return isinstance(self, TypeRational)


	def is_func(self):
		return isinstance(self, TypeFunc)


	# (this) type is VLA - variable langth array
	# [n]Int32 -> True, [][n]Int32 -> False
	def is_vla(self):
		if not self.is_array():
			return False
		if self.volume.is_undefined():
			return False
		return self.volume.is_runtime()


	# *[10]*[3]*[n] -> True
	# размер массива известен только при выполнении: VLA на любом его
	# уровне. [n]T и [3][n]T -> True, *[n]T и [n]*T -> False
	# (is_vla смотрит только на внешний уровень, ему хватает для lengthof)
	def is_runtime_sized(self):
		if not self.is_array() or self.of == None:
			return False
		return self.is_vla() or self.of.is_runtime_sized()


	def contains_vla(self):
		if self.is_vla():
			return True
		elif self.is_array():
			return self.of.contains_vla()
		elif self.is_pointer():
			return self.to.contains_vla()
		return False


	def is_scalar(t):
		return t.is_word() or t.is_int() or t.is_nat() or t.is_char() or t.is_integer() or t.is_rational()


	def is_aggregate(self):
		return self.is_array() or self.is_record()


	# Равенство значений этого типа - то же, что равенство их байтов, и `==`
	# можно делать через memcmp. Запись сравнивается по полям (BUG#26), и
	# байты подводят в двух случаях:
	#   - добивка между полями и в хвосте записи: она не принадлежит ни
	#     одному полю, и в ней лежит что угодно;
	#   - плавающая точка: NaN != NaN, хотя байты совпадают, и
	#     +0.0 == -0.0, хотя байты разные.
	# Массив дыр между элементами не имеет (размер элемента кратен его
	# выравниванию), так что он побайтовый ровно тогда, когда побайтовый его
	# элемент. Union по полям не сравнить - какое из них живое, неизвестно, -
	# у него сравнение побайтовое по определению. Вариант - так же, как было.
	def is_compared_bytewise(self):
		if self.is_float():
			return False

		if self.is_array():
			return self.of.is_compared_bytewise()

		if self.is_record():
			if self.layout == TYPE_RECORD_LAYOUT_UNION:
				return True
			fields_size = 0
			for field in self.fields:
				if not field.type.is_compared_bytewise():
					return False
				fields_size += field.type.get_size()
			return fields_size == self.get_size()

		return True


	def is_composite_type(self):
		return self.is_array() or self.is_record() or self.is_func() or self.is_pointer()


	def is_composite_type2(self):
		return self.is_aggregate()
		#return not (self.is_simple_type() or self.is_pointer())
		#return self.is_array() or self.is_record() or self.is_func()


	def is_simple_type(self):
		return isinstance(self, TypeSimple)


	def is_pointer(self):
		return isinstance(self, TypePointer)

	def is_variant(self):
		return isinstance(self, TypeVariant)

	def is_va_list(self):
		return isinstance(self, TypeVaList)

	def is_opaque(self):
		return isinstance(self, TypeOpaque)


	def is_generic_int(self):
		return self.is_int() and self.is_generic()


	def is_generic_nat(self):
		return self.is_nat() and self.is_generic()


	def is_generic_word(self):
		return self.is_word() and self.is_generic()


	def is_generic_char(self):
		return self.is_char() and self.is_generic()


	def is_generic_record(self):
		return self.is_record() and self.is_generic()


	def is_generic_array(self):
		return self.is_array() and self.is_generic()


	def is_generic_array_of_char(self):
		if self.is_generic_array():
			if t.of != None: # in case of empty array field #of can be None
				return self.of.is_char()

		return False


	def is_sized_array(self):
		if self.is_array():
			return not self.volume.is_undefined()
		return False


	def is_unsized_array(self):
		if self.is_array():
			return self.volume.is_undefined()
		return False


	# the array chain have an unsized array
	# [2][]Int32
	def is_holed(t):
		if t.is_array():
			if t.is_unsized_array():
				return True
			return t.of.is_holed()
		return False
	

	def is_empty_array(self):
		if self.is_array():
			return self.volume.is_immediate() and self.volume.asset == 0
		return False


	# the array chain have an empty array
	# [0]Int32, [2][0]Int32
	def has_empty_level(t):
		if t.is_array():
			if t.is_empty_array():
				return True
			return t.of.has_empty_level()
		return False


	def is_array_of_char(self):
		if self.is_array():
			return self.of.is_char()
		return False


	def is_array_of_array(self):
		if self.is_array():
			return self.of.is_array()
		return False


	# [10][]Int32, [][]Int32, [][][]Int64, etc..
	def is_array_of_unsized_array(self):
		if self.is_array():
			return self.of.is_unsized_array()
		return False


	# [][]Int32, [][][]Int64, etc..
	def is_unsized_array_of_unsized_array(self):
		if self.is_unsized_array():
			return self.of.is_unsized_array()
		return False


	def is_generic_pointer(self):
		if self.is_generic():
			return self.is_pointer()
		return False


	def is_free_pointer(self):
		if self.is_pointer():
			return self.to.is_unit()
		return False


	def is_pointer_to_record(self):
		if self.is_pointer():
			return self.to.is_record()
		return False


	def is_pointer_to_array(self):
		if self.is_pointer():
			return self.to.is_array()
		return False


	def is_pointer_to_array_of_char(self):
		if self.is_pointer_to_array():
			return self.to.of.is_char()
		return False


	# array of char not always is Str (!) see zarray attribute
	def is_pointer_to_str(self):
		if self.is_pointer():
			return self.to.is_array_of_char()
		return False


	# Str8, Str16, Str32
	def is_str(self):
		if self.is_array_of_char():
			return self.hasAttribute('zarray')
		return False


	def is_pointer_to_func(self):
		if self.is_pointer():
			return self.to.is_func()
		return False


	def is_pointer_to_unsized_array(self):
		if self.is_pointer():
			return self.to.is_unsized_array()
		return False


	def is_pointer_to_sized_array(self):
		if self.is_pointer():
			return self.to.is_sized_array()
		return False


	def is_signed(self):
		return self.signed


	def is_unsigned(self):
		return self.unsigned


	# returns root type of any array
	# ex: *[n][m][10]Int32  -> Int32
	def get_array_root(self):
		if self.is_array():
			return self.of.get_array_root()
		return self


	def is_anonymous(self):
		return not hasattr(self, "id")


	@staticmethod
	def eq_simple(a, b, opt):
		if a.kind == HLIR_TYPE_KIND_STRING and a.kind == b.kind:
			return True
		return (a.kind == b.kind) and (a.width == b.width) and (a.generic == b.generic) and (a.fraction == b.fraction)


	@staticmethod
	def eq_pointer(a, b, opt):
		return Type.eq(a.to, b.to, opt)


	@staticmethod
	def eq_array(a, b, opt):
		if a.volume.is_undefined() or b.volume.is_undefined():
			if a.volume.is_undefined() and b.volume.is_undefined():
				return Type.eq(a.of, b.of, opt)
			return False

		# a.volume & b.volume defined

		if a.volume.is_immediate() and b.volume.is_immediate():
			if a.volume.asset != b.volume.asset:
				return False

		# VLA и массив с длиной, известной при компиляции, - разные типы:
		# совпадут ли длины, известно только при выполнении, а их не
		# сравнивает никто (QUESTION#7). Срез - не VLA, см. TypeArray.slice
		if a.volume.is_immediate() != b.volume.is_immediate():
			if not (a.slice or b.slice):
				return False

		if a.of == None and b.of == None:
			return True

		return Type.eq(a.of, b.of, opt)

	@staticmethod
	def eq_func(a, b, opt):
		if not Type.eq(a.to, b.to, opt):
			return False
		return Type.eq_fields(a.params, b.params, opt)

	@staticmethod
	def eq_fields(a, b, opt):
		if len(a) != len(b):
			return False

		for ax, bx in zip(a, b):
			if ax.id.str != bx.id.str:
				return False

			# (infinity recursion protection)
			if id(ax.type) == id(bx.type):
				continue

			if not Type.eq(ax.type, bx.type, opt):
				return False

		return True

	@staticmethod
	def eq_record(a, b, opt):
		if a.layout != b.layout:
			if a.layout != TYPE_RECORD_LAYOUT_UNKNOWN and b.layout != TYPE_RECORD_LAYOUT_UNKNOWN:
				return False
		if len(a.fields) != len(b.fields):
			return False
		return Type.eq_fields(a.fields, b.fields, opt)


	def eq_variant(a, b, opt):
		if len(a.variants) != len(b.variants):
			return False
		for a, b in zip(a.variants, b.variants):
			if not Type.eq(a, b):
				return False
		return True


	@staticmethod
	def eq(a, b, opt=[], debug=False):
		assert (a != None) and isinstance(a, Type)
		assert (b != None) and isinstance(b, Type)

		if a.brand != b.brand:
			return False

		if debug:
			print("Type.EQ('%s', '%s')" % (a.to_str(), b.to_str()))

		if a.is_string() and b.is_string():
			return True

		if id(a) == id(b):
			return True

		if a.is_bad() or b.is_bad():
			return True

		if a.__class__.__name__ != b.__class__.__name__:
			return False

		# проверять аттрибуты (volatile, const)
		# использую для C чтобы можно было более строго проверить типы
		# напр для явного приведения в беканде C *volatile uint32_t -> uint32_t
		if 'att_checking' in opt:
			if a.attributes != b.attributes:
				print("Type.EQ: attributes are different: '%s' != '%s'" % (a.attributes, b.attributes))
				return False

		# дженерик и не дженерик типы не равны
		# это важно для конструирования записей из джененрков
		# (в противном случае конструирование будет скипнуто тк они типа уже равны)
		# (кроме Ptr: он дженерик только ради неявного приведения к *X,
		# а как тип это тот же *Unit)
		if a.is_generic() != b.is_generic():
			if not (a.is_free_pointer() and b.is_free_pointer()):
				return False

		# usual checking
		if a.is_simple_type(): return Type.eq_simple(a, b, opt)
		elif a.is_func(): return Type.eq_func(a, b, opt)
		elif a.is_record(): return Type.eq_record(a, b, opt)
		elif a.is_array(): return Type.eq_array(a, b, opt)
		elif a.is_pointer(): return Type.eq_pointer(a, b, opt)
		elif a.is_variant(): return Type.eq_variant(a, b, opt)
		elif a.is_string(): return True
		elif a.is_va_list(): return True
		elif a.is_opaque(): return a.origin is b.origin
		# тип элементов двух разных пустых литералов неизвестен - и не один и тот же:
		#   [[], []]: [0]Undefined != [0]Undefined
		elif a.is_undefined(): return False
		else: assert(False)
		return False


	def copy(self):
		y = copy.copy(self)
		y.attributes = copy.copy(self.attributes)
		return y

	def deep_copy(self):
		return copy.deepcopy(self)


	def update(self, src):
		# Это даже как то работает, ок, пока сойдет
		orig_id = None
		if hasattr(self, 'id'):
			orig_id = self.id
		orig_atts = self.attributes.copy()
		self.__dict__.clear()
		self.__dict__.update(src.__dict__)
		if hasattr(src, 'id'):
			self.id = copy.copy(src.id)

		self.__class__ = src.__class__

		orig_atts.update(src.attributes)
		self.attributes = orig_atts
		if orig_id:
			self.id = orig_id

				


	def is_forbidden_any(self):
		if self.is_func(): return True
		if self.is_opaque(): return True
		#if self.is_unit(): return True
		return False


	# cannot create field with type
	def is_forbidden_field(self):
		if self.is_func(): return True
		if self.is_opaque(): return True
		#if self.is_unit(): return True
		# [2][]Int32 has no size either, not just []Int32
		if self.is_holed(): return True
		# a zero length at any level, a flexible tail included:
		#   a: [0]Int32   ->   struct r r = {0};   // clang: no elements
		# the tail may come back once something needs it
		if self.has_empty_level(): return True
		return False


	def is_forbidden_param(self):
		if self.is_forbidden_field(): return True
		return False


	def is_forbidden_retval(self):
		if self.is_func():
			return True
		if self.is_opaque():
			return True
		if self.is_array():
			if self.of.is_forbidden_any(): return True
			if self.is_holed(): return True
			if self.has_empty_level(): return True
		return False


	def is_forbidden_var(self):
		if self.is_forbidden_any():
			return True

		if self.is_array():
			if self.of.is_forbidden_any():
				return True
			# [0]Int32, [2][0]Int32, [][0]Int32: nothing to store;
			# C refuses `int32_t a[2][0] = {0};` outright
			if self.has_empty_level():
				return True
			if self.is_unsized_array():
				# размер даёт инициализатор либо @extern;
				# это решает def_var_common, у него есть аннотации
				return False

		return False


	def is_forbidden_const(self):
		return self.is_forbidden_var()


	# выбирает общий тип для двух входных
		# CAN RETURN NONE!
	@staticmethod
	def select_common_type(a, b, ti):
		if a.is_bad(): return b
		if b.is_bad(): return a

		# Undefined - тип элементов пустого литерала [], взять его неоткуда;
		# он уступает любому, и раньше проверки на generic (сам он не generic):
		#   [[1], []]: Integer, Undefined -> Integer, а не Undefined
		# Два Undefined не равны друг другу, общего типа у них нет
		if a.is_undefined() != b.is_undefined():
			if a.is_undefined(): return b
			if b.is_undefined(): return a
		if a.is_undefined() and b.is_undefined():
			return None

		if Type.eq(a, b):
			return a

		if a.is_string() and b.is_string():
			if a.length > b.length:
				return a
			else:
				return b

		if a.is_generic() != b.is_generic():
			if a.is_generic(): return b
			if b.is_generic(): return a

		# 22.0 / 7 - Rational поглощает Integer
		if a.is_generic() and b.is_generic():
			if a.is_rational() and b.is_integer(): return a
			if b.is_rational() and a.is_integer(): return b

		if a.__class__.__name__ == b.__class__.__name__:
			# разные конкретные типы одного вида (Int32 & Int64) - общего нет
			if not (a.is_generic() and b.is_generic()):
				return None

			if a.is_record(): return Type.select_common_type_record(a, b, ti)
			elif a.is_array(): return Type.select_common_type_array(a, b, ti)

			if a.width > b.width:
				return a
			else:
				return b

		return Type.select_common_type_simple(a, b, ti)


	def select_common_type_simple(a, b, ti):
		# вид типа обычно должен совпадать, но есть и исключения!

		if a.is_char() and b.is_string(): return a
		if b.is_char() and a.is_string(): return b

		if a.is_word():
			if b.generic and (b.is_int() or b.is_nat()):
				return a


		if b.is_word():
			if a.generic and (a.is_int() or a.is_nat()):
				return b

		# array && string | string && array
		if a.is_array():
			if b.is_string():
				return a

		if b.is_array():
			if a.is_string():
				return b


		# array && string | string && array
		if a.is_pointer():
			if b.is_string():
				return a

		if b.is_pointer():
			if a.is_string():
				return b


		if a.is_unit():
			return b

		if b.is_unit():
			return a

		if a.is_float():
			if b.is_int() or b.is_nat():
				return a

		if b.is_float():
			if a.is_int() or a.is_nat():
				return b

		if a.is_fixed():
			if b.is_int() or b.is_nat():
				return a

		if b.is_fixed():
			if a.is_int() or a.is_nat():
				return b

		if a.is_integer() or a.is_rational():
			if b.is_int() or b.is_nat() or b.is_word() or b.is_float() or b.is_fixed():
				return b

		if a.is_int() or a.is_nat() or a.is_word() or a.is_float() or a.is_fixed():
			if b.is_integer() or b.is_rational():
				return a

		return None


	# получает на вход два типа GenericRecord
	# и создает третий тип который является общим для двух входных
	# (тк в случае записей ни один из двух может не подходить как общий)
	@staticmethod
	def select_common_type_record(a, b, ti):
		#from error import info
		#info("select_common_type_record", ti)

		# `{}` приводится к любой записи - он и уступает (docs/lang/type/generic.md);
		# иначе zip ниже обрезал бы поля: [{m = 5}, {}] - элементы {}, а не {m}
		if a.is_unit(): return b
		if b.is_unit(): return a
		# у generic-записи и цели должны совпадать имена полей: {a, b} и {a} несовместимы
		if len(a.fields) != len(b.fields):
			return None

		fields = []
		for fieldA, fieldB in zip(a.fields, b.fields):
			if fieldA.id.str != fieldB.id.str:
				return None

			fieldId = fieldA.id
			fieldType = Type.select_common_type(fieldA.type, fieldB.type, ti)
			if fieldType == None:
				return TypeBad(ti=ti)

			newField = Field(fieldId, fieldType, init_value=ValueUndefined(fieldType), ti=fieldId.ti)
			fields.append(newField)

		newRecord = TypeRecord(fields, ti=a.ti)
		newRecord.generic = True
		return newRecord


	def select_common_type_array(a, b, ti):
		#from error import info
		#info("select_common_type_array", ti)

		# общий тип элементов, а не тип одной из строк, длина - большая
		# (короткая строка дополнится хвостом по умолчанию):
		#   [[{m = 1}], [{}, {}]] -> [2]{m}, а не [2]{} (тогда {m = 1} не влез бы)
		# Оба пустые - тип элементов так и остается неизвестным:
		#   [[], []] -> [2][0]Undefined
		if a.of.is_undefined() and b.of.is_undefined():
			return b if a.volume.asset < b.volume.asset else a
		of = Type.select_common_type(a.of, b.of, ti)
		if of == None or of.is_bad():
			return of
		longer = b if a.volume.asset < b.volume.asset else a
		if of is longer.of:
			return longer
		return TypeArray(of, volume=longer.volume, generic=True, ti=longer.ti)


	def create_zero_literal(self, ti=None):
		return ValueLiteral(self, asset=0, ti=ti)


	# Ноль своего типа, помеченный как умолчание: значение обычное, а флаг
	# хранит то, чего в нем самом не видно - что его никто не писал
	def get_default_value(self, ti=None):
		v = self.create_zero_literal(ti)
		v.default_value = True
		return v


	@staticmethod
	def print(t, print_aka=True):
		assert isinstance(t, Type)
		from backend.modest import str_type
		print(str_type(t), end='')
		return


class TypeBad(Type):
	def __init__(self, ti: TextInfo | None = None):
		super().__init__(ti=ti)
		self.incomplete = False

	def create_zero_literal(self, ti=None):
		return ValueBad(self, ti=ti)


class TypeUndefined(Type):
	def __init__(self, ti: TextInfo | None = None):
		super().__init__(ti=ti)
		self.incomplete = False

	def create_zero_literal(self, ti=None):
		return ValueUndefined(self, ti=ti)


class TypeSimple(Type):
	def __init__(self, width: int, kind: int, id: Id, ops: tuple[str, ...], ti: TextInfo | None = None):
		super().__init__(width=width, ops=ops, ti=ti)
		self.kind = kind
		self.incomplete = False
		self.id = id
		# FloatX и FixedX знаковые наравне с IntX: без этого свертка
		# отрицательной константы упирается в проверку переполнения
		# (см. do_value_bin_op) и дает ложный "integer overflow"
		self.signed = kind in (HLIR_TYPE_KIND_INT, HLIR_TYPE_KIND_FLOAT, HLIR_TYPE_KIND_FIXED)
		self.unsigned = (kind == HLIR_TYPE_KIND_NAT)


class TypeString(TypeSimple):
	def __init__(self, width: int = 0, length: int = 0, ti: TextInfo | None = None):
		string_id = Id(None)
		string_id.c = None
		string_id.llvm = None

		if width > 0:
			string_id.c_alias = 'char%d_t' % align_bits_up(width)
		else:
			string_id.c_alias = 'char'

		super().__init__(width=width, kind=HLIR_TYPE_KIND_STRING, id=string_id, ops=STRING_OPS, ti=ti)
		self.length = length
		self.generic = True

	def create_zero_literal(self, ti=None):
		return ValueLiteral(self, items=[], ti=ti)


class TypeInteger(TypeSimple):
	def __init__(self, width: int = 0, unsigned: bool = False, ti: TextInfo | None = None):
		integer_id = Id(None)
		integer_id.c = None
		integer_id.llvm = None

		if width > 0:
			integer_id.c_alias = '%sint%d_t' % ('u' if unsigned else '', align_bits_up(width))
		else:
			integer_id.c_alias = 'unsigned int' if unsigned else 'int'

		super().__init__(width=width, kind=HLIR_TYPE_KIND_INTEGER, id=integer_id, ops=NUMBER_OPS, ti=ti)
		self.generic = True

		# Знаковость generic-числа: беззнаковым его делают только величины,
		# которые не бывают отрицательными (sizeof и родня). Литерал остаётся
		# без знаковости - её выберет тип, в который его сконструируют
		self.signed = False
		self.unsigned = unsigned

		# Ширину задала запись hex-литерала (0x0F - 8 бит), а не его значение:
		# такой литерал - битовый шаблон, и `~` и сдвиги работают в этой
		# ширине.  Десятичный литерал и арифметика дают ширину по значению
		self.spelled = False


class TypeRational(TypeSimple):
	def __init__(self, ti: TextInfo | None = None):
		rational_id = Id("Rational")
		rational_id.c = None
		rational_id.llvm = None
		super().__init__(width=0, kind=HLIR_TYPE_KIND_INTEGER, id=rational_id, ops=RATIONAL_OPS, ti=ti)
		self.generic = True


class TypeFunc(Type):
	def __init__(self, params: list[Field], to: Type, va_args: bool = False, ti: TextInfo | None = None):
		super().__init__(width=0, ops=PTR_OPS, ti=ti)
		self.incomplete = False
		self.params = params
		self.to = to
		self.extra_args = va_args


	# Получить список типов от которых данный тип зависит напрямую
#	def get_dir_deps(self):
#		deps = []
#		if self.to.is_composite_type2():
#			if not self.to in deps:
#				deps.append(self.to)
#				#deps.extend(self.to.get_dir_deps())
#		for p in self.params:
#			if p.type.is_composite_type2():
#				if not p.type in deps:
#					deps.append(p.type)
#					#deps.extend(p.type.get_dir_deps())
#		return deps

	def get_dir_deps(self, deps):
		if self.to.is_composite_type2():
			if not self.to in deps:
				deps.append(self.to)
				self.to.get_dir_deps(deps)
		for p in self.params:
			if p.type.is_composite_type2():
				if not p.type in deps:
					deps.append(p.type)
					p.type.get_dir_deps(deps)
		return deps


	# Чистый тип функции: нет переменных аргументов, результат не Unit,
	# и ни параметры, ни результат не несут ссылок наружу (см. type_has_ref)
	def is_pure_func(t):
		if t.extra_args or t.to.is_unit():
			return False
		if type_has_ref(t.to):
			return False
		for param in t.params:
			if type_has_ref(param.type):
				return False
		return True


# Тип несёт ссылку на память вне себя: указатель (в том числе спрятанный
# в поле записи, элементе массива или варианте), функция, va_list,
# @extern тип. Через такую величину функция может читать или менять
# чужое состояние. Рекурсия конечна: тип может сослаться на себя
# только через указатель, а на нём обход останавливается
def type_has_ref(t):
	if t.is_pointer() or t.is_func() or t.is_va_list() or t.is_opaque():
		return True
	if t.is_array():
		return type_has_ref(t.of)
	if t.is_record():
		return any(type_has_ref(f.type) for f in t.fields)
	if t.is_variant():
		return any(type_has_ref(v) for v in t.variants)
	return False


class TypeArray(Type):
	def __init__(self, of: Type, volume: Value, generic: bool = False, ti: TextInfo | None = None):
		item_size = 0
		item_align = 0
		if of != None:
			item_size = of.get_size()
			item_align = of.get_align()

		array_size = 0
		if volume != None and not volume.is_undefined():
			if volume.is_immediate():
				if volume.asset != None:  # check for ValueUndefined
					array_size = item_size * volume.asset

		super().__init__(generic=generic, ops=ARR_OPS, ti=ti)
		self.incomplete = False
		self.of = of
		self.volume = volume
		# Заполняет backend: значение volume, снятое там, где выполняется
		# объявление VLA-типа, - дальше размер берется из него (BUG#110)
		self.frozen_volume = None
		# тип среза `a[i:j]`: его длина `j - i` тоже бывает известна лишь
		# при выполнении, но копировать его в массив и обратно можно (UB#1)
		self.slice = False
		self.size = array_size
		self.align = of.get_align()


	# Получить список типов от которых данный тип зависит напрямую
	def get_dir_deps(self, deps):
		if self.of.is_composite_type2():
			if not self.of in deps:
				deps.append(self.of)
				self.of.get_dir_deps(deps)
		return deps


	def get_size(self):
		if self.volume.is_immediate():
			if self.volume.asset != None:  # check for ValueUndefined
				return self.of.get_size() * self.volume.asset
		return 0


	def get_root(self):
		if self.of.is_array():
			return self.of.get_root()
		return self.of

	def create_zero_literal(self, ti=None):
		return ValueArray(self, items=[], ti=ti)


# Раскладка полей записи. Три вида (@layout):
#   exact  - как в C: каждое поле по своему выравниванию, запись по наибольшему
#   packed - без единого байта добивки: поле начинается там, где кончилось
#            предыдущее, и сама запись ни в чём не нуждается (выравнивание 1)
#   union  - все поля от нуля, друг поверх друга: размер по наибольшему полю
def calc_record_size_align(fields, layout=TYPE_RECORD_LAYOUT_EXACT):
	packed = layout == TYPE_RECORD_LAYOUT_PACKED
	union = layout == TYPE_RECORD_LAYOUT_UNION

	field_no = 0
	offset = 0
	size = 0
	record_align = 1

	for field in fields:
		field.field_no = field_no
		field_no = field_no + 1

		field_size = field.type.get_size()
		field_align = 1 if packed else field.type.get_align()

		# смещение поля должно быть выровнено
		# по требуемому для него шагу выравнивания
		offset = 0 if union else align_to(offset, field_align)
		field.offset = offset
		offset = offset + field_size

		# конец записи - самое дальнее, куда достаёт поле: у union поля
		# идут не подряд, и последнее из них не обязательно самое длинное
		# (в остальных раскладках это ровно offset)
		size = max(size, offset)

		# выравнивание структуры - макс выравнивание в ней
		record_align = max(record_align, field_align)

	# Afterall we need to align record_size to record_align (!)
	record_size = align_to(size, record_align)
	return record_size, record_align


class TypeRecord(Type):
	def __init__(self, fields: list[Field], generic: bool = False, ti: TextInfo | None = None):
		record_size, record_align = calc_record_size_align(fields)
		# размер и выравнивание записи задаёт раскладка её полей, а не ширина
		# в битах: nbytes_for_bits округляет биты вверх до степени двойки, что
		# верно для скалярных типов и неверно для агрегата (см. TypeArray)
		super().__init__(generic=generic, ops=REC_OPS, ti=ti)
		self.incomplete = False
		self.fields = fields
		self.size = record_size
		self.align = record_align
		self.layout = TYPE_RECORD_LAYOUT_UNKNOWN

		# это структура с открытыми полями -> она идет через typedef в C backend
		self.is_open_record = False
		self.is_open_access = False


	# ищем поле с таким id в типе record
	def record_field_get(t, id):
		return get_item_by_id(t.fields, id)


	# Получить список типов от которых данный тип зависит напрямую
	def get_dir_deps(self, deps):
		for f in self.fields:
			if f.type.is_composite_type2():
				if not f.type in deps:
					deps.append(f.type)
					f.type.get_dir_deps(deps)
		return deps

	def create_zero_literal(self, ti=None):
		return ValueRecord(self, initializers=[], ti=ti)


class TypePointer(Type):
	def __init__(self, to: Type, generic: bool = False, ti: TextInfo | None = None):
		super().__init__(width=int(pointer_width), generic=generic, ops=PTR_OPS, ti=ti)
		self.incomplete = False
		self.to = to


class TypeVaList(Type):
	def __init__(self):
		super().__init__(width=0, ti=None)
		self.incomplete = False
		self.id = Id('va_list')
		self.id.c = 'va_list'
		self.id.llvm = '__VA_List'

	def create_zero_literal(self, ti=None):
		return ValueUndefined(self)


# Тип, определенный снаружи (`@extern type T`): известно только имя,
# ни размера, ни полей - доступен лишь через указатель.
# origin - сам исходный тип: псевдоним (type A = T) копирует его через
# update(), и по origin они узнают друг друга в Type.eq
class TypeOpaque(Type):
	def __init__(self, ti: TextInfo | None = None):
		super().__init__(width=0, ti=ti)
		self.incomplete = False
		self.origin = self

	def create_zero_literal(self, ti=None):
		return ValueUndefined(self, ti=ti)


class TypeVariant(Type):
	def __init__(self, variants: list[Type], generic: bool = False, ti: TextInfo | None = None):
		super().__init__(width=int(pointer_width), generic=generic, ops=PTR_OPS, ti=ti)
		self.incomplete = False
		self.variants = variants
		self.uid = None
		self.c_anon_id = None


	def getVariantId(self, t):
		i = 0
		for variant in self.variants:
			if Type.eq(t, variant):
				return i
			i += 1
		return None


HLIR_VALUE_STORAGE_CLASS_UNKNOWN = 'HLIR_VALUE_STORAGE_CLASS_UNKNOWN'
HLIR_VALUE_STORAGE_CLASS_EXTERN = 'HLIR_VALUE_STORAGE_CLASS_EXTERN'
HLIR_VALUE_STORAGE_CLASS_GLOBAL = 'HLIR_VALUE_STORAGE_CLASS_GLOBAL'
HLIR_VALUE_STORAGE_CLASS_PARAM = 'HLIR_VALUE_STORAGE_CLASS_PARAM'
HLIR_VALUE_STORAGE_CLASS_LOCAL = 'HLIR_VALUE_STORAGE_CLASS_LOCAL'
HLIR_VALUE_STORAGE_CLASS_REGISTER = 'HLIR_VALUE_STORAGE_CLASS_REGISTER'


HLIR_VALUE_STAGE_UNKNOWN = 'HLIR_VALUE_STAGE_UNKNOWN'
HLIR_VALUE_STAGE_COMPILETIME = 'HLIR_VALUE_STAGE_COMPILETIME'
HLIR_VALUE_STAGE_LINKTIME = 'HLIR_VALUE_STAGE_LINKTIME'
HLIR_VALUE_STAGE_RUNTIME = 'HLIR_VALUE_STAGE_RUNTIME'


class Value(Entity):
	id: Id | None
	definition: StmtDef | None

	def __init__(self, type: Type, ti: TextInfo | None = None):
		super().__init__(ti)
		self.id = None
		self.type = type
		self.storage_class = HLIR_VALUE_STORAGE_CLASS_REGISTER
		self.stage = HLIR_VALUE_STAGE_UNKNOWN
		self.attributes = {}
		self.definition = None  # *StmtDefVar, *StmtDefConst, *StmtDefFunc
		self.is_lvalue = False
		self.is_pure = False
		self.is_initialized = True

		# значение синтезировано компилятором как умолчание для типа:
		# инициализатор не был написан (см. Type#get_default_value).
		# Само значение при этом настоящее - ноль своего типа
		self.default_value = False

		# in case of scalar value type here is code
		# in case of record value here is list of Initializer objects
		# in case of array value here is list of values
		# (!) Array & Record items can be not only immediate value (!)
		self.asset = None

		self.nl = 0


	def add_atts(self, atts):
		if atts == []:
			return self
		nv = Value.copy(self)
		for a in atts:
			nv.addAttribute(a['kind'])
		return nv


	# Нормализует и присваивает asset (согласно типу значения)
	def set_asset(self, a):
		t = self.type
		if not t.is_generic():
			try:
				if t.is_int():
					a = pack_int(int(a), width=t.width, signed=True)
				elif t.is_nat() or t.is_word():
					a = pack_int(int(a), width=t.width, signed=False)
				elif t.is_fixed():
					# у FixedX asset это сырое хранилище (см. utils/real.py)
					a = pack_int(int(a), width=t.width, signed=True)
				elif t.is_float():
					a = pack_float(a, t.width)
			except (ValueError, TypeError):
				# int() над тем, что числом не является; переполнение
				# диапазона сюда больше не долетает - pack_float насыщает до +/- inf
				pass

		self.asset = a


	def change_type(self, t):
		self.type = t


	def cp_immediate(to, _from):
		if _from.asset != None:
			to.set_asset(_from.asset)

		to.stage = _from.stage
		return


	def eq(l, r, ti):
		#from error import info
		#info("value_eq", ti)
		assert(isinstance(l, Value))
		assert(isinstance(r, Value))
		if l.type.is_array():
			return ValueArray.eq(l, r, ti)
		if l.type.is_record():
			return ValueRecord.eq(l, r, ti)
		return l.asset == r.asset


	def isLvalue(self):
		return self.is_lvalue

	def is_immediate(self):
		return self.stage == HLIR_VALUE_STAGE_COMPILETIME

	def is_immutable(self):
		# ONLY lvalue CAN be a mutable value
		return not self.isLvalue()

	def is_linktime(self):
		return self.stage == HLIR_VALUE_STAGE_LINKTIME

	def is_runtime(self):
		return self.stage == HLIR_VALUE_STAGE_RUNTIME

	def is_bad(self):
		return isinstance(self, ValueBad)

	def is_undefined(self):
		return isinstance(self, ValueUndefined)

	def is_default(self):
		return self.default_value

	def is_literal(self):
		return isinstance(self, ValueLiteral)

	def is_array(self):
		return isinstance(self, ValueArray)

	def is_record(self):
		return isinstance(self, ValueRecord)

	def is_const(self):
		return isinstance(self, ValueConst)

	def is_var(self):
		return isinstance(self, ValueVar)

	def is_func(self):
		return isinstance(self, ValueFunc)

	def is_subexpr(self):
		return isinstance(self, ValueSubexpr)

	def is_new(self):
		return isinstance(self, ValueNew)

	def is_va_arg(self):
		return isinstance(self, ValueVaArg)

	def is_va_start(self):
		return isinstance(self, ValueVaStart)

	def is_va_end(self):
		return isinstance(self, ValueVaEnd)

	def is_va_copy(self):
		return isinstance(self, ValueVaCopy)

	def is_bin(self):
		return isinstance(self, ValueBin)

	def is_logic_or(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_LOGIC_OR

	def is_logic_and(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_LOGIC_AND

	def is_logic_not(self):
		return isinstance(self, ValueNot) and self.value.type.is_bool()

	def is_not(self):
		return isinstance(self, ValueNot) #and not self.value.type.is_bool()

	def is_add(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_ADD

	def is_sub(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_SUB

	def is_mul(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_MUL

	def is_div(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_DIV

	def is_rem(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_REM

	def is_neg(self):
		return isinstance(self, ValueNeg)

	def is_pos(self):
		return isinstance(self, ValuePos)

	def is_shl(self):
		return isinstance(self, ValueShl)

	def is_shr(self):
		return isinstance(self, ValueShr)

	def is_lt(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_LT

	def is_gt(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_GT

	def is_le(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_LE

	def is_ge(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_GE

	def is_eq(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_EQ

	def is_ne(self):
		return self.is_bin() and self.op == HLIR_VALUE_OP_NE

	def is_cons(self):
		return isinstance(self, ValueCons)

	def is_call(self):
		return isinstance(self, ValueCall)

	def is_ref(self):
		return isinstance(self, ValueRef)

	def is_deref(self):
		return isinstance(self, ValueDeref)

	def is_index(self):
		return isinstance(self, ValueIndex)

	def is_slice(self):
		return isinstance(self, ValueSlice)

	def is_access_record(self):
		return isinstance(self, ValueAccessRecord)

	def is_sizeof_type(self):
		return isinstance(self, ValueSizeofType)

	def is_sizeof_value(self):
		return isinstance(self, ValueSizeofValue)

	def is_alignof_type(self):
		return isinstance(self, ValueAlignofType)

	def is_alignof_value(self):
		return isinstance(self, ValueAlignofValue)

	def is_offsetof(self):
		return isinstance(self, ValueOffsetof)

	def is_lengthof_value(self):
		return isinstance(self, ValueLengthofValue)

	def is_lengthof_type(self):
		return isinstance(self, ValueLengthofType)

	def is_access_module(self):
		return isinstance(self, ValueAccessModule)


	def is_global(self):
		return self.storage_class == HLIR_VALUE_STORAGE_CLASS_GLOBAL
	
	def is_local(self):
		return self.storage_class == HLIR_VALUE_STORAGE_CLASS_LOCAL
	
	def is_param(self):
		return self.storage_class == HLIR_VALUE_STORAGE_CLASS_PARAM
	
	def is_extern(self):
		return self.storage_class == HLIR_VALUE_STORAGE_CLASS_EXTERN
	
	def is_register(self):
		return self.storage_class == HLIR_VALUE_STORAGE_CLASS_REGISTER


	def copy(self):
		v = copy.copy(self)
		v.attributes = copy.copy(self.attributes)
		return v


	# Свертка идет в Fraction, а у него нуль без знака: -0.0 сворачивается
	# в тот же 0, что и 0.0 - поэтому знак нуля восстанавливаем по дереву:
	# нечетное число отрицаний над нулем дает -0.0
	def is_negated_zero(self):
		v = self
		neg = False
		while True:
			if v.is_neg():
				neg = not neg
			elif not (v.is_pos() or v.is_subexpr() or v.is_cons()):
				return neg
			v = v.value


	# Only for immediate value (!)
	# Нуль здесь - нуль во всех битах: по нему пропускают элементы и
	# заменяют литерал на memset. Поэтому -0.0 - не нуль:
	#   {x = -0.0} -> zeroinitializer  дал бы x = +0.0
	def is_zero(self):
		if self.is_runtime():
			return False

		if self.is_literal():
			return self.asset == 0 or self.asset == []

		if self.type.is_array():
			if self.asset != None:
				for item in self.asset:
					if not item.is_zero():
						return False
			return True

		if self.type.is_record():
			for initializer in self.asset:
				if not initializer.value.is_zero():
					return False
			return True

		if self.type.is_fractional() and self.is_negated_zero():
			return False

		return self.asset == 0


	# Выражение чистое, если его значение зависит только от параметров и
	# констант: не читает переменных, не касается памяти через ссылки и
	# вызывает только чистые функции. Неизвестный вид значения - нечистый.
	# (не путать с полем is_pure у ValueFunc - чистота самой функции)
	def is_pure_expr(self):
		v = self

		if isinstance(v, ValueCall):
			f = v.func
			if isinstance(f, ValueAccessModule):
				f = f.value
			if not (isinstance(f, ValueFunc) and f.is_pure):
				return False
			if type_has_ref(v.type):
				return False
			return all(a.value.is_pure_expr() for a in v.args)

		# ссылка на память - указатель, функция как значение и т.п.;
		# заодно ловит разыменование и указатель, собранный из числа
		if v.type == None or v.is_bad() or type_has_ref(v.type):
			return False

		if isinstance(v, (ValueLiteral, ValueUndefined,
		                  ValueSizeofType, ValueSizeofValue,
		                  ValueLengthofType, ValueLengthofValue,
		                  ValueAlignofType, ValueAlignofValue, ValueOffsetof)):
			# sizeof и родня своего операнда не вычисляют
			return True

		if isinstance(v, ValueArray):
			return all(x.is_pure_expr() for x in v.asset if isinstance(x, Value))

		if isinstance(v, ValueRecord):
			return all(x.value.is_pure_expr() for x in v.asset)

		if isinstance(v, ValueConst):
			# параметр или константа; локальных констант в теле из одного
			# return не бывает
			return v.is_param() or v.is_global()

		if isinstance(v, (ValueAccessModule, ValueNot, ValueNeg, ValuePos,
		                  ValueSubexpr, ValueCons)):
			return v.value.is_pure_expr()

		if isinstance(v, (ValueBin, ValueShl, ValueShr)):
			return v.left.is_pure_expr() and v.right.is_pure_expr()

		if isinstance(v, ValueAccessRecord):
			return v.left.is_pure_expr()

		if isinstance(v, ValueIndex):
			return v.left.is_pure_expr() and v.index.is_pure_expr()

		if isinstance(v, ValueSlice):
			return all(x.is_pure_expr() for x in (v.left, v.index_from, v.index_to))

		# ValueVar (любая переменная), ValueFunc как значение, ValueRef,
		# ValueDeref, ValueNew, va_* и всё, что появится потом
		return False


	@staticmethod
	def print(x, msg="value_print:"):
		assert(isinstance(x, Value))
		from error import info
		info(msg, x.ti)
		print("kind: " + str(x.__class__.__name__))
		print("type: ", end="");
		Type.print(x.type); print()
		print("att: " + str(x.attributes))

		print('stage = ' + str(x.stage))

		if x.is_immediate():
			if x.asset != None:
				print("items_len = %d" % len(x.asset))
				print("items[0] = ")
				print(x.asset[0])
		print()


class ValueBad(Value):
	def __init__(self, type: Type | None = None, ti: TextInfo | None = None):
		if type == None:
			type=TypeBad(ti)
		super().__init__(type=type, ti=ti)
		self.id = Id('<value_bad>')
		self.stage = HLIR_VALUE_STAGE_UNKNOWN  #! unknown compile stage is important for bad value!


class ValueUndefined(Value):
	def __init__(self, type: Type, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		super().__init__(type=type, ti=ti)
		self.stage = HLIR_VALUE_STAGE_UNKNOWN  #! unknown compile stage is important for undefined value!
		self.asset = None


class ValueLiteral(Value):
	def __init__(self, type: Type, asset, ti: TextInfo | None):
		assert(isinstance(type, Type))
		super().__init__(type=type, ti=ti)
		self.set_asset(asset)
		self.stage = HLIR_VALUE_STAGE_COMPILETIME
		self.nsigns = 0


class ValueArray(Value):
	def __init__(self, type: Type, items: list[Value], ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		super().__init__(type=type, ti=ti)
		self.set_asset(items)
		self.stage = HLIR_VALUE_STAGE_COMPILETIME
		self.nsigns = 0


	def eq(l, r, ti):
		assert(isinstance(l, Value))
		assert(isinstance(r, Value))
		assert(isinstance(l.type, TypeArray))
		assert(isinstance(r.type, TypeArray))
		#from error import info
		#info("value_array_eq", ti)

		if not (l.is_immediate() and r.is_immediate()):
			return False

		lvolume = l.type.volume
		rvolume = r.type.volume
		if not (lvolume.is_immediate() and rvolume.is_immediate()):
			return False

		if lvolume.asset != rvolume.asset:
			return False

		for lx, rx in zip(l.asset, r.asset):
			if not Value.eq(lx, rx, ti):
				return False

		return True


class ValueRecord(Value):
	def __init__(self, type: Type, initializers: list[Initializer], ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		super().__init__(type=type, ti=ti)
		self.set_asset(initializers)
		self.stage = HLIR_VALUE_STAGE_COMPILETIME
		self.nsigns = 0


	def eq(l, r, ti):
		assert(isinstance(l, Value))
		assert(isinstance(r, Value))
		assert(isinstance(l.type, TypeRecord))
		assert(isinstance(r.type, TypeRecord))
		#from error import info
		#info("value_record_eq()", ti)

		if not (l.is_immediate() and r.is_immediate()):
			return False

		if len(l.asset) != len(r.asset):
			return False

		for lx, rx in zip(l.asset, r.asset):
			if not Value.eq(lx.value, rx.value, ti):
				return False

		return True


# Значение типа t по умолчанию.  Составное - в той же форме, что фронтенд
# строит для написанного руками `T {}` / `T []`: явное конструирование из
# пустого generic-литерала, asset уже заполнен.  По этой форме его узнают
# бэкенды (is_default_literal в llvm.py)
#	Cell {}     ->  ValueCons(Cell, {}),     asset [n = 7, m = 0]
#	[3]Nat8 []  ->  ValueCons([3]Nat8, []),  asset [0, 0, 0]
# Собираем сами, не правилами конструирования (semantic/cons): HLIR лежит
# ниже semantic, а бэкенды зовут эту функцию, когда semantic уже отработал
def create_default_value(t, ti):
	assert(isinstance(t, Type))
	assert(ti != None)

	if t.is_array():
		from .defs import builtin_ti, value_integer_create
		volume = value_integer_create(0, ti=builtin_ti)
		empty = ValueArray(TypeArray(TypeUndefined(ti), volume=volume, generic=True, ti=ti), items=[], ti=ti)
		nv = ValueCons(t, t, empty, 'explicit', ti=ti)
		items = []
		if t.is_sized_array() and not t.is_runtime_sized():
			items = [create_default_value(t.of, ti) for _ in range(t.volume.asset)]
		nv.set_asset(items)
		return nv

	if t.is_record():
		empty = ValueRecord(TypeRecord([], generic=True, ti=ti), initializers=[], ti=ti)
		nv = ValueCons(t, t, empty, 'explicit', ti=ti)
		# поле generic-записи помечается implicit (см. Initializer)
		implicit = t.is_generic()
		items = []
		for field in t.fields:
			iv = field.init_value
			if iv == None or iv.is_undefined():
				iv = create_default_value(field.type, ti)
			ni = Initializer(field.id, iv, ti=ti, nl=1)
			ni.implicit = implicit
			items.append(ni)
		nv.set_asset(items)
		return nv

	return ValueLiteral(t, asset=0, ti=ti)


# `[N]T a`, где `a` - более короткий массив, известный только во время
# исполнения: в хвост результата идут значения по умолчанию.  Известный
# при компиляции источник фронтенд раскладывает сам (value_array_cons),
# бэкендам остается только этот случай
def is_array_widening(x):
	if not x.is_cons() or x.asset != None:
		return False

	t = x.type
	from_type = x.value.type
	if from_type.is_string():
		return False
	if not (t.is_sized_array() and from_type.is_sized_array()):
		return False
	if t.is_runtime_sized() or from_type.is_runtime_sized():
		return False
	if not Type.eq(t.of, from_type.of):
		return False

	return from_type.volume.asset < t.volume.asset


# Литерал в массив с длиной времени исполнения (`[n]T`, `[2][n]T`): длина
# литерала L известна при компиляции, длина массива n - лишь при
# исполнении.  Бэкенд строит литерал своей длины, приемник обнуляет и на
# каждом уровне копирует min(L, n) элементов: за конец ни того, ни другого
# не выходим.  Что программа должна делать при L != n - пока не решено
# (QUESTION#7).  BUG#112, BUG#115
#
# Возвращает тип литерала его собственной длины: на уровне с длиной
# времени исполнения внутри - длина самой длинной из его строк (короткие
# дополняются нулями), ниже - тип элемента массива как есть.  None - если
# это не литерал (или строка в нем - не литерал) либо длина массива
# известна при компиляции
def vla_literal_type(t, v):
	if not t.is_array() or not t.is_runtime_sized():
		return None
	if not (v.is_cons() and v.value.is_array()) or v.value.is_zero():
		return None
	return _vla_literal_type(t, [v])


def _vla_literal_type(t, rows):
	length = 0
	for row in rows:
		if row.asset == None:
			return None
		length = max(length, len(row.asset))

	of = t.of
	if of.is_runtime_sized():
		of = _vla_literal_type(of, [item for row in rows for item in row.asset])
		if of == None:
			return None

	from .defs import value_integer_create
	return TypeArray(of, volume=value_integer_create(length, ti=t.ti), ti=t.ti)


class ValueCons(Value):
	def __init__(self, type: Type, oftype: Type, value: Value, method: str, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(value, Value))
		assert(method in ['implicit', 'explicit', 'unsafe', 'default', 'extra_arg'])
		super().__init__(type=type, ti=ti)
		self.value = value
		self.oftype = oftype
		self.method = method
		self.stage = value.stage


class ValueVar(Value):
	def __init__(self, type: Type, id: Id, init_value: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(id, Id))
		assert(isinstance(init_value, Value))
		super().__init__(type=type, ti=ti)
		self.id = id
		self.init_value = init_value
		self.stage = HLIR_VALUE_STAGE_RUNTIME
		self.usecnt = 0
		self.is_lvalue = True
		self.is_initialized = False


class ValueConst(Value):
	def __init__(self, type: Type, id: Id, init_value: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(id, Id))
		assert(isinstance(init_value, Value))
		super().__init__(type=type, ti=ti)
		self.id = id
		self.init_value = init_value
		self.usecnt = 0
		self.used_in_global = False


class ValueFunc(Value):
	def __init__(self, type: Type, id: Id, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(id, Id))
		super().__init__(type=type, ti=ti)
		self.id = id
		self.is_pure = False
		self.pure_retval = None  # выражение под return чистой функции
		self.param_values = []   # ValueConst параметров (см. create_params)
		self.usecnt = 0
		self.typedefs = []
		self.funcs = []


class ValueNot(Value):
	def __init__(self, type: Type, value: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(value, Value))
		super().__init__(type=type, ti=ti)
		self.value = value


class ValueNeg(Value):
	def __init__(self, type: Type, value: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(value, Value))
		super().__init__(type=type, ti=ti)
		self.value = value


class ValuePos(Value):
	def __init__(self, type: Type, value: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(value, Value))
		super().__init__(type=type, ti=ti)
		self.value = value


class ValueRef(Value):
	def __init__(self, value: Value, ti: TextInfo | None = None):
		assert(isinstance(value, Value))
		type = TypePointer(value.type, ti=ti)
		super().__init__(type=type, ti=ti)
		self.value = value

		if value.is_global():
			self.stage = HLIR_VALUE_STAGE_COMPILETIME
			# не можно поставить 0 тк иначе значение будет трактоваться как zero
			# и LLVM printer его не всунет в композитный тип (пропустит insertelement)
			# поэтому временно заткнул единицей, но вообще нужно будет обдумать
			self.set_asset(1)


class ValueDeref(Value):
	def __init__(self, value: Value, ti: TextInfo | None = None):
		assert(isinstance(value, Value))
		super().__init__(type=value.type.to, ti=ti)
		self.value = value
		self.is_lvalue = True


class ValueSubexpr(Value):
	def __init__(self, value: Value, ti: TextInfo | None = None):
		assert(isinstance(value, Value))
		super().__init__(type=value.type, ti=ti)
		self.value = value


class ValueBin(Value):
	def __init__(self, type: Type, op: str, left: Value, right: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(left, Value))
		assert(isinstance(right, Value))
		super().__init__(type=type, ti=ti)
		self.op = op
		self.left = left
		self.right = right


class ValueShl(Value):
	def __init__(self, type: Type, left: Value, right: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(left, Value))
		assert(isinstance(right, Value))
		super().__init__(type=type, ti=ti)
		self.left = left
		self.right = right


class ValueShr(Value):
	def __init__(self, type: Type, left: Value, right: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(left, Value))
		assert(isinstance(right, Value))
		super().__init__(type=type, ti=ti)
		self.left = left
		self.right = right


class ValueCall(Value):
	def __init__(self, type: Type, func: Value, args: list[Initializer], ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(func, Value))
		assert(isinstance(args, list))
		super().__init__(type=type, ti=ti)
		self.func = func
		self.args = args


class ValueAccessRecord(Value):
	def __init__(self, type: Type, left: Value, field: Field, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(left, Value))
		assert(isinstance(field, Field))
		super().__init__(type=type, ti=ti)
		self.left = left
		self.field = field
		self.is_lvalue = True

	# часть неизменяемого неизменяема, если взята не через указатель:
	#   let c: [4]Int32 = ...;  c[0] = 1    // expected mutable value
	#   let p: *[4]Int32 = &a;  p[0] = 1    // можно
	def is_immutable(self):
		if self.left.type.is_pointer():
			return super().is_immutable()
		return self.left.is_immutable()


class ValueAccessModule(Value):
	def __init__(self, type: Type, imp: StmtImport, id: Id, value: Value, ti: TextInfo | None = None):
		super().__init__(type=type, ti=ti)
		assert(isinstance(type, Type))
		assert(isinstance(imp, StmtImport))
		assert(isinstance(id, Id))
		assert(isinstance(value, Value))
		self.imp = imp
		self.id = id
		self.value = value
		self.stage = value.stage
		self.set_asset(value.asset)
		self.is_lvalue = True


class ValueIndex(Value):
	def __init__(self, type: Type, left: Value, index: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(left, Value))
		super().__init__(type=type, ti=ti)
		self.left = left
		self.index = index
		self.is_lvalue = True

	# см. ValueAccessRecord.is_immutable
	def is_immutable(self):
		if self.left.type.is_pointer():
			return super().is_immutable()
		return self.left.is_immutable()


class ValueSlice(Value):
	def __init__(self, type: Type, left: Value, index_from: Value, index_to: Value, ti: TextInfo | None = None):
		assert(isinstance(type, Type))
		assert(isinstance(left, Value))
		assert(isinstance(index_from, Value))
		assert(isinstance(index_to, Value))
		super().__init__(type=type, ti=ti)
		self.left = left
		self.index_from = index_from
		self.index_to = index_to
		self.is_lvalue = True

	# см. ValueAccessRecord.is_immutable
	def is_immutable(self):
		if self.left.type.is_pointer():
			return super().is_immutable()
		return self.left.is_immutable()


class ValueNew(Value):
	def __init__(self, value: Value, ti: TextInfo | None = None):
		assert(isinstance(value, Value))
		type = TypePointer(value.type, ti=ti)
		super().__init__(type=type, ti=ti)
		self.value = value


# Тип величины размера: пока она известна на этапе компиляции - это generic
# Integer ровно той ширины, которой хватает самому значению (тогда
# `var x: Nat16 = sizeof(T)` не требует приведения). У VLA размер известен
# только в рантайме, нести в типе нечего - остаётся Size
def type_for_size(size, is_runtime, ti=None):
	if is_runtime:
		return typeSysSize
	from .defs import type_size_for
	return type_size_for(size, ti=ti)


class ValueSizeofType(Value):
	def __init__(self, of: Type, ti: TextInfo | None = None):
		is_vla = of.is_runtime_sized()
		size = 0 if is_vla else of.get_size()
		super().__init__(type=type_for_size(size, is_vla, ti=ti), ti=ti)
		self.oftype = of
		if not is_vla:
			self.stage = HLIR_VALUE_STAGE_COMPILETIME
			self.set_asset(size)
		else:
			self.stage = HLIR_VALUE_STAGE_RUNTIME


class ValueSizeofValue(Value):
	def __init__(self, value: Value, ti: TextInfo | None = None):
		is_vla = value.type.is_runtime_sized()
		size = 0 if is_vla else value.type.get_size()
		super().__init__(type=type_for_size(size, is_vla, ti=ti), ti=ti)
		self.ofvalue = value
		if not is_vla:
			self.stage = HLIR_VALUE_STAGE_COMPILETIME
			self.set_asset(size)
		else:
			self.stage = HLIR_VALUE_STAGE_RUNTIME


# длина массива - такой же Size, как и у sizeof: величина одной природы
# (счёт элементов) и не бывает отрицательной
def array_length_of(t, value=None):
	if t.is_array() and t.volume.is_immediate():
		return t.volume.asset
	if t.is_string() and value != None:
		return len(value.asset)
	return 0


class ValueLengthofValue(Value):
	def __init__(self, value: Value, ti: TextInfo | None = None):
		is_vla = value.type.is_vla()
		length = 0 if is_vla else array_length_of(value.type, value)
		super().__init__(type=type_for_size(length, is_vla, ti=ti), ti=ti)
		if not is_vla:
			self.stage = HLIR_VALUE_STAGE_COMPILETIME
			self.set_asset(length)
		else:
			self.stage = HLIR_VALUE_STAGE_RUNTIME

		self.value = value


class ValueLengthofType(Value):
	def __init__(self, t: Type, ti: TextInfo | None = None):
		is_vla = t.is_vla()
		length = 0 if is_vla else array_length_of(t)
		super().__init__(type=type_for_size(length, is_vla, ti=ti), ti=ti)
		if not is_vla:
			self.stage = HLIR_VALUE_STAGE_COMPILETIME
			self.set_asset(length)
		else:
			self.stage = HLIR_VALUE_STAGE_RUNTIME

		self.oftype = t


class ValueAlignofType(Value):
	def __init__(self, of: Type, ti: TextInfo | None = None):
		align = of.get_align()
		super().__init__(type=type_for_size(align, False, ti=ti), ti=ti)
		self.oftype = of
		self.stage = HLIR_VALUE_STAGE_COMPILETIME
		self.set_asset(align)


class ValueAlignofValue(Value):
	def __init__(self, of: Value, ti: TextInfo | None = None):
		align = of.type.get_align()
		super().__init__(type=type_for_size(align, False, ti=ti), ti=ti)
		self.value = of
		self.stage = HLIR_VALUE_STAGE_COMPILETIME
		self.set_asset(align)


class ValueOffsetof(Value):
	def __init__(self, record: Type, field_id: Id, ti: TextInfo | None = None):
		from error import error
		field = TypeRecord.record_field_get(record, field_id.str)
		if field == None:
			error("undefined field '%s'" % field_id.str, field_id.ti)
			super().__init__(type=TypeBad(ti=ti), ti=ti)
			self.oftype = record
			self.field = field_id
			self.field_def = None
			return

		offset = field.offset
		super().__init__(type=type_for_size(offset, False, ti=ti), ti=ti)
		self.stage = HLIR_VALUE_STAGE_COMPILETIME
		self.set_asset(offset)
		self.oftype = record
		self.field = field_id
		# разрешённое поле записи: у него есть id для бэкендов
		# (field_id - это только имя из исходника)
		self.field_def = field


class ValueVaStart(Value):
	def __init__(self, type: Type, vaList: Value, lastParam: Value, ti: TextInfo | None = None):
		super().__init__(type=type, ti=ti)
		self.va_list = vaList
		self.last_param = lastParam


class ValueVaArg(Value):
	def __init__(self, type: Type, vaList: Value, ti: TextInfo | None = None):
		super().__init__(type=type, ti=ti)
		self.va_list = vaList


class ValueVaEnd(Value):
	def __init__(self, type: Type, vaList: Value, ti: TextInfo | None = None):
		super().__init__(type=type, ti=ti)
		self.va_list = vaList


class ValueVaCopy(Value):
	def __init__(self, type: Type, dst: Value, src: Value, ti: TextInfo | None = None):
		super().__init__(type=type, ti=ti)
		self.dst = dst
		self.src = src


