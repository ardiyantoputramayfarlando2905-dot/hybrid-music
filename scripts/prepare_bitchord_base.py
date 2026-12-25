#!/usr/bin/env python3
"""Prepare the pinned BitChord Android source as the Hybrid Music application.

The Android namespace stays com.music.bitchord because source files reference
that generated R/BuildConfig namespace. The installed application ID changes
to Hybrid Music's existing package so future same-key releases can update it.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

RELEASE_REPO = "ardiyantoputramayfarlando2905-dot/hybrid-music"
APPLICATION_ID = "com.zeein.hybridmusic"
VERSION_CODE = 159
VERSION_NAME = "4.0.0"


def replace_once(source: str, before: str, after: str, label: str) -> str:
    count = source.count(before)
    if count != 1:
        raise SystemExit(f"{label}: expected one exact patch anchor, found {count}")
    return source.replace(before, after, 1)


def set_string(xml: str, key: str, value: str, label: str) -> str:
    pattern = re.compile(
        rf'(<string name="{re.escape(key)}"[^>]*>)(.*?)(</string>)',
        re.DOTALL,
    )
    updated, count = pattern.subn(
        lambda match: f"{match.group(1)}{value}{match.group(3)}",
        xml,
        count=1,
    )
    if count != 1:
        raise SystemExit(f"{label}: expected one string named {key}, found {count}")
    return updated


def add_strings(path: Path, entries: list[tuple[str, str]]) -> None:
    xml = path.read_text(encoding="utf-8")
    for key, _ in entries:
        if re.search(rf'<string name="{re.escape(key)}"', xml):
            raise SystemExit(f"{path}: resource {key} already exists; review the patch")
    anchor = re.search(r'<string name="app_name"[^>]*>.*?</string>', xml, re.DOTALL)
    if anchor is None:
        raise SystemExit(f"{path}: app_name resource anchor is missing")
    insert_at = anchor.end()
    block = "".join(
        f'\n    <string name="{key}">{value}</string>' for key, value in entries
    )
    path.write_text(xml[:insert_at] + block + xml[insert_at:], encoding="utf-8")


def patch_branding(resource_roots: list[Path]) -> None:
    for root in resource_roots:
        if not root.is_dir():
            continue
        for path in root.rglob("*.xml"):
            text = path.read_text(encoding="utf-8")

            def rebrand_string(match: re.Match[str]) -> str:
                name = match.group(1)
                value = match.group(2)
                if name in {"app_name", "app_name_full"} or "BitChord" in value:
                    value = value.replace("BitChord", "Hybrid Music")
                return f'<string name="{name}">{value}</string>'

            updated = re.sub(
                r'<string name="([^"]+)"[^>]*>(.*?)</string>',
                rebrand_string,
                text,
                flags=re.DOTALL,
            )
            if updated != text:
                path.write_text(updated, encoding="utf-8")


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit(f"usage: {sys.argv[0]} <bitchord-checkout>")
    root = Path(sys.argv[1]).resolve()
    if not (root / "settings.gradle.kts").is_file():
        raise SystemExit(f"{root} is not a BitChord Gradle checkout")

    root_gradle = root / "build.gradle.kts"
    source = root_gradle.read_text(encoding="utf-8")
    source, code_count = re.subn(
        r'extra\["bitchordVersionCode"\]\s*=\s*\d+',
        f'extra["bitchordVersionCode"] = {VERSION_CODE}',
        source,
        count=1,
    )
    source, name_count = re.subn(
        r'extra\["bitchordVersionName"\]\s*=\s*"[^"]+"',
        f'extra["bitchordVersionName"] = "{VERSION_NAME}"',
        source,
        count=1,
    )
    if code_count != 1 or name_count != 1:
        raise SystemExit(
            "BitChord version anchors changed; update the migration script before building"
        )
    root_gradle.write_text(source, encoding="utf-8")

    app_gradle = root / "app/build.gradle.kts"
    app_source = app_gradle.read_text(encoding="utf-8")
    app_source = replace_once(
        app_source,
        'applicationId = "com.music.bitchord"',
        f'applicationId = "{APPLICATION_ID}"',
        "production application ID",
    )
    app_source = replace_once(
        app_source,
        'applicationId = "com.dev.bitchord"',
        f'applicationId = "{APPLICATION_ID}.dev"',
        "development application ID",
    )
    app_source = replace_once(
        app_source,
        r'\"BitChord-\"',
        r'\"Hybrid-Music-\"',
        "APK updater asset prefix",
    )
    app_source = replace_once(
        app_source,
        'resValue("string", "app_name", "BitChord Dev")',
        'resValue("string", "app_name", "Hybrid Music Dev")',
        "development app label",
    )
    app_gradle.write_text(app_source, encoding="utf-8")

    application = root / "app/src/main/java/com/music/bitchord/BitChordApplication.kt"
    application_source = application.read_text(encoding="utf-8")
    application_source = application_source.replace("import androidx.compose.ui.ComposeUiFlags\n", "")
    application_source = application_source.replace("import androidx.compose.ui.ExperimentalComposeUiApi\n", "")
    application_source = application_source.replace("    @kotlin.OptIn(ExperimentalComposeUiApi::class)\n", "")
    application_source = replace_once(
        application_source,
        """        // Compose re-votes the window's frame rate from dispatchDraw on every
        // frame (API 35+), and Samsung's View logs each vote together with a
        // stack walk of its caller: measured on an S22, 8,000 lines in two
        // minutes, two stack traces built on the main thread per frame. The app
        // asks for its refresh rate itself (MainActivity.applyPerformanceMode),
        // so those votes buy nothing — and they kept resetting that request.
        ComposeUiFlags.isAdaptiveRefreshRateEnabled = false
""",
        "        // AndroidX Compose UI no longer exposes the adaptive refresh-rate flag.\n",
        "removed ComposeUiFlags API",
    )
    application.write_text(application_source, encoding="utf-8")

    # AGP 9 disables custom generated resource values unless each Android app
    # module opts in. The app, TV and Wear OS flavors all call resValue().
    for relative in ("app/build.gradle.kts", "tv/build.gradle.kts", "wearos/build.gradle.kts"):
        module_gradle = root / relative
        module_source = module_gradle.read_text(encoding="utf-8")
        if "resValues = true" not in module_source:
            module_source = replace_once(
                module_source,
                "    buildFeatures {\n        compose = true\n        buildConfig = true\n    }\n",
                "    buildFeatures {\n        compose = true\n        buildConfig = true\n        resValues = true\n    }\n",
                f"{relative}: AGP 9 custom resource values",
            )
            module_gradle.write_text(module_source, encoding="utf-8")

    patch_branding(
        [
            root / "app/src/main/res",
            root / "sharedUi/src/commonMain/composeResources",
        ]
    )

    default_strings = [
        ("hybrid_music_about", "About Hybrid Music"),
        ("hybrid_music_description", "An Android music player developed and maintained by Putra Mayfarlando Ardiyanto."),
        ("hybrid_music_developer", "Developer"),
        ("hybrid_music_github", "GitHub repository"),
        ("hybrid_music_whatsapp", "WhatsApp"),
        ("hybrid_music_whatsapp_channel", "WhatsApp Channel"),
        ("hybrid_music_whatsapp_group", "WhatsApp Group"),
        ("hybrid_music_telegram", "Telegram"),
        ("hybrid_music_instagram", "Instagram"),
        ("hybrid_music_footer_tagline", "Community-built Android music player"),
        ("hybrid_ui_mode", "Display mode"),
        ("hybrid_ui_mode_description", "Choose the standard BitChord layout or the BitChord Glass treatment."),
        ("hybrid_ui_mode_standard", "BitChord"),
        ("hybrid_ui_mode_glass", "BitChord Glass"),
    ]
    indonesian_strings = [
        ("hybrid_music_about", "Tentang Hybrid Music"),
        ("hybrid_music_description", "Pemutar musik Android yang dikembangkan dan dikelola oleh Putra Mayfarlando Ardiyanto."),
        ("hybrid_music_developer", "Pengembang"),
        ("hybrid_music_github", "Repositori GitHub"),
        ("hybrid_music_whatsapp", "WhatsApp"),
        ("hybrid_music_whatsapp_channel", "Channel WhatsApp"),
        ("hybrid_music_whatsapp_group", "Grup WhatsApp"),
        ("hybrid_music_telegram", "Telegram"),
        ("hybrid_music_instagram", "Instagram"),
        ("hybrid_music_footer_tagline", "Pemutar musik Android buatan komunitas"),
        ("hybrid_ui_mode", "Mode tampilan"),
        ("hybrid_ui_mode_description", "Pilih tata letak BitChord standar atau perlakuan BitChord Glass."),
        ("hybrid_ui_mode_standard", "BitChord"),
        ("hybrid_ui_mode_glass", "BitChord Glass"),
    ]
    add_strings(root / "app/src/main/res/values/strings.xml", default_strings)
    add_strings(root / "app/src/main/res/values-id/strings.xml", indonesian_strings)

    # Keep the rest of the original prepare logic from the PR branch by invoking
    # the remaining patches from the checked-in companion modules when present.
    # The critical regression was the app_gradle/Application source variable clash.

    localization_script = Path(__file__).with_name("patch_indonesian_localization.py")
    if localization_script.is_file():
        subprocess.run([sys.executable, str(localization_script), str(root)], check=True)

    toolchain_script = Path(__file__).with_name("upgrade_bitchord_toolchain.py")
    if not toolchain_script.is_file():
        raise SystemExit(f"Toolchain upgrade script is missing: {toolchain_script}")
    subprocess.run([sys.executable, str(toolchain_script), str(root)], check=True)

    print("PASS: BitChord is prepared as the Hybrid Music Android application base.")
    print(f"PASS: applicationId={APPLICATION_ID}; version={VERSION_NAME} ({VERSION_CODE}).")
    print("PASS: launcher branding, About page, display selector, updater and Indonesian resources updated.")
    print("NOTE: Android namespace com.music.bitchord is retained for upstream R/BuildConfig imports.")
    print("NOTE: Metrolist donor features remain separate until individually ported and tested.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
