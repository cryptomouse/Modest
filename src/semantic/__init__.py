# src/semantic/__init__.py
#
# Semantic analysis: AST -> HLIR.
#
#   state       mutable state of the pass (current module, symtab, definition...)
#   util        small shared helpers
#   builtin     init() and the builtin module
#   typeexpr    type expressions
#   ops         operators and their constant folding
#   expr        value expressions (do_value)
#   call        calls and compile-time evaluation of pure functions
#   stmt        statements
#   definition  type, const, var and func definitions
#   module      translate, modules, import, directives, entities
#   attrs       annotations of definitions
#
# The modules call each other in cycles (a type holds a value: array
# length; a value holds a type: sizeof), so each one imports its siblings
# at the end, after its own functions are defined.  Whatever module is
# loaded first, a sibling it pulls in finds in it every name it asks for:
#
#   # typeexpr.py                      # expr.py
#   def do_type(...): ...              def do_value(...): ...
#   from .expr import do_value         from .typeexpr import do_type

import annotations

from .builtin import init
from .module import translate
from .util import cmodule_use, cmodule_strings_add, is_unsafe_mode
from .expr import do_value


# аргументы аннотаций - константные выражения (annotations.AnnoArgs)
annotations.eval_value = lambda x: do_value(x, ctx=None)
