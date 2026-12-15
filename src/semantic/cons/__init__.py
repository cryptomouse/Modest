# src/semantic/cons/__init__.py
#
# Construction `T v`: may a value of one type become a T, and what it
# becomes then.  One module per kind of the target type, each with the
# same pair; cons.py holds the table that picks the pair by the kind:
#
#   value_<t>_can(to, from_type, method, ti)   may it, by this method
#   value_<t>_cons(t, v, method, ti)           do it: fold a constant,
#                                              or wrap v in a ValueCons
#
# Here too: the literals whose type is made of their items (array,
# record) and the type a generic value gets by default.
#
# A module here imports nothing of semantic but state, util and
# common_type, so its names may be imported by name (see
# semantic/__init__.py).
#
# (!) no code in this file: importing the submodule int, float or bool
# binds its name here, over the builtin
#   int(x)   # TypeError: 'module' object is not callable

from .cons import (
	value_cons, value_cons_implicit, value_cons_implicit_check,
	value_cons_explicit, value_cons_default, info_number_into_word,
)
from .array import value_array_create, value_array_concat
from .record import value_record_create
from .string import value_string_concat
from .float import value_float_create
