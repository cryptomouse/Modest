
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
//include "libc/ctypes64"
//include "libc/stdio"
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

int32_t inc(int32_t x) {
	return x + 1;
}

int32_t main(void) {
	typedef int32_t Int;
	int32_t c = inc(1);
	int32_t d = inc(c);
	const int32_t e = d;
	return 0;
}

