def savings(start, percent, years):
    balance = start
    for _ in range(years):
        balance += balance * percent / 100
    return round(balance, 2)
