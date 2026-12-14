# src/hlir/stmts.py
#
# Statement nodes: Stmt and its ~25 kinds, definitions included.

from __future__ import annotations

from .base import *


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

