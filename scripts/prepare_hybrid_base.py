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
        """            CommunitySection(
                text = text,
                onOpenLink = openCommunityLink,
            )
""",
        """            CommunitySection(
                text = text,
                onOpenLink = openCommunityLink,
            )
            HybridMusicDeveloperSection { url ->
                runCatching { uriHandler.openUri(url) }
            }
""",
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


    # Persist a Hybrid Music visual-style choice inside Metrolist's existing settings store.
    setting_enums = root / "shared/src/commonMain/kotlin/com/metrolist/shared/settings/SettingEnums.kt"
    replace_once(
        setting_enums,
        "enum class SongShareLink { YOUTUBE_MUSIC, SONG_LINK }\n",
        "enum class SongShareLink { YOUTUBE_MUSIC, SONG_LINK }\n\n"
        "/** Hybrid Music visual system; appended to keep existing enum ordinals stable. */\n"
        "enum class HybridUiStyle { METROLIST, BITCHORD }\n",
        "Hybrid Music UI style enum",
    )

    settings_source = root / "shared/src/commonMain/kotlin/com/metrolist/shared/settings/Settings.kt"
    replace_once(
        settings_source,
        "    var themePaletteStyle by preference(ThemePaletteStyle.DYNAMIC)\n",
        "    var themePaletteStyle by preference(ThemePaletteStyle.DYNAMIC)\n"
        "    var hybridUiStyle by preference(HybridUiStyle.METROLIST)\n",
        "persistent Hybrid Music UI style preference",
    )

    appearance_settings = root / "shared/src/commonMain/kotlin/com/metrolist/shared/ui/settings/AppearanceSettingsRegistration.kt"
    replace_once(
        appearance_settings,
        "import com.metrolist.shared.settings.ThemePaletteStyle\n",
        "import com.metrolist.shared.settings.ThemePaletteStyle\n"
        "import com.metrolist.shared.settings.HybridUiStyle\n",
        "Hybrid Music UI style import",
    )
    replace_once(
        appearance_settings,
        "internal fun SettingsUiRegistryBuilder.registerAppearanceSettings(host: SharedSettingsHost) {\n"
        "    val settings = Settings.shared\n",
        "internal fun SettingsUiRegistryBuilder.registerAppearanceSettings(host: SharedSettingsHost) {\n"
        "    val settings = Settings.shared\n"
        "    val hybridUiStyleChoices =\n"
        "        listOf(\n"
        "            SettingsChoice(HybridUiStyle.METROLIST.name, stringResource(Res.string.hybrid_music_ui_style_metrolist)),\n"
        "            SettingsChoice(HybridUiStyle.BITCHORD.name, stringResource(Res.string.hybrid_music_ui_style_bitchord)),\n"
        "        )\n"
        "    val selectedHybridUiStyleLabel = hybridUiStyleChoices.first { it.id == settings.hybridUiStyle.name }.label\n",
        "Hybrid Music UI style choices",
    )
    replace_once(
        appearance_settings,
        '        group("theme", stringResource(Res.string.appearance_theme)) {\n',
        '        group("theme", stringResource(Res.string.appearance_theme)) {\n'
        "            choice(\n"
        '                id = "hybridUiStyle",\n'
        "                title = stringResource(Res.string.hybrid_music_ui_style),\n"
        "                description = stringResource(Res.string.hybrid_music_ui_style_summary),\n"
        "                valueLabel = selectedHybridUiStyleLabel,\n"
        "                choices = hybridUiStyleChoices,\n"
        "                selectedChoiceId = settings.hybridUiStyle.name,\n"
        "            ) { selected -> settings.hybridUiStyle = HybridUiStyle.valueOf(selected) }\n',
        "Hybrid Music UI style setting row",
    )

    common_strings = root / "shared/src/commonMain/composeResources/values/strings.xml"
    replace_once(
        common_strings,
        '    <string name="theme_mode">Theme mode</string>\n',
        '    <string name="theme_mode">Theme mode</string>\n'
        '    <string name="hybrid_music_ui_style">HYBRID-MUSIC UI style</string>\n'
        '    <string name="hybrid_music_ui_style_summary">Choose the Metrolist or BitChord-inspired visual system. Playback, queue, library, and account data stay shared.</string>\n'
        '    <string name="hybrid_music_ui_style_metrolist">Metrolist UI Style</string>\n'
        '    <string name="hybrid_music_ui_style_bitchord">BitChord UI Style</string>\n',
        "Hybrid Music UI style strings",
    )

    common_theme = root / "shared/src/commonMain/kotlin/com/metrolist/shared/ui/theme/CommonTheme.kt"
    replace_once(
        common_theme,
        "import com.metrolist.shared.settings.Settings\n",
        "import com.metrolist.shared.settings.Settings\n"
        "import com.metrolist.shared.settings.HybridUiStyle\n",
        "Hybrid Music theme style import",
    )
    replace_once(
        common_theme,
        "    val colorScheme =\n        remember(baseColorScheme, pureBlack, darkTheme) {\n            if (darkTheme && pureBlack) {\n                baseColorScheme.pureBlack()\n            } else {\n                baseColorScheme\n            }\n        }\n\n    val motionScheme = remember { MotionScheme.expressive() }\n",
        "    val hybridUiStyle = Settings.shared.hybridUiStyle\n"
        "    val colorScheme =\n        remember(baseColorScheme, pureBlack, darkTheme, hybridUiStyle) {\n"
        "            val base = if (darkTheme && pureBlack) baseColorScheme.pureBlack() else baseColorScheme\n"
        "            if (hybridUiStyle == HybridUiStyle.BITCHORD) {\n"
        "                base.copy(\n"
        "                    background = if (darkTheme) Color.Black else Color.White,\n"
        "                    onBackground = if (darkTheme) Color.White else Color.Black,\n"
        "                    surface = when { darkTheme && pureBlack -> Color.Black; darkTheme -> Color(0xFF0D0D0F); else -> Color(0xFFF7F7F9) },\n"
        "                    onSurface = if (darkTheme) Color.White else Color.Black,\n"
        "                    surfaceVariant = if (darkTheme) Color(0xFF1C1C1E) else Color(0xFFF2F2F7),\n"
        "                    onSurfaceVariant = if (darkTheme) Color(0xFF8E8E93) else Color(0xFF6E6E73),\n"
        "                    outline = if (darkTheme) Color(0xFF2C2C2E) else Color(0xFFE5E5EA),\n"
        "                )\n"
        "            } else {\n"
        "                base\n"
        "            }\n"
        "        }\n\n"
        "    val motionScheme = remember(hybridUiStyle) {\n"
        "        if (hybridUiStyle == HybridUiStyle.BITCHORD) MotionScheme.standard() else MotionScheme.expressive()\n"
        "    }\n",
        "BitChord-inspired surface and motion theme",
    )
    replace_once(
        common_theme,
        "                shapes = MetrolistShapes,\n",
        "                shapes = if (hybridUiStyle == HybridUiStyle.BITCHORD) BitChordShapes else MetrolistShapes,\n",
        "BitChord shape system selection",
    )

    shapes_source = root / "shared/src/commonMain/kotlin/com/metrolist/shared/ui/theme/Shapes.kt"
    replace_once(
        shapes_source,
        "private val EnhancedSmallThumbnailShape = RoundedCornerShape(8.dp)\n",
        "val BitChordShapes =\n"
        "    Shapes(\n"
        "        extraSmall = RoundedCornerShape(8.dp),\n"
        "        small = RoundedCornerShape(12.dp),\n"
        "        medium = RoundedCornerShape(18.dp),\n"
        "        large = RoundedCornerShape(24.dp),\n"
        "        extraLarge = RoundedCornerShape(28.dp),\n"
        "    )\n\n"
        "private val EnhancedSmallThumbnailShape = RoundedCornerShape(8.dp)\n",
        "BitChord shape tokens",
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

    print("Hybrid Music identity, persistent UI style selector, BitChord-inspired theme tokens, and DSD/DST decoder module applied.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
