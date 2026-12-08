
#if !defined(GEOM_H)
#define GEOM_H
#include <stdio.h>
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
typedef struct geom_vec2 geom_Vec2;
struct geom_vec2 {
	double x;
	double y;
};
geom_Vec2 geom_add(geom_Vec2 a, geom_Vec2 b);
double geom_dot(geom_Vec2 a, geom_Vec2 b);
uint32_t geom_callCount(void);
void geom_hello(void);
#endif

