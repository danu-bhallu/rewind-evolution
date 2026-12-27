def days_between(first, second):
    def day_number(text):
        year, month, day = map(int, text.split("-"))
        return year * 365 + month * 30 + day
    return abs(day_number(first) - day_number(second))
