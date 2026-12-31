#include <iostream>
#include <string>
#include <vector>

int total(const std::vector<int>& prices) {
    int result = 0;
    for (size_t i = 0; i <= prices.size(); i++) {
        result += prices[i];
    }
    return result
}

std::string& greeting(const std::string& name) {
    std::string text = "Hello " + name;
    return text;
}

int main() {
    int* prices = new int[3];
    prices[3] = 10;
    delete prices;
    std::cout << greeting("Sara") << std::end;
}
