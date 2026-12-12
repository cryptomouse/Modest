# Resolution of a module's global declarations on demand: a declaration is
# resolved when it is first needed, not where it stands in the file (see
# docs/todo/resolver.md).
#
# This module knows when and in what order a declaration is resolved;
# what resolving it means is semantic.py's, registered in `define` and
# `define_signature`, so that this module does not import it.  The hooks
# (*_on_demand) are called by semantic.py where a lookup meets a
# declaration of the current module that is not resolved yet.

from error import error
from hlir import ValueBad


DECL_UNRESOLVED = 'unresolved'
DECL_RESOLVING = 'resolving'
DECL_RESOLVED = 'resolved'


# define(decl) -> the definition, or None if it went bad
define = None
# define_signature(decl) builds the signature of a function declaration
define_signature = None


class Decl:
	def __init__(self, x, module):
		self.ast = x              # ast_definition
		self.kind = x['kind']     # type, const, func, var
		self.name = x['id']['str']
		self.module = module      # the module it is resolved in
		self.index = len(module.decls)  # its place in the file
		self.state = DECL_UNRESOLVED
		self.df = None            # the StmtDef*; None if it went bad
		# a function's signature is resolved apart from its body: a
		# caller needs the one, nobody asks for the other
		self.signature_state = DECL_UNRESOLVED


	def __str__(self):
		return "Decl(%s %s, %s)" % (self.kind, self.name, self.state)


def collect_decls(ast, module):
	for x in ast:
		if x['isa'] != 'ast_definition':
			continue
		decl = Decl(x, module)
		module.decls.append(decl)
		# a second definition of the name stays out of the table:
		# resolving it reports the redefinition
		if not decl.name in module.decl_table:
			module.decl_table[decl.name] = decl


# Phases C and D of process_module (semantic.py; A and B, the directives
# and the prototypes, are before).  Phase C resolves every outline:
# constants, types, variables, function signatures; phase D the bodies of
# the functions.  A body thus sees every global name, a variable below it
# too:
#   func reset () -> Unit { counter = 0 }
#   var counter: Int32 = 0
# A body may still be resolved in phase C, on demand: a compile-time call
# needs it (func_body_on_demand).

# phase C: разрешаем константы, типы, переменные и сигнатуры функций
def resolve_outlines(module):
	for decl in module.decls:
		if decl.kind == 'func':
			resolve_signature(decl)
		else:
			resolve_decl(decl)
	module.outlines_done = True


# phase D: разрешаем тела функций
def resolve_bodies(module):
	assert module.outlines_done, "phase D before phase C"
	for decl in module.decls:
		if decl.kind == 'func':
			resolve_decl(decl)


# the declarations being resolved, the outermost first
resolving = []


def resolve_decl(decl):
	if decl.state == DECL_RESOLVED:
		return decl.df
	assert decl.state == DECL_UNRESOLVED, "cycle through %s" % decl
	# phase D resolves the bodies only: whatever else a body needs is
	# resolved already
	assert decl.kind == 'func' or not decl.module.outlines_done, \
		"%s unresolved in phase D" % decl

	decl.state = DECL_RESOLVING
	resolving.append(decl)
	decl.df = define(decl)
	if decl.df != None:
		# a type and a function have it since their prototype
		decl.df.decl = decl
	resolving.pop()
	decl.state = DECL_RESOLVED
	return decl.df


def resolve_signature(decl):
	if decl.signature_state == DECL_RESOLVED:
		return
	assert decl.signature_state == DECL_UNRESOLVED, "cycle through the signature of %s" % decl
	assert not decl.module.outlines_done, "%s: signature unresolved in phase D" % decl

	decl.signature_state = DECL_RESOLVING
	resolving.append(decl)
	define_signature(decl)
	resolving.pop()
	decl.signature_state = DECL_RESOLVED


# the declaration being resolved now, the innermost; None outside of any
def current_decl():
	return resolving[-1] if resolving else None


#
# Hooks
#

# A miss in the symbol table that names a global declaration not resolved
# yet.  A constant or a variable is resolved there and then, wherever it
# stands:
#   const b = a + 1   // resolves a
#   const a = 1
#   var p = &w        // resolves w; C gets `static int32_t w;` above p
#   var w: Int32 = 7
# Returns the value, a ValueBad once the error is reported, or None if no
# declaration has the name.
def value_on_demand(module, name, ti):
	decl = module.decl_table.get(name)
	if decl == None:
		return None

	# no ValueBad goes into the table for it: the definition would then
	# find its name taken (BUG#153)
	if decl.state == DECL_RESOLVING:
		error_cycle(decl, ti)
		return ValueBad(ti=ti)

	if decl.state != DECL_UNRESOLVED or not decl.kind in ('const', 'var'):
		return None

	resolve_decl(decl)
	return module.symtab.value_get(name)


# The prototype of a module's type not resolved yet is filled there and
# then, wherever the type stands (the object stays, nt.update fills it):
#   type Arr = [lengthof(Q)]Int32   // resolves Q
#   type Q = [3]Int32
# One still resolving stays a prototype: a pointer to it needs no more
#   type N = {next: *N}
def type_on_demand(module, t):
	decl = type_decl(module, t)
	if decl != None and decl.state == DECL_UNRESOLVED:
		resolve_decl(decl)


# The signature of a module's function not built yet is built
# there and then, in the function's own context.  Returns False once a
# cycle is reported:
#   const n = f()
#   func f (x: [n]Int32) -> Int32   ->   'f' depends on itself: f -> n -> f
def func_signature_on_demand(module, v, ti):
	decl = func_decl(module, v)
	if decl == None:
		return True
	if decl.signature_state == DECL_RESOLVING:
		error_cycle(decl, ti)
		return False
	resolve_signature(decl)
	return True


# A function of this module not resolved yet is resolved whole, body and
# all.  One still resolving stays as it is: a call from its own body is a
# call at run time
def func_body_on_demand(module, fn):
	decl = func_decl(module, fn)
	if decl != None and decl.state == DECL_UNRESOLVED:
		resolve_decl(decl)


# Where a type is needed whole (a field, an array element, a result),
# a prototype left incomplete is one still resolving: a cycle
#   type A = {b: B}
#   type B = {a: A}   ->   'A' depends on itself: A -> B -> A
def error_incompleted_type(module, t, ti):
	decl = type_decl(module, t)
	if decl != None and decl.state == DECL_RESOLVING:
		error_cycle(decl, ti)
	else:
		error("using of an incompleted type", ti)


# `v` is a function or a global variable defined below the declaration
# being resolved: the C backend prints the definitions in source order,
# so it needs a declaration before the use
def defined_below(module, v):
	decl = value_decl(module, v, ('func', 'var'))
	cur = current_decl()
	return decl != None and cur != None and decl.index > cur.index


#
# The declaration of a value or a type
#

# the declaration whose value `v` is, if it is one of `kinds` of `module`
def value_decl(module, v, kinds):
	decl = decl_of(getattr(v, 'definition', None), module)
	if decl == None or not decl.kind in kinds:
		return None
	return decl


def func_decl(module, v):
	return value_decl(module, v, ('func',))


# the declaration whose prototype `t` is, if it is a type of `module`
def type_decl(module, t):
	decl = decl_of(getattr(t, 'definition', None), module)
	if decl == None or decl.kind != 'type':
		return None
	return decl


# A global definition of `module` knows its Decl (set by its prototype
# or by resolve_decl); a local one, a builtin or an imported one has none
def decl_of(definition, module):
	decl = getattr(definition, 'decl', None)
	if decl == None or decl.module != module:
		return None
	return decl


# For a lookup that met `decl` still resolving, the names from it to the
# lookup and back:
#   const a = b
#   const b = a   ->   a -> b -> a
# A function is on the stack twice while its signature is built from its
# own resolution; the chain starts at the inner one.
def cycle_chain(decl):
	i = len(resolving) - 1 - resolving[::-1].index(decl)
	return [d.name for d in resolving[i:]] + [decl.name]


def error_cycle(decl, ti):
	error("'%s' depends on itself: %s" % (decl.name, " -> ".join(cycle_chain(decl))), ti)

