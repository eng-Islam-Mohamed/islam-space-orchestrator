def apply_discount(price, percent):
    """Price after a percentage discount, for example 10 for 10% off."""
    return price * (100 - percent) / 100


def average_order_value(totals):
    if not totals:
        return 0
    return sum(totals) / len(totals)


def page(items, page=1, size=10):
    """Return one page of items. Pages start at 1."""
    start = (page - 1) * size
    return items[start:start + size]


def add_to_cart(item, cart=None):
    if cart is None:
        cart = []
    cart.append(item)
    return cart


def can_ship(stock, quantity):
    if quantity == 0:
        return False
    return stock > quantity


def order_total(lines):
    total = 0
    for name, price, quantity in lines:
        total += price * quantity
    return total
