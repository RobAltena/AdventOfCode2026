from fractions import Fraction
from pathlib import Path

current_dir = Path(__file__).resolve().parent
file_path = current_dir.parent / "Inputs" / "Day7.txt"

with open(file_path, "r", encoding="utf-8") as file:
    text = file.read()


def parse(text):
    rules = {}
    for line in text.strip().splitlines():
        name, rest = line.split(' is ', 1)
        if rest.startswith('at '):
            rules[name] = ('at', tuple(map(int, rest[3:].split(','))))
        elif rest.startswith('between '):
            rules[name] = ('between', tuple(rest[8:].split(' and ')))
        else:
            offset, ref = rest.split(' from ')
            rules[name] = ('from', tuple(map(int, offset.split(','))), ref)
    return rules


def locate(rules, target):
    """Resolve only what target needs; iterative, so long chains don't hit the recursion limit."""
    pos = {}
    stack = [target]
    while stack:
        name = stack[-1]
        if name in pos:
            stack.pop()
            continue
        kind, *args = rules[name]
        deps = [] if kind == 'at' else list(args[0]) if kind == 'between' else [args[1]]
        missing = [d for d in deps if d not in pos]
        if missing:
            stack.extend(missing)
            continue
        stack.pop()
        if kind == 'at':
            pos[name] = args[0]
        elif kind == 'from':
            (dx, dy), ref = args
            x, y = pos[ref]
            pos[name] = (x + dx, y + dy)
        else:
            (ax, ay), (bx, by) = (pos[d] for d in args[0])
            assert (ax + bx) % 2 == 0 and (ay + by) % 2 == 0, name
            pos[name] = ((ax + bx) // 2, (ay + by) // 2)
    return pos[target]


x, y = locate(parse(text), 'SHOVEL')
print(f'Day 7, part 1: {x},{y}')


# --- Part Two ---

def equations(text):
    """Every line (duplicate names included) as a linear equation: coefficients on names = (x, y)."""
    for line in text.strip().splitlines():
        name, rest = line.split(' is ', 1)
        if rest.startswith('at '):
            yield {name: 1}, tuple(map(int, rest[3:].split(',')))
        elif rest.startswith('between '):
            a, b = rest[8:].split(' and ')
            yield {name: 2, a: -1, b: -1}, (0, 0)  # assumes a != b
        else:
            offset, ref = rest.split(' from ')
            yield {name: 1, ref: -1}, tuple(map(int, offset.split(',')))


def solve(text, target):
    """Exact Gauss-Jordan elimination; the rules also run backwards (Y and the offset give X, a midpoint and one end give the other)."""
    pivots = {}  # name -> (row with row[name] == 1, rhs), other pivots eliminated
    for row, rhs in equations(text):
        row = {n: Fraction(c) for n, c in row.items()}
        rhs = [Fraction(v) for v in rhs]
        for n in [n for n in row if n in pivots]:
            f = row.pop(n)
            prow, prhs = pivots[n]
            for m, c in prow.items():
                if m != n:
                    row[m] = row.get(m, 0) - f * c
            rhs = [r - f * p for r, p in zip(rhs, prhs)]
        row = {n: c for n, c in row.items() if c}
        if not row:
            assert rhs == [0, 0], 'contradiction'
            continue
        p = next(iter(row))
        f = row[p]
        row = {n: c / f for n, c in row.items()}
        rhs = [r / f for r in rhs]
        for q, (qrow, qrhs) in pivots.items():
            if p in qrow:
                g = qrow.pop(p)
                for m, c in row.items():
                    if m != p:
                        qrow[m] = qrow.get(m, 0) - g * c
                pivots[q] = ({m: c for m, c in qrow.items() if c}, [a - g * b for a, b in zip(qrhs, rhs)])
        pivots[p] = (row, rhs)
    row, (x, y) = pivots[target]
    assert row.keys() == {target} and x.denominator == y.denominator == 1, f'{target} is not pinned down'
    return int(x), int(y)


x, y = solve(text, 'X')
print(f'Day 7, part 2: {x},{y}')
