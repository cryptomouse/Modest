
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#define C0 10
static int32_t sum(int32_t a, int32_t b);
#define C1 11
typedef int32_t main_Ta[C1];
static main_Ta a;

static int32_t *fill(int32_t *__out) {
	return __builtin_memmove(__out, &(main_Ta){0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10}, sizeof(main_Ta));
}

static int32_t sum(int32_t a, int32_t b) {
	return a + b;
}

int32_t main(void) {
	return 0;
}

