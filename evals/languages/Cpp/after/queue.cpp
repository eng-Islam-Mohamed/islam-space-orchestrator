#include <string>
#include <stdexcept>
#include <vector>

class Queue {
    int *data;
    int size, used;
public:
    Queue(int n) : data(nullptr), size(0), used(0) {
        if (n < 0) throw std::invalid_argument("negative size");
        data = new int[n];
        size = n;
    }
    ~Queue() { delete[] data; }
    void push(int value) {
        if (used >= size) throw std::overflow_error("queue full");
        data[used++] = value;
    }
    int pop() {
        if (used == 0) throw std::underflow_error("queue empty");
        int first = data[0];
        for (int i = 0; i < used - 1; i++) data[i] = data[i + 1];
        used--;
        return first;
    }
    Queue(const Queue &) = delete;
    Queue &operator=(const Queue &) = delete;
    int count() const { return used; }
};

int largest(const std::vector<int> &values) {
    if (values.empty()) throw std::invalid_argument("empty values");
    int best = values[0];
    for (size_t i = 1; i < values.size(); i++)
        if (values[i] > best) best = values[i];
    return best;
}

std::string label(int number) {
    std::string text = "item " + std::to_string(number);
    return text;
}

double percent(int part, int whole) {
    if (whole == 0) throw std::invalid_argument("whole is zero");
    return static_cast<double>(part) / whole * 100.0;
}
