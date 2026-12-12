from collections import Counter
from pathlib import Path

current_dir = Path(__file__).resolve().parent
file_path = current_dir.parent / "Inputs" / "Day2.txt"

with open(file_path, "r", encoding="utf-8") as file:
   program = file.read().strip()

waypoints = "roygbv"
distance = 0

# The road repeats every len(waypoints), so only the robot's colour index matters.
position = 0
for instruction in program:
    target = waypoints.index(instruction)
    # Distance 1..6 to the next matching waypoint; the same colour means a full lap.
    distance += (target - position - 1) % len(waypoints) + 1
    position = target

print(f'Day 2, part 1: {distance}')


# --- Part Two ---

def greedy_distance(program):
    """Always pick the remaining colour that moves the robot furthest from where it stands."""
    remaining = Counter(program)
    n = len(waypoints)
    position, total = 0, 0
    for _ in range(len(program)):
        # Distance n is the same colour, n-1 is the colour just before it, and so on.
        for step in range(n, 0, -1):
            target = (position + step) % n
            if remaining[waypoints[target]]:
                remaining[waypoints[target]] -= 1
                total += step
                position = target
                break
    return total

print(f'Day 2, part 2: {greedy_distance(program)}')
