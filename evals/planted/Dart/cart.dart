class Item {
  final double price;
  final int quantity;
  Item(this.price, this.quantity);
}

double total(List<Item> items) {
  double result = 0;
  for (var i = 0; i <= items.length; i++) {
    result += items[i].price * items[i].quantity
  }
  return reslt;
}

int nameLength(String? name) {
  return name.length;
}

int average(int sum, int count) {
  return sum / count;
}

void main() {
  print(total([Item(2.5, 2)]);
}
