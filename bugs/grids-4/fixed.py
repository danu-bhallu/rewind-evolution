def count_islands(grid):
    seen = set()

    def explore(row, col):
        if not (0 <= row < len(grid) and 0 <= col < len(grid[0])):
            return
        if grid[row][col] == 0 or (row, col) in seen:
            return
        seen.add((row, col))
        explore(row + 1, col)
        explore(row, col + 1)
        explore(row - 1, col)
        explore(row, col - 1)

    islands = 0
    for row in range(len(grid)):
        for col in range(len(grid[0])):
            if grid[row][col] == 1 and (row, col) not in seen:
                islands += 1
                explore(row, col)
    return islands
