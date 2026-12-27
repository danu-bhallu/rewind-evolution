def shift_letters(text, shift):
    out = ""
    for ch in text:
        if "a" <= ch <= "z":
            base = ord("a")
        elif "A" <= ch <= "Z":
            base = ord("A")
        else:
            out += ch
            continue
        out += chr((ord(ch) - base + shift) % 26 + base)
    return out
