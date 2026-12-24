#!/usr/bin/env python3
"""Validate Hybrid Music's pinned sources and single-app integration guardrails."""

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
    require(app["release_ready"] is False, "release_ready must remain false until all integration gates pass")

    features = manifest["features"]
    feature_ids = [feature["id"] for feature in features]
    require(len(feature_ids) == len(set(feature_ids)), "duplicate feature IDs found")

    allowed_statuses = {
        "retained",
        "duplicate-excluded",
        "candidate-not-integrated",
        "scope-review",
        "ported-pending-validation",
        "integrated",
        "partial",
    }
    for feature in features:
        require(feature["status"] in allowed_statuses, f"unknown status for {feature['id']}")
        if feature["status"] in {"integrated", "ported-pending-validation"}:
            implementation = feature.get("implementation")
            require(implementation, f"{feature['id']} is ported without an implementation path")
            require((root / implementation).is_file(), f"implementation missing for {feature['id']}")

    require(has_gpl3(root / "LICENSE"), "repository LICENSE is not GNU GPL version 3")
    require((root / "dsdDecoder" / "build.gradle.kts").is_file(), "DSD decoder module Gradle file is missing")
    require((root / "dsdDecoder" / "src/main/cpp/CMakeLists.txt").is_file(), "DSD native CMake file is missing")
    require(
        (root / "dsdDecoder" / "src/main/java/com/metrolist/android/playback/dsd/DsdExtractor.kt").is_file(),
        "DSD extractor implementation is missing",
    )
    require((root / "THIRD-PARTY-NOTICES.md").is_file(), "third-party notices are missing")
    require(
        (root / "integration/HybridMusicDeveloperSection.kt").is_file(),
        "Hybrid Music About screen section source is missing",
    )
    prepare_script = (root / "scripts/prepare_hybrid_base.py").read_text(encoding="utf-8")
    require(
        "HybridMusicDeveloperSection" in prepare_script,
        "About screen integration patch is missing from the preparation script",
    )
    require("HybridUiStyle" in prepare_script, "Hybrid Music UI style integration patch is missing")
    require("hybrid_music_ui_style_bitchord" in prepare_script, "BitChord UI style setting labels are missing")
    require("BitChordShapes" in prepare_script, "BitChord-inspired shape integration is missing")
    require("remove_region_once" in prepare_script, "About contributor roster cleanup patch is missing")
    require("effectiveMiniPlayerType" in prepare_script, "BitChord mini-player layout switch is missing")
    require("glassBorder" in prepare_script, "glass-inspired navigation surface is missing")
    require("hybridUiTypography" in prepare_script, "BitChord typography integration is missing")
    developer_section = (root / "integration/HybridMusicDeveloperSection.kt").read_text(encoding="utf-8")
    require("Aplikasi ini dikembangkan" in developer_section, "Hybrid Music About wording is not corrected")
    require("Bot ini" not in developer_section, "The old bot wording remains in About")
    require(manifest["sources"]["bitchord"]["repository"] == "TeamBitChord/BitChord", "BitChord source must use the canonical repository")
    require((root / ".gitignore").is_file(), ".gitignore is missing")
    gitignore = (root / ".gitignore").read_text(encoding="utf-8")
    for required in (".gradle/", "build/", "local.properties", "*.jks"):
        require(required in gitignore, f"Android .gitignore entry missing: {required}")

    if args.metrolist_dir:
        metrolist = args.metrolist_dir.resolve()
        for relative_path in (
            "androidApp/build.gradle.kts",
            "shared/src/commonMain/composeResources/values/strings.xml",
            "shared/src/commonMain/kotlin/com/metrolist/shared/playback/Crossfade.kt",
            "shared/src/commonMain/kotlin/com/metrolist/shared/ui/mobile/MobileApp.kt",
            "shared/src/commonMain/kotlin/com/metrolist/shared/ui/components/MiniPlayer.kt",
            "shared/src/commonMain/kotlin/com/metrolist/shared/ui/navigation/FloatingNavigationBar.kt",
            "shared/src/commonMain/kotlin/com/metrolist/shared/ui/theme/CommonTheme.kt",
            "shared/src/commonMain/kotlin/com/metrolist/shared/ui/screens/AboutScreen.kt",
            "LICENSE",
        ):
            require((metrolist / relative_path).is_file(), f"Metrolist source path missing: {relative_path}")
        require(has_gpl3(metrolist / "LICENSE"), "Metrolist upstream license is not GPL-3.0")
        mobile_app = (metrolist / "shared/src/commonMain/kotlin/com/metrolist/shared/ui/mobile/MobileApp.kt").read_text(encoding="utf-8")
        require("val useFloatingNavBar = Settings.shared.floatingNavBar" in mobile_app, "Metrolist floating navigation patch anchor changed")
        require("MiniPlayerType.MODERN" in mobile_app and "MiniPlayerType.EXPRESSIVE" in mobile_app, "Metrolist mini-player patch anchors changed")
        nav_source = (metrolist / "shared/src/commonMain/kotlin/com/metrolist/shared/ui/navigation/FloatingNavigationBar.kt").read_text(encoding="utf-8")
        require("color = MaterialTheme.colorScheme.surfaceContainer" in nav_source and "modifier = itemModifier(item.key)," in nav_source, "Metrolist floating navigation patch anchors changed")
        about_source = (metrolist / "shared/src/commonMain/kotlin/com/metrolist/shared/ui/screens/AboutScreen.kt").read_text(encoding="utf-8")
        require("contributors = listOf(AboutContributors.lead)" in about_source and "text = text.licenseDescription," in about_source, "Metrolist About roster/license anchors changed")

    if args.bitchord_dir:
        bitchord = args.bitchord_dir.resolve()
        for relative_path in (
            "app/build.gradle.kts",
            "app/src/main/java/com/music/bitchord/playback/PlaybackService.kt",
            "app/src/main/java/com/music/bitchord/playback/CrossfadeController.kt",
            "app/src/main/java/com/music/bitchord/playback/smart/TrackAnalyzer.kt",
            "app/src/main/cpp/bitperfect/usb_stream.h",
            "app/src/main/java/com/music/bitchord/playback/dsd/DsdExtractor.kt",
            "app/src/main/java/com/music/bitchord/ui/components/LiquidGlass.kt",
            "app/src/main/java/com/music/bitchord/ui/components/GlassNavBar.kt",
            "app/src/main/java/com/music/bitchord/ui/components/FrostedTopBar.kt",
            "app/src/main/java/com/music/bitchord/playback/QualityUpgrade.kt",
            "app/src/main/java/com/music/bitchord/playback/StreamChoice.kt",
            "app/src/main/java/com/music/bitchord/playback/AudioOutputPolicy.kt",
            "app/src/main/java/com/music/bitchord/playback/loopmix/LoopMixRenderer.kt",
            "app/src/main/java/com/music/bitchord/playback/KaraokeProcessor.kt",
            "app/src/main/java/com/music/bitchord/playback/audio/bitperfect/usb/UsbDirectTransport.kt",
            "app/src/main/cpp/dsd/dsd_decimator.cpp",
            "app/src/main/cpp/dsd/dst/NOTICE.md",
            "LICENSE",
        ):
            require((bitchord / relative_path).is_file(), f"BitChord source path missing: {relative_path}")
        require(has_gpl3(bitchord / "LICENSE"), "BitChord upstream license is not GPL-3.0")

    integrated_count = sum(feature["status"] == "integrated" for feature in features)
    ported_pending_count = sum(feature["status"] == "ported-pending-validation" for feature in features)
    pending_count = sum(feature["status"] in {"candidate-not-integrated", "scope-review"} for feature in features)
    print(
        f"PASS: {len(features)} feature decisions; {integrated_count} validated integration(s); "
        f"{ported_pending_count} ported feature(s) await validation; "
        f"{pending_count} feature(s) remain under review."
    )
    print("PASS: single-app guardrails, source pins, and GPL-3.0 project license are valid.")
    if args.metrolist_dir and args.bitchord_dir:
        print("PASS: pinned Metrolist and BitChord source trees contain the required integration targets.")
    print("NOTE: release_ready remains false until the remaining feature integration and release tests pass.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
