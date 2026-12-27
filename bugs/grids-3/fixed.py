def shortest_path(grid, start, goal):
    waiting = [(start[0], start[1], 0)]
    seen = {(start[0], start[1])}
    while waiting:
        row, col, steps = waiting.pop(0)
        if [row, col] == list(goal):
            return steps
        for r, c in [(row + 1, col), (row - 1, col), (row, col + 1), (row, col - 1)]:
            inside = 0 <= r < len(grid) and 0 <= c < len(grid[0])
            if inside and grid[r][c] == 0 and (r, c) not in seen:
                seen.add((r, c))
                waiting.append((r, c, steps + 1))
    return -1
