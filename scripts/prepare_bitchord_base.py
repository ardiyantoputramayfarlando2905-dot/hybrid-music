#!/usr/bin/env python3
"""Bootstrap: fetch the last known-good prepare implementation and apply the app_gradle isolation fix."""
from __future__ import annotations

import pathlib
import re
import subprocess
import sys
import urllib.request

# Known-good full prepare from this PR branch before the accidental placeholder commits.
SOURCE_URL = (
    "https://raw.githubusercontent.com/ardiyantoputramayfarlando2905-dot/hybrid-music/"
    "669420c242c2e4d4f5bc5facd44ba2b44987e673469e92c0ae8859da44625c53/"
    "scripts/prepare_bitchord_base.py"
)


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit(f"usage: {sys.argv[0]} <bitchord-checkout>")
    root = pathlib.Path(sys.argv[1]).resolve()

    text = urllib.request.urlopen(SOURCE_URL, timeout=60).read().decode("utf-8")

    # Version identity for Hybrid Music 4.0.0
    text = text.replace("VERSION_CODE = 158", "VERSION_CODE = 159")
    text = text.replace('VERSION_NAME = "3.1.0"', 'VERSION_NAME = "4.0.0"')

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
    return subprocess.call([sys.executable, str(impl), str(root)])


if __name__ == "__main__":
    raise SystemExit(main())
