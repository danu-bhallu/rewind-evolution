def headline(text):
    words = text.split(" ")
    return " ".join(word.capitalize() for word in words)
