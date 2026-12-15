# src/semantic/annotations.py

# Механизм аннотаций в том виде, в каком их отдает парсер
# (ast_annotation: kind, args, ti): снять нужную со списка, разобрать
# ее аргументы, превратить флаги в атрибуты, отвергнуть лишние. Что
# значит конкретная аннотация - не здесь: аннотации определений
# разбирает attributes, аннотации типов - typeexpr.
#
# Обработчики снимают со списка то, что поняли, сразу с проверенными
# аргументами; что осталось - ошибка:
#   ast_annos = x['annos'].copy()
#   fraction = pop_anno(ast_annos, 'fraction', keys=(None,))
#   if fraction: t.fraction = fraction.int()
#   ast_annos_to_attributes(df, ast_annos, ('used',))  # флаги, без аргументов
#   reject_unknown_annos(ast_annos)

from error import error
from parser import AST_VALUE_STRING, AST_VALUE_NUMBER
from . import expr


# Аргументы аннотации по именам. Безымянный (ключ None) - не больше
# одного и только первым, остальные key=value:
#   @fraction(16)                 keys=(None,)
#   @section(".d", alignment=8)   keys=(None, 'alignment')
#   @section(".d", 8)             -> arguments after the first must be named
# Ошибку формы anno_args сообщает сам; ok == False, если она была
class AnnoArgs:
	def __init__(self, a):
		self.anno = a
		self.kind = a['kind']
		self.ti = a['ti']
		self.args = {}  # ключ (None - безымянный) -> AST значения
		self.ok = True

	def error(self, msg, ti):
		error(msg, ti)
		self.ok = False

	def has(self, key=None):
		return key in self.args

	# AST значения; None, если его нет (required - тогда это ошибка).
	# what - как назвать аргумент в ошибке: "the section name"
	def value(self, key=None, what=None, required=True):
		v = self.args.get(key)
		# после ошибки формы о пропуске молчим: @fraction(x=3) - одна ошибка
		if v == None and required and self.ok:
			kind = self.anno['kind']
			if key != None:
				self.error("@%s expects %s=" % (kind, key), self.anno['ti'])
			elif what != None:
				self.error("@%s expects %s as its first argument" % (kind, what), self.anno['ti'])
			else:
				self.error("@%s expects an argument" % kind, self.anno['ti'])
		return v

	def str(self, key=None, what=None, required=True):
		v = self.value(key, what, required)
		if v == None:
			return None
		if v['kind'] == AST_VALUE_STRING:
			return v['str']
		c = self.const(v)
		if c == None:
			return None
		if c.type.is_string():
			return c.asset
		# a typed one is an array of chars by then:
		#   const nm: Str8 = "ab"   ->   [Char8 'a', Char8 'b']
		if c.type.is_array_of_char() and isinstance(c.asset, list):
			return ''.join(chr(int(ch.asset)) for ch in c.asset)
		self.error("expected string constant", v['ti'])
		return None

	# @fraction(0x10) -> 16, @fraction(n) -> the value of n
	def int(self, key=None, what=None, required=True):
		v = self.value(key, what, required)
		if v == None:
			return None
		if v['kind'] == AST_VALUE_NUMBER and not '.' in v['str']:
			s = v['str']
			if s[0:2] == '0x':
				return int(s[2:], 16)
			return int(s, 10)
		c = self.integral(v)
		if c == None:
			return None
		return int(c.asset)

	# то же, но Value - для атрибута, который бэкенд читает через .asset:
	#   @alignment(16)  ->  addAttribute('alignment', <Value 16>)
	def int_value(self, key=None, what=None, required=True):
		v = self.value(key, what, required)
		if v == None:
			return None
		return self.integral(v)

	def integral(self, v):
		c = self.const(v)
		if c == None:
			return None
		if not c.type.is_integral():
			self.error("expected integer constant", v['ti'])
			return None
		return c

	# the value of a constant expression; None once an error is reported
	# (an argument need not be a literal:
	#   const n = 16
	#   type Q = @fraction(n) Fixed32)
	def const(self, v):
		c = expr.do_value(v, ctx=None)
		if c.is_bad():
			self.ok = False
			return None
		if not c.is_immediate():
			self.error("expected constant", v['ti'])
			return None
		return c


# keys=() - флаг: @used, @volatile; @used(1) - ошибка
def anno_args(a, keys=()):
	res = AnnoArgs(a)
	kind = a['kind']
	if keys == () and a['args'] != []:
		res.error("@%s takes no arguments" % kind, a['args'][0]['ti'])
		return res
	for i, arg in enumerate(a['args']):
		key = None if arg['key'] == None else arg['key']['str']
		if key == None and i > 0:
			res.error("@%s: arguments after the first must be named, like key=value" % kind, arg['ti'])
		elif key not in keys:
			if key == None:
				res.error("@%s takes only named arguments" % kind, arg['ti'])
			else:
				res.error("unknown argument '%s' in @%s" % (key, kind), arg['ti'])
		elif key in res.args:
			res.error("duplicate argument '%s' in @%s" % (key, kind), arg['ti'])
		else:
			res.args[key] = arg['value']
	return res


# Снимает со списка все аннотации kind, без разбора аргументов
def take_annos(alist, kind):
	res = [a for a in alist if a['kind'] == kind]
	alist[:] = [a for a in alist if a['kind'] != kind]
	return res


# Снимает аннотацию kind и разбирает ее аргументы (keys - как у
# anno_args); None, если ее нет. Повтор - ошибка, и копии снимаются
# тоже, иначе лишняя дойдет до общей проверки:
#   @used @used  ->  "duplicate @used", а не "annotation 'used' not defined"
def pop_anno(alist, kind, keys=()):
	annos = take_annos(alist, kind)
	if annos == []:
		return None
	if len(annos) > 1:
		error("duplicate @%s" % kind, annos[1]['ti'])
	return anno_args(annos[0], keys)


# Снимает все аннотации kind - для тех, что могут повторяться (@alias)
def pop_annos(alist, kind, keys=()):
	return [anno_args(a, keys) for a in take_annos(alist, kind)]


def ast_annos_to_attributes(x, ast_annos, allowed):
	for anno in allowed:
		a = pop_anno(ast_annos, anno)
		if a:
			x.addAttribute(anno, {})


def ast_annos_not_allowed(ast_annos, not_allowed, for_what):
	for kind in not_allowed:
		# аргументы не разбираем: аннотации тут не место в любом виде
		annos = take_annos(ast_annos, kind)
		if annos != []:
			error("@%s is not allowed on a %s" % (kind, for_what), annos[0]['ti'])


# Все, что не снял ни один обработчик, здесь не определено
def reject_unknown_annos(ast_annos):
	for a in ast_annos:
		error("annotation '%s' not defined\n" % a['kind'], a['ti'])

