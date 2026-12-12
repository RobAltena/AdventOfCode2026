import math
from pathlib import Path
from collections import Counter

current_dir = Path(__file__).resolve().parent
file_path = current_dir.parent / "Inputs" / "Day1.txt"

with open(file_path, "r", encoding="utf-8") as file:
    my_list = [int(x) for x in file.read().split()]

counts = Counter(my_list)
top_3_product = math.prod(item_id for item_id, _ in counts.most_common(3))

print(f'Day 1, part 1: {top_3_product}')

bottom_3_product = math.prod(item_id for item_id, _ in counts.most_common()[-3:])
print(f'Day 1, part 2: {bottom_3_product}')