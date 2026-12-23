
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
struct main_point {
	int32_t x;
	int32_t y;
};
struct main_line {
	struct main_point a;
	struct main_point b;
};
static struct main_point p0 = (struct main_point){.x = 0, .y = 0};
static int32_t aa[10];
struct main_xa {
	struct main_point *pp;
};
static struct main_xa xa = (struct main_xa){.pp = &p0};

static int32_t init(void);

int32_t inc(int32_t x) {
	return x + 1;
}

int32_t main(void) {
	init();
	struct main_point p = (struct main_point){.x = 1, .y = 2};
	struct main_line l = (struct main_line){.a = p, .b = (struct main_point){.x = 3, .y = 4}};
	l.a = p;
	typedef int32_t Int;
	int32_t c = inc(1);
	int32_t d = inc(c);
	const int32_t e = d;
	return 0;
}

static int32_t init(void) {
	main_Ta a;
	fill(a);
	return 0;
}

