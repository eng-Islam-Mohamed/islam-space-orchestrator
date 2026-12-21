def discounted(price, rate):
    factor = 1 - rate
    return price * factor * factor
