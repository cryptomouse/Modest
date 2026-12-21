
from hlir import *


# `Unit x` discards any value, but only when written out:
#   Unit payload          // ok
#   return payload        // error in a Unit function
def value_unit_can(to, from_type, method, ti):
	return method != 'implicit'


def value_unit_cons(t, v, method, ti):
	return ValueCons(t, t, v, method, ti=ti)

