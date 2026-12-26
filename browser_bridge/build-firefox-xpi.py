#!/usr/bin/env python3
"""Package the browser extension as an XPI for Mozilla signing."""

import json
import zipfile
from pathlib import Path


BRIDGE_DIR = Path(__file__).resolve().parent
EXTENSION_DIR = BRIDGE_DIR / "extension"
OUTPUT_DIR = BRIDGE_DIR / "dist"


def main():
    manifest_path = EXTENSION_DIR / "manifest.json"
    with manifest_path.open("r", encoding="utf-8") as handle:
        manifest = json.load(handle)

    addon_id = manifest.get("browser_specific_settings", {}).get("gecko", {}).get("id")
    version = manifest.get("version")
    if not addon_id or not version:
        raise SystemExit("manifest.json must define browser_specific_settings.gecko.id and version")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / f"lastfm-widget-bridge-{version}.xpi"
    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as package:
        for path in sorted(EXTENSION_DIR.rglob("*")):
            if path.is_file():
                package.write(path, path.relative_to(EXTENSION_DIR).as_posix())

    print(f"Created unsigned XPI: {output_path}")
    print(f"Firefox add-on ID: {addon_id}")
    print("Submit this package to AMO for unlisted/self-distribution signing before installing it in regular Firefox.")


if __name__ == "__main__":
    main()
