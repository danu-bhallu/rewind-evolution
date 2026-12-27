def tax(income):
    if income <= 10000:
        return 0
    if income <= 30000:
        return (income - 10000) * 0.10
    return 2000 + (income - 30000) * 0.20
