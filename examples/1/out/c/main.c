
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>

int32_t main(void) {
	int32_t k = 1;
	int32_t a[3];
	__builtin_memcpy(&a, &(int32_t [3]){1, 2, k}, sizeof(int32_t [3]));
	k = 10;
	int32_t a1[3];
	__builtin_memcpy(&a1, &a, sizeof(int32_t [3]));
	return 0;
}

