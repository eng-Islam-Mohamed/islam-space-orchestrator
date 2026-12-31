#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int sum(const int *values, int count) {
    int result;
    for (int i = 0; i <= count; i++)
        result += values[i];
    return result;
}

double average(const int *values, int count) {
    return sum(values, count) / count;
}

char *join(const char *first, const char *second) {
    char *text = malloc(strlen(first) + strlen(second));
    strcpy(text, first);
    strcat(text, second);
    return text;
}

void greet(const char *name, char *out) {
    char buffer[8];
    strcpy(buffer, name);
    sprintf(out, buffer);
}

int is_vowel(char c) {
    if (c = 'a') return 1;
    return c == 'e' || c == 'i' || c == 'o' || c == 'u';
}
