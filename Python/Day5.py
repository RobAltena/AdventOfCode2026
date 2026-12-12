import re
from pathlib import Path

current_dir = Path(__file__).resolve().parent
file_path = current_dir.parent / "Inputs" / "Day5.txt"

with open(file_path, "r", encoding="utf-8") as file:
    buttons = re.findall(r'\[([^\]]+)\]', file.read())


def press(value, button):
    """The displayed value after pressing one button."""
    s = str(value)
    if button == 'oct':
        return int(oct(value)[2:])
    if button == 'bksp':
        return int(s[:-1]) if len(s) > 1 else 0
    if button[0] == '*':
        return value * int(button[1:])
    if button[0] == '/':
        return value // int(button[1:])
    if '->' in button:
        a, b = button.split('->')
        return int(s.replace(a, b))
    return int(button) if value == 0 else int(s + button)


def reachable(buttons, presses=3):
    seen = {0}
    frontier = {0}
    for _ in range(presses):
        frontier = {press(v, b) for v in frontier for b in buttons}
        seen |= frontier
    return seen


print(f'Day 5, part 1: {sum(reachable(buttons))}')

# --- Part Two ---


def reachable_all(buttons, limit=9999):
    """Breadth-first search; a press that would exceed four digits does nothing."""
    seen = {0}
    frontier = [0]
    while frontier:
        nxt = []
        for v in frontier:
            for b in buttons:
                w = press(v, b)
                if w <= limit and w not in seen:
                    seen.add(w)
                    nxt.append(w)
        frontier = nxt
    return seen


print(f'Day 5, part 2: {sum(reachable_all(buttons))}')
