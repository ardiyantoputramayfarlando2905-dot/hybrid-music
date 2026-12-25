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
VERSION_CODE = 158
VERSION_NAME = "3.1.0"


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
    block = "\n".join(
        f'    <string name="{key}">{value}</string>' for key, value in entries
    )
    xml = xml[:anchor.end()] + "\n" + block + xml[anchor.end():]
    path.write_text(xml, encoding="utf-8")


def patch_branding(resource_roots: list[Path]) -> None:
    # Rewrite user-facing XML values only. Kotlin package names, upstream
    # copyright headers and license files are deliberately left untouched.
    for resource_root in resource_roots:
        if not resource_root.is_dir():
            raise SystemExit(f"Required resource directory is missing: {resource_root}")
        for path in resource_root.rglob("strings.xml"):
            xml = path.read_text(encoding="utf-8")
            def rebrand_string(match: re.Match[str]) -> str:
                value = re.sub(
                    r"BitChord",
                    "Hybrid Music",
                    match.group(2),
                    flags=re.IGNORECASE,
                )
                return match.group(1) + value + match.group(3)

            xml = re.sub(
                r"(<string\b[^>]*>)(.*?)(</string>)",
                rebrand_string,
                xml,
                flags=re.DOTALL,
            )
            path.write_text(xml, encoding="utf-8")


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: prepare_bitchord_base.py <BitChord checkout>")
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
    source = app_gradle.read_text(encoding="utf-8")
    source = replace_once(
        source,
        'applicationId = "com.music.bitchord"',
        f'applicationId = "{APPLICATION_ID}"',
        "production application ID",
    )
    source = replace_once(
        source,
        'applicationId = "com.dev.bitchord"',
        f'applicationId = "{APPLICATION_ID}.dev"',
        "development application ID",
    )
    source = replace_once(
        source,
        r'\"BitChord-\"',
        r'\"Hybrid-Music-\"',
        "APK updater asset prefix",
    )
    source = replace_once(
        source,
        'resValue("string", "app_name", "BitChord Dev")',
        'resValue("string", "app_name", "Hybrid Music Dev")',
        "development app label",
    )
    application = root / "app/src/main/java/com/music/bitchord/BitChordApplication.kt"
    source = application.read_text(encoding="utf-8")
    source = source.replace("import androidx.compose.ui.ComposeUiFlags\n", "")
    source = source.replace("import androidx.compose.ui.ExperimentalComposeUiApi\n", "")
    source = source.replace("    @kotlin.OptIn(ExperimentalComposeUiApi::class)\n", "")
    source = replace_once(
        source,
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
    application.write_text(source, encoding="utf-8")
    app_gradle.write_text(source, encoding="utf-8")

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
        ("hybrid_music_whatsapp_channel", "Kanal WhatsApp"),
        ("hybrid_music_whatsapp_group", "Grup WhatsApp"),
        ("hybrid_music_telegram", "Telegram"),
        ("hybrid_music_instagram", "Instagram"),
        ("hybrid_music_footer_tagline", "Pemutar musik Android komunitas"),
        ("hybrid_ui_mode", "Mode tampilan"),
        ("hybrid_ui_mode_description", "Pilih tampilan BitChord standar atau BitChord Glass."),
        ("hybrid_ui_mode_standard", "BitChord"),
        ("hybrid_ui_mode_glass", "BitChord Glass"),
    ]
    add_strings(root / "app/src/main/res/values/strings.xml", default_strings)
    add_strings(root / "app/src/main/res/values-id/strings.xml", indonesian_strings)

    # LocaleStringsTest requires every translatable key from values/strings.xml
    # to exist in every supported locale. Keep the Indonesian catalogue fully
    # translated; add English fallbacks only for the other catalogues until
    # their dedicated translations are reviewed.
    app_res = root / "app/src/main/res"
    for locale_dir in sorted(app_res.glob("values-*")):
        if not locale_dir.is_dir() or locale_dir.name in {"values-id", "values-night"}:
            continue
        locale_strings = locale_dir / "strings.xml"
        if locale_strings.is_file():
            add_strings(locale_strings, default_strings)

    id_app = root / "app/src/main/res/values-id/strings.xml"
    xml = id_app.read_text(encoding="utf-8")
    for key, value in {
        "lyrics_offset": "Penyesuaian waktu lirik",
        "settings_search_hint": "Cari pengaturan",
        "settings_search_empty": "Tidak ada pengaturan yang cocok dengan “%1$s”",
    }.items():
        xml = set_string(xml, key, value, str(id_app))
    id_app.write_text(xml, encoding="utf-8")

    id_shared = root / "sharedUi/src/commonMain/composeResources/values-id/strings.xml"
    xml = id_shared.read_text(encoding="utf-8")
    for key, value in {
        "data_saver": "Hemat data",
        "decrease_lyrics_offset": "Kurangi penyesuaian waktu lirik",
        "increase_lyrics_offset": "Tambah penyesuaian waktu lirik",
        "lyrics_offset": "Penyesuaian waktu lirik",
        "lyrics_offset_description": "Nilai positif menunda tampilan lirik; nilai negatif mempercepatnya.",
        "lyrics_offset_reset": "Atur ulang",
        "medium_quality": "Kualitas sedang",
        "open_lyrics": "Buka lirik",
        "played_by": "Diputar oleh %1$s",
        "playing_from": "Diputar dari %1$s",
    }.items():
        xml = set_string(xml, key, value, str(id_shared))
    id_shared.write_text(xml, encoding="utf-8")

    settings = root / "app/src/main/java/com/music/bitchord/ui/screens/SettingsSheet.kt"
    source = settings.read_text(encoding="utf-8")
    old_mode = """            val liquidGlassTitle = stringResource(R.string.liquid_glass)
            row(liquidGlassTitle, "glass", "blur") {
                SettingsRow(
                    icon = SfIcons.AutoAwesome,
                    title = liquidGlassTitle,
                    subtitle = stringResource(
                        if (liquidGlassSupported) {
                            R.string.liquid_glass_subtitle
                        } else {
                            R.string.liquid_glass_unavailable
                        },
                    ),
                    enabled = liquidGlassSupported,
                    trailing = {
                        IosSwitch(
                            checked = liquidGlass,
                            onCheckedChange = AppSettings::setLiquidGlass,
                            enabled = liquidGlassSupported,
                        )
                    },
                    onClick = { AppSettings.setLiquidGlass(!liquidGlass) },
                )
            }
"""
    new_mode = """            val displayModeTitle = stringResource(R.string.hybrid_ui_mode)
            row(displayModeTitle, "display", "mode", "glass", "standard", "classic") {
                SettingsRow(
                    icon = SfIcons.AutoAwesome,
                    title = displayModeTitle,
                    subtitle = stringResource(
                        if (liquidGlassSupported) {
                            R.string.hybrid_ui_mode_description
                        } else {
                            R.string.liquid_glass_unavailable
                        },
                    ),
                )
                SegmentedControl(
                    options = listOf(
                        stringResource(R.string.hybrid_ui_mode_standard),
                        stringResource(R.string.hybrid_ui_mode_glass),
                    ),
                    selectedIndex = if (liquidGlass && liquidGlassSupported) 1 else 0,
                    onSelect = { AppSettings.setLiquidGlass(it == 1 && liquidGlassSupported) },
                    modifier = Modifier.padding(start = ROW_INSET, end = ROW_INSET, bottom = 14.dp),
                )
            }
"""
    source = replace_once(source, old_mode, new_mode, "BitChord display mode selector")

    about_section = """        if (shows(SettingsCategory.ABOUT)) SearchableSettingsGroup(
            search,
            header = stringResource(R.string.hybrid_music_about),
        ) {
            row("hybrid music", "about", "informasi", "aplikasi") {
                SettingsRow(
                    icon = SfIcons.Miscellaneous,
                    title = stringResource(R.string.app_name),
                    subtitle = stringResource(R.string.hybrid_music_description),
                )
            }
            row("developer", "pengembang", "maintainer") {
                SettingsRow(
                    icon = SfIcons.Person,
                    title = stringResource(R.string.hybrid_music_developer),
                    subtitle = "Putra Mayfarlando Ardiyanto",
                )
            }
            val officialLinks = listOf(
                R.string.hybrid_music_github to "https://github.com/ardiyantoputramayfarlando2905-dot/hybrid-music",
                R.string.hybrid_music_whatsapp to "https://wa.me/628132753301",
                R.string.hybrid_music_whatsapp_channel to "https://whatsapp.com/channel/0029VbDXay93mFY9Aupwqg0O",
                R.string.hybrid_music_whatsapp_group to "https://chat.whatsapp.com/LYQPjhyIRtM2hRM9gGmlWj?s=cl&p=a&iam=2",
                R.string.hybrid_music_telegram to "https://t.me/its_kaeldraven",
                R.string.hybrid_music_instagram to "https://www.instagram.com/archen_rcj0",
            )
            officialLinks.forEach { (labelResource, url) ->
                val label = stringResource(labelResource)
                row(label, "kontak", "komunitas", "dukungan", "resmi") {
                    SettingsRow(
                        icon = SfIcons.Miscellaneous,
                        title = label,
                        onClick = {
                            val intent = Intent(Intent.ACTION_VIEW, Uri.parse(url))
                            if (intent.resolveActivity(context.packageManager) != null) {
                                context.startActivity(intent)
                            }
                        },
                    )
                }
            }
        }

"""
    source = replace_once(
        source,
        "        // Read after every group above has had its turn at the query, which is\n",
        about_section + "        // Read after every group above has had its turn at the query, which is\n",
        "Hybrid Music About settings page",
    )

    old_footer = """        if (section == null && searchQuery.isBlank()) {
        Text(
            text = buildAnnotatedString {
                append("bitchord $version  ")
                val linkStyles = TextLinkStyles(
                    style = SpanStyle(
                        color = MaterialTheme.colorScheme.primary,
                        textDecoration = TextDecoration.Underline,
                    ),
                )
                withLink(LinkAnnotation.Url("https://github.com/TeamBitChord/BitChord", linkStyles)) {
                    append("GitHub")
                }
                append("  ")
                withLink(LinkAnnotation.Url("https://github.com/kushagrasinghx", linkStyles)) {
                    append("Developer")
                }
                append("  ")
                withLink(LinkAnnotation.Url("https://discord.gg/pDdKfrdHY6", linkStyles)) {
                    append("Discord")
                }
                append("  ")
                withLink(LinkAnnotation.Url("https://bitchord.kushagrasingh.in/", linkStyles)) {
                    append("Website")
                }
                append("\\n~YouTube Music & Listen Together Backend")
            },
            style = MaterialTheme.typography.labelSmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            textAlign = TextAlign.Center,
            modifier = Modifier
                .fillMaxWidth()
                .padding(top = 24.dp, bottom = 8.dp),
        )
        }
"""
    new_footer = """        if (section == null && searchQuery.isBlank()) {
            Text(
                text = "Hybrid Music $version\\n" + stringResource(R.string.hybrid_music_footer_tagline),
                style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                textAlign = TextAlign.Center,
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(top = 24.dp, bottom = 8.dp),
            )
        }
"""
    source = replace_once(source, old_footer, new_footer, "Hybrid Music settings footer")

    source = replace_once(
        source,
        "    LANGUAGE(R.string.language),\n",
        "    LANGUAGE(R.string.language),\n    ABOUT(R.string.hybrid_music_about),\n",
        "About settings category",
    )
    source = replace_once(
        source,
        "            LANGUAGE -> SfIcons.Language\n",
        "            LANGUAGE -> SfIcons.Language\n            ABOUT -> SfIcons.Miscellaneous\n",
        "About settings category icon",
    )
    settings.write_text(source, encoding="utf-8")

    localization_script = Path(__file__).with_name("patch_indonesian_localization.py")
    if not localization_script.is_file():
        raise SystemExit(f"Indonesian localization patch is missing: {localization_script}")
    subprocess.run([sys.executable, str(localization_script), str(root)], check=True)

    updater = root / "app/src/main/java/com/music/bitchord/data/AppUpdateChecker.kt"
    source = updater.read_text(encoding="utf-8")
    source = replace_once(
        source,
        '.url(if (isTv) recentReleasesUrl(repo) else latestReleaseUrl(repo))',
        '.url(recentReleasesUrl(repo))',
        "Hybrid Music updater release endpoint",
    )
    source = replace_once(
        source,
        """            if (isTv) {
                findTvUpdate(parsed as? JsonArray ?: return@runCatching null, abis, prefix)
            } else {
                val release = parsed as? JsonObject ?: return@runCatching null
                val tag = release["tag_name"]?.jsonPrimitive?.contentOrNull ?: return@runCatching null
                Candidate(release, tag.removePrefix("v"), selectUpdateApk(release, abis, prefix))
            }
""",
        """            val releases = parsed as? JsonArray ?: return@runCatching null
            if (isTv) {
                findTvUpdate(releases, abis, prefix)
            } else {
                findPhoneUpdate(releases, abis, prefix)
            }
""",
        "Hybrid Music prerelease-aware updater selection",
    )
    find_tv_anchor = """    internal fun findTvUpdate(
        releases: JsonArray,
        supportedAbis: List<String>,
        prefix: String,
    ): Candidate? {
"""
    find_phone_function = """    internal fun findPhoneUpdate(
        releases: JsonArray,
        supportedAbis: List<String>,
        prefix: String,
    ): Candidate? {
        for (release in releases.filterIsInstance<JsonObject>()) {
            if (release["draft"]?.jsonPrimitive?.contentOrNull == "true") continue
            val tag = release["tag_name"]?.jsonPrimitive?.contentOrNull ?: continue
            val asset = selectUpdateApk(release, supportedAbis, prefix) ?: continue
            return Candidate(release, tag.removePrefix("v"), asset)
        }
        return null
    }

"""
    source = replace_once(
        source,
        find_tv_anchor,
        find_phone_function + find_tv_anchor,
        "Hybrid Music prerelease-aware updater helper",
    )

    updater.write_text(source, encoding="utf-8")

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
