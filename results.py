#!/usr/bin/env python3
"""results.py: print the table of README.md from the outputs in evidence/, one column for each sandbox."""
import sys
from pathlib import Path

SIGN = {"closed": "✅", "OPEN": "❌", "unknown": "?"}


def main() -> int:
    outputs = {f.stem: dict(line.split()[:2] for line in f.read_text().splitlines() if len(line.split()) > 1 and line[0] not in "#e")
               for f in sorted((Path(__file__).parent / "evidence").glob("probe-*.txt"))}
    names = [n.removeprefix("probe-") for n in outputs]
    print("| Surface |", " | ".join(names), "|")
    print("|---" * (len(names) + 1) + "|")
    for surface in next(iter(outputs.values())):
        print(f"| `{surface}` |", " | ".join(SIGN[o[surface]] for o in outputs.values()), "|")
    print("| **open** |", " | ".join(str(sum(v == "OPEN" for v in o.values())) for o in outputs.values()), "|")
    return 0


if __name__ == "__main__":
    sys.exit(main())
