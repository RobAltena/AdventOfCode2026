from collections import defaultdict, deque
from pathlib import Path

current_dir = Path(__file__).resolve().parent
file_path = current_dir.parent / "Inputs" / "Day6.txt"

graph = defaultdict(set)
with open(file_path, "r", encoding="utf-8") as file:
    for line in file.read().split():
        a, rest = line.split('-')
        for b in rest.split(','):
            graph[a].add(b)
            graph[b].add(a)

# Corners are the only lights with two wires.
corners = [n for n in graph if len(graph[n]) == 2]


def bfs(start):
    dist = {start: 0}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        for nxt in graph[node]:
            if nxt not in dist:
                dist[nxt] = dist[node] + 1
                queue.append(nxt)
    return dist


def middle():
    """The only light equally far from all four corners."""
    dists = [bfs(c) for c in corners]
    return next(n for n in graph if len({d[n] for d in dists}) == 1)


print(f'Day 6, part 1: {middle()}')


# --- Part Two ---

def layout():
    """Corner A at (0,0), adjacent corner B at (side-1,0); each light's spot follows from its distances to A and B."""
    da = bfs(corners[0])
    side = max(da.values()) // 2 + 1
    db = bfs(next(c for c in corners if da[c] == side - 1))
    return {n: ((da[n] - db[n] + side - 1) // 2, (da[n] + db[n] - side + 1) // 2) for n in graph}


ORIENTATIONS = [lambda x, y: (x, y), lambda x, y: (-y, x), lambda x, y: (-x, -y), lambda x, y: (y, -x),
                lambda x, y: (y, x), lambda x, y: (-x, y), lambda x, y: (-y, -x), lambda x, y: (x, -y)]


def position(anchors, target):
    """Turn or flip the grid, shift it so the first anchor sits on its mark, and keep the one that fits them all."""
    pos = layout()
    first, (fx, fy) = next(iter(anchors.items()))
    matches = []
    for turn in ORIENTATIONS:
        x0, y0 = turn(*pos[first])
        dx, dy = fx - x0, fy - y0
        place = {n: (x + dx, y + dy) for n, (x, y) in ((n, turn(*p)) for n, p in pos.items())}
        if all(place[n] == p for n, p in anchors.items()):
            matches.append(place[target])
    assert len(matches) == 1, matches
    return matches[0]


x, y = position({'1': (47, 30), '2': (29, 59), '3': (56, 35)}, '2026')
print(f'Day 6, part 2: {x},{y}')
