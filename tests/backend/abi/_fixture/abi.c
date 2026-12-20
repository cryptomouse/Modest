// The C side of the tests in tests/backend/abi.
//
// abi_<what>       takes and returns the type by value
// abi_call_<what>  calls back into Modest with it

#include <stdarg.h>
#include <stdint.h>

typedef struct { int8_t a, b; } B2;
typedef struct { int32_t a, b, c; } I3;
typedef struct { int8_t a; int64_t b; } Mixed;
typedef struct { float x, y, z; } F3;
typedef struct { double x, y; } D2;
typedef struct { int64_t a, b, c; } Big;

int32_t abi_widen_s8(int8_t x) { return x; }
int32_t abi_widen_u16(uint16_t x) { return x; }
int8_t abi_neg8(int8_t x) { return (int8_t)-x; }
int32_t abi_call_s8(int8_t (*f)(int8_t x), int8_t x) { return f(x); }

// every record comes back with its fields reversed
B2 abi_b2(B2 v) { return (B2){v.b, v.a}; }
I3 abi_i3(I3 v) { return (I3){v.c, v.b, v.a}; }
Mixed abi_mixed(Mixed v) { return (Mixed){(int8_t)v.b, v.a}; }
F3 abi_f3(F3 v) { return (F3){v.z, v.y, v.x}; }
D2 abi_d2(D2 v) { return (D2){v.y, v.x}; }
Big abi_big(int64_t k, Big v) { return (Big){v.c + k, v.b + k, v.a + k}; }

B2 abi_call_b2(B2 (*f)(B2 v), B2 v) { return f(v); }
I3 abi_call_i3(I3 (*f)(I3 v), I3 v) { return f(v); }
Mixed abi_call_mixed(Mixed (*f)(Mixed v), Mixed v) { return f(v); }
F3 abi_call_f3(F3 (*f)(F3 v), F3 v) { return f(v); }
D2 abi_call_d2(D2 (*f)(D2 v), D2 v) { return f(v); }
Big abi_call_big(Big (*f)(int64_t k, Big v), int64_t k, Big v) { return f(k, v); }

// n records I3 in `...`: the sum of a * 100 + b * 10 + c
int32_t abi_sum_i3(int32_t n, ...) {
	va_list va;
	va_start(va, n);
	int32_t sum = 0;
	while (n-- > 0) {
		I3 v = va_arg(va, I3);
		sum += v.a * 100 + v.b * 10 + v.c;
	}
	va_end(va);
	return sum;
}
