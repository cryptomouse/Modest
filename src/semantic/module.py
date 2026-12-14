# src/semantic/module.py
#
# What the semantic pass keeps about a module while it builds it: the
# resolver's state.  The module itself, the IR the backends get, is
# hlir.Module (`hlir`); none of this reaches them.
#
#   state.cmodule   # hlir.Module being built
#   state.csem      # its SemModule


class SemModule:
	def __init__(self, hlir, ast):
		self.hlir = hlir
		self.ast = ast

		self.entities = []      # Entity (semantic/resolver.py), in source order
		self.entity_table = {}  # name -> its first Entity
		self.resolving = []     # the entities being resolved, the outermost first
		self.outlines_done = False  # phase E: only function bodies are left

		# id(StmtDef) -> its Entity: a global definition knows it since its
		# prototype (types, functions) or since resolve_entity
		self.entity_by_def = {}

