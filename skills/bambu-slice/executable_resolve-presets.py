#!/usr/bin/env python3
"""Write complete Bambu Studio presets for its command line.

The command line does not resolve the `inherits` and `include` keys of a preset.
Without this step it uses default values for the missing settings, which include
the start and end G-code of the printer.
"""

import argparse
import json
import os
import sys
from pathlib import Path

if sys.platform == "darwin":
    SYSTEM = Path("/Applications/BambuStudio.app/Contents/Resources/profiles")
    CONFIG = Path.home() / "Library/Application Support/BambuStudio"
else:
    SYSTEM = Path("C:/Program Files/Bambu Studio/resources/profiles")
    CONFIG = Path(os.environ.get("APPDATA", "")) / "BambuStudio"


# The slicer uses a Cool Plate for any other name.
BEDS = ("Cool Plate", "Engineering Plate", "High Temp Plate", "Supertack Plate", "Textured PEI Plate")


def system_paths(kind):
    index = json.loads((SYSTEM / "BBL.json").read_text(encoding="utf-8"))
    return {entry["name"]: SYSTEM / "BBL" / entry["sub_path"] for entry in index[f"{kind}_list"]}


def resolve(kind, name, system):
    path = system.get(name) or next(CONFIG.glob(f"user/*/{kind}/**/{name}.json"), None)
    if path is None:
        sys.exit(f"no {kind} preset has the name {name!r}")
    preset = json.loads(path.read_text(encoding="utf-8"))
    parent = preset.pop("inherits", "")
    resolved = {}
    for base in [parent, *preset.pop("include", [])]:
        if base:
            resolved |= resolve(kind, base, system)
    resolved |= preset
    if name not in system and parent in system:
        # The slicer finds the printer of a user preset from its system parent.
        resolved["inherits"] = parent
    return resolved


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True, help="folder for the complete presets")
    parser.add_argument("--bed", required=True, choices=BEDS, help="build plate")
    for kind in ("machine", "process", "filament"):
        parser.add_argument(kind, help=f"name of the {kind} preset")
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    for kind in ("machine", "process", "filament"):
        preset = resolve(kind, getattr(args, kind), system_paths(kind))
        if kind == "process":
            preset["curr_bed_type"] = args.bed
        (args.out / f"{kind}.json").write_text(json.dumps(preset, indent=1), encoding="utf-8")


main()
