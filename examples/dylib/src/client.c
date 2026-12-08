// examples/dylib/src/client.c — a C client of libgeom.dylib,
// through the header the C backend generates (out/c/geom.h)

#include <stdio.h>
#include "geom.h"

int main(void) {
	geom_hello();
	geom_Vec2 a = {.x = 1.0, .y = 2.0};
	geom_Vec2 b = {.x = 3.0, .y = 4.0};
	geom_Vec2 s = geom_add(a, b);
	printf("C: add = (%g, %g), dot = %g, calls = %u\n",
		s.x, s.y, geom_dot(a, b), geom_callCount());
	return 0;
}
