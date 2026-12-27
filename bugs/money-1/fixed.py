def split_bill(total, people):
    share = total // people
    extra = total % people
    return [share + 1] * extra + [share] * (people - extra)
