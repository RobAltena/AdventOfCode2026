import re
from pathlib import Path

current_dir = Path(__file__).resolve().parent
file_path = current_dir.parent / "Inputs" / "Day11.txt"

with open(file_path, "r", encoding="utf-8") as file:
    text = file.read()

LINE = re.compile(r'acc = (?:acc \+ (-?\d+)|(-?\d+) - acc)(?: if acc ([<>]) (-?\d+))?$')


def parse(text):
    """One (add, sub, op, bound) per line: acc + add, or sub - acc; optional condition."""
    program = []
    for line in text.strip().splitlines():
        add, sub, op, bound = LINE.match(line.strip()).groups()
        program.append((None if add is None else int(add), None if sub is None else int(sub),
                        op, None if bound is None else int(bound)))
    return program


def run(program, acc):
    for add, sub, op, bound in program:
        if op == '<' and not acc < bound or op == '>' and not acc > bound:
            continue
        acc = acc + add if add is not None else sub - acc
    return acc


program = parse(text)
print(f'Day 11, part 1: {run(program, 2026)}')

# --- Part Two ---
INF = float('inf')


def merge(intervals):
    """Sort and join overlapping or adjacent integer intervals."""
    out = []
    for lo, hi in sorted(intervals):
        if out and lo <= out[-1][1] + 1:
            out[-1] = (out[-1][0], max(out[-1][1], hi))
        else:
            out.append((lo, hi))
    return out


def clip(intervals, lo, hi):
    return [(max(a, lo), min(b, hi)) for a, b in intervals if max(a, lo) <= min(b, hi)]


def preimage(program, target):
    """Walk the program backwards: the set of starting values ending at target, as intervals."""
    values = [(target, target)]
    for add, sub, op, bound in reversed(program):
        if add is not None:
            before = [(a - add, b - add) for a, b in values]
        else:
            before = [(sub - b, sub - a) for a, b in values]
        if op is None:
            values = merge(before)
        elif op == '<':  # ran when acc < bound, otherwise acc passed through unchanged
            values = merge(clip(before, -INF, bound - 1) + clip(values, bound, INF))
        else:
            values = merge(clip(before, bound + 1, INF) + clip(values, -INF, bound))
    return values


print(f'Day 11, part 2: {sum(b - a + 1 for a, b in preimage(program, 2026))}')
