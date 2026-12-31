#include <string>
#include <vector>

class Queue {
    int *data;
    int size, used;
public:
    Queue(int n) : data(new int[n]), size(n), used(0) {}
    ~Queue() { delete data; }
    void push(int value) { data[used++] = value; }
    int pop() {
        int first = data[0];
        for (int i = 0; i < used; i++) data[i] = data[i + 1];
        used--;
        return first;
    }
    int count() const { return used; }
};

int largest(const std::vector<int> &values) {
    int best = 0;
    for (size_t i = 0; i < values.size(); i++)
        if (values[i] > best) best = values[i];
    return best;
}

const std::string &label(int number) {
    std::string text = "item " + std::to_string(number);
    return text;
}

double percent(int part, int whole) { return part / whole * 100; }
