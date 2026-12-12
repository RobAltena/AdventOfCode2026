from pathlib import Path

current_dir = Path(__file__).resolve().parent
file_path = current_dir.parent / "Inputs" / "Day3.txt"

with open(file_path, "r", encoding="utf-8") as file:
    grid = file.read().split()

# Each row as the set of columns that hold a tree.
trees = [{c for c, ch in enumerate(line) if ch == "#"} for line in grid]

squares = 0
for r, row in enumerate(trees):
    cols = sorted(row)
    for i, left in enumerate(cols):
        for right in cols[i + 1:]:
            # The gap is the side length, so look for the same two columns that many rows down.
            bottom = r + right - left
            if bottom < len(trees) and {left, right} <= trees[bottom]:
                squares += 1

print(f'Day 3, part 1: {squares}')


# --- Part Two ---

def count_any_squares(grid):
    """Count squares at any rotation whose four corners are all trees.

    Each square has exactly one side vector v = (dr, dc) with dc >= 1, dr >= 0.
    With w = (dc, -dr), v turned a quarter, the corners are p, p+v, p+w and p+v+w.
    Rows are bitmasks (bit c = column c), so one AND tests a whole row of p's.
    """
    rows = [sum(1 << c for c, ch in enumerate(line) if ch == "#") for line in grid]
    n = len(rows)
    total = 0
    for dc in range(1, n):
        for dr in range(n - dc):
            for r in range(n - dr - dc):
                far = rows[r + dr + dc]                      # p + v + w = (r+dr+dc, c+dc-dr)
                far = far >> (dc - dr) if dc >= dr else far << (dr - dc)
                hits = (rows[r]                              # p         = (r,       c)
                        & rows[r + dr] >> dc                 # p + v     = (r+dr,    c+dc)
                        & rows[r + dc] << dr                 # p + w     = (r+dc,    c-dr)
                        & far)
                total += hits.bit_count()
    return total

print(f'Day 3, part 2: {count_any_squares(grid)}')
