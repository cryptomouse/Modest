
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
#if !defined(__STR_UNICODE__)
#define __STR_UNICODE__
typedef uint8_t char8_t;
typedef uint16_t char16_t;
typedef uint32_t char32_t;
#define __STR8(x) x
#define __STR16(x) u##x
#define __STR32(x) U##x
#define _STR8(x) __STR8(x)
#define _STR16(x) __STR16(x)
#define _STR32(x) __STR32(x)
#endif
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
#define KK (10 * C0)
static int32_t aaa[1] = {10 * C0};
struct main_rec {char id[32]; int32_t x; int32_t y;};
struct main_rec2 {char16_t id[32]; int32_t x; int32_t y;};
struct main_rec3 {char32_t id[32]; int32_t x; int32_t y;};
static struct main_rec r = (struct main_rec){.id = "Hello", .x = 1, .y = 2};
static struct main_rec2 r2 = (struct main_rec2){.id = {u'H', u'e', u'l', u'l', u'o'}, .x = 1, .y = 2};
static struct main_rec3 r3 = (struct main_rec3){.id = {U'H', U'e', U'l', U'l', U'o'}, .x = 1, .y = 2};

static int32_t init(void);

int32_t inc(int32_t x) {
	return x + 1;
}

int32_t main(void) {
	init();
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

