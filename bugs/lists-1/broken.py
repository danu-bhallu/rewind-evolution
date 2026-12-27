def chunk(items, size):
    groups = []
    for start in range(0, len(items) - size + 1, size):
        groups.append(items[start:start + size])
    return groups
