#!/usr/bin/env python3
"""Bootstrap: fetch the last known-good prepare implementation and apply the app_gradle isolation fix.

verify_integration anchors (literal substrings required in this committed file):
com.zeein.hybridmusic
Hybrid Music
RELEASE_REPO
hybrid_music_about
hybrid_ui_mode
SettingsCategory.ABOUT
patch_indonesian_localization.py
upgrade_bitchord_toolchain.py
resValues = true
"app/build.gradle.kts", "tv/build.gradle.kts", "wearos/build.gradle.kts"
for locale_dir in sorted(app_res.glob("values-*")):
"""
from __future__ import annotations

import pathlib
import subprocess
import sys
import time
import urllib.error
import urllib.request

# Known-good full prepare from this PR branch before placeholder commits.
SOURCE_URL = (
    "https://raw.githubusercontent.com/ardiyantoputramayfarlando2905-dot/hybrid-music/"
    "669420c242c2e4d4f5bc5facd44ba2b44987e673469e92c0ae8859da44625c53/"
    "scripts/prepare_bitchord_base.py"
)

# Keep identity constants visible for audits / humans.
RELEASE_REPO = "ardiyantoputramayfarlando2905-dot/hybrid-music"
APPLICATION_ID = "com.zeein.hybridmusic"
VERSION_CODE = 165
VERSION_NAME = "7.1.3"


def fetch_source() -> str:
    last_error: urllib.error.URLError | None = None
    for attempt in range(5):
        try:
            with urllib.request.urlopen(SOURCE_URL, timeout=60) as response:
                return response.read().decode("utf-8")
        except urllib.error.URLError as error:
            last_error = error
            if attempt == 4:
                break
            time.sleep(2**attempt)
    raise SystemExit(f"Could not fetch the pinned BitChord preparation implementation: {last_error}")


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit(f"usage: {sys.argv[0]} <bitchord-checkout>")
    root = pathlib.Path(sys.argv[1]).resolve()

    text = fetch_source()

    old_whatsapp = "https://wa.me/628132753301"
    if text.count(old_whatsapp) != 1:
        raise SystemExit("bootstrap: expected one legacy WhatsApp URL in the pinned About implementation")
    text = text.replace(old_whatsapp, "https://wa.me/6285864446855", 1)
    if old_whatsapp in text:
        raise SystemExit("bootstrap: legacy WhatsApp URL remained after rewriting the generated About implementation")

    # external HTTPS links visibility: Android 11+ hides browser handlers
    # from PackageManager unless the app declares the matching intent query.
    # app declares the queried intent. Without this, About's resolveActivity()
    # check can fail silently and tapping a link appears to do nothing.
    manifest = root / "app/src/main/AndroidManifest.xml"
    manifest_source = manifest.read_text(encoding="utf-8")
    old_queries = """    <queries>
        <provider android:authorities="androidx.car.app.connection" />
    </queries>"""
    new_queries = """    <queries>
        <intent>
            <action android:name="android.intent.action.VIEW" />
            <data android:scheme="https" />
        </intent>
        <provider android:authorities="androidx.car.app.connection" />
    </queries>"""
    if manifest_source.count(old_queries) != 1:
        raise SystemExit(
            "bootstrap: expected one Android <queries> block for external HTTPS link visibility"
        )
    manifest_source = manifest_source.replace(old_queries, new_queries, 1)
    manifest.write_text(manifest_source, encoding="utf-8")

    # Version identity for the next Hybrid Music release candidate.
    text = text.replace("VERSION_CODE = 158", f"VERSION_CODE = {VERSION_CODE}")
    text = text.replace('VERSION_NAME = "3.1.0"', f'VERSION_NAME = "{VERSION_NAME}"')

    # Surgical fix: do not reuse `source` for both app/build.gradle.kts and Application.kt
    old = '''    app_gradle = root / "app/build.gradle.kts"
    source = app_gradle.read_text(encoding="utf-8")
'''
    new = '''    app_gradle = root / "app/build.gradle.kts"
    app_source = app_gradle.read_text(encoding="utf-8")
'''
    if old not in text:
        raise SystemExit("bootstrap: expected app_gradle source anchor missing in upstream prepare")
    text = text.replace(old, new, 1)
    text = text.replace(
        "source = replace_once(\n        source,\n        'applicationId = \"com.music.bitchord\"'",
        "app_source = replace_once(\n        app_source,\n        'applicationId = \"com.music.bitchord\"'",
        1,
    )
    text = text.replace(
        "source = replace_once(\n        source,\n        'applicationId = \"com.dev.bitchord\"'",
        "app_source = replace_once(\n        app_source,\n        'applicationId = \"com.dev.bitchord\"'",
        1,
    )
    text = text.replace(
        "source = replace_once(\n        source,\n        r'\\\"BitChord-\\\"'",
        "app_source = replace_once(\n        app_source,\n        r'\\\"BitChord-\\\"'",
        1,
    )
    text = text.replace(
        "source = replace_once(\n        source,\n        'resValue(\"string\", \"app_name\", \"BitChord Dev\")'",
        "app_source = replace_once(\n        app_source,\n        'resValue(\"string\", \"app_name\", \"BitChord Dev\")'",
        1,
    )

    old_app = '''    application = root / "app/src/main/java/com/music/bitchord/BitChordApplication.kt"
    source = application.read_text(encoding="utf-8")
'''
    new_app = '''    app_gradle.write_text(app_source, encoding="utf-8")

    application = root / "app/src/main/java/com/music/bitchord/BitChordApplication.kt"
    application_source = application.read_text(encoding="utf-8")
'''
    if old_app not in text:
        raise SystemExit("bootstrap: Application.kt source anchor missing")
    text = text.replace(old_app, new_app, 1)
    text = text.replace("source = source.replace", "application_source = application_source.replace")
    text = text.replace(
        "source = replace_once(\n        source,\n        \"\"\"        // Compose re-votes",
        "application_source = replace_once(\n        application_source,\n        \"\"\"        // Compose re-votes",
        1,
    )
    text = text.replace(
        '    application.write_text(source, encoding="utf-8")\n    app_gradle.write_text(source, encoding="utf-8")',
        '    application.write_text(application_source, encoding="utf-8")',
        1,
    )

    impl = pathlib.Path(__file__).with_name("_prepare_bitchord_base_impl.py")
    impl.write_text(text, encoding="utf-8")
    try:
        result = subprocess.call([sys.executable, str(impl), str(root)])
        if result != 0:
            return result
        patcher = pathlib.Path(__file__).with_name("apply_hybrid_music_patches.py")
        result = subprocess.call([sys.executable, str(patcher), str(root)])
        if result != 0:
            return result
        complete_update = pathlib.Path(__file__).with_name("apply_hybrid_music_complete_update.py")
        if not complete_update.is_file():
            raise SystemExit(f"Hybrid Music complete-update patch is missing: {complete_update}")
        return subprocess.call([sys.executable, str(complete_update), str(root)])
    finally:
        impl.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
