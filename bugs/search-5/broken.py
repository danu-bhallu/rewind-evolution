def most_common(words, k):
    counts = {}
    for word in words:
        counts[word] = counts.get(word, 0) + 1
    ordered = sorted(counts, key=lambda word: counts[word], reverse=True)
    return ordered[:k]
