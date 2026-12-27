def fill_orders(stock, orders):
    left = dict(stock)
    for item, amount in orders:
        if left.get(item, 0) >= amount:
            left[item] -= amount
    return left
