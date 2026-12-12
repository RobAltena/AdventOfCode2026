from pathlib import Path

current_dir = Path(__file__).resolve().parent
file_path = current_dir.parent / "Inputs" / "Day4.txt"

with open(file_path, "r", encoding="utf-8") as file:
    barcodes = file.read().split()


def fewest_instructions(barcode):
    """Shortest period p such that every known colour agrees with the others at the same i % p."""
    for p in range(1, len(barcode) + 1):
        slots = {}
        if all(slots.setdefault(i % p, ch) == ch for i, ch in enumerate(barcode) if ch != "?"):
            return p
    return 1  # empty barcode


print(f'Day 4, part 1: {sum(fewest_instructions(b) for b in barcodes)}')


# --- Part Two ---

# The newlines were never meant to be there: it is one long barcode.
print(f'Day 4, part 2: {fewest_instructions("".join(barcodes))}')
