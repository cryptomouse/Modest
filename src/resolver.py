# Resolution of a module's global declarations on demand: a declaration is
# resolved when it is first needed, not where it stands in the file (see
# docs/todo/resolver.md).
#
# This module knows the order of resolution only; what resolving a
# declaration means is semantic.py's, passed in as `define`, so that this
# module does not import it.

DECL_UNRESOLVED = 'unresolved'
DECL_RESOLVING = 'resolving'
DECL_RESOLVED = 'resolved'


class Decl:
	def __init__(self, x, module):
		self.x = x                # ast_definition
		self.kind = x['kind']     # type, const, func, var
		self.name = x['id']['str']
		self.module = module      # the module it is resolved in
		self.index = len(module.decls)  # its place in the file
		self.state = DECL_UNRESOLVED
		self.df = None            # the StmtDef*; None if it went bad
		# a function's header (its signature) is resolved apart from the
		# body: a caller needs the one, nobody asks for the other
		self.header_state = DECL_UNRESOLVED


	def __str__(self):
		return "Decl(%s %s, %s)" % (self.kind, self.name, self.state)


def collect_decls(ast, module):
	for x in ast:
		if x['isa'] != 'ast_definition':
			continue
		decl = Decl(x, module)
		x['decl'] = decl
		module.decls.append(decl)
		# a second definition of the name stays out of the table:
		# resolving it reports the redefinition
		if not decl.name in module.decl_table:
			module.decl_table[decl.name] = decl


# the declarations being resolved, the outermost first
resolving = []


# define(decl) -> the definition, or None if it went bad
def resolve_decl(decl, define):
	if decl.state == DECL_RESOLVED:
		return decl.df
	assert decl.state == DECL_UNRESOLVED, "cycle through %s" % decl

	decl.state = DECL_RESOLVING
	resolving.append(decl)
	try:
		decl.df = define(decl)
	finally:
		resolving.pop()
	decl.state = DECL_RESOLVED
	return decl.df


# define_header(decl) builds the header of a function declaration
def resolve_header(decl, define_header):
	if decl.header_state == DECL_RESOLVED:
		return
	assert decl.header_state == DECL_UNRESOLVED, "cycle through the header of %s" % decl

	decl.header_state = DECL_RESOLVING
	resolving.append(decl)
	try:
		define_header(decl)
	finally:
		resolving.pop()
	decl.header_state = DECL_RESOLVED


# the declaration being resolved now, the innermost; None outside of any
def current_decl():
	return resolving[-1] if resolving else None


# For a lookup that met `decl` still resolving, the names from it to the
# lookup and back:
#   const a = b
#   const b = a   ->   a -> b -> a
# A function is on the stack twice while its header is built from its own
# resolution; the chain starts at the inner one.
def cycle_chain(decl):
	i = len(resolving) - 1 - resolving[::-1].index(decl)
	return [d.name for d in resolving[i:]] + [decl.name]
