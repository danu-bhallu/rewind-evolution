def headline(text):
    words = text.split(" ")
    return " ".join(word[:1].upper() + word[1:] for word in words)
