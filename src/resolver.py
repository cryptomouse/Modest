# Resolution of a module's global definitions on demand: a definition is
# resolved when it is first needed, not where it stands in the file (see
# docs/todo/resolver.md).
#
# This module knows when and in what order a definition is resolved;
# what resolving it means is semantic.py's, registered in `define` and
# `define_signature`, so that this module does not import it.  The hooks
# (*_on_demand) are called by semantic.py where a lookup meets a
# definition of the current module that is not resolved yet.
#
# A ResolveEntry is the record of one global definition: its AST and its
# state of resolution.  Not a "declaration" in the sense of the language
# (`type T` with @extern, defined elsewhere): every global one has an
# entry, with a body or without.

from error import error
from hlir import ValueBad


ENTRY_UNRESOLVED = 'unresolved'
ENTRY_RESOLVING = 'resolving'
ENTRY_RESOLVED = 'resolved'


# define(entry) -> the definition, or None if it went bad
define = None
# define_signature(entry) builds the signature of a function
define_signature = None


class ResolveEntry:
	def __init__(self, x, module):
		self.ast = x              # ast_definition
		self.kind = x['kind']     # type, const, func, var
		self.name = x['id']['str']
		self.module = module      # the module it is resolved in
		self.index = len(module.entries)  # its place in the file
		self.state = ENTRY_UNRESOLVED
		self.df = None            # the StmtDef*; None if it went bad
		# a function's signature is resolved apart from its body: a
		# caller needs the one, nobody asks for the other
		self.signature_state = ENTRY_UNRESOLVED


	def __str__(self):
		return "ResolveEntry(%s %s, %s)" % (self.kind, self.name, self.state)


def collect_entries(ast, module):
	for x in ast:
		if x['isa'] != 'ast_definition':
			continue
		entry = ResolveEntry(x, module)
		module.entries.append(entry)
		# a second definition of the name stays out of the table:
		# resolving it reports the redefinition
		if not entry.name in module.entry_table:
			module.entry_table[entry.name] = entry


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
	for entry in module.entries:
		if entry.kind == 'func':
			resolve_signature(entry)
		else:
			resolve_entry(entry)
	module.outlines_done = True


# phase D: разрешаем тела функций
def resolve_bodies(module):
	assert module.outlines_done, "phase D before phase C"
	for entry in module.entries:
		if entry.kind == 'func':
			resolve_entry(entry)


# the entries being resolved, the outermost first
resolving = []


def resolve_entry(entry):
	if entry.state == ENTRY_RESOLVED:
		return entry.df
	assert entry.state == ENTRY_UNRESOLVED, "cycle through %s" % entry
	# phase D resolves the bodies only: whatever else a body needs is
	# resolved already
	assert entry.kind == 'func' or not entry.module.outlines_done, \
		"%s unresolved in phase D" % entry

	entry.state = ENTRY_RESOLVING
	resolving.append(entry)
	entry.df = define(entry)
	if entry.df != None:
		# a type and a function have it since their prototype
		entry.df.entry = entry
	resolving.pop()
	entry.state = ENTRY_RESOLVED
	return entry.df


def resolve_signature(entry):
	if entry.signature_state == ENTRY_RESOLVED:
		return
	assert entry.signature_state == ENTRY_UNRESOLVED, "cycle through the signature of %s" % entry
	assert not entry.module.outlines_done, "%s: signature unresolved in phase D" % entry

	entry.signature_state = ENTRY_RESOLVING
	resolving.append(entry)
	define_signature(entry)
	resolving.pop()
	entry.signature_state = ENTRY_RESOLVED


# the entry being resolved now, the innermost; None outside of any
def current_entry():
	return resolving[-1] if resolving else None


#
# Hooks
#

# A miss in the symbol table that names a global definition not resolved
# yet.  A constant or a variable is resolved there and then, wherever it
# stands:
#   const b = a + 1   // resolves a
#   const a = 1
#   var p = &w        // resolves w; C gets `static int32_t w;` above p
#   var w: Int32 = 7
# Returns the value, a ValueBad once the error is reported, or None if no
# definition has the name.
def value_on_demand(module, name, ti):
	entry = module.entry_table.get(name)
	if entry == None:
		return None

	# no ValueBad goes into the table for it: the definition would then
	# find its name taken (BUG#153)
	if entry.state == ENTRY_RESOLVING:
		error_cycle(entry, ti)
		return ValueBad(ti=ti)

	if entry.state != ENTRY_UNRESOLVED or not entry.kind in ('const', 'var'):
		return None

	resolve_entry(entry)
	return module.symtab.value_get(name)


# The prototype of a module's type not resolved yet is filled there and
# then, wherever the type stands (the object stays, nt.update fills it):
#   type Arr = [lengthof(Q)]Int32   // resolves Q
#   type Q = [3]Int32
# One still resolving stays a prototype: a pointer to it needs no more
#   type N = {next: *N}
def type_on_demand(module, t):
	entry = type_entry(module, t)
	if entry != None and entry.state == ENTRY_UNRESOLVED:
		resolve_entry(entry)


# The signature of a module's function not built yet is built
# there and then, in the function's own context.  Returns False once a
# cycle is reported:
#   const n = f()
#   func f (x: [n]Int32) -> Int32   ->   'f' depends on itself: f -> n -> f
def func_signature_on_demand(module, v, ti):
	entry = func_entry(module, v)
	if entry == None:
		return True
	if entry.signature_state == ENTRY_RESOLVING:
		error_cycle(entry, ti)
		return False
	resolve_signature(entry)
	return True


# A function of this module not resolved yet is resolved whole, body and
# all.  One still resolving stays as it is: a call from its own body is a
# call at run time
def func_body_on_demand(module, fn):
	entry = func_entry(module, fn)
	if entry != None and entry.state == ENTRY_UNRESOLVED:
		resolve_entry(entry)


# Where a type is needed whole (a field, an array element, a result),
# a prototype left incomplete is one still resolving: a cycle
#   type A = {b: B}
#   type B = {a: A}   ->   'A' depends on itself: A -> B -> A
def error_incompleted_type(module, t, ti):
	entry = type_entry(module, t)
	if entry != None and entry.state == ENTRY_RESOLVING:
		error_cycle(entry, ti)
	else:
		error("using of an incompleted type", ti)


# `v` is a function or a global variable defined below the definition
# being resolved: the C backend prints the definitions in source order,
# so it needs a declaration before the use
def defined_below(module, v):
	entry = value_entry(module, v, ('func', 'var'))
	cur = current_entry()
	return entry != None and cur != None and entry.index > cur.index


#
# The entry of a value or a type
#

# the entry whose value `v` is, if it is one of `kinds` of `module`
def value_entry(module, v, kinds):
	entry = entry_of(getattr(v, 'definition', None), module)
	if entry == None or not entry.kind in kinds:
		return None
	return entry


def func_entry(module, v):
	return value_entry(module, v, ('func',))


# the entry whose prototype `t` is, if it is a type of `module`
def type_entry(module, t):
	entry = entry_of(getattr(t, 'definition', None), module)
	if entry == None or entry.kind != 'type':
		return None
	return entry


# A global definition of `module` knows its ResolveEntry (set by its prototype
# or by resolve_entry); a local one, a builtin or an imported one has none
def entry_of(definition, module):
	entry = getattr(definition, 'entry', None)
	if entry == None or entry.module != module:
		return None
	return entry


# For a lookup that met `entry` still resolving, the names from it to the
# lookup and back:
#   const a = b
#   const b = a   ->   a -> b -> a
# A function is on the stack twice while its signature is built from its
# own resolution; the chain starts at the inner one.
def cycle_chain(entry):
	i = len(resolving) - 1 - resolving[::-1].index(entry)
	return [d.name for d in resolving[i:]] + [entry.name]


def error_cycle(entry, ti):
	error("'%s' depends on itself: %s" % (entry.name, " -> ".join(cycle_chain(entry))), ti)

