# src/printer.py
#
# HLIR types and values printed as Modest source.  Semantic names types
# with it in diagnostics; -mbackend=modest prints expressions with it and
# adds the statements and the file around them.  HLIR itself does not
# print.
#
# A multi-line record or literal is indented from `indent`, the level of
# the statement it stands in: the caller passes its own, the nesting
# below it the printer adds itself.  cmodule is the module being printed
# (None in a diagnostic), whose imports name the types of other modules
# (str_type_import_prefix).

from hlir import *
from error import info
from utils.real import str_fractional
from parser import AST_VALUE_ID, AST_VALUE_NUMBER, AST_VALUE_STRING


nl_symbol = "\n"
indent_symbol = "\t"


# nl переводов строки и отступ на уровень indent - вложенность, от которой
# печатается значение (бэкенд передает свой уровень, внутри растет сам)
def nl_indent(nl, indent):
	s = nl_symbol * nl
	if nl > 0:
		s += indent_symbol * indent
	return s


SHOW_ANY_CONS = True


def get_id_str(x):
	if not hasattr(x, 'id'):
		return None

	if x.id == None:
		return None

	return x.id.str


cmodule = None





def str_stmt_comment(x, indent=0):
	#return "//comment"
	if isinstance(x, StmtCommentLine):
		return str_stmt_comment_line(x, indent=indent)
	elif isinstance(x, StmtCommentBlock):
		return str_stmt_comment_block(x)
	return ""


def str_stmt_comment_block(x):
	return "/*%s*/" % x.text


def str_stmt_comment_line(x, indent=0):
	lines = x.lines
	i = 0
	n = len(lines)
	s = ''
	while i < n:
		line = lines[i]
		s += "//%s" % line
		i = i + 1
		if i < n:
			s += nl_indent(1, indent)
	return s



def str_TypeNat(t):
	return get_id_str(t)


def str_TypeInt(t):
	return get_id_str(t)


def str_type_array(t, indent=0):
	s = ""
	s += "["
	if not t.volume.is_undefined():
		s += str_value(t.volume, indent=indent)
	s += "]"
	s += str_type(t.of, indent=indent)
	return s


def str_type_pointer(t, indent=0):
	if t.is_free_pointer():
		return "Ptr"
	return "*" + str_type(t.to, indent=indent)


def str_type_variant(t, indent=0):
	xs = []
	for variant in t.variants:
		xs.append(str_type(variant, indent=indent))
	return " or ".join(xs)


def str_field(x, indent=0):
	s = get_id_str(x) + ": " + str_type(x.type, indent=indent)
	if not x.init_value.is_undefined():
		s += " = " + str_value(x.init_value, indent=indent)
	return s


def str_type_record(t, indent=0):
	s = ""

	is_public = t.hasAttribute('public')

	s += "{"

	prev_nl = 1
	nl_end_e = 0
	for field in t.fields:
		if prev_nl == 0:
			s += ", "

		# print comments
		if field.comments:
			for comment in field.comments:
				s += nl_indent(comment.nl, indent + 1)
				s += str_stmt_comment(comment, indent=indent + 1)

		if field.nl > 0:
			nl_end_e = 1

		s += nl_indent(field.nl, indent + 1)
		prev_nl = field.nl

		if is_public:
			if field.access_level == HLIR_ACCESS_LEVEL_PRIVATE:
				s += "private "
		else:
			if field.access_level == HLIR_ACCESS_LEVEL_PUBLIC:
				s += "public "

		s += str_field(field, indent=indent + 1)

		if field.line_comment:
			s += '  ' + str_stmt_comment(field.line_comment, indent=indent + 1)

	s += nl_indent(nl_end_e, indent)
	s += "}"
	return s


def str_type_func(t, indent=0):
	s = '('
	fields = t.params
	i = 0
	n = len(fields)
	while i < n:
		if i > 0:
			s += ", "
		s += str_field(fields[i], indent=indent)
		i = i + 1

	if t.extra_args:
		s += ", ..."

	s += ') -> '
	s += str_type(t.to, indent=indent)
	return s


def str_type(t, indent=0):
	# аннотации печатаем из AST, а не из attributes, поскольку часть из них
	# семантика съедает (@layout, @branded, @fraction), меняя сам тип
	if t.definition == None and t.ast_annotations != []:
		atts = []
		for a in t.ast_annotations:
			atts.append(str_ast_annotation(a))
		return ' '.join(atts) + ' ' + str_type2(t, indent=indent)

	return str_type2(t, indent=indent)


# A type from a module brought in by `import` is named through it, as in
# the source: `sha256.Hash`.  The type itself does not keep how it was
# reached, so the prefix comes from the import of its module.  An
# `include`d module has no prefix, nor does the implicit `builtin` one.
def str_type_import_prefix(t):
	# cmodule is None when a diagnostic names a type before any output
	df = t.definition
	module = getattr(df, 'module', None)
	if cmodule == None or module == None or module == cmodule:
		return ""
	for imp in cmodule.imports.values():
		if imp.module == module and imp.impline != "builtin":
			return imp.name + "."
	return ""


def str_type2(t, indent=0):
	assert(isinstance(t, Type))

	# generic Float (builtin.nan, builtin.inf) - это FloatX ширины float_width
	# с флагом generic, и идентификатор у него от той ширины (Float64). Как
	# Integer и Rational, он называется по сути, а не по ширине. В объявления
	# он не попадает - там уже конкретный тип (_select_default_type_for)
	if t.is_float() and t.is_generic():
		return "Float"

	# Если тип связан с идентификатором - распечатаем его
	id_str = get_id_str(t)
	if id_str != None:
		return str_type_import_prefix(t) + id_str

	# Если у типа нет связанного идентификатора
	# распечатаем полное выражение типа
	if t.is_func(): return str_type_func(t, indent=indent)
	elif t.is_array(): return str_type_array(t, indent=indent)
	elif t.is_record(): return str_type_record(t, indent=indent)
	elif t.is_pointer(): return str_type_pointer(t, indent=indent)
	elif t.is_variant(): return str_type_variant(t, indent=indent)
	elif t.is_string(): return "String(length=%d)" % t.length
	# ширина 0 - это `Integer`, как его пишут в коде (`Integer n`):
	# у значения ширина не бывает меньше 1
	elif t.is_integer() and t.width == 0: return "Integer"
	elif t.is_integer(): return "Integer(%d)" % t.width
	elif t.is_generic_word(): return "GenericWord(%d)" % t.width
	elif t.is_rational(): return "Rational"
	elif t.is_undefined(): return "Undefined"
	elif t.is_bad(): return "<bad>"
	return str(t)


bin_ops = {
	HLIR_VALUE_OP_EQ: '==',
	HLIR_VALUE_OP_NE: '!=',
	HLIR_VALUE_OP_LT: '<',
	HLIR_VALUE_OP_GT: '>',
	HLIR_VALUE_OP_LE: '<=',
	HLIR_VALUE_OP_GE: '>=',
	HLIR_VALUE_OP_ADD: '+',
	HLIR_VALUE_OP_SUB: '-',
	HLIR_VALUE_OP_MUL: '*',
	HLIR_VALUE_OP_DIV: '/',
	HLIR_VALUE_OP_REM: '%',
	HLIR_VALUE_OP_LOGIC_AND: 'and',
	HLIR_VALUE_OP_LOGIC_OR: 'or',
	HLIR_VALUE_OP_SHL: '<<',
	HLIR_VALUE_OP_SHR: '>>',
	HLIR_VALUE_OP_BITWISE_OR: '|',
	HLIR_VALUE_OP_BITWISE_XOR: '^',
	HLIR_VALUE_OP_BITWISE_AND: '&',
	HLIR_VALUE_OP_STRCAT: '+',
	HLIR_VALUE_OP_ARRCAT: '+'
}


def str_value_bin(x, ctx, indent=0):
	s = ''
	s += str_value(x.left, parent_expr=x, indent=indent)
	s += ' %s ' % bin_ops[x.op]
	s += str_value(x.right, parent_expr=x, indent=indent)
	return s


def str_value_shl(x, ctx, indent=0):
	s = ''
	s += str_value(x.left, parent_expr=x, indent=indent)
	s += ' << '
	s += str_value(x.right, parent_expr=x, indent=indent)
	return s


def str_value_shr(x, ctx, indent=0):
	s = ''
	s += str_value(x.left, parent_expr=x, indent=indent)
	s += ' >> '
	s += str_value(x.right, parent_expr=x, indent=indent)
	return s


def str_value_ref(x, ctx, indent=0):
	return '&' + str_value(x.value, parent_expr=x, indent=indent)


def str_value_deref(x, ctx, indent=0):
	return '*' + str_value(x.value, parent_expr=x, indent=indent)


# one node for both `not` and `~`: the operand's type tells them apart
def str_value_not(x, ctx, indent=0):
	if x.value.type.is_bool():
		return 'not ' + str_value(x.value, parent_expr=x, indent=indent)
	return '~' + str_value(x.value, parent_expr=x, indent=indent)


def str_value_sign(sign, x, indent=0):
	s = str_value(x.value, parent_expr=x, indent=indent)
	# `- -x` без пробела - это токен `--`, и он в Modest не отрицание
	if s.startswith(sign):
		return sign + ' ' + s
	return sign + s


def str_value_neg(x, ctx, indent=0):
	return str_value_sign('-', x, indent=indent)


def str_value_pos(x, ctx, indent=0):
	return str_value_sign('+', x, indent=indent)


def str_value_call(x, ctx, indent=0):
	s = str_value(x.func, indent=indent)
	s += "("
	i = 0
	args = x.args
	need_sk = False
	n = len(args)
	while i < n:
		arg = args[i]

		if arg.nl > 0:
			need_sk = True
			s += nl_indent(args[i].nl, indent + 1)
		elif i > 0:
			s += ", "

		if arg.named:
			if arg.nl > 0:
				s += "%s = " % get_id_str(arg)
			else:
				s += "%s=" % get_id_str(arg)
		s += str_value(arg.value, indent=indent)

		i = i + 1

	if need_sk:
		s += nl_indent(1, indent)

	s += ")"
	return s


def str_value_index(x, ctx, indent=0):
	s = str_value(x.left, parent_expr=x, indent=indent)
	s += "[" + str_value(x.index, indent=indent) + "]"
	return s


def str_value_slice(x, ctx, indent=0):
	left = x.left
	s = str_value(left, parent_expr=x, indent=indent)
	s += "["
	s += str_value(x.index_from, indent=indent)
	s += ":"
	if not x.index_to.is_undefined():
		s += str_value(x.index_to, indent=indent)
	s += "]"
	return s


def str_value_access(x, ctx, indent=0):
	return "%s.%s" % (str_value(x.left, parent_expr=x, indent=indent), get_id_str(x.field))


def str_value_access_module(x, ctx, indent=0):
	return "%s.%s" % (x.imp.name, x.id.str)


def str_value_cons(x, ctx, indent=0):
	value = x.value
	from_type = value.type
	to_type = x.oftype

	if SHOW_ANY_CONS:
		if x.method in ['implicit', 'default']:
			return str_value(value, indent=indent)

	s = str_type(to_type, indent=indent)
	s += " "
	s += str_value(value, ctx=ctx, indent=indent)

	if x.method == 'unsafe':
		s = 'unsafe(%s)' % s

	return s



# print Array literal
def str_value_array(v, ctx, indent=0):

	if v.is_immediate():
		if v.type.is_array_of_char():
			return str_value_str(v, ctx=[], indent=indent)

	s = ""
	nl_end_e = 0
	values = v.asset
	i = 0
	n = len(values)
	while i < n:
		a = values[i]

		# items are printed as written, trailing zeros too: a generic
		# literal's length is part of its type
		#   let g = [1, 0, 0]   // not [1]: g[2] must stay in bounds
		nl = a.nl
		if nl > 0:
			nl_end_e = 1
			s += nl_indent(nl, indent + 1)
		else:
			if i > 0:
				s += ', '

		s += str_value(a, ctx=ctx, indent=indent + 1)

		i = i + 1

	if nl_end_e > 0:
		s += nl_indent(nl_end_e, indent)

	return "[%s]" % s



def code_to_char(cc):
	if cc < 0x20:
		if cc == 0x07: return "\\a"    # bell
		elif cc == 0x08: return "\\b"  # backspace
		elif cc == 0x09: return "\\t"  # horizontal tab
		elif cc == 0x0A: return "\\n"  # line feed
		elif cc == 0x0B: return "\\v"  # vertical tab
		elif cc == 0x0C: return "\\f"  # form feed
		elif cc == 0x0D: return "\\r"  # carriage return
		elif cc == 0x1B: return "\\e"  # escape
		else: return "\\x%X" % cc

	elif cc <= 0x7E :
		sym = chr(cc)
		if sym == '\\': return '\\\\'
		elif sym == '"': return '\\"'
		else: return sym

	elif cc != 0:
		return chr(cc)


# print Array of Char literal
def str_value_str(x, ctx, indent=0):
	asset = x.asset

	char_codes = []
	i = 0
	while i < len(x.asset):
		cc = x.asset[i].asset
		char_codes.append(cc)
		i = i + 1
	return str_literal_string(char_codes)


# print value with type String
def str_strx(string):
	char_codes = []
	for c in string.asset:
		cc = ord(c)
		char_codes.append(cc)
	return str_literal_string(char_codes)


# print Array of Char codes literal
def str_literal_string(char_codes):
	s = ''
	for cc in char_codes:
		s += code_to_char(cc)
	return '"%s"' % s


# print Record literal
def str_value_record(v, ctx, indent=0):
	multiline = not 'oneline' in ctx

	s = ''

	nl_end_e = 0
	nitems = len(v.asset)
	i = 0
	while i < nitems:
		item = v.type.fields[i]
		field_str = get_id_str(item)
		ini = record_initializer_get(v.asset, field_str)

		nl = ini.nl
		if nl > 0:
			nl_end_e = 1
			s += nl_indent(nl, indent + 1)
		else:
			if i > 0:
				s += " "

		s += "%s = " % field_str
		s += str_value(ini.value, ctx, indent=indent + 1)

		if nl == 0:
			if i < (nitems - 1):
				s += ","

		i = i + 1

	if nl_end_e > 0:
		s += nl_indent(nl_end_e, indent)

	return "{%s}" % s


# print Bool literal
def str_value_bool_create(x, ctx, indent=0):
	if x.asset:
		return 'true'
	else:
		return 'false'


# print Char literal
def str_value_char_create(x, ctx, indent=0):
	cc = x.asset
	if cc < 0x20:
		return "\"\\x%x\"" % cc
	return "\"%s\"" % chr(cc)


# print Int literal
# Hex пишет только generic-слово, и столько цифр, сколько дает его ширина:
# запись восстанавливается точно (0x7 - 3 бита, 0x0F - 8, 0x000F - 16)
def str_value_integral(x, ctx, indent=0):
	if x.type.is_generic_word():
		return "0x%0*X" % ((x.type.width + 3) // 4, x.asset)
	return "%d" % x.asset



def str_value_fractional(v, ctx, indent=0):
	return str_fractional(v.asset)


# print Pointer literal
def str_value_ptr(x, ctx, indent=0):
	if x.asset == 0:
		return "nil"

	return str_type(x['type'], indent=indent) + " 0x%08X" % x.asset


def str_value_enum(x, ctx, indent=0):
	return get_id_str(x)


def str_value_by_id(x, ctx, indent=0):
	return get_id_str(x)


def str_value_new(x, ctx, indent=0):
	return "new(%s)" % str_value(x.value, indent=indent)


# Сделал отдельный метод печати строк и есть отдельный для печати
def str_value_string(x, ctx, indent=0):
	char_codes = []
	for char in x.asset:
		cc = ord(char)
		char_codes.append(cc)
	return str_literal_string(char_codes)


def str_value_literal(x, ctx, indent=0):
	t = x.type
	if t.is_integral(): return str_value_integral(x, ctx, indent=indent)
	elif t.is_fractional(): return str_value_fractional(x, ctx, indent=indent)
	elif t.is_string(): return str_value_string(x, ctx, indent=indent)
	elif t.is_record(): return str_value_record(x, ctx, indent=indent)
	elif t.is_pointer(): return str_value_ptr(x, ctx, indent=indent)
	elif t.is_bool(): return str_value_bool_create(x, ctx, indent=indent)
	elif t.is_char(): return str_value_char_create(x, ctx, indent=indent)
	elif t.is_word(): return str_value_integral(x, ctx, indent=indent)
	return "<str_value_literal:%s>" % str(x)


# sizeof takes parentheses, like a call: `sizeof x` does not parse
def str_value_sizeof_value(x, ctx, indent=0):
	return "sizeof(" + str_value(x.ofvalue, indent=indent) + ")"

def str_value_sizeof_type(x, ctx, indent=0):
	return "sizeof(" + str_type(x.oftype, indent=indent) + ')'

def str_value_alignof_type(x, ctx, indent=0):
	return "alignof(" + str_type(x.oftype, indent=indent) + ")"

def str_value_alignof_value(x, ctx, indent=0):
	return "alignof(" + str_value(x.value, indent=indent) + ")"

def str_value_lengthof_type(x, ctx, indent=0):
	return "lengthof(" + str_type(x.oftype, indent=indent) + ")"

def str_value_lengthof_value(x, ctx, indent=0):
	return "lengthof(" + str_value(x.value, indent=indent) + ")"

def str_value_offsetof(x, ctx, indent=0):
	return "offsetof(" + str_type(x.oftype, indent=indent) + '.' + x.field.id.str + ')'


def str_value_va_start(x, ctx, indent=0):
	s = "__va_start("
	s += str_value(x.va_list, indent=indent)
	s += ", "
	s += str_value(x.last_param, indent=indent)
	s += ")"
	return s


def str_value_va_arg(x, ctx, indent=0):
	s = "__va_arg("
	s += str_value(x.va_list, indent=indent)
	s += ", "
	s += str_type(x.type, indent=indent)
	s += ")"
	return s


def str_value_va_end(x, ctx, indent=0):
	return "__va_end(" + str_value(x.va_list, indent=indent) + ")"


def str_value_va_copy(x, ctx, indent=0):
	s = "__va_copy("
	s += str_value(x.dst, indent=indent)
	s += ", "
	s += str_value(x.src, indent=indent)
	s += ")"
	return s


def str_value_subexpr(x, ctx, indent=0):
	return "(" + str_value(x.value, indent=indent) + ")"


def str_value(x, ctx=[], parent_expr=None, indent=0):
	assert(isinstance(x, Value))

	if x.is_literal(): return str_value_literal(x, ctx, indent=indent)
	elif x.is_array(): return str_value_array(x, ctx, indent=indent)
	elif x.is_record(): return str_value_record(x, ctx, indent=indent)
	elif x.is_bin(): return str_value_bin(x, ctx, indent=indent)
	elif x.is_shl(): return str_value_shl(x, ctx, indent=indent)
	elif x.is_shr(): return str_value_shr(x, ctx, indent=indent)
	elif x.is_ref(): return str_value_ref(x, ctx, indent=indent)
	elif x.is_deref(): return str_value_deref(x, ctx, indent=indent)
	elif x.is_const(): return str_value_by_id(x, ctx, indent=indent)
	elif x.is_func(): return str_value_by_id(x, ctx, indent=indent)
	elif x.is_var(): return str_value_by_id(x, ctx, indent=indent)
	elif x.is_cons(): return str_value_cons(x, ctx, indent=indent)
	elif x.is_call(): return str_value_call(x, ctx, indent=indent)
	elif x.is_index(): return str_value_index(x, ctx, indent=indent)
	elif x.is_access_module(): return str_value_access_module(x, ctx, indent=indent)
	elif x.is_access_record(): return str_value_access(x, ctx, indent=indent)
	elif x.is_slice(): return str_value_slice(x, ctx, indent=indent)
	elif x.is_subexpr(): return str_value_subexpr(x, ctx, indent=indent)
	elif x.is_not(): return str_value_not(x, ctx, indent=indent)
	elif x.is_neg(): return str_value_neg(x, ctx, indent=indent)
	elif x.is_pos(): return str_value_pos(x, ctx, indent=indent)
	elif x.is_new(): return str_value_new(x, ctx, indent=indent)
	elif x.is_sizeof_value(): return str_value_sizeof_value(x, ctx, indent=indent)
	elif x.is_sizeof_type(): return str_value_sizeof_type(x, ctx, indent=indent)
	elif x.is_alignof_type(): return str_value_alignof_type(x, ctx, indent=indent)
	elif x.is_alignof_value(): return str_value_alignof_value(x, ctx, indent=indent)
	elif x.is_offsetof(): return str_value_offsetof(x, ctx, indent=indent)
	elif x.is_lengthof_value(): return str_value_lengthof_value(x, ctx, indent=indent)
	elif x.is_lengthof_type(): return str_value_lengthof_type(x, ctx, indent=indent)
	elif x.is_va_arg(): return str_value_va_arg(x, ctx, indent=indent)
	elif x.is_va_start(): return str_value_va_start(x, ctx, indent=indent)
	elif x.is_va_end(): return str_value_va_end(x, ctx, indent=indent)
	elif x.is_va_copy(): return str_value_va_copy(x, ctx, indent=indent)
	elif x.is_undefined(): return "<undef>"
	else: return "%s" % str(x.__class__)

	#if need_wrap:
	#	out(")")




def str_ast_value(x):
	k = x['kind']
	if k == AST_VALUE_STRING:
		return str_literal_string([ord(c) for c in x['str']])
	elif k in [AST_VALUE_NUMBER, AST_VALUE_ID]:
		return x['str']
	return '?'


def str_ast_annotation(a):
	s = "@" + a['kind']
	if a['args'] != []:
		args = []
		for arg in a['args']:
			v = str_ast_value(arg['value'])
			if arg['key'] != None:
				v = arg['key']['str'] + "=" + v
			args.append(v)
		s += "(" + ", ".join(args) + ")"
	return s


# the annotations written on a definition (StmtDef.annotations), each
# followed by `sep`
def str_annotations(x, sep):
	ss = []
	for a in getattr(x, 'annotations', []):
		ss.append(str_ast_annotation(a))
		ss.append(sep)
	return ''.join(ss)


# Отладочный дамп значения (было Value.print в HLIR)
def value_dump(x, msg="value_print:"):
	assert(isinstance(x, Value))
	info(msg, x.ti)
	print("kind: " + str(x.__class__.__name__))
	print("type: " + str_type(x.type))
	print("att: " + str(x.attributes))

	print('stage = ' + str(x.stage))

	if x.is_immediate():
		if x.asset != None:
			print("items_len = %d" % len(x.asset))
			print("items[0] = ")
			print(x.asset[0])
	print()
