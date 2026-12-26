#!/usr/bin/env python3
"""Upgrade the pinned BitChord source to a supported Gradle/AGP/Kotlin toolchain."""
from __future__ import annotations

import re
import sys
from pathlib import Path

GRADLE_VERSION = "9.8.1"
GRADLE_SHA256 = "dce76f55f8e251a3a1f130eb120f30b3d271de2b76c9b0729d316b5a1b6dc01f"
AGP_VERSION = "9.4.1"
KOTLIN_VERSION = "2.5.0"
COMPOSE_VERSION = "1.12.1"


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one exact anchor, found {count}")
    return text.replace(old, new, 1)


def replace_block(text: str, pattern: str, replacement: str, label: str) -> str:
    updated, count = re.subn(pattern, lambda _: replacement, text, count=1, flags=re.MULTILINE | re.DOTALL)
    if count != 1:
        raise SystemExit(f"{label}: expected one block, found {count}")
    return updated


def patch_kmp_library(root: Path, relative: str, namespace: str, old_android_block: str) -> None:
    path = root / relative
    if not path.is_file():
        raise SystemExit(f"Required KMP module is missing: {relative}")
    source = path.read_text(encoding="utf-8")
    source = replace_once(
        source,
        'id("com.android.library")',
        'id("com.android.kotlin.multiplatform.library")',
        f"{relative}: Android-KMP plugin",
    )
    old_target = """    androidTarget {
        compilerOptions {
            jvmTarget.set(JvmTarget.JVM_17)
        }
    }
"""
    new_target = f"""    androidLibrary {{
        namespace = "{namespace}"
        compileSdk = 37
        minSdk = 26
        compilerOptions {{
            jvmTarget.set(JvmTarget.JVM_17)
        }}
        androidResources {{
            enable = true
        }}
    }}
"""
    source = replace_once(source, old_target, new_target, f"{relative}: KMP Android target")
    source = replace_once(source, old_android_block, "", f"{relative}: remove legacy Android extension")
    path.write_text(source.rstrip() + "\n", encoding="utf-8")


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: upgrade_bitchord_toolchain.py <BitChord checkout>")
    root = Path(sys.argv[1]).resolve()
    if not (root / "settings.gradle.kts").is_file():
        raise SystemExit(f"{root} is not a BitChord Gradle checkout")

    root_build = root / "build.gradle.kts"
    source = root_build.read_text(encoding="utf-8")

    # Remove the legacy standalone R8 override. AGP 9.4.1 supplies its
    # own modern D8/R8; Kotlin 2.5.0 is aligned through the versioned KMP,
    # JVM, Compose Compiler and serialization plugins below.
    source = replace_block(
        source,
        r"^buildscript \{\n.*?^\}\n",
        "",
        "legacy standalone R8 override",
    )

    new_plugins = """plugins {
    id("com.android.application") version "9.4.1" apply false
    id("com.android.kotlin.multiplatform.library") version "9.4.1" apply false
    id("org.jetbrains.kotlin.multiplatform") version "2.5.0" apply false
    id("org.jetbrains.kotlin.jvm") version "2.5.0" apply false
    id("org.jetbrains.kotlin.plugin.compose") version "2.5.0" apply false
    id("org.jetbrains.kotlin.plugin.serialization") version "2.5.0" apply false
    id("org.jetbrains.compose") version "1.12.1" apply false
}
"""
    source = replace_block(
        source,
        r"^plugins \{\n.*?^\}\n",
        new_plugins,
        "root plugin version block",
    )
    root_build.write_text(source, encoding="utf-8")

    # AGP 9 enables built-in Kotlin. The Android app modules must no longer
    # apply the legacy org.jetbrains.kotlin.android plugin.
    for relative in ("app/build.gradle.kts", "tv/build.gradle.kts", "wearos/build.gradle.kts"):
        path = root / relative
        if not path.is_file():
            raise SystemExit(f"Required Android app module is missing: {relative}")
        source = path.read_text(encoding="utf-8")
        source = replace_once(
            source,
            '    id("org.jetbrains.kotlin.android")\n',
            "",
            f"{relative}: remove legacy Kotlin Android plugin",
        )
        path.write_text(source, encoding="utf-8")

    shared_android_block = """android {
    namespace = "com.music.bitchord.shared"
    compileSdk = 36
    // Without a minSdk the library's manifest has no <uses-sdk>, which the
    // manifest merger reads as targetSdk < 4 and answers by granting every app
    // that depends on it READ_PHONE_STATE — a permission nothing here uses.
    defaultConfig {
        minSdk = 26
    }
}
"""
    sharedui_android_block = """android {
    namespace = "com.music.bitchord.sharedui"
    compileSdk = 36
    defaultConfig {
        minSdk = 26
    }
}
"""
    patch_kmp_library(
        root,
        "shared/build.gradle.kts",
        "com.music.bitchord.shared",
        shared_android_block,
    )
    patch_kmp_library(
        root,
        "sharedUi/build.gradle.kts",
        "com.music.bitchord.sharedui",
        sharedui_android_block,
    )

    # AGP 9 built-in Kotlin only consumes custom Kotlin roots registered in
    # AndroidSourceSet.kotlin. java.srcDir(...) no longer adds Kotlin files.
    app_gradle = root / "app/build.gradle.kts"
    source = app_gradle.read_text(encoding="utf-8")
    source = replace_once(
        source,
        'getByName("main") { java.srcDir("../wearos/protocol") }',
        'getByName("main") { kotlin.directories += "../wearos/protocol" }',
        "app shared phone-watch Kotlin protocol source root",
    )
    app_gradle.write_text(source, encoding="utf-8")

    tv_gradle = root / "tv/build.gradle.kts"
    source = tv_gradle.read_text(encoding="utf-8")
    source = replace_once(
        source,
        'java.srcDir("../app/src/main/java")',
        'java.srcDir("../app/src/main/java"); kotlin.directories += "../app/src/main/java"',
        "TV shared phone Kotlin source root",
    )
    source = replace_once(
        source,
        'java.srcDir("../app/src/debug/java")',
        'java.srcDir("../app/src/debug/java"); kotlin.directories += "../app/src/debug/java"',
        "TV shared debug Kotlin source root",
    )
    tv_gradle.write_text(source, encoding="utf-8")

    wear_gradle = root / "wearos/build.gradle.kts"
    source = wear_gradle.read_text(encoding="utf-8")
    source = replace_once(
        source,
        'getByName("main") { java.srcDir("protocol") }',
        'getByName("main") { kotlin.directories += "protocol" }',
        "Wear OS shared phone-watch Kotlin protocol source root",
    )
    wear_gradle.write_text(source, encoding="utf-8")

    # Keep the Android Compose anchor and Linux desktop graph aligned with the
    # stable CMP release containing the Kotlin 2.5 compatibility fix. Windows
    # deliberately stays on 1.10.3 because of its pinned Haze/Skiko runtime.
    sharedui = root / "sharedUi/build.gradle.kts"
    source = sharedui.read_text(encoding="utf-8")
    source = replace_once(source, 'val cmp = "1.10.3"', 'val cmp = "1.12.1"', "Compose Multiplatform Android version")
    source = replace_once(source, 'else "1.12.0"', 'else "1.12.1"', "Compose Multiplatform Linux desktop version")
    sharedui.write_text(source, encoding="utf-8")

    # Use a checksum-pinned Gradle distribution. The CI workflow runs the
    # wrapper task twice to refresh both the distribution and wrapper JAR.
    wrapper = root / "gradle/wrapper/gradle-wrapper.properties"
    if not wrapper.is_file():
        raise SystemExit("Gradle wrapper properties are missing")
    wrapper.write_text(
        "# Hybrid Music toolchain pin; verify the distribution with SHA-256.\n"
        "distributionBase=GRADLE_USER_HOME\n"
        "distributionPath=wrapper/dists\n"
        f"distributionSha256Sum={GRADLE_SHA256}\n"
        f"distributionUrl=https\\://services.gradle.org/distributions/gradle-{GRADLE_VERSION}-bin.zip\n"
        "networkTimeout=10000\n"
        "retries=3\n"
        "retryBackOffMs=1000\n"
        "validateDistributionUrl=true\n"
        "zipStoreBase=GRADLE_USER_HOME\n"
        "zipStorePath=wrapper/dists\n",
        encoding="utf-8",
    )

    # The old unsupported-compileSdk suppression was only necessary for AGP 8.2.x.
    gradle_properties = root / "gradle.properties"
    if gradle_properties.is_file():
        source = gradle_properties.read_text(encoding="utf-8")
        source, count = re.subn(
            r"(?m)^# AGP is pinned to 8\.2\.1.*\n"
            r"^# SDK 36/37\..*\n"
            r"^android\.suppressUnsupportedCompileSdk=36,37\n?",
            "",
            source,
            count=1,
        )
        if count != 1:
            raise SystemExit("Could not find the stale AGP 8.2 compileSdk suppression")
        gradle_properties.write_text(source, encoding="utf-8")

    # The TV module compiles the phone's shared Java and Kotlin sources.
    # Keep Java roots registered: FFmpeg's renderer/library are vendored Java
    # classes, while PlaybackService and the remaining shared app are Kotlin.
    for relative in (
        "app/src/main/java/androidx/media3/decoder/ffmpeg/FfmpegAudioRenderer.java",
        "app/src/main/java/androidx/media3/decoder/ffmpeg/FfmpegLibrary.java",
    ):
        if not (root / relative).is_file():
            raise SystemExit(f"Required vendored FFmpeg Java source is missing: {relative}")

    # Fail closed if an upstream refresh changes the expected plugin topology.
    final_root = root_build.read_text(encoding="utf-8")
    app_source = (root / "app/build.gradle.kts").read_text(encoding="utf-8")
    tv_source = (root / "tv/build.gradle.kts").read_text(encoding="utf-8")
    wear_source = (root / "wearos/build.gradle.kts").read_text(encoding="utf-8")
    shared_source = (root / "shared/build.gradle.kts").read_text(encoding="utf-8")
    shared_ui_source = (root / "sharedUi/build.gradle.kts").read_text(encoding="utf-8")

    required_by_file = (
        (
            "root build.gradle.kts",
            final_root,
            (
                'id("com.android.application") version "9.4.1" apply false',
                'id("com.android.kotlin.multiplatform.library") version "9.4.1" apply false',
                'id("org.jetbrains.kotlin.multiplatform") version "2.5.0" apply false',
                'id("org.jetbrains.kotlin.jvm") version "2.5.0" apply false',
                'id("org.jetbrains.kotlin.plugin.compose") version "2.5.0" apply false',
                'id("org.jetbrains.kotlin.plugin.serialization") version "2.5.0" apply false',
                'id("org.jetbrains.compose") version "1.12.1" apply false',
            ),
        ),
        (
            "app/build.gradle.kts",
            app_source,
            ('kotlin.directories += "../wearos/protocol"',),
        ),
        (
            "tv/build.gradle.kts",
            tv_source,
            (
                'java.srcDir("../app/src/main/java"); kotlin.directories += "../app/src/main/java"',
                'java.srcDir("../app/src/debug/java"); kotlin.directories += "../app/src/debug/java"',
            ),
        ),
        (
            "wearos/build.gradle.kts",
            wear_source,
            ('kotlin.directories += "protocol"',),
        ),
        (
            "shared/build.gradle.kts",
            shared_source,
            (
                'id("com.android.kotlin.multiplatform.library")',
                "androidLibrary {",
                'namespace = "com.music.bitchord.shared"',
                "compileSdk = 37",
                "minSdk = 26",
            ),
        ),
        (
            "sharedUi/build.gradle.kts",
            shared_ui_source,
            (
                'id("com.android.kotlin.multiplatform.library")',
                "androidLibrary {",
                'namespace = "com.music.bitchord.sharedui"',
                "compileSdk = 37",
                'val cmp = "1.12.1"',
                'else "1.12.1"',
            ),
        ),
    )
    for label, content, required_tokens in required_by_file:
        for token in required_tokens:
            if token not in content:
                raise SystemExit(
                    f"Toolchain verification failed in {label}; missing {token}"
                )

    android_module_sources = {
        "app/build.gradle.kts": app_source,
        "tv/build.gradle.kts": tv_source,
        "wearos/build.gradle.kts": wear_source,
    }
    for label, content in android_module_sources.items():
        if 'id("org.jetbrains.kotlin.android")' in content:
            raise SystemExit(
                f"Legacy org.jetbrains.kotlin.android plugin remains in {label}"
            )

    all_build_scripts = "\\n".join(
        (final_root, app_source, tv_source, wear_source, shared_source, shared_ui_source)
    )
    if "com.android.tools:r8:8.13.23" in all_build_scripts:
        raise SystemExit("A stale standalone R8 override remains in the Gradle build scripts")
    wrapper_text = wrapper.read_text(encoding="utf-8")
    if f"gradle-{GRADLE_VERSION}-bin.zip" not in wrapper_text or GRADLE_SHA256 not in wrapper_text:
        raise SystemExit("Gradle wrapper version/checksum verification failed")

    print(f"PASS: Gradle Wrapper {GRADLE_VERSION} with pinned SHA-256.")
    print(f"PASS: Android Gradle Plugin {AGP_VERSION}; Kotlin Gradle Plugin {KOTLIN_VERSION}.")
    print(f"PASS: Compose Multiplatform {COMPOSE_VERSION}.")
    print("PASS: AGP built-in Kotlin enabled; app modules no longer apply kotlin-android.")
    print("PASS: shared and sharedUi use the Android-KMP library plugin and its kotlin.androidLibrary DSL.")
    print("PASS: legacy AGP 8.x R8 override and compileSdk warning suppression removed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
