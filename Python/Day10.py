from collections import deque
from itertools import combinations, product
from math import prod
from pathlib import Path

current_dir = Path(__file__).resolve().parent
file_path = current_dir.parent / "Inputs" / "Day10.txt"

with open(file_path, "r", encoding="utf-8") as file:
    text = file.read()

STEPS = [(-1, 0), (1, 0), (0, -1), (0, 1)]
INF = float('inf')


def parse(text):
    """One (open tiles, robots, shelters) per blank-line-separated region."""
    regions = []
    for block in text.strip().split('\n\n'):
        tiles = {(r, c): ch for r, line in enumerate(block.splitlines()) for c, ch in enumerate(line) if ch != '#'}
        regions.append((set(tiles), tuple(sorted(p for p, ch in tiles.items() if ch == '@')),
                        [p for p, ch in tiles.items() if ch == 'S']))
    return regions


def distances(open_, start):
    """BFS distance from start to every reachable open tile, ignoring robots."""
    dist, queue = {start: 0}, deque([start])
    while queue:
        r, c = queue.popleft()
        for dr, dc in STEPS:
            n = (r + dr, c + dc)
            if n in open_ and n not in dist:
                dist[n] = dist[(r, c)] + 1
                queue.append(n)
    return dist


def fewest_instructions(open_, robots, shelters):
    """Cheapest assignment of robots to distinct shelters by shortest-path distance (call it F).

    No schedule beats F: each robot's own route to its final shelter is at least a shortest path.
    F is reachable, one move at a time lowering F by exactly 1. Take a cheapest assignment.
    Swapping the shelters of robots u and w, where w stands on u's shortest path to g, never
    costs more: w is d(u,w) closer to g, and u reaches w's shelter via w in at most d(u,w) more.
    So first hand every occupied shelter to the robot standing on it; then some robot u is not
    home and its shelter g is empty. Give g to the last robot w on u's shortest path to g: the
    tile ahead of w is free, and stepping there lowers F by 1 (a move never lowers it by more)."""
    to_shelter = [distances(open_, s) for s in shelters]
    best = {0: 0}  # shelters used (bitmask) -> cheapest cost for the robots placed so far
    for p in robots:
        nxt = {}
        for used, cost in best.items():
            for j, dist in enumerate(to_shelter):
                if not used >> j & 1 and p in dist and cost + dist[p] < nxt.get(used | 1 << j, INF):
                    nxt[used | 1 << j] = cost + dist[p]
        best = nxt
    return min(best.values())


regions = parse(text)
print(f'Day 10, part 1: {prod(fewest_instructions(*region) for region in regions)}')


# --- Part Two ---

def solo_distances(group, areas, move, goal):
    """Fewest broadcasts from every position of these robots alone to their shelters:
    a BFS backwards from the goal over the group's own positions."""
    back = {}
    for state in product(*(areas[i] for i in group)):
        for d in range(4):
            back.setdefault(tuple(move[i][p][d] for i, p in zip(group, state)), []).append(state)
    sub_goal = tuple(goal[i] for i in group)
    dist, queue = {sub_goal: 0}, deque([sub_goal])
    while queue:
        s = queue.popleft()
        for t in back.get(s, ()):
            if t not in dist:
                dist[t] = dist[s] + 1
                queue.append(t)
    return dist


def fewest_broadcasts(open_, robots, shelters):
    """A* over the tuple of robot positions, every instruction moving all robots that can. Each robot
    is alone in its walled-off area with one shelter, so robots never meet. The heuristic is the largest
    exact answer for any pair of robots alone."""
    areas = [distances(open_, p) for p in robots]
    goal = []
    for area in areas:
        own = [s for s in shelters if s in area]
        assert len(own) == 1 and sum(p in area for p in robots) == 1, 'expected one robot and shelter per area'
        goal.append(own[0])
    goal = tuple(goal)
    move = [{(r, c): tuple((r + dr, c + dc) if (r + dr, c + dc) in area else (r, c) for dr, dc in STEPS)
             for r, c in area} for area in areas]
    tables = [(group, solo_distances(group, areas, move, goal))
              for group in combinations(range(len(robots)), min(2, len(robots)))]

    def h(state):
        return max(dist.get(tuple(state[i] for i in group), INF) for group, dist in tables)

    start = tuple(robots)
    f = h(start)
    best, buckets = {start: 0}, {f: [start]}  # A* with unit steps: a bucket queue by f = g + h
    while f < INF:
        if not buckets.get(f):
            buckets.pop(f, None)
            f = min(buckets, default=INF)
            continue
        state = buckets[f].pop()
        cost = best[state]
        if state == goal:
            return cost
        if cost + h(state) < f:
            continue  # stale entry: reached more cheaply since
        for d in range(4):
            nxt = tuple(move[i][p][d] for i, p in enumerate(state))
            if cost + 1 < best.get(nxt, INF) and (hn := h(nxt)) < INF:
                best[nxt] = cost + 1
                buckets.setdefault(cost + 1 + hn, []).append(nxt)
    return None


print(f'Day 10, part 2: {prod(fewest_broadcasts(*region) for region in regions)}')
