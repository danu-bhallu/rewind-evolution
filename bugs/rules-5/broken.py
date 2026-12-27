def unpack(text):
    out = ""
    number = 0
    for ch in text:
        if ch.isdigit():
            number = int(ch)
        else:
            out += ch * (number or 1)
            number = 0
    return out
