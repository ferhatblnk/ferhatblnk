"""Puts the 3D contribution calendar inside the same card frame as the other profile images.

github-profile-3d-contrib draws its own canvas without a border. This wraps every SVG in a directory in place: the
calendar is scaled into an 840px wide card with the profile's rounded border, and its background is set to the card
background so the two read as one surface. Standard library only.
"""

import argparse
import glob
import re

WIDTH = 840
PAD = 16

THEMES = {
    "dark": {"bg": "#0D1117", "border": "#30363D"},
    "light": {"bg": "#FFFFFF", "border": "#D0D7DE"},
}

ROOT = re.compile(r'<svg xmlns="http://www.w3.org/2000/svg" width="(\d+)" height="(\d+)" viewBox="([^"]+)">')
BACKGROUND = re.compile(r"(\.(?:fill|stroke)-bg \{ (?:fill|stroke): )([^;]+)(; \})")


def frame(source: str) -> str:
    match = ROOT.search(source)
    if not match:
        raise ValueError("not a github-profile-3d-contrib SVG")
    width, height, view_box = int(match.group(1)), int(match.group(2)), match.group(3)
    light = re.search(r"\.fill-bg \{ fill: #(?:fff|ffffff); \}", source, re.IGNORECASE) is not None
    theme = THEMES["light" if light else "dark"]
    inner_width = WIDTH - 2 * PAD
    inner_height = round(inner_width * height / width, 1)
    total_height = round(inner_height + 2 * PAD)
    body = BACKGROUND.sub(lambda m: m.group(1) + theme["bg"] + m.group(3), source[match.end():])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{total_height}" '
        f'viewBox="0 0 {WIDTH} {total_height}">\n'
        f'<rect x="1" y="1" width="{WIDTH - 2}" height="{total_height - 2}" rx="14" fill="{theme["bg"]}" '
        f'stroke="{theme["border"]}" stroke-width="1.5"/>\n'
        f'<svg x="{PAD}" y="{PAD}" width="{inner_width}" height="{inner_height}" viewBox="{view_box}">'
        f"{body}\n</svg>\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", default="dist/3d")
    args = parser.parse_args()
    for path in glob.glob(f"{args.dir}/*.svg"):
        with open(path) as file:
            source = file.read()
        with open(path, "w") as file:
            file.write(frame(source))


if __name__ == "__main__":
    main()
