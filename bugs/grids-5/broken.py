def can_reach(links, start, goal):
    to_visit = [start]
    while to_visit:
        place = to_visit.pop()
        if place == goal:
            return True
        to_visit.extend(links.get(place, []))
    return False
