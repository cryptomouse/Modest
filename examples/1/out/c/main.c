
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
struct main_cell {int32_t n; int32_t m;};

int32_t main(void) {
	int32_t k = 42;
	struct {int32_t m;} x = {.m = k};
	const struct main_cell c = (struct main_cell){
		.n = 7, .m = x.m
	};
	struct main_cell a[10];
	__builtin_memcpy(&a, &(struct main_cell [10]){(struct main_cell)x, (struct main_cell){
			.n = 7
		}, (struct main_cell){
			.n = 7
		}, (struct main_cell){
			.n = 7
		}, (struct main_cell){
			.n = 7
		}, (struct main_cell){
			.n = 7
		}, (struct main_cell){
			.n = 7
		}, (struct main_cell){
			.n = 7
		}, (struct main_cell){
			.n = 7
		}, (struct main_cell){
			.n = 7
		}}, sizeof(struct main_cell [10]));
	return 0;
}

