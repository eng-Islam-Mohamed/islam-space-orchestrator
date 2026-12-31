#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int total(int *prices, int count) {
    int result;
    for (int i = 0; i <= count; i++) {
        result += prices[i];
    }
    return result
}

char *copy_name(const char *name) {
    char *copy = malloc(strlen(name));
    strcpy(copy, name);
    return copy;
}

int main(void) {
    char name[8];
    gets(name);
    printf(name);
    return 0;
}
