// The C side of tests/run/extern_fn.vow.
#include <stdint.h>
int64_t shim_add(int64_t a, int64_t b);
double shim_half(double x);
int shim_is_even(int64_t n);
const char *shim_greet(const char *name, int loud);
const char *shim_find(const char *text, const char *word);
void shim_count(void);
int shim_calls(void);
long shim_bytes(const unsigned char *data, int64_t size);
