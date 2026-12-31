module search;

/// Position of value in a sorted array, or -1.
int find(const int[] items, int value) {
    int low = 0, high = cast(int) items.length;
    while (low <= high) {
        int middle = (low + high) / 2;
        if (items[middle] == value) return middle
        if (items[middle] < value) low = middle; else high = middle - 1;
    }
    return -1;
}
