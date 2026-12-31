#include "queue.cpp"
#include <cassert>
#include <iostream>

int main() {
    Queue queue(2);
    queue.push(1);
    queue.push(2);
    bool full = false, empty = false;
    try { queue.push(3); } catch (std::overflow_error &) { full = true; }
    assert(full);
    assert(queue.pop() == 1);
    assert(queue.pop() == 2);
    try { queue.pop(); } catch (std::underflow_error &) { empty = true; }
    assert(empty);
    assert(largest({-5, -2, -9}) == -2);
    assert(label(7) == "item 7");
    assert(percent(1, 4) == 25.0);
    std::cout << "RIGHT\n";
}
