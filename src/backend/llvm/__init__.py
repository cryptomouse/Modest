# src/backend/llvm/__init__.py
#
# LLVM backend: HLIR -> LLVM IR (.ll).
#
#   codegen   init() and run(): walks HLIR and builds the IR tree
#   llshape   the IR tree and its text, render(); what cshape is to c11
#   abi       how a parameter or a result crosses a call
#   debug     debug info, -g

from .codegen import init, run
