#!/usr/bin/env python3
"""Print rpi-imager.json, built from Releases/<version>/*.imager.json and the release file."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MENU_ICON = "https://repo.pcplayer.org/images/pCP_sm.png"


def version_key(version):
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:-(.+))?", version)
    if not match:
        sys.exit(f"Invalid version: {version!r}")
    *numbers, suffix = match.groups()
    # A final release is newer than its pre-releases, and rc10 is newer than rc2.
    parts = tuple(
        (1, int(p), "") if p.isdigit() else (0, 0, p)
        # Letters compare alphabetically, ignoring case: b1 is older than rc1.
        for p in re.findall(r"\d+|[a-z]+", (suffix or "").lower())
    )
    return tuple(map(int, numbers)), suffix is None, parts


def is_64bit(image):
    return any(device.endswith("-64bit") for device in image["devices"])


def load_images(folder):
    images = []
    for path in sorted(folder.glob("*.imager.json")):
        try:
            images.append(json.loads(path.read_text(encoding="utf-8-sig")))
        except json.JSONDecodeError as error:
            sys.exit(f"{path.relative_to(ROOT)}: {error}")
    return sorted(images, key=is_64bit)


def main():
    current = (ROOT / "release").read_text(encoding="utf-8-sig").strip()
    current_key = version_key(current)
    folders = sorted(
        (p for p in (ROOT / "Releases").iterdir() if p.is_dir()),
        key=lambda p: version_key(p.name),
        reverse=True,
    )

    top, previous, testing = [], [], []
    for folder in folders:
        key = version_key(folder.name)
        numbers, final, _ = key
        # Hide pre-releases of any version that has already been released.
        if not final and (numbers, True) <= current_key[:2]:
            continue
        target = top if key == current_key else previous if key < current_key else testing
        target.extend(load_images(folder))

    if not top:
        sys.exit(f"No images found for current release {current} in Releases/{current}/")

    for name, description, items in (
        ("piCorePlayer Previous Release", "piCorePlayer Release Archive", previous),
        ("piCorePlayer Test Images", "piCorePlayer Development/Test Releases", testing),
    ):
        if items:
            top.append({"name": name, "description": description,
                        "icon": MENU_ICON, "subitems": items})

    print(json.dumps({"os_list": top}, indent=2))


if __name__ == "__main__":
    main()
