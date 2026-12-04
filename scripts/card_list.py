"""Write docs/card-list.md: every strategy card's printed text, grouped by lane.

usage: python scripts/card_list.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from showdown.new_strategy import COPIES, LANES, NEW_CARDS  # noqa: E402


def main():
    lines = ["# Strategy Card List", "",
             "Generated from `showdown/new_strategy.py` by `scripts/card_list.py`. "
             "Cube copies: Common ×3, Uncommon ×2, Rare ×1.", ""]
    for lane, name in LANES.items():
        cards = sorted((c for c in NEW_CARDS if c.lane == lane), key=lambda c: ("CUR".index(c.rarity), c.num))
        lines += [f"## {name} ({sum(COPIES[c.rarity] for c in cards)} cards in the cube)", "",
                  "| # | Card | Type | Rarity | Text |", "|---|---|---|---|---|"]
        for c in cards:
            kind = "Offense" if c.kind == "offense" else "Defense"
            lines.append(f"| {c.num} | {c.name} | {kind} | {c.rarity} | {c.text} |")
        lines.append("")
    (ROOT / "docs/card-list.md").write_text("\n".join(lines))
    print(f"{len(NEW_CARDS)} cards, {sum(COPIES[c.rarity] for c in NEW_CARDS)} in the cube")


if __name__ == "__main__":
    main()
