#!/usr/bin/python3
"""Generate the Rodin variant from the pinned Stevia terminal, preserving actions."""
import json
from pathlib import Path
import sys


def build(layout):
    for level_name, letter, direct in (("", "ç", "/"), ("shift", "Ç", "|")):
        level = next(level for level in layout["levels"] if level["level"] == level_name)
        home_row, bottom = level["rows"][1], level["rows"][3]
        if home_row[-1][0].lower() != "l" or len(home_row) != 9 or bottom[1] != [" "]:
            raise ValueError("upstream terminal geometry changed")
        home_row.append([letter])
        bottom.insert(1, [direct])
    layout["locale"] = "pt-BR"
    layout["name"] = "Terminal (Brasil)"
    return layout


if __name__ == "__main__":
    src, dest = map(Path, sys.argv[1:])
    dest.write_text(json.dumps(build(json.loads(src.read_text())), ensure_ascii=False) + "\n")
