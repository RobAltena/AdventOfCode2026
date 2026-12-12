from pathlib import Path

current_dir = Path(__file__).resolve().parent
file_path = current_dir.parent / "Inputs" / "Day9.txt"

with open(file_path, "r", encoding="utf-8") as file:
    lines = file.read().split()

# shape -> connections (up, right, down, left)
SHAPES = {'|': (1, 0, 1, 0), '-': (0, 1, 0, 1), 'F': (0, 1, 1, 0),
          '7': (0, 0, 1, 1), 'L': (1, 1, 0, 0), 'J': (1, 0, 0, 1)}
COST = {'|': 2, '-': 3, 'F': 5, '7': 7, 'L': 11, 'J': 13}
DIRS = [(-1, 0), (0, 1), (1, 0), (0, -1)]


def domains(lines):
    """The shapes each open tile may still have: one for a known trace, all six for a damaged one."""
    return {(r, c): set(SHAPES) if ch == '.' else {ch}
            for r, line in enumerate(lines) for c, ch in enumerate(line) if ch != '#'}


def prune(dom):
    """Keep only shapes whose connection on every side the neighbour can match (edges and
    obstructions never connect), until nothing changes. Works in place; False on a contradiction."""
    changed = True
    while changed:
        changed = False
        for (r, c), shapes in dom.items():
            for d, (dr, dc) in enumerate(DIRS):
                nb = dom.get((r + dr, c + dc))
                ok = {SHAPES[s][(d + 2) % 4] for s in nb} if nb else {0}
                keep = {s for s in shapes if SHAPES[s][d] in ok}
                if keep != shapes:
                    if not keep:
                        return False
                    shapes &= keep
                    changed = True
    return True


def print_time(dom):
    """Total print time of the tiles whose shape is known."""
    return sum(COST[next(iter(s))] * (1 + r + 1000 * c) for (r, c), s in dom.items() if len(s) == 1)


dom = domains(lines)
prune(dom)
print(f'Day 9, part 1: {print_time(dom)}')


# --- Part Two ---

def propagate(dom):
    """Prune, plus the loop rule: all traces form one loop, so a connection may not close a
    chain on itself before it covers the whole board. Works in place; False on a contradiction."""
    total = len(dom)
    while True:
        if not prune(dom):
            return False
        # union-find over the connections every remaining shape agrees on (right and down: each edge once)
        parent = {p: p for p in dom}
        size = {p: 1 for p in dom}

        def find(p):
            while parent[p] != p:
                parent[p] = parent[parent[p]]
                p = parent[p]
            return p

        for (r, c), shapes in dom.items():
            for d in (1, 2):
                if all(SHAPES[s][d] for s in shapes):
                    a, b = find((r, c)), find((r + DIRS[d][0], c + DIRS[d][1]))
                    if a == b:
                        return size[a] == total  # a closed loop must be the whole board
                    parent[a] = b
                    size[b] += size[a]
        # an undecided connection inside one chain would close a short loop: rule it out
        changed = False
        for (r, c), shapes in dom.items():
            for d in (1, 2):
                q = (r + DIRS[d][0], c + DIRS[d][1])
                if q in dom and 0 < sum(SHAPES[s][d] for s in shapes) < len(shapes) \
                        and find((r, c)) == find(q) and size[find(q)] < total:
                    shapes -= {s for s in shapes if SHAPES[s][d]}
                    if not shapes:
                        return False
                    changed = True
        if not changed:
            return True


def solve(dom):
    """Propagate, then try the shapes of the most constrained tile if that stalls."""
    if not propagate(dom):
        return None
    open_ = [p for p, s in dom.items() if len(s) > 1]
    if not open_:
        return dom
    p = min(open_, key=lambda q: len(dom[q]))
    for s in sorted(dom[p]):
        trial = {q: set(v) for q, v in dom.items()}
        trial[p] = {s}
        if (res := solve(trial)) is not None:
            return res
    return None


print(f'Day 9, part 2: {print_time(solve(domains(lines)))}')
