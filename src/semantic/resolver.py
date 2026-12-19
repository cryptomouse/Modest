# src/semantic/resolver.py
#
# Resolution of a module's global definitions on demand: a definition is
# resolved when it is first needed, not where it stands in the file (see
# docs/todo/resolver.md).
#
# This module knows when and in what order a definition is resolved;
# what resolving it means is toplevel.py's: define_item and
# define_func_signature.  The hooks (*_on_demand) are called where a
# lookup meets a definition of the current module that is not resolved
# yet.
#
# A Resolver is the resolution state of one module: its items, the stack
# of the ones being resolved.  process_module makes it and drops it after
# phase E; meanwhile the module holds it (SemModule.resolver), so a hook
# reaches it as `state.csem.resolver`, and an item as `item.module.resolver`.
#
# An Item is one element of the module, in source order: a directive, a
# global definition or a comment.  It holds its AST, the HLIR made of it
# and its state of resolution.  The items are collected in phase A and
# the directives resolved in phase B, before any definition; a comment has
# nothing to look up, it is resolved in its turn in phase D.  Not a "declaration" in the sense of the language (`type T`
# with @extern, defined elsewhere): every global definition is an item,
# with a body or without.

from error import error, log
from hlir import ValueBad
from . import toplevel


ITEM_UNRESOLVED = 'unresolved'
ITEM_RESOLVING = 'resolving'
ITEM_RESOLVED = 'resolved'

ITEM_KIND_COMMENT = 'comment'
ITEM_KIND_DIRECTIVE = 'directive'
ITEM_KIND_TYPE = 'type'
ITEM_KIND_CONST = 'const'
ITEM_KIND_VAR = 'var'
ITEM_KIND_FUNC = 'func'


class Resolver:
	def __init__(self, module):
		self.module = module        # the SemModule it resolves
		self.items = []             # Item, in source order
		self.item_table = {}        # name -> its first Item
		self.resolving_stack = []   # the items being resolved: [0] the outermost, [-1] the current one
		self.outlines_done = False  # phase E: only function bodies are left

		# id(StmtDef) -> its Item: a global definition knows it since its
		# prototype (types, functions) or since resolve_item
		self.item_by_def = {}


class Item:
	def __init__(self, x, module):
		self.ast = x              # ast_definition, ast_comment, ast_directive
		self.kind = item_kind(x)  # ITEM_KIND_*
		self.name = x['id']['str'] if x['isa'] == 'ast_definition' else None
		self.module = module      # the SemModule it is resolved in
		self.index = len(module.resolver.items)  # its place in the file
		self.state = ITEM_UNRESOLVED
		self.hlir = None          # what goes into defs; None if nothing
		self.proto = None         # the StmtDef made in phase C, if any
		self.annos = None         # its annotations, parsed (toplevel.annotate)
		# a function's signature is resolved apart from its body: a
		# caller needs the one, nobody asks for the other
		self.signature_state = ITEM_UNRESOLVED


	def __str__(self):
		return "Item(%s %s, %s)" % (self.kind, self.name, self.state)


def item_kind(x):
	if x['isa'] == 'ast_comment':
		return ITEM_KIND_COMMENT
	if x['isa'] == 'ast_directive':
		return ITEM_KIND_DIRECTIVE
	assert x['isa'] == 'ast_definition', x['isa']
	# the definition's kind in the AST is already one of ITEM_KIND_*
	k = x['kind']
	if k == 'type': return ITEM_KIND_TYPE
	if k == 'const': return ITEM_KIND_CONST
	if k == 'var': return ITEM_KIND_VAR
	assert k == 'func', k
	return ITEM_KIND_FUNC


def collect_items(resolver, ast):
	log("collect_items: ")
	for x in ast:
		item = Item(x, resolver.module)
		resolver.items.append(item)
		# a comment or a directive has no name; a second definition of the
		# name stays out of the table: resolving it reports the redefinition
		if item.name != None and not item.name in resolver.item_table:
			log("- %s %s" % (item.kind, item.name))
			resolver.item_table[item.name] = item


# Phase B of process_module (semantic/toplevel.py) resolves the directives: the
# imports, the pragmas.  Every definition needs them, so they go first
def resolve_directives(resolver):
	for item in resolver.items:
		if item.kind == ITEM_KIND_DIRECTIVE:
			resolve_item(item)


# Phases D and E (phase C, the prototypes, is before).  Phase D resolves
# every outline (the directives are resolved already):
# constants, types, variables, function signatures; phase E the bodies of
# the functions.  A body thus sees every global name, a variable below it
# too:
#   func reset () -> Unit { counter = 0 }
#   var counter: Int32 = 0
# A body may still be resolved in phase D, on demand: a compile-time call
# needs it (func_body_on_demand).

# phase D: разрешаем константы, типы, переменные и сигнатуры функций
def resolve_outlines(resolver):
	log("# resolve_outlines:")
	for item in resolver.items:
		if item.kind == ITEM_KIND_FUNC:
			resolve_signature(item)
		else:
			resolve_item(item)
	resolver.outlines_done = True


def resolve_signature(item):
	if item.signature_state == ITEM_RESOLVED:
		return
	assert item.signature_state == ITEM_UNRESOLVED, "cycle through the signature of %s" % item
	assert not item.module.resolver.outlines_done, "%s: signature unresolved in phase E" % item

	item.signature_state = ITEM_RESOLVING
	item.module.resolver.resolving_stack.append(item)
	toplevel.define_func_signature(item)
	item.module.resolver.resolving_stack.pop()
	item.signature_state = ITEM_RESOLVED


def resolve_item(item):
	if item.state == ITEM_RESOLVED:
		return item.hlir
	assert item.state == ITEM_UNRESOLVED, "cycle through %s" % item
	# phase E resolves the bodies only: whatever else a body needs is
	# resolved already
	assert item.kind == ITEM_KIND_FUNC or not item.module.resolver.outlines_done, \
		"%s unresolved in phase E" % item

	item.state = ITEM_RESOLVING
	item.module.resolver.resolving_stack.append(item)
	item.hlir = toplevel.define_item(item)
	if item.hlir != None and item.name != None:
		# a type and a function have it since their prototype
		item.module.resolver.item_by_def[id(item.hlir)] = item
	item.module.resolver.resolving_stack.pop()
	item.state = ITEM_RESOLVED
	return item.hlir


# phase E: разрешаем тела функций
def resolve_bodies(resolver):
	log("# resolve_bodies:")
	assert resolver.outlines_done, "phase E before phase D"
	for item in resolver.items:
		if item.kind == ITEM_KIND_FUNC:
			resolve_item(item)


# The item of the module being resolved now, the innermost; None outside
# of any.  Each module has its own stack: an import in phase B stays
# resolving while the module it brings goes through all its phases, and
# that module's items must not be compared with the importer's
#   a.modest: import "b"   // index 0 in a, under b's whole resolution
def current_item(resolver):
	return resolver.resolving_stack[-1] if resolver.resolving_stack else None


#
# Hooks
#

# A miss in the symbol table, or a prototype of a constant or a variable
# (is_unresolved_value), that names a global definition not resolved yet.
# A constant or a variable is resolved there and then, wherever it
# stands:
#   const b = a + 1   // resolves a
#   const a = 1
#   var p = &w        // resolves w; C gets `static int32_t w;` above p
#   var w: Int32 = 7
# Returns the value, a ValueBad once the error is reported, or None if no
# definition has the name.
def value_on_demand(resolver, name, ti):
	item = resolver.item_table.get(name)
	if item == None:
		return None

	# no ValueBad goes into the table for it: the definition would then
	# find its name taken (BUG#153)
	if item.state == ITEM_RESOLVING:
		error_cycle(item, ti)
		return ValueBad(ti=ti)

	if item.state != ITEM_UNRESOLVED or not item.kind in (ITEM_KIND_CONST, ITEM_KIND_VAR):
		return None

	resolve_item(item)
	return resolver.module.symtab.value_get(name)


# `v` is the prototype of a constant or a variable of this module (phase
# C): its item is not resolved yet.  An imported one has no item here
def is_unresolved_value(resolver, v):
	item = value_item(resolver, v, (ITEM_KIND_CONST, ITEM_KIND_VAR))
	return item != None and item.state != ITEM_RESOLVED


# The prototype of a module's type not resolved yet is filled there and
# then, wherever the type stands (the object stays, nt.update fills it):
#   type Arr = [lengthof(Q)]Int32   // resolves Q
#   type Q = [3]Int32
# One still resolving stays a prototype: a pointer to it needs no more
#   type N = {next: *N}
def type_on_demand(resolver, t):
	item = type_item(resolver, t)
	if item != None and item.state == ITEM_UNRESOLVED:
		resolve_item(item)


# The signature of a module's function not built yet is built
# there and then, in the function's own context.  Returns False once a
# cycle is reported:
#   const n = f()
#   func f (x: [n]Int32) -> Int32   ->   'f' depends on itself: f -> n -> f
def func_signature_on_demand(resolver, v, ti):
	item = func_item(resolver, v)
	if item == None:
		return True
	if item.signature_state == ITEM_RESOLVING:
		error_cycle(item, ti)
		return False
	resolve_signature(item)
	return True


# A function of this module not resolved yet is resolved whole, body and
# all.  One still resolving stays as it is: a call from its own body is a
# call at run time
def func_body_on_demand(resolver, fn):
	item = func_item(resolver, fn)
	if item != None and item.state == ITEM_UNRESOLVED:
		resolve_item(item)


# Where a type is needed whole (a field, an array element, a result),
# a prototype left incomplete is one still resolving: a cycle
#   type A = {b: B}
#   type B = {a: A}   ->   'A' depends on itself: A -> B -> A
def error_incompleted_type(resolver, t, ti):
	item = type_item(resolver, t)
	if item != None and item.state == ITEM_RESOLVING:
		error_cycle(item, ti)
	else:
		error("using of an incompleted type", ti)


# `v` is a function or a global variable defined below the definition
# being resolved: the C backend prints the definitions in source order,
# so it needs a declaration before the use
# Сущность определена ниже текущей сущности, которая разрешается:
# (C-бэкенду нужно объявление перед использованием)
def defined_below(resolver, v):
	item = value_item(resolver, v, (ITEM_KIND_FUNC, ITEM_KIND_VAR))
	cur = current_item(resolver)
	return item != None and cur != None and item.index > cur.index


#
# The item of a value or a type
#

# the item whose value `v` is, if it is one of `kinds` of the module
def value_item(resolver, v, kinds):
	item = item_of(getattr(v, 'definition', None), resolver)
	if item == None or not item.kind in kinds:
		return None
	return item


def func_item(resolver, v):
	return value_item(resolver, v, (ITEM_KIND_FUNC,))


# the item whose prototype `t` is, if it is a type of the module
def type_item(resolver, t):
	item = item_of(getattr(t, 'definition', None), resolver)
	if item == None or item.kind != ITEM_KIND_TYPE:
		return None
	return item


# A global definition of the module knows its Item (set by its prototype
# or by resolve_item); a local one, a builtin or an imported one has none
def item_of(definition, resolver):
	return resolver.item_by_def.get(id(definition))


# For a lookup that met `item` still resolving, the names from it to the
# lookup and back:
#   const a = b
#   const b = a   ->   a -> b -> a
# A function is on the stack twice while its signature is built from its
# own resolution; the chain starts at the inner one.  A cycle never leaves
# a module: an import is complete before its importer uses it.
def cycle_chain(item):
	stack = item.module.resolver.resolving_stack
	i = len(stack) - 1 - stack[::-1].index(item)
	return [d.name for d in stack[i:]] + [item.name]


def error_cycle(item, ti):
	error("'%s' depends on itself: %s" % (item.name, " -> ".join(cycle_chain(item))), ti)

