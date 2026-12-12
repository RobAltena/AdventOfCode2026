import heapq
import re
from collections import deque
from pathlib import Path

current_dir = Path(__file__).resolve().parent
file_path = current_dir.parent / "Inputs" / "Day12.txt"

with open(file_path, "r", encoding="utf-8") as file:
    text = file.read()

SIDES = ((-1, 0, 2), (0, 1, 3), (1, 0, 0), (0, -1, 1))  # U R D L: step and facing side


def parse(text):
    rooms = {}
    for name, body in re.findall(r'Room "(.)":\s*\n(.*?)(?=Room "|\Z)', text, re.S):
        lines = body.split()
        n = len(lines[0])
        rooms[name] = (lines[:n], lines[n:2 * n])
    return rooms


rooms = parse(text)


def room_block(m):
    """A mundane room as a block: its doorways (side, offset) and the steps between them."""
    n = len(m)
    sides = [[(0, i) for i in range(n)], [(i, n - 1) for i in range(n)],
             [(n - 1, i) for i in range(n)], [(i, 0) for i in range(n)]]
    doors = [(s, i, cell) for s in range(4) for i, cell in enumerate(sides[s]) if m[cell[0]][cell[1]] == '.']
    dist = {}
    for a, (_, _, start) in enumerate(doors):
        seen = {start: 0}
        q = deque([start])
        while q:
            r, c = q.popleft()
            for dr, dc, _ in SIDES:
                nxt = (r + dr, c + dc)
                if 0 <= nxt[0] < n and 0 <= nxt[1] < n and m[nxt[0]][nxt[1]] == '.' and nxt not in seen:
                    seen[nxt] = seen[(r, c)] + 1
                    q.append(nxt)
        for b, (_, _, cell) in enumerate(doors):
            if b != a and cell in seen:
                dist[(a, b)] = seen[cell]
    return prune([(s, i) for s, i, _ in doors], dist)


def prune(ports, dist):
    """Keep only ports that lead to another port; a lone port is a dead end."""
    keep = sorted({a for a, _ in dist})
    new = {old: k for k, old in enumerate(keep)}
    return [ports[a] for a in keep], {(new[a], new[b]): d for (a, b), d in dist.items()}


def combine(layout, blocks, size):
    """Join an n x n layout of sub-blocks (each size cells wide) into one block."""
    n = len(layout)
    node, adj, outer = {}, {}, []
    for r in range(n):
        for c in range(n):
            ports, dist = blocks[layout[r][c]]
            for (a, b), d in dist.items():
                adj.setdefault((r, c, a), []).append(((r, c, b), d))
            for a, (s, i) in enumerate(ports):
                node[(r, c, s, i)] = (r, c, a)
                if (s == 0 and r == 0) or (s == 2 and r == n - 1):
                    outer.append(((s, c * size + i), (r, c, a)))
                if (s == 1 and c == n - 1) or (s == 3 and c == 0):
                    outer.append(((s, r * size + i), (r, c, a)))
    for (r, c, s, i), u in node.items():
        dr, dc, facing = SIDES[s]
        v = node.get((r + dr, c + dc, facing, i))
        if v is not None:
            adj.setdefault(u, []).append((v, 1))
    index = {u: k for k, (_, u) in enumerate(outer)}
    dist = {}
    for a, (_, start) in enumerate(outer):
        best = {start: 0}
        pq = [(0, start)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > best[u]:
                continue
            if u != start and u in index:
                dist[(a, index[u])] = d
            for v, w in adj.get(u, ()):
                if d + w < best.get(v, float('inf')):
                    best[v] = d + w
                    heapq.heappush(pq, (d + w, v))
    return prune([p for p, _ in outer], dist)


def fewest_steps(rooms, expansions, start='T'):
    n = len(rooms[start][1])
    blocks = {name: room_block(m) for name, (_, m) in rooms.items()}
    size = n
    for _ in range(expansions + 1):
        blocks = {name: combine(rec, blocks, size) for name, (rec, _) in rooms.items()}
        size *= n
    ports, dist = blocks[start]
    return min(d for (a, b), d in dist.items() if ports[a][0] == 3 and ports[b][0] == 1)


print(f'Day 12, part 1: {fewest_steps(rooms, 8)}')
