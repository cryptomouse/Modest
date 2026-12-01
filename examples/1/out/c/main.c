
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>

int32_t main(void) {
	#define f {1.5, 2}
	double f64[2] = {0};
	__builtin_memcpy(&f64, &(double [2]){1.5, 2}, sizeof(double [2]));
	return 0;
	#undef f
}

