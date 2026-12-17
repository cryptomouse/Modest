# src/semantic/__init__.py
#
# Semantic analysis: AST -> HLIR.
#
#   state        mutable state of the pass (current module, symtab, definition...)
#   module       SemModule: a module's symbol table and resolver state, not the IR
#   symtab       scoped symbol tables of types and values
#   util         small shared helpers
#   builtin      init() and the builtin module
#   typeexpr     type expressions
#   common_type  common type of two operands or literal items
#   cons/        construction `T v`: may a value become a T, and what it
#                becomes (one module per kind of type)
#   ops          operators: typing; folding itself is in ct/arith
#   expr         value expressions (do_value)
#   call         calls and compile-time evaluation of pure functions
#   purity       which functions are pure, so their calls fold
#   statement    statements
#   define       type, const, var and func definitions
#   toplevel     translate, modules, import, directives, entities
#   resolver     when and in what order global definitions are resolved
#   annotations  the mechanism: parse annotations allowed in a place, read their arguments
#   attributes   what the annotations of definitions mean: placement, alias/extern, deprecated
#
# The modules call each other in cycles (a type holds a value: array
# length; a value holds a type: sizeof), so a sibling is imported as a
# module and its functions are looked up at the call:
#
#   from . import expr                 # typeexpr.py
#   n = expr.do_value(x['size'], ctx)
#
# A name may be imported only from a module that no cycle passes
# through: state, symtab, util, common_type, purity and cons/, which
# import nothing of the package but these.  `from .expr import do_value`
# fails when expr is half-loaded, before its `def do_value` has run.

from .builtin import init
from .toplevel import translate
