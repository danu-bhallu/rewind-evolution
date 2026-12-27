def group_names(people, field):
    groups = {}
    for person in people:
        value = person[field]
        groups.setdefault(value, []).append(person["name"])
    return groups
