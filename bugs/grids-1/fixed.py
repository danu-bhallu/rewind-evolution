def flip(grid):
    size = len(grid)
    return [[grid[row][col] for row in range(size)] for col in range(len(grid[0]))]
