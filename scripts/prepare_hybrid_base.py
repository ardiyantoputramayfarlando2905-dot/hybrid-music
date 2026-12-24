#!/usr/bin/env python3
"""Apply Hybrid Music identity and its isolated BitChord DSD decoder port."""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil


def replace_once(path: Path, old: str, new: str, label: str) -> None:
    if not path.is_file():
        raise SystemExit(f"Required file missing for {label}: {path}")
    text = path.read_text(encoding="utf-8")
    if new in text:
        return
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"Patch refused for {label}: expected exactly one anchor, found {count} in {path}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("metrolist_dir", type=Path)
    parser.add_argument("--source-root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    root = args.metrolist_dir.resolve()
    source_root = args.source_root.resolve()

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

    module_source = source_root / "dsdDecoder"
    if not (module_source / "build.gradle.kts").is_file():
        raise SystemExit(f"Hybrid Music DSD module is missing: {module_source}")
    shutil.copytree(module_source, root / "dsdDecoder", dirs_exist_ok=True)

    about_section_source = source_root / "integration/HybridMusicDeveloperSection.kt"
    if not about_section_source.is_file():
        raise SystemExit(f"Hybrid Music About section is missing: {about_section_source}")
    about_section_destination = (
        root / "shared/src/commonMain/kotlin/com/metrolist/shared/ui/screens/HybridMusicDeveloperSection.kt"
    )
    about_section_destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(about_section_source, about_section_destination)

    about_screen = root / "shared/src/commonMain/kotlin/com/metrolist/shared/ui/screens/AboutScreen.kt"
    replace_once(
        about_screen,
        "            CommunitySection(\\n"
        "                text = text,\\n"
        "                onOpenLink = openCommunityLink,\\n"
        "            )\\n",
        "            CommunitySection(\\n"
        "                text = text,\\n"
        "                onOpenLink = openCommunityLink,\\n"
        "            )\\n"
        "            HybridMusicDeveloperSection { url ->\\n"
        "                runCatching { uriHandler.openUri(url) }\\n"
        "            }\\n",
        "Hybrid Music developer links in About screen",
    )

    replace_once(
        root / "settings.gradle.kts",
        'include(":opusDecoder")\n',
        'include(":opusDecoder")\ninclude(":dsdDecoder")\n',
        "DSD Gradle module registration",
    )
    replace_once(
        root / "androidApp/build.gradle.kts",
        'implementation(project(":opusDecoder"))\n',
        'implementation(project(":opusDecoder"))\n    implementation(project(":dsdDecoder"))\n',
        "DSD application dependency",
    )

    extractor_factory = root / "androidApp/src/main/kotlin/com/metrolist/android/playback/CachedAudioExtractorsFactory.kt"
    replace_once(
        extractor_factory,
        "import com.metrolist.shared.youtube.playback.PlaybackResource\n",
        "import com.metrolist.shared.youtube.playback.PlaybackResource\n"
        "import com.metrolist.android.playback.dsd.DsdExtractorsFactory\n",
        "DSD extractor import",
    )
    replace_once(
        extractor_factory,
        "if (profileId == CACHED_AUDIO_PROFILE_ID) CachedAudioExtractorsFactory() else DefaultExtractorsFactory()",
        "if (profileId == CACHED_AUDIO_PROFILE_ID) CachedAudioExtractorsFactory() else DsdExtractorsFactory(DefaultExtractorsFactory())",
        "DSD extractor registration",
    )

    print("Hybrid Music identity and BitChord DSD/DST decoder module applied.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
