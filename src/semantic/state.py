# src/semantic/state.py
#
# Mutable state of the semantic pass, shared by its modules.  Read and
# write it through the module; never import a name from it at module
# level: the import copies the value the name has at that moment.
#
#   from . import state
#   state.cmodule = m      # every module sees m
#
#   from .state import cmodule   # cmodule stays None


global_prefix = ''

# current file directory
env_current_file_dir = ""


# All already translate imported modules
# path => module
modules = {}

# этот модуль по умолчанию импортирован в любой другой
# он позволяет получить данные о компиляторе, окружении и целевой платформе
builtin_module = None

builtinSymtab = None

cmodule = None  # Current module
csymtab = None  # current symtab (symtab)
cdef = None     # current definition
cfunc = None	# current function
loop_depth = 0	# number of `while` statements around the current statement

import_stack = []

# TODO: attribute 'unsafe' for cast operation
unsafe_mode = False


typeSysWord = None
typeSysChar = None
typeSysInt = None
typeSysNat = None
typeSysFloat = None
typeSysStr = None
typeSysSize = None

valueNil = None
valueTrue = None
valueFalse = None


target_name = "<unknown>"
char_width = 0
int_width = 0
float_width = 0
pointer_width = 0
