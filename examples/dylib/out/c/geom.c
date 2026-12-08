
#include "geom.h"
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
static uint32_t calls = 0;

geom_Vec2 geom_add(geom_Vec2 a, geom_Vec2 b) {
	calls += 1;
	return (geom_Vec2){.x = a.x + b.x, .y = a.y + b.y};
}

double geom_dot(geom_Vec2 a, geom_Vec2 b) {
	calls += 1;
	return a.x * b.x + a.y * b.y;
}

uint32_t geom_callCount(void) {
	return calls;
}

void geom_hello(void) {
	printf("hello from libgeom.dylib\n");
}

