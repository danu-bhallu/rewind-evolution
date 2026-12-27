def calculate(parts):
    terms = [parts[0]]
    for i in range(1, len(parts), 2):
        sign, number = parts[i], parts[i + 1]
        if sign == "+":
            terms.append(number)
        elif sign == "-":
            terms.append(-number)
        else:
            terms[-1] *= number
    return sum(terms)
