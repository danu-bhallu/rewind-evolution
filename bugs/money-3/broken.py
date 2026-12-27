def savings(start, percent, years):
    balance = start
    for _ in range(years):
        balance += start * percent / 100
    return round(balance, 2)
