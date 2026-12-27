def ticket_price(age, day):
    if age < 5:
        price = 0
    elif age < 18:
        price = 6
    elif age >= 18:
        price = 10
    else:
        price = 5
    return price / 2 if day == "Tue" else price
