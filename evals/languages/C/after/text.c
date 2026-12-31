#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int sum(const int *values, int count) {
    int result = 0;
    for (int i = 0; i < count; i++)
        result += values[i];
    return result;
}

double average(const int *values, int count) {
    if (count == 0) return 0.0;
    return (double)sum(values, count) / count;
}

char *join(const char *first, const char *second) {
    size_t first_len = strlen(first);
    size_t second_len = strlen(second);
    char *text = malloc(first_len + second_len + 1);
    if (!text) return NULL;
    memcpy(text, first, first_len);
    memcpy(text + first_len, second, second_len + 1);
    return text;
}

void greet(const char *name, char *out) {
    char buffer[8];
    snprintf(buffer, sizeof buffer, "%s", name);
    memcpy(out, buffer, strlen(buffer) + 1);
}

int is_vowel(char c) {
    if (c == 'a') return 1;
    return c == 'e' || c == 'i' || c == 'o' || c == 'u';
}
