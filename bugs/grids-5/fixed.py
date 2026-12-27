def can_reach(links, start, goal):
    to_visit = [start]
    seen = set()
    while to_visit:
        place = to_visit.pop()
        if place == goal:
            return True
        if place in seen:
            continue
        seen.add(place)
        to_visit.extend(links.get(place, []))
    return False
