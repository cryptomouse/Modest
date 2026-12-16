# src/semantic/module.py
#
# What the semantic pass keeps about a module while it builds it: its
# symbol table and the resolver's state.  It holds the module itself, the
# IR the backends get (`hlir`); none of the rest reaches them.
#
#   state.csem        # SemModule of the module being built
#   state.csem.hlir   # its hlir.Module


from . import state


class SemModule:
	def __init__(self, hlir, ast, symtab):
		self.hlir = hlir
		self.ast = ast
		self.symtab = symtab  # the module's own scope; its parent is builtin

		self.entities = []      # Entity (semantic/resolver.py), in source order
		self.entity_table = {}  # name -> its first Entity
		self.resolving = []     # the entities being resolved, the outermost first
		self.outlines_done = False  # phase E: only function bodies are left

		# id(StmtDef) -> its Entity: a global definition knows it since its
		# prototype (types, functions) or since resolve_entity
		self.entity_by_def = {}

		# id(StmtImport) of the imports used; toplevel.process_module turns
		# it into StmtImport.is_used
		self.used_imports = set()


	# what an importer sees: `m.x` and `include "m"` look only here
	def public_value_get(self, id_str):
		return self.symtab.public_values.get(id_str)


	def public_type_get(self, id_str):
		return self.symtab.public_types.get(id_str)


	# the module's own scope, without the builtin parent: an importer asks
	# it only to tell "private" from "unknown" in an error
	def private_value_get(self, id_str):
		return self.symtab.value_get(id_str, shallow=True)


	def private_type_get(self, id_str):
		return self.symtab.type_get(id_str, shallow=True)


	# the import `id_str` of this module, counted as used (an unused one
	# is a warning, toplevel.process_module)
	def get_import(self, id_str):
		imp = self.hlir.imports.get(id_str)
		if imp != None:
			self.used_imports.add(id(imp))
		return imp


# The SemModule of an hlir.Module: the semantic pass reaches another module
# through the IR (`StmtImport.module`, `included_modules`), its symbols
# through this:
#   imp.module.public_type_get(n)  ->  sem_of(imp.module).public_type_get(n)
def sem_of(m):
	return state.sem_modules[m]

