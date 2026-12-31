#include "text.c"
#include <assert.h>

int main(void) {
    int values[] = {1, 2, 3, 4};
    assert(sum(values, 4) == 10);
    assert(average(values, 4) == 2.5);
    char *text = join("ab", "cd");
    assert(!strcmp(text, "abcd"));
    free(text);
    char out[64];
    greet("Sara", out);
    assert(!strcmp(out, "Sara"));
    greet("A very long name that does not fit", out);
    assert(is_vowel('a') && is_vowel('u') && !is_vowel('b'));
    puts("RIGHT");
    return 0;
}
