def remove_all(items, value):
    result = items
    for item in result:
        if item == value:
            result.remove(item)
    return result
