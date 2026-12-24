#!/usr/bin/env python3
"""Validate Hybrid Music's pinned source map and single-app integration guardrails."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"FAIL: {message}")


def has_gpl3(path: Path) -> bool:
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8", errors="replace")
    return "GNU GENERAL PUBLIC LICENSE" in text and "Version 3" in text


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--metrolist-dir", type=Path)
    parser.add_argument("--bitchord-dir", type=Path)
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()

    root = args.repo_root.resolve()
    manifest_path = root / "integration" / "feature-map.json"
    require(manifest_path.is_file(), "integration/feature-map.json is missing")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    app = manifest["application"]
    require(app["name"] == "Hybrid Music", "application name must be Hybrid Music")
    require(app["application_id"] == "com.zeein.hybridmusic", "unexpected application ID")
    require(app["architecture"] == "single-android-app", "the architecture must remain one Android app")
    require(app["release_ready"] is False, "release_ready must remain false until integration gates are satisfied")

    features = manifest["features"]
    feature_ids = [feature["id"] for feature in features]
    require(len(feature_ids) == len(set(feature_ids)), "duplicate feature IDs found")

    allowed_statuses = {
        "retained",
        "duplicate-excluded",
        "candidate-not-integrated",
        "scope-review",
        "integrated",
    }
    for feature in features:
        require(feature["status"] in allowed_statuses, f"unknown status for {feature['id']}")
        if feature["status"] == "integrated":
            require(feature.get("implementation"), f"{feature['id']} is marked integrated without an implementation path")
            require((root / feature["implementation"]).exists(), f"implementation missing for {feature['id']}")

    require(has_gpl3(root / "LICENSE"), "repository LICENSE is not GNU GPL version 3")
    require((root / "dsdDecoder/build.gradle.kts").is_file(), "DSD decoder module Gradle file is missing")\n    require((root / "dsdDecoder/src/main/cpp/CMakeLists.txt").is_file(), "DSD native CMake file is missing")\n    require((root / "dsdDecoder/src/main/java/com/metrolist/android/playback/dsd/DsdExtractor.kt").is_file(), "DSD extractor implementation is missing")\n    require((root / "THIRD-PARTY-NOTICES.md").is_file(), "third-party notices are missing")\n    require((root / ".gitignore").is_file(), ".gitignore is missing")
    gitignore = (root / ".gitignore").read_text(encoding="utf-8")
    for required in (".gradle/", "build/", "local.properties", "*.jks"):
        require(required in gitignore, f"Android .gitignore entry missing: {required}")

    if args.metrolist_dir:
        m = args.metrolist_dir.resolve()
        for rel in (
            "androidApp/build.gradle.kts",
            "shared/src/commonMain/composeResources/values/strings.xml",
            "shared/src/commonMain/kotlin/com/metrolist/shared/playback/Crossfade.kt",
            "LICENSE",
        ):
            require((m / rel).is_file(), f"Metrolist source path missing: {rel}")
        require(has_gpl3(m / "LICENSE"), "Metrolist upstream license is not GPL-3.0")

    if args.bitchord_dir:
        b = args.bitchord_dir.resolve()
        for rel in (
            "app/build.gradle.kts",
            "app/src/main/java/com/music/bitchord/playback/PlaybackService.kt",
            "app/src/main/java/com/music/bitchord/playback/CrossfadeController.kt",
            "app/src/main/java/com/music/bitchord/playback/smart/TrackAnalyzer.kt",
            "app/src/main/cpp/bitperfect/usb_stream.h",
            "LICENSE",
        ):
            require((b / rel).is_file(), f"BitChord source path missing: {rel}")
        require(has_gpl3(b / "LICENSE"), "BitChord upstream license is not GPL-3.0")

    print(f"PASS: {len(features)} feature decisions; one-app guardrails and GPL-3.0 source map are valid.")
    if args.metrolist_dir and args.bitchord_dir:
        print("PASS: pinned Metrolist and BitChord source trees contain the expected integration targets.")
    print("NOTE: candidate BitChord features remain unintegrated; this audit does not authorize a final release.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
