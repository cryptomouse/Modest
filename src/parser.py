# src/parser.py

import os

from textinfo import TextInfo
from error import error, warning, info, note, get_errcnt
from utils.unicode import utf32cc_to_utf8_str


# `kind` of AST value nodes; semantic maps the operators onto
# their HLIR codes (hlir_op_of_ast)
AST_VALUE_ID = 'id'
AST_VALUE_NUMBER = 'number'
AST_VALUE_STRING = 'string'
AST_VALUE_RECORD = 'record'
AST_VALUE_ARRAY = 'array'
AST_VALUE_UNDEFINED = 'undefined'
AST_VALUE_BAD = 'bad'

AST_VALUE_OP_LOGIC_OR = 'logical-or'
AST_VALUE_OP_LOGIC_AND = 'logical-and'
AST_VALUE_OP_LOGIC_NOT = 'logical-not'

AST_VALUE_OP_BITWISE_AND = 'bitwise-and'
AST_VALUE_OP_BITWISE_XOR = 'bitwise-xor'
AST_VALUE_OP_BITWISE_OR = 'bitwise-or'
AST_VALUE_OP_BITWISE_NOT = 'bitwise-not'

AST_VALUE_OP_SHL = 'shl'
AST_VALUE_OP_SHR = 'shr'

AST_VALUE_OP_LT = 'lt'
AST_VALUE_OP_GT = 'gt'
AST_VALUE_OP_LE = 'le'
AST_VALUE_OP_GE = 'ge'
AST_VALUE_OP_EQ = 'eq'
AST_VALUE_OP_NE = 'ne'

AST_VALUE_OP_ADD = 'add'
AST_VALUE_OP_SUB = 'sub'
AST_VALUE_OP_MUL = 'mul'
AST_VALUE_OP_DIV = 'div'
AST_VALUE_OP_REM = 'rem'
AST_VALUE_OP_NEG = 'neg'
AST_VALUE_OP_POS = 'pos'

AST_VALUE_OP_CONS = 'cons'
AST_VALUE_OP_DEREF = 'deref'
AST_VALUE_OP_INDEX = 'index'
AST_VALUE_OP_ACCESS = 'access'

AST_VALUE_OP_CALL = 'call'
AST_VALUE_OP_REF = 'ref'
AST_VALUE_OP_SLICE = 'slice'
AST_VALUE_OP_SUBEXPR = 'subexpr'
AST_VALUE_OP_NEW = 'new'
AST_VALUE_OP_UNSAFE = 'unsafe'

AST_VALUE_OP_SIZEOF_TYPE = 'sizeof-type'
AST_VALUE_OP_SIZEOF_VALUE = 'sizeof-value'
AST_VALUE_OP_ALIGNOF_TYPE = 'alignof-type'
AST_VALUE_OP_ALIGNOF_VALUE = 'alignof-value'
AST_VALUE_OP_LENGTHOF_TYPE = 'lengthof-type'
AST_VALUE_OP_LENGTHOF_VALUE = 'lengthof-value'
AST_VALUE_OP_OFFSETOF = 'offsetof'

AST_VALUE_OP_DEFINED_TYPE = 'defined-type'
AST_VALUE_OP_DEFINED_VALUE = 'defined-value'

AST_VALUE_OP_VA_START = 43
AST_VALUE_OP_VA_ARG = 44
AST_VALUE_OP_VA_COPY = 45
AST_VALUE_OP_VA_END = 46


top_level_stoppers = ['type', 'let', 'const', 'var', 'func']
func_stoppers = ['let', 'var', 'if', 'while', 'return', 'type']
# Tokens no argument can start with: an argument list that reaches one has
# lost its `)`
args_stoppers = ['}'] + top_level_stoppers + func_stoppers

# 'func name: (...) -> Ret' is the recommended form; 'func name (...) -> Ret'
# still parses. Set to False to accept the colon-less form silently again,
# with no warning, while this syntax change is still being decided.
WARN_MISSING_FUNC_COLON = False

# The opening '{' of a body (func, if, else, while) may sit alone on the next
# line, one newline after the header; likewise 'else' may start the line
# after the '}' that closes the preceding branch. Set to False to require
# both on the same line — 'func f: () -> T' followed by a newline then
# always reads as a bodyless declaration, 'if c' / 'while c' followed by a
# newline is an error, and an 'else' on its own line is an unknown name.
ALLOW_BRACE_ON_NEXT_LINE = True


def ast_value_bad(ti):
	return {
		'isa': 'ast_value',
		'kind': AST_VALUE_BAD,
		'annos': [],
		'ti': ti
	}


# `&`, `|`, `^` and the shifts share one precedence level, so a chain that
# mixes two of them has no grouping to fall back on and the parentheses have
# to be written down.  Operators of the same kind chain freely: `<<` and `>>`
# count as one kind, the other three as one kind each.
bitwise_kind_of_op = {
	AST_VALUE_OP_BITWISE_AND: '&',
	AST_VALUE_OP_BITWISE_OR: '|',
	AST_VALUE_OP_BITWISE_XOR: '^',
	AST_VALUE_OP_SHL: 'shift',
	AST_VALUE_OP_SHR: 'shift',
}

bitwise_kind_of_token = {
	'&': '&',
	'|': '|',
	'^': '^',
	'<<': 'shift',
	'>>': 'shift',
}

# `==`, `!=`, `<`, `>`, `<=` and `>=` share one precedence level, so a chain of
# two of them would group from the left, and the left half is always a `Bool`:
# `a == b < c` is `(a == b) < c` and `a < b == f` is `(a < b) == f`.  Neither is
# what the line was meant to say, so a chain is refused and the parentheses
# that would settle it have to be written down.
comparison_ops = (AST_VALUE_OP_EQ, AST_VALUE_OP_NE, AST_VALUE_OP_LT, AST_VALUE_OP_GT, AST_VALUE_OP_LE, AST_VALUE_OP_GE)
comparison_tokens = ['==', '!=', '<', '>', '<=', '>=']

# `x op= y` is `x = x op y` with `x` evaluated once
assign_op_of_token = {
	'+=': AST_VALUE_OP_ADD,
	'-=': AST_VALUE_OP_SUB,
	'*=': AST_VALUE_OP_MUL,
	'/=': AST_VALUE_OP_DIV,
	'%=': AST_VALUE_OP_REM,
	'&=': AST_VALUE_OP_BITWISE_AND,
	'|=': AST_VALUE_OP_BITWISE_OR,
	'^=': AST_VALUE_OP_BITWISE_XOR,
	'<<=': AST_VALUE_OP_SHL,
	'>>=': AST_VALUE_OP_SHR,
}

def isUpperIdentifierToken(token):
	# skip _ before letters
	while len(token) > 0 and token[0] == '_':
		token = token[1:]
	if len(token) > 0:
		return token[0].isupper()
	return False


class Parser:
	def __init__(self):
		self.comment = None
		# closing tokens of the lists being parsed, innermost last
		self.closers = []
		# inside check(): the tokens are only looked at, and will be parsed
		# again for real — nothing to report yet
		self.is_trial = False
		pass

	def is_end(self):
		if self.tokens[self.ctoken][0] == None:
			return True
		return self.ctoken >= (len(self.tokens) - 1)


	#def is_blank(self, c):
	#	return c == ' ' or c == '\t' or c == '\n'

	def is_comment(self):
		c = self.ctok_class()
		return c in ['comment-line', 'comment-block']


	def skip1(self):
		if self.ctoken < (len(self.tokens) - 1):
			self.ctoken = self.ctoken + 1

	def skip(self, token):
		self.skip1()

	def skipn(self, token):
		while self.match(token):
			pass

	# Where an expression goes on past the end of the line (after a binary
	# operator, `(` or `=`): skip the line breaks and any comments between
	# it and the operand that follows.
	def skip_continuation(self):
		while self.match("\n") or self.skip_tokens_class(['comment-line', 'comment-block']):
			pass


	# The opposite: a place the line may not break at.  Reports the break and
	# steps over it, so that what follows is parsed as if on the same line.
	# Comments are seen through, they do not hide the break:
	#   type Q =  // comment
	#   	{x: Int32}
	def reject_line_break(self, where, what):
		n = 0
		while self.get_ntok(n)[0] in ('comment-line', 'comment-block'):
			n += 1
		if self.get_ntok(n)[0] != 'nl':
			return False
		if not self.is_trial:
			error("line break %s: %s" % (where, what), self.textInfo())
		self.skip_continuation()
		return True


	def ctok_class(self):
		return self.tokens[self.ctoken][0]


	def ctok(self):
		return self.tokens[self.ctoken][1]


	def getpos(self):
		return self.ctoken


	def setpos(self, pos):
		self.ctoken = pos

	# вернет ТОКЕН отстоящий на n от текущей позиции (или Null если там ничего нет)
	def get_ntok(self, n):
		if self.ctoken + n >= len(self.tokens):
			return None
		return self.tokens[self.ctoken + n]


	def tokenInfo(self):
		assert(len(self.tokens[self.ctoken]) == 3)
		return self.tokens[self.ctoken][2]


	def textInfo(self):
		tokenInfo = self.tokenInfo()
		return TextInfo(start=tokenInfo, mid=tokenInfo, end=tokenInfo)


	def gettok(self):
		t = self.ctok()
		self.skip1()
		return t


	#skip_tokens_class(['nl'])
	def skip_tokens_class(self, classes):
		res = False
		while self.ctok_class() in classes:
			self.skip1()
			res = True
		return res


	def skip_tokens(self, tokens):
		while self.look_any(tokens):
			self.skip1()


	# Token checks go by class as well as text: a string "}" or a comment
	# '//}' carries the same text as the '}' operator, so the text alone
	# never tells what a token is.
	def look(self, token):
		return self.look_at(0, token)


	def look_any(self, tokens):
		return self.look_at_any(0, tokens)


	# the token n positions ahead of the current one is `token`
	def look_at(self, n, token):
		t = self.get_ntok(n)
		if t == None or t[0] not in ('id', 'op', 'nl'):
			return False
		return t[1] == token


	def look_at_any(self, n, tokens):
		return any(self.look_at(n, t) for t in tokens)


	def look_nl(self):
		return self.ctok_class() == 'nl'


	# a statement (in a block or at the top level) ends at a newline or ';'
	def look_sep(self):
		return self.look_nl() or self.look(';')


	# step over the separators that end a statement; returns the number of
	# newlines among them — ';' is not an empty line
	def skip_seps(self):
		nl_cnt = 0
		while self.look_sep():
			if self.look_nl():
				nl_cnt += 1
			self.skip1()
		return nl_cnt


	# a statement ends at a separator, a '}' or a comment — 'var x = 1 x = 2'
	# is an error; skipped if the statement has already reported one
	# (errcnt — the count before it), so as not to pile up on it
	def need_stmt_end(self, errcnt):
		if self.look_sep() or self.look('}') or self.is_comment() or self.is_end():
			return
		if get_errcnt() != errcnt:
			return
		error("expected newline or ';'", self.textInfo())
		self.restore(['\n', ';', '}'])


	# step over the single newline that may separate `token` from what
	# precedes it — 'header\n{' and '}\nelse' (see ALLOW_BRACE_ON_NEXT_LINE);
	# only one, so a blank line is never skipped.  A comment on either line
	# is stepped over with it, but only if `token` does follow:
	#   if a == 10  // ten
	#   {
	def skip_nl_before(self, token):
		if not ALLOW_BRACE_ON_NEXT_LINE:
			return
		n = 0
		while self.get_ntok(n)[0] in ('comment-line', 'comment-block'):
			n += 1
		if self.get_ntok(n)[0] != 'nl':
			return
		n += 1
		while self.get_ntok(n)[0] == 'comment-block':
			n += 1
		if self.look_at(n, token):
			self.setpos(self.getpos() + n)

	def skip_nl_before_brace(self):
		self.skip_nl_before('{')


	def match(self, token):
		hit = self.look(token)
		if hit:
			self.skip1()
		return hit


	def token_class_is(self, clas):
		c = self.ctok_class()
		if c == clas:
			return True
		return False


	def need(self, token):
		ti = self.textInfo()
		yes = self.match(token)
		if not yes:
			error("expected '%s' token" % token, ti)
		return yes


	def is_assign_operator(self):
		return self.look("=")  #or self.look("<-") or self.look(":=")

	def is_number(self):
		return self.ctok_class() == 'num'

	def is_identifier(self):
		return self.ctok_class() == 'id'

	def is_Identifier(self):
		return self.ctok_class() == 'Id'

	def is_string(self):
		return self.ctok_class() == 'str'

	def is_operator(self):
		return self.ctok_class() == 'op'

	def is_tag(self):
		return self.ctok_class() == 'tag'


	# value identifier: the first letter (leading '_' skipped) must be small
	def parse_identifier(self):
		ti = self.textInfo()
		s = self.gettok()
		if isUpperIdentifierToken(s):
			error("value identifier must start with a small letter; '%s' names a type" % s, ti)
		return {'isa': 'ast_id', 'kind': AST_VALUE_ID, 'str': s, 'ti': ti}


	# type identifier: the first letter (leading '_' skipped) must be capital
	def parse_Identifier(self):
		ti = self.textInfo()
		s = self.gettok()
		if not isUpperIdentifierToken(s):
			error("type identifier must start with a capital letter; '%s' names a value" % s, ti)
		return {'isa': 'ast_id', 'kind': 'id', 'str': s, 'ti': ti}


	def need_sep(self, separators=['\n', ';'], stoppers=['}'], eat=True, restore_to=top_level_stoppers + func_stoppers):
		if self.look_any(separators):
			if eat:
				while self.is_operator() and self.look_any(separators):
					self.skip1()

		elif self.look_any(stoppers):
			pass
		elif self.ctok_class() in ['comment-line', 'comment-block']:
			self.skip1()
			pass
		else:
			error("expected separator", self.textInfo())
			self.restore(restore_to)
			return False

		return True

	#
	# Parse Type
	#


	def parse_type_record(self, start_ti):
		mid_ti = self.tokenInfo()
		end_ti = None
		self.need("{")
		fields = []

		while True:
			nl_cnt = 0
			comments = []
			annotations = []

			# Skip blanks, handle comments & annotations
			while True:
				comm = self.parse_if_comment()
				if comm != None:
					comm['nl'] = nl_cnt
					nl_cnt = 0
					comments.append(comm)
				elif self.token_class_is('annotation'):
					x = self.parse_annotation()
					x['nl'] = nl_cnt
					annotations.append(x)
				elif self.match("\n"):
					nl_cnt += 1
				elif self.match(","):
					pass
				else:
					break
			if self.look("}"):
				end_ti = self.tokenInfo()
				self.skip("}")
				break

			if self.is_end():
				end_ti = self.tokenInfo()
				error("expected '}' (unexpected end of file)", self.textInfo())
				break

			access_modifier = self.parse_access_modifier()
			f = self.parse_stmt_field(in_type=True)
			for ff in f:
				ff['access_modifier'] = access_modifier

			line_comm = self.parse_if_comment()

			# fields are separated by ',' or a newline — never ';'
			self.need_sep(separators=[',', '\n'], stoppers=['}'], eat=False, restore_to=['}', '\n'])

			if f:
				f[0].update({
					'annos': annotations,
					'comments': comments,
					'line_comment': line_comm,
					'nl': nl_cnt,
				})

				if len(f) > 1:
					for subf in f[1:]:
						subf.update({
							'annos': annotations,
							'line_comment': None,
							'comments': [],
							'nl': 1
						})

				fields.extend(f)

		return {
			'isa': 'ast_type',
			'kind': 'record',
			'fields': fields,
			'ti': TextInfo(start=start_ti, mid=mid_ti, end=end_ti)
		}


	def check_is_field(self):
		self.parse_access_modifier()
		if self.is_identifier():
			self.skip1()
			if self.match(':'):
				return True

			# still a field; parse_stmt_field() warns and recovers
			return self.missing_colon_type_follows()


	def is_annotation(self):
		return self.token_class_is('annotation')


	def check_is_type(self):
		self.parse_comments_annotations()

		if self.is_Identifier():
			return True

		elif self.is_identifier():
			# `record { ... }` — record type with explicit keyword
			if self.look('record') and self.look_at(1, '{'):
				return True

			# parse type expressions like 'builtin.machine.Word'
			while self.is_identifier():
				self.skip1() # skip ident
				if not self.look('.'):
					return False
				self.skip1() # skip '.'
				if self.is_Identifier():
					return True

			return False

		elif self.is_operator():
			token = self.gettok()
			if token == '*':
				# maybe it is pointer? (or it's 'deref' operation)
				return self.is_type_expr()

			elif token == '[':
				# maybe it is array?
				# FIXIT: очень тупо все это, но пока для начальных тестов канает
				cc = 1
				while cc > 0:
					if self.is_end():
						return False
					elif self.match('['):
						cc += 1
					elif self.match(']'):
						cc -= 1
					else:
						self.skip1()
				# the type is on the same line, or the brackets are a literal:
				#   let a = [5]
				#   Unit a        // not  [5]Unit a
				# a trailing comment does not hide the line break:
				#   let a = [5]  // comment
				#   Unit a
				self.skip_tokens_class(['comment-block'])
				if self.ctok_class() in ['nl', 'comment-line']:
					return False
				return self.is_type_expr()

			elif token == '(':
				self.skip_tokens_class(['nl', 'comment-line', 'comment-block'])
				# `(Int32)` — a parameter without a name; still a func type,
				# parse_stmt_field() reports it
				if self.is_type_name_as_field():
					return True

				if self.match(")"):
					return self.match("->") or self.match("{")

				# maybe it's func?
				if not self.match(")"):
					if self.check_is_field():
						return True

				return False

			elif token == '{':
				# {} / {id: ...}
				while self.skip_tokens_class(['nl']) or self.skip_tokens_class(['comment-line']) or self.skip_tokens_class(['comment-block']) or self.is_annotation():
					if self.is_annotation():
						self.parse_annotation()
					pass
				if self.match('}'):
					return True
				self.skip_tokens_class(['nl'])
				self.parse_access_modifier()
				# `{Int32}` — a field without a name; still a record,
				# parse_stmt_field() reports it
				if self.is_type_name_as_field():
					return True
				if self.is_identifier():
					self.skip1()
					if self.match(":"):
						return True
					return self.missing_colon_type_follows()


			return False

		elif self.is_annotation():
			self.parse_annotation()
			return self.check_is_type()

		else:
			return False

		return False


	def check(self, checker):
		pos = self.getpos()
		was_trial = self.is_trial
		self.is_trial = True
		result = checker()
		self.is_trial = was_trial
		self.setpos(pos)
		return result


	def is_type_expr(self):
		return self.check(self.check_is_type)

	# a ':' was expected but is missing; true if a type clearly follows
	# anyway (same line) — caller should warn and parse it as if the ':'
	# were there, instead of erroring out
	def missing_colon_type_follows(self):
		return not self.look_nl() and self.is_type_expr()

	# a type name stands where a field / parameter is expected:
	# `{Int32}`, `{x: Int32, Int32}`, `(Int32) -> Unit`
	def is_type_name_as_field(self):
		return self.is_Identifier() and self.look_at_any(1, [',', '}', ')', '\n'])

	def is_expr(self):
		return not self.is_type_expr()

	def parse_type_func(self):
		ti = self.textInfo()
		self.skip1()  # "("
		self.skip_tokens_class(['nl'])
		arghack = False
		fields = []
		# каждая итерация обязана съесть хотя бы один токен или выйти,
		# иначе неожиданный токен в списке параметров вешает парсер
		while True:
			self.skip_tokens_class(['nl', 'comment-line', 'comment-block'])
			if self.match(")"):
				break
			if self.is_end():
				error("expected ')' (unexpected end of file)", self.textInfo())
				break
			if self.is_identifier() or self.is_type_name_as_field():
				f = self.parse_stmt_field(in_type=True)
				if isinstance(f, list):
					fields.extend(f)
				else:
					fields.append(f)
			elif self.match("..."):
				arghack = True
			elif self.token_class_is('annotation'):
				x = self.parse_annotation()
				error("unexpected annotation in parameter list (an annotation goes before the type: `x: @%s T`)" % x['kind'], x['ti'])
			elif not self.look(","):
				error("unexpected token '%s' in parameter list" % self.ctok(), self.textInfo())
				self.skip1()
			self.skip_tokens_class(['nl', 'comment-line', 'comment-block'])
			self.match(",")

		if self.match("->"):
			t = self.expr_type()
			return {
				'isa': 'ast_type',
				'kind': 'func',
				'params': fields,
				'arghack': arghack,
				'to': t,
				'ti': ti
			}
		else:
			# error: function type return type not specified
			error("expected -> return type", ti)
			to = {
				'isa': 'ast_type',
				'kind': 'named',
				'id': {'isa': 'ast_id', 'kind': 'id', 'str': 'Unit', 'ti': ti},
				'annos': [],
				'ti': ti,
			}

			return {
				'isa': 'ast_type',
				'kind': 'func',
				'params': fields,
				'to': to,
				'arghack': arghack,
				'size': 0,
				'align': 0,
				'ti': ti
			}
		#return r


	def _parse_type_atom(self):
		start_ti = self.textInfo()

		if not self.is_type_expr():
			error("expected type expr", start_ti)
			return None

		# parse all annotations before
		annotations = []
		ca = self.parse_comments_annotations()
		#comments.extend(ca[0])
		annotations.extend(ca[1])

		start_ti = self.textInfo()

		t = {
			'isa': 'ast_type',
			'kind': 'unknown',
			'ti': start_ti
		}

		if self.look("("):
			t = self.parse_type_func()

		elif self.match("*"):
			to = self.expr_type()
			t = {
				'isa': 'ast_type',
				'kind': 'pointer',
				'to': to,
				'ti': TextInfo(start=start_ti, mid=start_ti, end=to['ti'])
			}

		elif self.look("{") or self.match("record"):
			t = self.parse_type_record(start_ti)

		elif self.match("["):
			size = None
			if self.match("]"):
				size = self.expr_ValueUndefined(start_ti)
			else:
				size = self.expr_value()
				self.need("]")
			of = self.expr_type()
			t = {
				'isa': 'ast_type',
				'kind': 'array',
				'of': of,
				'size': size,
				'ti': TextInfo(start=start_ti, mid=start_ti, end=of['ti'])
			}

		elif self.is_Identifier():
			id = self.parse_Identifier()
			t = {
				'isa': 'ast_type',
				'kind': 'named',
				'id': id,
				'ti': TextInfo(start=start_ti, mid=start_ti, end=start_ti)
			}

		elif self.is_identifier():
			left = [self.parse_identifier()]
			dot_ti = self.textInfo()
			if self.look("."):
				while self.match("."):
					if self.is_Identifier():
						break
					left.append(self.parse_identifier())

			right = self.parse_Identifier()
			#print(left)
			t = {
				'isa': 'ast_type',
				'kind': 'named',
				'module_path': left,
				'id': right,
				'ti': TextInfo(start=start_ti, mid=dot_ti, end=right['ti'])
			}

		t['annos'] = annotations
		return t


	def expr_type(self):
		t = self._parse_type_atom()
		if t is None:
			return None

		# or-type has the lowest priority: `*Int or Error` -> `(*Int) or Error`
		or_ti = self.textInfo()
		if self.match("or"):
			variants = [t]
			while True:
				r = self._parse_type_atom()
				variants.append(r)
				if not self.match("or"):
					break
			t = {
				'isa': 'ast_type',
				'kind': 'variant',
				'variants': variants,
				'annos': [],
				'ti': TextInfo(start=variants[0]['ti'], mid=or_ti, end=variants[-1]['ti'])
			}

		return t

	#
	# Parse Value
	#

	def expr_ValueUndefined(self, ti):
		return {
			'isa': 'ast_value',
			'kind': AST_VALUE_UNDEFINED,
			'annos': [],
			'ti': ti
		}


	def expr_value(self):
		x = self.expr_value_1()
		return x


	def expr_value_1(self):
		v = self.expr_value_2()
		while True:
			ti = self.textInfo()
			if self.match("or"):
				self.skip_continuation()
				r = self.expr_value_2()
				ti.start = v['ti']
				ti.end = r['ti']
				v = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_LOGIC_OR,
					'left': v,
					'right': r,
					'annos': [],
					'ti': ti
				}
			else:
				break
		return v


	def expr_value_2(self):
		v = self.expr_value_3()
		while True:
			ti = self.textInfo()
			if self.match("and"):
				self.skip_continuation()
				r = self.expr_value_3()
				ti.start = v['ti']
				ti.end = r['ti']
				v = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_LOGIC_AND,
					'left': v,
					'right': r,
					'annos': [],
					'ti': ti
				}
			else:
				break
		return v


	def expr_value_3(self):
		v = self.expr_value_4()
		while True:
			ti_mid = self.tokenInfo()
			ti = self.textInfo()

			if v['kind'] in comparison_ops and self.look_any(comparison_tokens):
				error("required parentheses", ti)
				v = ast_value_bad(ti)

			if self.match("=="):
				self.skip_continuation()
				r = self.expr_value_4()
				v = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_EQ,
					'left': v,
					'right': r,
					'annos': [],
					'ti': TextInfo(start=v['ti'].start, mid=ti_mid, end=r['ti'].end)
				}
			elif self.match("!="):
				self.skip_continuation()
				r = self.expr_value_4()
				v = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_NE,
					'left': v,
					'right': r,
					'annos': [],
					'ti': TextInfo(start=v['ti'].start, mid=ti_mid, end=r['ti'].end)
				}
			elif self.match("<"):
				self.skip_continuation()
				r = self.expr_value_4()
				v = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_LT,
					'left': v,
					'right': r,
					'annos': [],
					'ti': TextInfo(start=v['ti'].start, mid=ti_mid, end=r['ti'].end)
				}
			elif self.match(">"):
				self.skip_continuation()
				r = self.expr_value_4()
				v = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_GT,
					'left': v,
					'right': r,
					'annos': [],
					'ti': TextInfo(start=v['ti'].start, mid=ti_mid, end=r['ti'].end)
				}
			elif self.match("<="):
				self.skip_continuation()
				r = self.expr_value_4()
				v = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_LE,
					'left': v,
					'right': r,
					'annos': [],
					'ti': TextInfo(start=v['ti'].start, mid=ti_mid, end=r['ti'].end)
				}
			elif self.match(">="):
				self.skip_continuation()
				r = self.expr_value_4()
				v = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_GE,
					'left': v,
					'right': r,
					'annos': [],
					'ti': TextInfo(start=v['ti'].start, mid=ti_mid, end=r['ti'].end)
				}
			else:
				break
		return v


	def expr_value_4(self):
		v = self.expr_value_5()
		while True:
			ti_mid = self.tokenInfo()

			# Two bitwise operators of different kinds, side by side and
			# unparenthesised.  Arithmetic is not part of this: `+` never
			# meets a WordX, so a mixed chain there is a type error and the
			# type error is the more useful thing to say.
			left_kind = bitwise_kind_of_op.get(v['kind'])
			if left_kind != None:
				op_kind = bitwise_kind_of_token.get(self.ctok()) if self.is_operator() else None
				if op_kind != None and op_kind != left_kind:
					ti = self.textInfo()
					error("required parentheses", ti)
					# Take the operator and its right operand out of the way
					# and go on from a bad value: without this the rest of
					# the chain reports a second time, about types, over an
					# expression the parser has already refused.
					self.skip1()
					self.skip_continuation()
					self.expr_value_5()
					v = ast_value_bad(ti)
					continue

			if self.match("+"):
				self.skip_continuation()
				r = self.expr_value_5()
				v = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_ADD,
					'left': v,
					'right': r,
					'annos': [],
					'ti': TextInfo(start=v['ti'].start, mid=ti_mid, end=r['ti'].end)
				}
			elif self.match("-"):
				self.skip_continuation()
				r = self.expr_value_5()
				v = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_SUB,
					'left': v,
					'right': r,
					'annos': [],
					'ti': TextInfo(start=v['ti'].start, mid=ti_mid, end=r['ti'].end)
				}
			elif self.match("&"):
				self.skip_continuation()
				r = self.expr_value_5()
				v = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_BITWISE_AND,
					'left': v,
					'right': r,
					'annos': [],
					'ti': TextInfo(start=v['ti'].start, mid=ti_mid, end=r['ti'].end)
				}
			elif self.match("|"):
				self.skip_continuation()
				r = self.expr_value_5()
				v = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_BITWISE_OR,
					'left': v,
					'right': r,
					'annos': [],
					'ti': TextInfo(start=v['ti'].start, mid=ti_mid, end=r['ti'].end)
				}
			elif self.match("^"):
				self.skip_continuation()
				r = self.expr_value_5()
				v = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_BITWISE_XOR,
					'left': v,
					'right': r,
					'annos': [],
					'ti': TextInfo(start=v['ti'].start, mid=ti_mid, end=r['ti'].end)
				}
			elif self.match("<<"):
				self.skip_continuation()
				r = self.expr_value_5()
				v = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_SHL,
					'left': v,
					'right': r,
					'annos': [],
					'ti': TextInfo(start=v['ti'].start, mid=ti_mid, end=r['ti'].end)
				}
			elif self.match(">>"):
				self.skip_continuation()
				r = self.expr_value_5()
				v = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_SHR,
					'left': v,
					'right': r,
					'annos': [],
					'ti': TextInfo(start=v['ti'].start, mid=ti_mid, end=r['ti'].end)
				}
			else:
				break
		return v


	def expr_value_5(self):
		v = self.expr_value_6()
		while True:
			ti = self.textInfo()
			if self.match("*"):
				self.skip_continuation()
				r = self.expr_value_6()
				v = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_MUL,
					'left': v,
					'right': r,
					'annos': [],
					'ti': TextInfo(start=v['ti'].start, mid=ti, end=r['ti'].end)
				}
			elif self.match("/"):
				self.skip_continuation()
				r = self.expr_value_6()
				v = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_DIV,
					'left': v,
					'right': r,
					'annos': [],
					'ti': TextInfo(start=v['ti'].start, mid=ti, end=r['ti'].end)
				}
			elif self.match("%"):
				self.skip_continuation()
				r = self.expr_value_6()
				v = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_REM,
					'left': v,
					'right': r,
					'annos': [],
					'ti': TextInfo(start=v['ti'].start, mid=ti, end=r['ti'].end)
				}
			else:
				break
		return v


	def is_type_before_value(self):
		c = self.ctok_class()
		if c == 'num' or c == 'str':
			return False
		if c == 'id' and not self.look_at(1, '.'):
			return False
		if not self.is_type_expr():
			return False
		if self.look("{"):
			if self.look_at(1, '}'):
				# Встретили в выражении значения {} и не понимаем это тип {} или значение {} ?
				# считаем что если дальше None | NL | комментарий | ';' | ',' | ')' | ']' | '}' - то это литерал пустой записи
				# (эти токены не могут быть началом следующего значения, так что "тип перед значением" тут невозможен)
				nex = self.get_ntok(2)
				if nex == None:
					return False
				if (nex[0] in ('nl', 'comment-line', 'comment-block')) or self.look_at_any(2, [';', ',', ')', ']', '}']):
					return False
		return True

	# cons
	def expr_value_6(self):
		if self.is_type_before_value():
			ti = self.textInfo()
			t = self.expr_type()
			# the value goes on the line of its type: `Int32` alone on a
			# line, the value on the next one, is never a construction
			if self.ctok_class() in ['nl', 'comment-line']:
				error("value construction split across lines: the value must start on the line of its type", ti)
				# read on as if the value stood on that line, so the
				# construction does not fall apart into more errors —
				# unless the next line closes the list or is empty
				self.skip_tokens_class(['comment-line'])
				nex = self.get_ntok(1)
				if nex == None or nex[0] == None or self.look_at_any(1, ['}', ']', ')', '\n']):
					return ast_value_bad(ti)
				self.skip1()
			v = self.expr_value_6()
			return {
				'isa': 'ast_value',
				'kind': AST_VALUE_OP_CONS,
				'value': v,
				'type': t,
				'annos': [],
				'ti': TextInfo(start=ti, mid=ti, end=v['ti'].end)
			}

		else:
			return self.expr_value_7()



	def expr_value_7(self):
		start_ti = self.textInfo()
		if self.match("*"):
			v = self.expr_value_6()
			return {
				'isa': 'ast_value',
				'kind': AST_VALUE_OP_DEREF,
				'value': v,
				'annos': [],
				'ti': TextInfo(start=start_ti, mid=start_ti, end=v['ti'].end)
			}

		elif self.match("&"):
			v = self.expr_value_6()
			return {
				'isa': 'ast_value',
				'kind': AST_VALUE_OP_REF,
				'value': v,
				'annos': [],
				'ti': TextInfo(start=start_ti, mid=start_ti, end=v['ti'].end)
			}

		elif self.match("not"):
			v = self.expr_value_6()
			return {
				'isa': 'ast_value',
				'kind': AST_VALUE_OP_LOGIC_NOT,
				'value': v,
				'annos': [],
				'ti': TextInfo(start=start_ti, mid=start_ti, end=v['ti'].end)
			}

		elif self.match("~"):
			v = self.expr_value_6()
			return {
				'isa': 'ast_value',
				'kind': AST_VALUE_OP_BITWISE_NOT,
				'value': v,
				'annos': [],
				'ti': TextInfo(start=start_ti, mid=start_ti, end=v['ti'].end)
			}

		elif self.match("+"):
			v = self.expr_value_6()
			return {
				'isa': 'ast_value',
				'kind': AST_VALUE_OP_POS,
				'value': v,
				'annos': [],
				'ti': TextInfo(start=start_ti, mid=start_ti, end=v['ti'].end)
			}

		elif self.match("-"): #or self.match("−"):
			v = self.expr_value_6()
			return {
				'isa': 'ast_value',
				'kind': AST_VALUE_OP_NEG,
				'value': v,
				'annos': [],
				'ti': TextInfo(start=start_ti, mid=start_ti, end=v['ti'].end)
			}

		else:
			y = self.expr_value_8()
			return y


	def in_list(self, closer, parse, *args):
		self.closers.append(closer)
		rv = parse(*args)
		self.closers.pop()
		return rv


	def parse_args(self):
		# Leaves the closing `)` to the caller.  When it is missing, reports
		# it and stops where the enclosing statement can resume.
		args = []
		self.closers.append(')')
		while True:
			nl_cnt = 0
			while self.token_class_is('nl'):
				self.skip1()
				nl_cnt += 1

			if self.look(")"):
				break

			if self.is_end() or self.look_any(args_stoppers):
				error("expected ')' token", self.textInfo())
				break

			comm = self.parse_if_comment()
			if comm != None:
				#comm['nl'] = nl_cnt
				#args.append(comm)
				continue

			pos = self.getpos()
			mid_ti = self.textInfo()
			start_ti = mid_ti
			end_ti = mid_ti
			arg_value = self.expr_value()
			arg_id = None
			if self.look("="):
				mid_ti = self.textInfo()
				self.skip("=")
				if arg_value['kind'] != AST_VALUE_ID:
					error("expected identifier", arg_value['ti'])

				arg_id = arg_value
				self.reject_line_break("after '='", "the value must start on the same line")
				arg_value = self.expr_value()
				end_ti = self.textInfo()

			arg = {
				'isa': 'ast_kv',
				'key': arg_id,
				'value': arg_value,
				'nl': nl_cnt,
				'ti': TextInfo(start=start_ti, mid=mid_ti, end=end_ti)
			}
			args.append(arg)

			if not self.token_class_is('nl'):
				self.need_sep(separators=[',', '\n'], stoppers=[')'], restore_to=[')', '\n'] + args_stoppers)

			# An argument that stopped on a token it cannot use would be
			# re-parsed from the same place forever (BUG#20).
			if self.getpos() == pos:
				error("expected ')' token", self.textInfo())
				break

		self.closers.pop()
		return args


	def expr_value_8(self):
		# CALL, ACCESS, INDEX, SLICE
		v = self.expr_value_term()
		while True:
			mid_ti = self.textInfo()
			if self.match("("):
				args = self.parse_args()
				end_ti = self.textInfo()
				self.match(")")
				v = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_CALL,
					'left': v,
					'args': args,
					'annos': [],
					'nl': 0,
					'ti': TextInfo(start=v['ti'], mid=mid_ti, end=end_ti)
				}

			elif self.match("."):
				field_id = self.parse_identifier()
				v = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_ACCESS,
					'left': v,
					'right': field_id,
					'annos': [],
					'ti': TextInfo(start=v['ti'], mid=mid_ti, end=field_id['ti'])
				}

			elif self.match("["):
				#
				# ARRAY INDEXING OR SLICING
				#

				i = None
				j = None
				is_slicing = False

				one_line = "an index must start and end on the line of its brackets"
				self.reject_line_break("after '['", one_line)
				if self.match(":"):
					is_slicing = True
				else:
					i = self.expr_value()
					self.reject_line_break("inside an index", one_line)
					is_slicing = self.match(":")
				if is_slicing:
					self.reject_line_break("after ':'", one_line)
					if not self.look("]"):
						j = self.expr_value()
						self.reject_line_break("before ']'", one_line)
				end_ti = self.textInfo()
				self.need("]")

				if is_slicing:
					v = {
						'isa': 'ast_value',
						'kind': AST_VALUE_OP_SLICE,
						'left': v,
						'index_from': i,
						'index_to': j,
						'annos': [],
						'ti': TextInfo(start=v['ti'], mid=mid_ti, end=end_ti)
					}
					continue

				v = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_INDEX,
					'left': v,
					'index': i,
					'annos': [],
					'ti': TextInfo(start=v['ti'], mid=mid_ti, end=end_ti)
				}
			else:
				return v


	def parse_if_comment(self, merge=True):
		if self.token_class_is('comment-block'):
			return self.parse_comment_block()
		elif self.token_class_is('comment-line'):
			return self.parse_comment_line(merge)
		return None


	def parse_if_annotation(self):
		if self.token_class_is('annotation'):
			return self.parse_annotation()
		return None


	def parse_value_array(self, ti):
		ti_start = self.tokenInfo()
		items = []
		nl_cnt = 0
		item_id = 0
		self.need("[")
		ti_end = self.tokenInfo()
		while not self.match("]"):
			if self.is_end():
				error("expected ']' (unexpected end of file)", self.textInfo())
				break
			#self.skip_tokens_class(['nl'])
			nl_cnt = self.skip_blanks()

			comm = self.parse_if_comment()
			if comm != None:
				comm['nl'] = nl_cnt
				items.append(comm)
				continue

			if self.look("]"):
				ti_end = self.tokenInfo()
				self.skip("]")
				break

			item_value = self.expr_value()

			if not self.look_nl():
				self.need_sep(separators=[','], stoppers=[']'])

			item = {
				'isa': 'ast_kv',
				'key': item_id,
				'value': item_value,
				'nl': nl_cnt,
				'ti': item_value['ti']
			}
			items.append(item)

			item_id += 1

			if self.look("]"):
				ti_end = self.tokenInfo()
				self.skip("]")
				break

		return {
			'isa': 'ast_value',
			'kind': AST_VALUE_ARRAY,
			'items': items,
			'annos': [],
			'ti': TextInfo(start=ti_start, mid=ti_start, end=ti_end)
		}


	def parse_value_record(self, ti):
		ti_start = self.textInfo()
		items = []
		nl_cnt = 0
		self.need("{")
		ti_end = self.textInfo()
		while not self.match("}"):
			if self.is_end():
				error("expected '}' (unexpected end of file)", self.textInfo())
				break
			#self.skip_tokens_class(['nl'])
			nl_cnt = self.skip_blanks()

			comm = self.parse_if_comment()
			if comm != None:
				comm['nl'] = nl_cnt
				items.append(comm)
				continue

			if self.look("}"):
				ti_end = self.textInfo()
				self.skip("}")
				break

			item_ti = self.textInfo()
			item_id = self.parse_identifier()
			self.need("=")
			self.reject_line_break("after '='", "the value must start on the same line")
			item_value = self.expr_value()

			if not self.look_nl():
				self.need_sep(separators=[',', '\n'], stoppers=['}'])

			item = {
				'isa': 'ast_kv',
				'key': item_id,
				'value': item_value,
				'nl': nl_cnt,
				'ti': item_ti
			}
			items.append(item)

			if self.look("}"):
				ti_end = self.textInfo()
				self.skip("}")
				break

		ti = TextInfo(start=ti_start, mid=ti_start, end=ti_end)
		#info("here", ti)
		return {
			'isa': 'ast_value',
			'kind': AST_VALUE_RECORD,
			'items': items,
			'annos': [],
			'ti': ti
		}


	def parse_value_string(self, s, ti):
			str_len = 0
			new_s = ''
			i = 0
			while i < len(s):
				sym = s[i]

				if sym == '\\':

					# nexsym
					i += 1
					sym = s[i]

					if sym == '\\':
						new_s = new_s + '\\'
						i += 1
						continue

					elif sym == '"':
						# eat "\""
						new_s = new_s + sym
						str_len = str_len + 1
						i += 1
						continue

					# '\xHH' | '\u{HHHHHH}' ?
					is_hex = sym == 'x'
					is_unicode = sym == 'u'


					def isxdigit(char):
						return char in '0123456789abcdefABCDEF'


					code = 0

					# case \xHH (exactly 2 hex digits)
					if is_hex:
						cod = ""
						i += 1  # skip 'x' prefix
						while i < len(s) and len(cod) < 2:
							sym = s[i]
							if not isxdigit(sym):
								break
							cod = cod + sym
							i += 1
						if len(cod) != 2:
							error("expected exactly 2 hex digits after \\x", ti)
							cod = "00"
						i -= 1
						code = int(cod, 16)

					# case \u{HHHHHH} (1-6 hex digits, braces required)
					elif is_unicode:
						i += 1  # skip 'u' prefix
						if i >= len(s) or s[i] != '{':
							error("expected '{' after \\u", ti)
							code = 0
						else:
							i += 1  # skip '{'
							cod = ""
							while i < len(s) and isxdigit(s[i]) and len(cod) < 6:
								cod = cod + s[i]
								i += 1
							if cod == "" or i >= len(s) or s[i] != '}':
								error("expected \\u{H...H} with 1-6 hex digits", ti)
								code = 0
								if i < len(s) and s[i] == '}':
									pass  # consumed by the i += 1 below
								else:
									i -= 1  # compensate for the trailing i += 1 below
							else:
								code = int(cod, 16)
								if code > 0x10FFFF:
									error("\\u{%s} is outside the Unicode range (max 10FFFF)" % cod, ti)
									code = 0
								# i stays on '}', consumed by the i += 1 below

					elif sym == 'n': code = ord("\n")   # LF
					elif sym == '"': code = ord("\"")   # QUOTE2
					elif sym == "'": code = ord("'")    # QUOTE1
					elif sym == '\\': code = ord("\\")  # BACKSLASH
					elif sym == 'r': code = ord("\r")   # CR
					elif sym == 't': code = ord("\t")   # TAB
					elif sym == 'a': code = ord("\a")   # BELL
					elif sym == 'b': code = ord("\b")   # BACKSPACE
					#elif sym == 'e': code = 0x1B       # ESC
					elif sym == 'v': code = ord("\v")   # VT
					elif sym == 'f': code = ord("\f")   # FF

					if is_unicode:
						sym = utf32cc_to_utf8_str(code)
					else:
						sym = chr(code)

				str_len = str_len + 1
				new_s = new_s + sym
				i += 1

			string = ''.join(new_s)

			return {
				'isa': 'ast_value',
				'kind': AST_VALUE_STRING,
				'len': str_len,  # in Characters (!)
				'str': string,
				'annos': [],
				'ti': ti
			}

	# The parentheses of `sizeof(...)`, `unsafe(...)` and the like: the line
	# may break inside them, as in a plain `(...)`
	def need_open_paren(self):
		self.need("(")
		self.skip_continuation()

	# returns the position of the ')'
	def need_close_paren(self):
		self.skip_continuation()
		end_ti = self.tokenInfo()
		self.need(")")
		return end_ti


	def expr_value_term(self):
		ti_start = self.textInfo()

		if self.match("("):
			self.skip_continuation()
			v = self.expr_value()
			self.skip_continuation()
			ti_end = self.textInfo()
			self.need(")")
			return {
				'isa': 'ast_value',
				'kind': AST_VALUE_OP_SUBEXPR,
				'value': v,
				'annos': [],
				'ti': TextInfo(start=ti_start, mid=v['ti'].mid, end=ti_end)
			}

		elif self.match("new"):
			mid_ti = self.textInfo()
			self.need_open_paren()
			v = self.expr_value()
			end_ti = self.need_close_paren()
			return {
				'isa': 'ast_value',
				'kind': AST_VALUE_OP_NEW,
				'value': v,
				'annos': [],
				'ti': TextInfo(start=ti_start, mid=mid_ti, end=end_ti)
			}

		elif self.match("unsafe"):
			mid_ti = self.textInfo()
			self.need_open_paren()
			v = self.expr_value()
			end_ti = self.need_close_paren()
			return {
				'isa': 'ast_value',
				'kind': AST_VALUE_OP_UNSAFE,
				'value': v,
				'annos': [],
				'ti': TextInfo(start=ti_start, mid=mid_ti, end=end_ti)
			}

		elif self.match("sizeof"):
			mid_ti = self.textInfo()
			self.need_open_paren()
			rv = None
			if self.is_type_expr():
				t = self.expr_type()
				rv = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_SIZEOF_TYPE,
					'type': t,
					'annos': [],
				}
			else:
				v = self.expr_value()
				rv = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_SIZEOF_VALUE,
					'value': v,
					'annos': [],
				}
			end_ti = self.need_close_paren()
			rv['ti'] = TextInfo(start=ti_start, mid=mid_ti, end=end_ti)
			return rv

		elif self.match("alignof"):
			mid_ti = self.textInfo()
			self.need_open_paren()
			rv = None
			if self.is_type_expr():
				t = self.expr_type()
				rv = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_ALIGNOF_TYPE,
					'type': t,
					'annos': [],
				}
			else:
				v = self.expr_value()
				rv = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_ALIGNOF_VALUE,
					'value': v,
					'annos': [],
				}
			end_ti = self.need_close_paren()
			rv['ti'] = TextInfo(start=ti_start, mid=mid_ti, end=end_ti)
			return rv

		elif self.match("offsetof"):
			mid_ti = self.textInfo()
			self.need_open_paren()
			t = self.expr_type()
			self.need('.')
			f = self.parse_identifier()
			end_ti = self.need_close_paren()
			return {
				'isa': 'ast_value',
				'kind': AST_VALUE_OP_OFFSETOF,
				'type': t,
				'field': f,
				'annos': [],
				'ti': TextInfo(start=ti_start, mid=mid_ti, end=end_ti)
			}

		elif self.match("lengthof"):
			mid_ti = self.textInfo()
			self.need_open_paren()
			if self.is_type_expr():
				t = self.expr_type()
				end_ti = self.need_close_paren()
				return {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_LENGTHOF_TYPE,
					'type': t,
					'annos': [],
					'ti': TextInfo(start=ti_start, mid=mid_ti, end=end_ti)
				}
			else:
				v = self.expr_value()
				end_ti = self.need_close_paren()
				return {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_LENGTHOF_VALUE,
					'value': v,
					'annos': [],
					'ti': TextInfo(start=ti_start, mid=mid_ti, end=end_ti)
				}

		elif self.match("__va_start"):
			mid_ti = self.textInfo()
			self.need_open_paren()
			v0 = self.expr_value()
			self.need(",")
			self.skip_continuation()
			v1 = self.expr_value()
			end_ti = self.need_close_paren()
			return {
				'isa': 'ast_value',
				'kind': AST_VALUE_OP_VA_START,
				'values': [v0, v1],
				'annos': [],
				'ti': TextInfo(start=ti_start, mid=mid_ti, end=end_ti)
			}

		elif self.match("__va_copy"):
			mid_ti = self.textInfo()
			self.need_open_paren()
			v0 = self.expr_value()
			self.need(",")
			self.skip_continuation()
			v1 = self.expr_value()
			end_ti = self.need_close_paren()
			return {
				'isa': 'ast_value',
				'kind': AST_VALUE_OP_VA_COPY,
				'values': [v0, v1],
				'annos': [],
				'ti': TextInfo(start=ti_start, mid=mid_ti, end=end_ti)
			}

		elif self.match("__va_end"):
			mid_ti = self.textInfo()
			self.need_open_paren()
			v = self.expr_value()
			end_ti = self.need_close_paren()
			return {
				'isa': 'ast_value',
				'kind': AST_VALUE_OP_VA_END,
				'value': v,
				'annos': [],
				'ti': TextInfo(start=ti_start, mid=mid_ti, end=end_ti)
			}

		elif self.match("__va_arg"):
			mid_ti = self.textInfo()
			self.need_open_paren()
			v = self.expr_value()
			self.need(",")
			self.skip_continuation()
			t = self.expr_type()
			end_ti = self.need_close_paren()
			return {
				'isa': 'ast_value',
				'kind': AST_VALUE_OP_VA_ARG,
				'va_list': v,
				'type': t,
				'annos': [],
				'ti': TextInfo(start=ti_start, mid=mid_ti, end=end_ti)
			}

		elif self.match("__defined"):
			mid_ti = self.textInfo()
			self.need_open_paren()
			rv = None
			if self.is_type_expr():
				t = self.expr_type()
				rv = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_DEFINED_TYPE,
					'type': t,
					'annos': [],
				}
			else:
				v = self.expr_value()
				rv = {
					'isa': 'ast_value',
					'kind': AST_VALUE_OP_DEFINED_VALUE,
					'value': v,
					'annos': [],
				}
			end_ti = self.need_close_paren()
			rv['ti'] = TextInfo(start=ti_start, mid=mid_ti, end=end_ti)
			return rv

		elif self.is_identifier():
			id = self.parse_identifier()
			return {
				'isa': 'ast_value',
				'kind': AST_VALUE_ID,
				'str': id['str'],
				'annos': [],
				'ti': ti_start
			}

		elif self.is_number():
			numstr = self.gettok()
			return {
				'isa': 'ast_value',
				'kind': AST_VALUE_NUMBER,
				'str': numstr,
				'annos': [],
				'ti': ti_start
			}

		elif self.is_string():
			ti = self.tokenInfo()
			s = self.gettok()
			return self.parse_value_string(s, ti_start)

#		elif self.is_tag():
#			num = self.gettok()
#			return {'isa': 'ast_value', 'kind': 'tag', 'tag': num, 'ti': ti_start}

		elif self.look("["):
			return self.in_list(']', self.parse_value_array, ti_start)

		elif self.look("{"):
			return self.in_list('}', self.parse_value_record, ti_start)

		else:
			cl = self.ctok_class()
			tokstr = self.ctok()

			if cl == 'nl':
				tokstr = 'newline'
			elif cl == None:
				tokstr = 'end-of-file'

			error("unexpected token '%s'" % tokstr, self.textInfo())
			# The closer of the list around this value is left for that
			# list to end on.
			if not (len(self.closers) > 0 and self.look_any([self.closers[-1], ','])):
				self.skip1()
			return ast_value_bad(ti_start)


	#
	# Parse Statement
	#

	def stmt_let(self):
		ti_start = self.tokenInfo()
		self.skip("let")
		xx = self.parse_stmt_field()
		for x in xx:
			x['isa'] = 'ast_stmt'
			x['kind'] = 'let'
			x['ti'].start = ti_start
		return xx


	def stmt_const(self):
		ti_start = self.tokenInfo()
		self.skip("const")
		xx = self.parse_stmt_field()
		for x in xx:
			x['isa'] = 'ast_stmt'
			x['kind'] = 'const'
			x['ti'].start = ti_start
		return xx


	def stmt_var(self):
		ti_start = self.tokenInfo()
		self.skip("var")
		xx = self.parse_stmt_field()
		for x in xx:
			x['isa'] = 'ast_stmt'
			x['kind'] = 'var'
			x['ti'].start = ti_start
		return xx


	def stmt_if(self, ti_start=None):
		if ti_start == None:
			ti_start = self.tokenInfo()
			self.skip("if")
		c = self.expr_value()
		t = self.stmt_block()
		e = None
		self.skip_nl_before('else')
		if self.match('else'):
			ti = self.textInfo()
			if self.match('if'):
				e = self.stmt_if(self.tokenInfo())
			else:
				e = self.stmt_block()
			e['ti'] = ti
		return {
			'isa': 'ast_stmt',
			'kind': 'if',
			'cond': c,
			'then': t,
			'else': e,
			'annos': [],
			'ti': TextInfo(start=ti_start, mid=ti_start, end=ti_start),
			'nl': 0
		}


	def stmt_while(self):
		ti_start = self.tokenInfo()
		self.skip("while")
		cond = self.expr_value()
		stmt = self.stmt_block()
		return {
			'isa': 'ast_stmt',
			'kind': 'while',
			'cond': cond,
			'stmt': stmt,
			'annos': [],
			'ti': TextInfo(start=ti_start, mid=ti_start, end=ti_start),
			'nl': 0
		}


	def stmt_return(self):
		ti_start = self.tokenInfo()
		ti_end = ti_start
		self.skip("return")

		v = None
		if not (self.look_sep() or self.look("}") or self.is_comment()):
			v = self.expr_value()
			ti_end = v['ti'].end

		return {
			'isa': 'ast_stmt',
			'kind': 'return',
			'value': v,
			'annos': [],
			'ti': TextInfo(start=ti_start, mid=ti_start, end=ti_end),
		}


	def stmt_again(self):
		ti = self.tokenInfo()
		self.skip("again")
		return {
			'isa': 'ast_stmt',
			'kind': 'again',
			'annos': [],
			'ti': TextInfo(start=ti, mid=ti, end=ti),
		}


	def stmt_break(self):
		ti = self.tokenInfo()
		self.skip("break")
		return {
			'isa': 'ast_stmt',
			'kind': 'break',
			'annos': [],
			'ti': TextInfo(start=ti, mid=ti, end=ti),
		}


	def stmt_asm(self):
		ti_start = self.tokenInfo()
		v = self.expr_value()
		if v['kind'] != AST_VALUE_OP_CALL:
			error("expected '(' token", self.textInfo())
			return {'isa': 'ast_stmt', 'kind': 'value', 'value': ast_value_bad(v['ti']), 'annos': [], 'ti': v['ti']}
		return {
			'isa': 'ast_stmt',
			'kind': 'asm',
			'args': v['args'],
			'annos': [],
			'ti': TextInfo(start=ti_start, mid=ti_start, end=v['ti'].end),
		}


	def stmt_expr_value(self):
		v = self.expr_value()

		assign_ti = self.textInfo()
		if self.is_assign_operator():
			# stmt assign
			self.skip1() # skip assign operator
			self.skip_continuation()
			r = self.expr_value()
			return {
				'isa': 'ast_stmt',
				'kind': 'assign',
				'left': v,
				'right': r,
				'annos': [],
				'ti': assign_ti
			}

		for token, op in assign_op_of_token.items():
			if self.match(token):
				self.skip_continuation()
				r = self.expr_value()
				return {
					'isa': 'ast_stmt',
					'kind': 'assign_op',
					'op': op,
					'left': v,
					'right': r,
					'annos': [],
					'ti': assign_ti
				}

		return {
			'isa': 'ast_stmt',
			'kind': 'value',
			'value': v,
			'annos': [],
			'ti': v['ti'],
		}



	def skip_blanks(self):
		nl_cnt = 0
		while not self.is_end():
			if not self.look_nl():
				break

			self.skip1()
			nl_cnt = nl_cnt + 1
			continue

		return nl_cnt



	def stmt_block(self):
		ti = self.textInfo()
		#print('stmt_block')

		spaceline_cnt = 0
		self.skip_nl_before_brace()
		brace_ti = self.textInfo()
		self.need("{")
		stmts = []
		# the comments after the last statement: they stay out of `stmts`,
		# where the last statement is checked to be a `return`
		#   return x  // done
		#   }
		end_comments = []
		end_ti = None
		while True:
			s = None

			ca = self.parse_comments_annotations()
			comments = ca[0]
			spaceline_cnt = ca[2]

			end_ti = self.textInfo()
			if self.match('}'):
				end_comments = comments
				break

			# The comment right above a statement goes with it, as at the
			# top level; the ones further up, cut off from it by a blank
			# line, stand on their own.
			comment = None
			if comments != [] and spaceline_cnt == 1:
				comment = comments.pop()
			for c in comments:
				c['annos'] = []
				stmts.append(c)

			# nothing past the end of the file can close the block: a statement
			# parsed there would not move and be re-parsed forever (BUG#79)
			if self.is_end():
				error("expected '}' (unexpected end of file)", self.textInfo())
				note("to match this '{'", brace_ti)
				break

			errcnt = get_errcnt()

			if self.look('let'):
				s = self.stmt_let()
			elif self.look('if'):
				s = self.stmt_if()
			elif self.look('while'):
				s = self.stmt_while()
			elif self.look('return'):
				s = self.stmt_return()
			elif self.look('var'):
				s = self.stmt_var()
			elif self.look('again'):
				s = self.stmt_again()
			elif self.look('break'):
				s = self.stmt_break()
			elif self.look('type'):
				s = self.parse_def_type()
			elif self.look('const'):
				s = self.stmt_const()
			elif self.look('func'):
				s = self.parse_def_func()
			elif self.look('__asm'):
				s = self.stmt_asm()
			else:
				s = self.stmt_expr_value()

			if s != None:
				self.need_stmt_end(errcnt)

				if isinstance(s, list):
					s[0]['nl'] = spaceline_cnt
					s[0]['comment'] = comment
					s[0]['annos'] = ca[1]
					stmts.extend(s)
				else:
					s['nl'] = spaceline_cnt
					s['comment'] = comment
					s['annos'] = ca[1]
					stmts.append(s)

			spaceline_cnt = 0

		return {
			'isa': 'ast_stmt',
			'kind': 'block',
			'stmts': stmts,
			'end_comments': end_comments,
			'annos': [],
			'nl': 0,
			'ti': ti,
			'end_ti': end_ti
		}


	def parse_access_modifier(self):
		if not self.look_any(['public', 'private']): #or self.look('export'):
			return 'undefined'
		modifier = self.gettok()
		# the top level would take the line break for the end of a definition
		# and forget the modifier:
		#   public
		#   func f () -> Unit {}   // stays private
		self.reject_line_break("after '%s'" % modifier, "the definition must start on the same line")
		if (self.look(';') or self.is_end()) and not self.is_trial:
			error("expected definition after '%s'" % modifier, self.textInfo())
		return modifier


	def parse_comments_annotations(self):
		comments = []
		annotations  = []
		nl_cnt = 0

		while not self.is_end():
			nl_cnt = self.skip_seps()

			# nl_cnt == 0: the comment trails the line before it
			comm = self.parse_if_comment(merge=nl_cnt > 0)
			if comm != None:
				comm['nl'] = nl_cnt
				comments.append(comm)
				continue

			anno = self.parse_if_annotation()
			if anno != None:
				anno['nl'] = nl_cnt
				annotations.append(anno)
				continue

			break

		return (comments, annotations, nl_cnt)


	def parse_annotations(self, nl_cnt=0):
		anno = []
		while not self.is_end():
			if self.token_class_is('annotation'):
				x = self.parse_annotation()
				x['nl'] = nl_cnt
				anno.append(x)
			#elif self.match("\n"):
			#	pass
			else:
				break
			nl_cnt += self.skip_blanks()

		return (anno, nl_cnt)


	#
	# Top Level Directives
	#

	def parse_include(self):
		ti_start = self.textInfo()
		self.skip("include")
		import_expr = self.expr_value()
		ti_end = import_expr['ti'].end

		return {
			'isa': 'ast_directive',
			'kind': 'include',
			'expr': import_expr,
			'is_include': True,
			'as': None,
			'args': [],
			'ti': TextInfo(start=ti_start, mid=ti_start, end=ti_end)
		}


	def parse_import(self, include=False):
		ti_start = self.textInfo()
		self.skip("import")
		import_expr = self.expr_value()
		ti_end = import_expr['ti'].end

		_as = None
		if self.match("as"):
			_as = self.parse_identifier()
			ti_end = _as['ti'].end

		return {
			'isa': 'ast_directive',
			'kind': 'import',
			'expr': import_expr,
			'is_include': False,
			'as': _as,
			'args': [],
			'annos': [],
			'ti': TextInfo(start=ti_start, mid=ti_start, end=ti_end)
		}



	def parse_def_func(self):
		ti_start = self.textInfo()
		self.skip("func")
		id = self.parse_identifier()

		if not self.match(":"):
			if not self.missing_colon_type_follows():
				error("expected ':' token", self.textInfo())
			elif WARN_MISSING_FUNC_COLON:
				warning("function signature should be preceded by ':' — write 'func %s: (...) -> ...'" % id['str'], self.textInfo())

		ftyp = self.expr_type()

		if self.is_comment():
			self.skip1()

#		while self.is_comment() or self.look_nl():
#			if self.is_end():
#				break
#			self.skip1()

		end_ti = ftyp['ti'].end
		stmt = None

		# allow a single newline between the signature and '{' — a bare '{'
		# can never start a top-level or nested statement on its own, so this
		# is unambiguous with the no-body (prototype) case
		self.skip_nl_before_brace()
		if self.look("{"):
			stmt = self.stmt_block()
			end_ti= stmt['ti'].end

		return {
			'isa': 'ast_definition',
			'kind': 'func',
			'id': id,
			'type': ftyp,
			'stmt': stmt,
			'access_modifier': 'undefined',
			'ti': TextInfo(start=ti_start, mid=ti_start, end=end_ti)
		}


	def parse_stmt_field(self, in_type=False):
		ti_start = self.textInfo()
		ti_mid = ti_start
		ti_end = ti_start

		# record field / func parameter without a name: `{Int32}`, `(Int32)`
		if in_type and self.is_type_name_as_field():
			error("invalid field definition: expected 'name: Type', got type '%s'" % self.ctok(), ti_start)
			self.skip1()
			return []

		id = self.parse_identifier()

		ids = [id]
		while self.match(","):
			id = self.parse_identifier()
			ids.append(id)

		t = None
		if self.look(":"):
			ti_mid = self.textInfo()
			self.skip(":")
			t = self.expr_type()
			if t != None:
				ti_end = t['ti'].end
		elif self.missing_colon_type_follows():
			warning("missing ':' before type", self.textInfo())
			ti_mid = self.textInfo()
			t = self.expr_type()
			if t != None:
				ti_end = t['ti'].end
		else:
			t = None

		init_value = None
		if self.is_assign_operator():
			self.skip1() # skip assign operator
			self.skip_continuation()
			init_value = self.expr_value()
			ti_end = init_value['ti'].end
		else:
			init_value = self.expr_ValueUndefined(ti_mid)

		res = []
		for id in ids:
			xx = {
				'isa': 'ast_stmt',
				'kind': 'field',
				'id': id,
				'type': t,
				'init_value': init_value,
				'access_modifier': 'undefined',
				'annos': [],
				'nl': 1,
				'ti': TextInfo(start=ti_start, mid=ti_mid, end=ti_end)
			}
			res.append(xx)

		return res


	def parse_def_const(self):
		ti_start = self.tokenInfo()
		self.skip("const")
		xx = self.parse_stmt_field()
		for x in xx:
			x['isa'] = 'ast_definition'
			x['kind'] = 'const'
			x['ti'].start = ti_start
		return xx


	def parse_def_var(self):
		ti_start = self.tokenInfo()
		self.skip("var")
		xx = self.parse_stmt_field()
		for x in xx:
			x['isa'] = 'ast_definition'
			x['kind'] = 'var'
			x['ti'].start = ti_start
		return xx


	def parse_def_type(self):
		ti = self.textInfo()
		self.skip("type")
		id = self.parse_Identifier()

		if self.is_comment():
			self.skip1()

		# `type T` with nothing after the name is a declaration
		# of a type defined elsewhere (see @extern)
		if self.look_sep() or self.is_end():
			return {
				'isa': 'ast_definition',
				'kind': 'type',
				'id': id,
				'type': None,
				'is_decl': True,
				'access_modifier': 'undefined',
				'ti': ti
			}

		self.need("=")

		t = None
		if self.is_type_expr():
			self.reject_line_break("after '='", "the type must start on the same line")
			t = self.expr_type()
		else:
			error("expected type expr", self.textInfo())

		# the error is already reported — skip the rest of the definition,
		# so the top level does not trip over its tail
		if t is None:
			self.restore_top_level()

		return {
			'isa': 'ast_definition',
			'kind': 'type',
			'id': id,
			'type': t,
			'is_decl': False,
			'access_modifier': 'undefined',
			'ti': ti
		}


	def restore_top_level(self):
		while not self.is_end():
			if self.look_any(['func', 'const', 'var', 'type', 'exist', 'extern', 'include', 'import']):
				break
			self.skip1()


	# merge=False for a comment that trails a line of code: the comment
	# lines under it start a comment of their own
	#   let n = 30  // trails `let`
	#   // about the next statement
	def parse_comment_line(self, merge=True):
		ti = self.textInfo()
		x = self.gettok()
		lines = [x]
		#pos = self.getpos()
		# Связываем все идущие под ряд линейные комментарии в один
		while merge and not self.is_end():
			pos = self.getpos()
			if self.match("\n"):
				if self.token_class_is('comment-line'):
					x = self.gettok()
					lines.append(x)
				else:
					self.setpos(pos)
					break

		return {
			'isa': 'ast_comment',
			'kind': 'comment-line',
			'lines': lines,
			'nl': 0,
			'ti': ti
		}


	def parse_comment_block(self):
		ti = self.textInfo()
		x = self.gettok()
		return {
			'isa': 'ast_comment',
			'kind': 'comment-block',
			'text': x,
			'nl': 0,
			'ti': ti
		}


	def parse_annotation(self):
		ti = self.textInfo()
		x = self.gettok()

		args = []
		if self.match("("):
			args = self.parse_args()
			self.match(")")

		return {
			'isa': 'ast_annotation',
			'kind': x,
			'args': args,
			'ti': ti
		}


	def parse_pragma(self):
		ti = self.textInfo()
		x = self.gettok()  # 'pragma'
		id = self.parse_identifier() # pragma 'name'

		# a trailing comment ends the arguments, as it ends any statement:
		# `pragma do_not_include  // why` has none
		args = []
		while not (self.look_sep() or self.is_comment() or self.is_end()):
			args.append(self.expr_value())
			if not self.match(","):
				break

		dir = {
			'isa': 'ast_directive',
			'kind': x,
			'id': id,
			'args': args,
			'ti': ti
		}

		return dir


	def skipnl(self):
		n = 0
		if self.match('\n'):
			n = n + 1
		return n


	def parse(self, tokens):
		if len(tokens) == 0:
			return []

		self.tokens = drop_inline_comments(tokens)
		self.ctoken = 0

		output = []

		spaceline_cnt = 0

		while self.skipnl():
			spaceline_cnt += 1
		# the comment that opens the file is its header: it belongs to the
		# file, not to the definition under it (see Module.header_comment)
		comm = self.parse_if_comment()
		if comm != None:
			comm['nl'] = spaceline_cnt
			spaceline_cnt = 0
		while self.skipnl():
			spaceline_cnt += 1
		if self.match('module'):
			ti = self.textInfo()
			s = self.gettok()
			module_str = self.parse_value_string(s, ti)
			module_directive = {
				'isa': 'ast_directive',
				'kind': 'module',
				'line': module_str,
				'comment': comm,
				'ti': ti
			}
			output.append(module_directive)
		elif comm != None:
			comm['header'] = True
			output.append(comm)


		annotations = []
		seen_definition = False
		#comments = []
		while not self.is_end():
			# the blank lines before a definition are the ones above its
			# first annotation; ca[1] also counts the line break that ends
			# each annotation, and gave '@inline' an extra blank line
			ca = self.parse_annotations(nl_cnt=spaceline_cnt)
			annotations.extend(ca[0])

			errcnt = get_errcnt()

			access_modifier = self.parse_access_modifier()
			# `public` + line break + `@inline`: the break is reported already
			if access_modifier != 'undefined' and get_errcnt() != errcnt:
				annotations.extend(self.parse_annotations()[0])

			x = None
			errcnt = get_errcnt()

			if self.look_sep():
				spaceline_cnt += self.skip_seps()

				if spaceline_cnt > 1:
					if self.comment != None:
						output.append(self.comment)
						self.comment = None

				continue

			if self.look('func'):
				x = self.parse_def_func()
			elif self.look('const'):
				x = self.parse_def_const()
			elif self.look('var'):
				x = self.parse_def_var()
			elif self.look('type'):
				x = self.parse_def_type()
			elif self.token_class_is('comment-block'):
				if self.comment != None:
					output.append(self.comment)
				self.comment = self.parse_comment_block()
				self.comment['nl'] = spaceline_cnt
				spaceline_cnt = 0
				continue
			elif self.token_class_is('comment-line'):
				# a comment that trails a definition (spaceline_cnt == 0)
				# stands alone; so does one with another comment under it
				if self.comment != None:
					output.append(self.comment)
				self.comment = self.parse_comment_line(merge=spaceline_cnt > 0)
				self.comment['nl'] = spaceline_cnt
				spaceline_cnt = 0
				continue
			elif self.look('pragma'):
				x = self.parse_pragma()
			elif self.look('import'):
				x = self.parse_import()
			elif self.look('include'):
				x = self.parse_include()
			else:
				error("unexpected token '%s'" % self.ctok(), self.textInfo())
				self.restore_top_level()
				continue

			if x != None:
				self.need_stmt_end(errcnt)

				# directives act on the whole module, so they stand at its
				# head; one below a definition would act above itself:
				#   func f () -> Unit {}
				#   pragma prefix "q"   ->   error (would rename f)
				if not isinstance(x, list) and x['isa'] == 'ast_directive':
					if seen_definition:
						error("%s must come before the first definition" % x['kind'], x['ti'])
						x = None
				else:
					seen_definition = True

			if x != None:
				if not isinstance(x, list):
					if x['isa'] == 'ast_directive' and x['kind'] != 'include':
						if access_modifier != 'undefined':
							error("%s cannot have any access level modifier" % x['kind'], x['ti'])

					x['comment'] = self.comment
					x['nl'] = spaceline_cnt
					x['access_modifier'] = access_modifier
					x['annos'] = annotations
					output.append(x)
				else:
					for xx in x:
						xx['nl'] = 1
						xx['access_modifier'] = access_modifier
						xx['annos'] = annotations
					x[0]['nl'] = spaceline_cnt
					x[0]['comment'] = self.comment
					output.extend(x)

			self.comment = None
			annotations = []
			spaceline_cnt = 0

		# the comment the file ends with has no definition to go with
		if self.comment != None:
			output.append(self.comment)
			self.comment = None

		return output



	def restore(self, stoppers):
		while not self.look_any(stoppers):
			if self.is_end():
				return
			self.skip1()


# A block comment with code on both sides of it on its line is dropped before
# parsing.  A comment ends a statement, so left in place it would cut this one
# in two:
#   let c = a /* minus */ - b   ->   let c = a
#                                    -b
# One that opens or closes the line stays: the `modest` backend prints it.
def drop_inline_comments(tokens):
	output = []
	i = 0
	while i < len(tokens):
		start = i
		while tokens[i][0] == 'comment-block':
			i += 1
		is_after_code = start > 0 and tokens[start - 1][0] != 'nl'
		is_before_code = tokens[i][0] not in (None, 'nl', 'comment-line')
		if not (is_after_code and is_before_code):
			output.extend(tokens[start:i])
		output.append(tokens[i])
		i += 1
	return output

