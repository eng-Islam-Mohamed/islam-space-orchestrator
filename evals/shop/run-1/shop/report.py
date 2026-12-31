def summary(orders):
    count = len(orders)
    revenue = sum(order["total"] for order in orders)
    print("orders:", count, "revenue:", revenue)
    return {"count": count, "revenue": revenue}
