# src/semantic/state.py
#
# Mutable state of the semantic pass, shared by its modules.  Read and
# write it through the module; never import a name from it at module
# level: the import copies the value the name has at that moment.
#
#   from . import state
#   state.csem = m      # every module sees m
#
#   from .state import csem   # csem stays None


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

# the module being built: its SemModule (symbol table, resolver state,
# semantic/module.py); the IR itself, what the backends get, is csem.hlir
csem = None
sem_modules = {}  # hlir.Module -> its SemModule, the builtin one included
csymtab = None  # current symtab (symtab)
cdef = None     # current definition
cfunc = None	# current function
# id() of the parameters a body read (an unused one is a warning,
# define.check_unused_params); one set for the whole run, so a nested
# function reading an outer parameter counts too
used_params = set()
loop_depth = 0	# number of `while` statements around the current statement

import_stack = []

# Типы, которые конфиг выбирает за `Int`, `Size`, `Str`, ...: правило
# языка, а не устройство машины.  Строит builtin.init() один раз на весь
# запуск, semantic.init() их не сбрасывает:
#   state.typeSysInt   # Int32 при integer_width = 32
typeSysWord = None
typeSysChar = None
typeSysInt = None
typeSysFloat = None
typeSysStr = None
typeSysSize = None

# TODO: attribute 'unsafe' for cast operation
unsafe_mode = False

