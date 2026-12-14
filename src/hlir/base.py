# src/hlir/base.py
#
# What every HLIR node is made of: the Entity base, Module, Id, Field,
# Initializer, lookup by id, and the constants shared by several kinds of
# node (operations, access levels, record layouts).

from __future__ import annotations

# позиция в исходнике - не IR; реэкспорт, чтобы `from hlir import *` ее давал
from textinfo import TokenInfo, TextInfo, builtin_ti


# returns -1 if not found
def get_index_of_item_with_id(_list, id):
	i = 0
	while i < len(_list):
		item = _list[i]
		if item != None and item.id.str == id:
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


HLIR_VALUE_OP_STRCAT = 50
HLIR_VALUE_OP_ARRCAT = 51


HLIR_ACCESS_LEVEL_UNDEFINED = 'undefined'
HLIR_ACCESS_LEVEL_PUBLIC = 'public'
HLIR_ACCESS_LEVEL_PRIVATE = 'private'
HLIR_ACCESS_LEVEL_LOCAL = 'local'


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
		# anonymous record & variant types written in the module, in order;
		# a type leaves it once `type T = ...` names it
		self.anon_types = []
		self.symbol_prefix = ''  # of the module's symbols, `m_` in `m_f`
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

		# имя в выводе, заданное в исходнике: @alias(..., backend="c11"),
		# @alias(..., backend="llvm") и общее (@alias / @extern); свое имя
		# каждый бэкенд строит сам, из str и prefix
		self.c_alias = None
		self.llvm_alias = None

		self.common = None

		# имя задано языком, а не исходником (Word32, Bool, Size, ...): по
		# нему бэкенд выбирает свое имя типа (uint32_t).  Копия типа делит
		# Id с оригиналом, а локальный `type Size` получает свой Id
		self.is_builtin = False


def builtin_id(id_str: str | None) -> Id:
	id = Id(id_str)
	id.is_builtin = True
	return id


class Field(Entity):
	line_comment: StmtCommentLine | None

	def __init__(self, _id: Id, _type: Type, init_value: Value, access_level: str = HLIR_ACCESS_LEVEL_UNDEFINED, ti: TextInfo | None = None):
		assert(init_value!=None)
		super().__init__(ti)
		self.id = _id
		self.type = _type
		self.init_value = init_value
		self.field_no = 0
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

