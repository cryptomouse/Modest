
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include "geom.h"

int main(void) {
	geom_hello();
	const geom_Vec2 a = (geom_Vec2){.x = 1.0, .y = 2.0};
	const geom_Vec2 b = (geom_Vec2){.x = 3.0, .y = 4.0};
	const geom_Vec2 s = geom_add(a, b);
	printf("add = (%g, %g)\n", s.x, s.y);
	printf("dot = %g\n", geom_dot(a, b));
	printf("calls = %u\n", geom_callCount());
	return 0;
}

