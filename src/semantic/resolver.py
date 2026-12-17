# src/semantic/resolver.py
#
# Resolution of a module's global definitions on demand: a definition is
# resolved when it is first needed, not where it stands in the file (see
# docs/todo/resolver.md).
#
# This module knows when and in what order a definition is resolved;
# what resolving it means is toplevel.py's: define_entity and
# define_func_signature.  The hooks (*_on_demand) are called where a
# lookup meets a definition of the current module that is not resolved
# yet.
#
# An Entity is one item of the module, in source order: a directive, a
# global definition or a comment.  It holds its AST, the HLIR made of it
# and its state of resolution.  The entities are collected in phase A and
# the directives resolved in phase B, before any definition; a comment has
# nothing to look up, it is resolved in its turn in phase D.  Not a "declaration" in the sense of the language (`type T`
# with @extern, defined elsewhere): every global definition is an entity,
# with a body or without.

from error import error
from hlir import ValueBad
from . import toplevel


ENTITY_UNRESOLVED = 'unresolved'
ENTITY_RESOLVING = 'resolving'
ENTITY_RESOLVED = 'resolved'


ENTITY_KIND_COMMENT = 'comment'
ENTITY_KIND_DIRECTIVE = 'directive'
ENTITY_KIND_TYPE = 'type'
ENTITY_KIND_CONST = 'const'
ENTITY_KIND_VAR = 'var'
ENTITY_KIND_FUNC = 'func'


class Entity:
	def __init__(self, x, module):
		self.ast = x              # ast_definition, ast_comment, ast_directive
		self.kind = entity_kind(x)  # ENTITY_KIND_*
		self.name = x['id']['str'] if x['isa'] == 'ast_definition' else None
		self.module = module      # the module it is resolved in
		self.index = len(module.entities)  # its place in the file
		self.state = ENTITY_UNRESOLVED
		self.hlir = None          # what goes into defs; None if nothing
		self.proto = None         # the StmtDef made in phase C, if any
		self.annos = None         # its annotations, parsed (toplevel.annotate)
		# a function's signature is resolved apart from its body: a
		# caller needs the one, nobody asks for the other
		self.signature_state = ENTITY_UNRESOLVED


	def __str__(self):
		return "Entity(%s %s, %s)" % (self.kind, self.name, self.state)


def entity_kind(x):
	if x['isa'] == 'ast_comment':
		return ENTITY_KIND_COMMENT
	if x['isa'] == 'ast_directive':
		return ENTITY_KIND_DIRECTIVE
	assert x['isa'] == 'ast_definition', x['isa']
	# the definition's kind in the AST is already one of ENTITY_KIND_*
	return x['kind']


def collect_entities(ast, module):
	for x in ast:
		entity = Entity(x, module)
		module.entities.append(entity)
		# a comment or a directive has no name; a second definition of the
		# name stays out of the table: resolving it reports the redefinition
		if entity.name != None and not entity.name in module.entity_table:
			module.entity_table[entity.name] = entity


# Phase B of process_module (semantic/toplevel.py) resolves the directives: the
# imports, the pragmas.  Every definition needs them, so they go first
def resolve_directives(module):
	for entity in module.entities:
		if entity.kind == ENTITY_KIND_DIRECTIVE:
			resolve_entity(entity)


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
def resolve_outlines(module):
	for entity in module.entities:
		if entity.kind == ENTITY_KIND_FUNC:
			resolve_signature(entity)
		else:
			resolve_entity(entity)
	module.outlines_done = True


def resolve_signature(entity):
	if entity.signature_state == ENTITY_RESOLVED:
		return
	assert entity.signature_state == ENTITY_UNRESOLVED, "cycle through the signature of %s" % entity
	assert not entity.module.outlines_done, "%s: signature unresolved in phase E" % entity

	entity.signature_state = ENTITY_RESOLVING
	entity.module.resolving.append(entity)
	toplevel.define_func_signature(entity)
	entity.module.resolving.pop()
	entity.signature_state = ENTITY_RESOLVED


def resolve_entity(entity):
	if entity.state == ENTITY_RESOLVED:
		return entity.hlir
	assert entity.state == ENTITY_UNRESOLVED, "cycle through %s" % entity
	# phase E resolves the bodies only: whatever else a body needs is
	# resolved already
	assert entity.kind == ENTITY_KIND_FUNC or not entity.module.outlines_done, \
		"%s unresolved in phase E" % entity

	entity.state = ENTITY_RESOLVING
	entity.module.resolving.append(entity)
	entity.hlir = toplevel.define_entity(entity)
	if entity.hlir != None and entity.name != None:
		# a type and a function have it since their prototype
		entity.module.entity_by_def[id(entity.hlir)] = entity
	entity.module.resolving.pop()
	entity.state = ENTITY_RESOLVED
	return entity.hlir


# phase E: разрешаем тела функций
def resolve_bodies(module):
	assert module.outlines_done, "phase E before phase D"
	for entity in module.entities:
		if entity.kind == ENTITY_KIND_FUNC:
			resolve_entity(entity)


# The entity of `module` being resolved now, the innermost; None outside
# of any.  Each module has its own stack: an import in phase B stays
# resolving while the module it brings goes through all its phases, and
# that module's entities must not be compared with the importer's
#   a.modest: import "b"   // index 0 in a, under b's whole resolution
def current_entity(module):
	return module.resolving[-1] if module.resolving else None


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
def value_on_demand(module, name, ti):
	entity = module.entity_table.get(name)
	if entity == None:
		return None

	# no ValueBad goes into the table for it: the definition would then
	# find its name taken (BUG#153)
	if entity.state == ENTITY_RESOLVING:
		error_cycle(entity, ti)
		return ValueBad(ti=ti)

	if entity.state != ENTITY_UNRESOLVED or not entity.kind in (ENTITY_KIND_CONST, ENTITY_KIND_VAR):
		return None

	resolve_entity(entity)
	return module.symtab.value_get(name)


# `v` is the prototype of a constant or a variable of this module (phase
# C): its entity is not resolved yet.  An imported one has no entity here
def is_unresolved_value(module, v):
	entity = value_entity(module, v, (ENTITY_KIND_CONST, ENTITY_KIND_VAR))
	return entity != None and entity.state != ENTITY_RESOLVED


# The prototype of a module's type not resolved yet is filled there and
# then, wherever the type stands (the object stays, nt.update fills it):
#   type Arr = [lengthof(Q)]Int32   // resolves Q
#   type Q = [3]Int32
# One still resolving stays a prototype: a pointer to it needs no more
#   type N = {next: *N}
def type_on_demand(module, t):
	entity = type_entity(module, t)
	if entity != None and entity.state == ENTITY_UNRESOLVED:
		resolve_entity(entity)


# The signature of a module's function not built yet is built
# there and then, in the function's own context.  Returns False once a
# cycle is reported:
#   const n = f()
#   func f (x: [n]Int32) -> Int32   ->   'f' depends on itself: f -> n -> f
def func_signature_on_demand(module, v, ti):
	entity = func_entity(module, v)
	if entity == None:
		return True
	if entity.signature_state == ENTITY_RESOLVING:
		error_cycle(entity, ti)
		return False
	resolve_signature(entity)
	return True


# A function of this module not resolved yet is resolved whole, body and
# all.  One still resolving stays as it is: a call from its own body is a
# call at run time
def func_body_on_demand(module, fn):
	entity = func_entity(module, fn)
	if entity != None and entity.state == ENTITY_UNRESOLVED:
		resolve_entity(entity)


# Where a type is needed whole (a field, an array element, a result),
# a prototype left incomplete is one still resolving: a cycle
#   type A = {b: B}
#   type B = {a: A}   ->   'A' depends on itself: A -> B -> A
def error_incompleted_type(module, t, ti):
	entity = type_entity(module, t)
	if entity != None and entity.state == ENTITY_RESOLVING:
		error_cycle(entity, ti)
	else:
		error("using of an incompleted type", ti)


# `v` is a function or a global variable defined below the definition
# being resolved: the C backend prints the definitions in source order,
# so it needs a declaration before the use
# Сущность определена ниже текущей сущности, которая разрешается:
# (C-бэкенду нужно объявление перед использованием)
def defined_below(module, v):
	entity = value_entity(module, v, (ENTITY_KIND_FUNC, ENTITY_KIND_VAR))
	cur = current_entity(module)
	return entity != None and cur != None and entity.index > cur.index


#
# The entity of a value or a type
#

# the entity whose value `v` is, if it is one of `kinds` of `module`
def value_entity(module, v, kinds):
	entity = entity_of(getattr(v, 'definition', None), module)
	if entity == None or not entity.kind in kinds:
		return None
	return entity


def func_entity(module, v):
	return value_entity(module, v, (ENTITY_KIND_FUNC,))


# the entity whose prototype `t` is, if it is a type of `module`
def type_entity(module, t):
	entity = entity_of(getattr(t, 'definition', None), module)
	if entity == None or entity.kind != ENTITY_KIND_TYPE:
		return None
	return entity


# A global definition of `module` knows its Entity (set by its prototype
# or by resolve_entity); a local one, a builtin or an imported one has none
def entity_of(definition, module):
	return module.entity_by_def.get(id(definition))


# For a lookup that met `entity` still resolving, the names from it to the
# lookup and back:
#   const a = b
#   const b = a   ->   a -> b -> a
# A function is on the stack twice while its signature is built from its
# own resolution; the chain starts at the inner one.  A cycle never leaves
# a module: an import is complete before its importer uses it.
def cycle_chain(entity):
	resolving = entity.module.resolving
	i = len(resolving) - 1 - resolving[::-1].index(entity)
	return [d.name for d in resolving[i:]] + [entity.name]


def error_cycle(entity, ti):
	error("'%s' depends on itself: %s" % (entity.name, " -> ".join(cycle_chain(entity))), ti)

