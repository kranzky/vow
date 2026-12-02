#include "extern_fn.h"
#include <stdio.h>
#include <string.h>

static int calls = 0;

int64_t shim_add(int64_t a, int64_t b) { return a + b; }

double shim_half(double x) { return x / 2; }

// Any value but 0 is true.
int shim_is_even(int64_t n) { return n % 2 == 0 ? 7 : 0; }

// The text is in a buffer that the next call writes over: Vow keeps a copy.
const char *shim_greet(const char *name, int loud) {
    static char buf[128];
    snprintf(buf, sizeof buf, loud ? "HELLO, %s!" : "hello, %s", name);
    return buf;
}

// NULL when the word is not there.
const char *shim_find(const char *text, const char *word) { return strstr(text, word); }

void shim_count(void) { calls++; }

int shim_calls(void) { return calls; }

long shim_bytes(const unsigned char *data, int64_t size) {
    long sum = 0;
    for (int64_t i = 0; i < size; i++) sum += data[i];
    return sum;
}
