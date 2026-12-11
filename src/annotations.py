# src/annotations.py

# Аннотации в том виде, в каком их отдает парсер (ast_annotation:
# kind, args, ti): снять нужные со списка, превратить в атрибуты,
# отвергнуть лишние. Только то, что обходится без semantic - разбор,
# которому нужны значения (do_value) или типы, остается там.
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


# Бэкенды (из -mbackend), у которых есть выходные имена символов
OUTPUT_NAME_BACKENDS = ['c11', 'llvm']

# аргументы @extern и @alias: ("name", backend="llvm")
OUTPUT_NAME_KEYS = (None, 'backend')


# Вычисляет аргумент, который не литерал: AST -> Value.  Ставит
# semantic.py (do_value), чтобы этот модуль его не импортировал:
#   const n = 16
#   type Q = @fraction(n) Fixed32
eval_value = None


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
		c = self.const(v)
		if c == None:
			return None
		if not c.type.is_integral():
			self.error("expected integer constant", v['ti'])
			return None
		return int(c.asset)

	# the value of a constant expression; None once an error is reported
	def const(self, v):
		c = eval_value(v)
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


# Снимает AST аннотации kind со списка, без разбора аргументов
def take_anno(alist, kind):
	for a in alist:
		if a['kind'] == kind:
			alist.remove(a)
			return a


# Снимает аннотацию kind и разбирает ее аргументы (keys - как у
# anno_args); None, если ее нет
def pop_anno(alist, kind, keys=()):
	a = take_anno(alist, kind)
	if a == None:
		return None
	return anno_args(a, keys)


# Снимает все аннотации kind (их может быть несколько)
def pop_annos(alist, kind, keys=()):
	res = []
	a = pop_anno(alist, kind, keys)
	while a != None:
		res.append(a)
		a = pop_anno(alist, kind, keys)
	return res


def ast_annos_to_attributes(x, ast_annos, allowed):
	for anno in allowed:
		a = pop_anno(ast_annos, anno)
		if a:
			x.addAttribute(anno, {})


def ast_annos_not_allowed(ast_annos, not_allowed, for_what):
	for kind in not_allowed:
		# снимаем все, иначе дубль дойдет до общей проверки:
		#   @section(".a") @section(".b")  ->  "annotation 'section' not defined"
		# аргументы не разбираем: аннотации тут не место в любом виде
		annos = []
		a = take_anno(ast_annos, kind)
		while a != None:
			annos.append(a)
			a = take_anno(ast_annos, kind)
		if annos != []:
			error("@%s is not allowed on a %s" % (kind, for_what), annos[0]['ti'])


# Все, что не снял ни один обработчик, здесь не определено
def reject_unknown_annos(ast_annos):
	for a in ast_annos:
		error("annotation '%s' not defined\n" % a['kind'], a['ti'])


def deprecated_ast_annos_to_attribute(x, ast_annos):
	# Значение атрибута - необязательное сообщение из @deprecated("...")
	a = pop_anno(ast_annos, 'deprecated', keys=(None,))
	if a == None:
		return
	x.addAttribute('deprecated', a.str(required=False))


# Разбирает @alias/@extern: ("name") или ("name", backend="c11"|"llvm").
# args - pop_annos(..., keys=OUTPUT_NAME_KEYS).
# Возвращает (name, backend) - backend None, если имя общее, - или None
def parse_output_name(args):
	name = args.str(what="the symbol name")
	backend = args.str('backend', required=False)
	if not args.ok:
		return None

	if backend != None and backend not in OUTPUT_NAME_BACKENDS:
		error("unknown backend in @%s, expected \"c11\" or \"llvm\"" % args.kind, args.value('backend')['ti'])
		return None

	return (name, backend)


# Общая часть @alias и @extern: каждая аннотация задает имя для своего
# бэкенда (или общее), повторяться для одного и того же они не могут
def def_set_output_names(x, ast_annos):
	seen = []
	for a in ast_annos:
		r = parse_output_name(a)
		if r == None:
			continue

		name, backend = r
		if backend in seen:
			if backend == None:
				error("duplicate @%s without a backend" % a.kind, a.ti)
			else:
				error("duplicate @%s for backend '%s'" % (a.kind, backend), a.ti)
			continue
		seen.append(backend)

		if backend == None:
			x.id.common = name
		elif backend == 'c11':
			x.id.c_alias = name
		elif backend == 'llvm':
			x.id.llvm_alias = name
