#!/usr/bin/env python3
"""Apply Hybrid Music identity to a clean, pinned Metrolist checkout."""

from __future__ import annotations

import argparse
from pathlib import Path


def replace_once(path: Path, old: str, new: str, label: str) -> None:
    if not path.is_file():
        raise SystemExit(f"Required file missing for {label}: {path}")
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"Patch refused for {label}: expected exactly one anchor, found {count} in {path}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("metrolist_dir", type=Path)
    args = parser.parse_args()
    root = args.metrolist_dir.resolve()

    replace_once(
        root / "androidApp/build.gradle.kts",
        'applicationId = "com.metrolist.music"',
        'applicationId = "com.zeein.hybridmusic"',
        "Android application ID",
    )
    strings = root / "shared/src/commonMain/composeResources/values/strings.xml"
    replace_once(
        strings,
        '<string name="app_name" translatable="false">Metrolist</string>',
        '<string name="app_name" translatable="false">Hybrid Music</string>',
        "app display name",
    )
    replace_once(
        strings,
        '<string name="app_name_debug" translatable="false">Metrolist Debug</string>',
        '<string name="app_name_debug" translatable="false">Hybrid Music Debug</string>',
        "debug display name",
    )
    print("Hybrid Music package identity and display name applied to the single FOSS app target.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
