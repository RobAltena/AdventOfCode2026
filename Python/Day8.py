from math import isqrt
from pathlib import Path

current_dir = Path(__file__).resolve().parent
file_path = current_dir.parent / "Inputs" / "Day8.txt"

with open(file_path, "r", encoding="utf-8") as file:
    params = dict(line.split(': ') for line in file.read().strip().splitlines())

seed = params['Seed']
start = int(params['Password start'])
length = int(params['Password length'])


def password(seed, start, length):
    """Grow the string: step n appends the n letters from the nth letter on, reversed."""
    s = list(seed)
    n = 0
    while len(s) < start - 1 + length:
        n += 1
        s.extend(reversed(s[n - 1:2 * n - 1]))
    return ''.join(s[start - 1:start - 1 + length])


print(f'Day 8, part 1: {password(seed, start, length)}')


# --- Part Two ---

def letter(seed, p):
    """0-based letter p without building the string: step k appends reversed s[k-1:2k-1] at len(seed) + (k-1)k/2."""
    while p >= len(seed):
        d = p - len(seed)
        k = (1 + isqrt(1 + 8 * d)) // 2  # largest k with (k-1)k/2 <= d
        j = d - (k - 1) * k // 2         # offset inside step k's block
        p = 2 * k - 2 - j
    return seed[p]


start += 100000000000000
print(f'Day 8, part 2: {"".join(letter(seed, start - 1 + i) for i in range(length))}')
