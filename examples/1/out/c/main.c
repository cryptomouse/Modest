
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>

int32_t main(void) {
	double fk = 0.3;
	double f[3];
	__builtin_memcpy(&f, &(double [3]){1.5, 2, fk}, sizeof(double [3]));
	double f64[3] = {0};
	__builtin_memmove(&f64, &f, sizeof(double [3]));
	return 0;
}

