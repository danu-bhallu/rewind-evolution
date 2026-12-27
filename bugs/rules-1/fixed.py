def good_password(password):
    long_enough = len(password) >= 8
    has_digit = any(ch.isdigit() for ch in password)
    has_capital = any(ch.isupper() for ch in password)
    return long_enough and has_digit and has_capital
