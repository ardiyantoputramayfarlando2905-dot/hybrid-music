#!/usr/bin/env python3
"""Prepare Hybrid Music identity, dual visual systems, clean About screen, and DSD port."""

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


def remove_region_once(path: Path, start: str, end: str, label: str) -> None:
    """Remove one UI region while preserving the following legal section."""
    if not path.is_file():
        raise SystemExit(f"Required file missing for {label}: {path}")
    text = path.read_text(encoding="utf-8")
    if start not in text:
        if "CollaboratorsList(" not in text:
            return
        raise SystemExit(f"Patch refused for {label}: start anchor is missing in {path}")
    if text.count(start) != 1:
        raise SystemExit(f"Patch refused for {label}: expected one start anchor in {path}")
    start_at = text.index(start)
    end_at = text.find(end, start_at)
    if end_at < 0:
        raise SystemExit(f"Patch refused for {label}: end anchor is missing in {path}")
    path.write_text(text[:start_at] + text[end_at:], encoding="utf-8")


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
    remove_region_once(
        about_screen,
        "            CollaboratorsList(\n                contributors = listOf(AboutContributors.lead),",
        "            Text(\n                text = text.licenseDescription,",
        "About screen contributor roster cleanup",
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
        "            ) { selected -> settings.hybridUiStyle = HybridUiStyle.valueOf(selected) }\n",
        "Hybrid Music UI style setting row",
    )

    common_strings = root / "shared/src/commonMain/composeResources/values/strings.xml"
    replace_once(
        common_strings,
        '    <string name="theme_mode">Theme mode</string>\n',
        '    <string name="theme_mode">Theme mode</string>\n'
        '    <string name="hybrid_music_ui_style">Gaya tampilan HYBRID-MUSIC</string>\n'
        '    <string name="hybrid_music_ui_style_summary">Pilih gaya Android khas Metrolist atau gaya Apple ala BitChord. Navigasi, pemutar mini, warna, bentuk, dan animasi ikut berubah; mesin pemutar, antrean, pustaka, serta akun tetap satu.</string>\n'
        '    <string name="hybrid_music_ui_style_metrolist">Metrolist · Android</string>\n'
        '    <string name="hybrid_music_ui_style_bitchord">BitChord · iOS + Glass</string>\n',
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
        "import androidx.compose.ui.graphics.toArgb\n",
        "import androidx.compose.ui.graphics.toArgb\n"
        "import androidx.compose.ui.unit.sp\n",
        "BitChord typography units",
    )
    replace_once(
        common_theme,
        "    val colorScheme =\n        remember(baseColorScheme, pureBlack, darkTheme) {\n            if (darkTheme && pureBlack) {\n                baseColorScheme.pureBlack()\n            } else {\n                baseColorScheme\n            }\n        }\n\n    val motionScheme = remember { MotionScheme.expressive() }\n",
        "    val hybridUiStyle = Settings.shared.hybridUiStyle\n"
        "    val colorScheme =\n"
        "        remember(baseColorScheme, pureBlack, darkTheme, hybridUiStyle) {\n"
        "            val base = if (darkTheme && pureBlack) baseColorScheme.pureBlack() else baseColorScheme\n"
        "            if (hybridUiStyle == HybridUiStyle.BITCHORD) {\n"
        "                base.copy(\n"
        "                    primary = if (darkTheme) Color(0xFF0A84FF) else Color(0xFF007AFF),\n"
        "                    onPrimary = Color.White,\n"
        "                    primaryContainer = if (darkTheme) Color(0xFF123A5C) else Color(0xFFD7EAFE),\n"
        "                    onPrimaryContainer = if (darkTheme) Color(0xFFD7EAFE) else Color(0xFF00365B),\n"
        "                    secondary = if (darkTheme) Color(0xFFAEAEB2) else Color(0xFF636366),\n"
        "                    onSecondary = if (darkTheme) Color.Black else Color.White,\n"
        "                    secondaryContainer = if (darkTheme) Color(0xFF2C2C2E) else Color(0xFFE5E5EA),\n"
        "                    onSecondaryContainer = if (darkTheme) Color.White else Color(0xFF1C1C1E),\n"
        "                    tertiary = if (darkTheme) Color(0xFF30D158) else Color(0xFF248A3D),\n"
        "                    onTertiary = Color.Black,\n"
        "                    tertiaryContainer = if (darkTheme) Color(0xFF123D22) else Color(0xFFD8F5DF),\n"
        "                    onTertiaryContainer = if (darkTheme) Color(0xFFD8F5DF) else Color(0xFF0B3518),\n"
        "                    background = if (darkTheme) Color.Black else Color(0xFFF2F2F7),\n"
        "                    onBackground = if (darkTheme) Color.White else Color(0xFF1C1C1E),\n"
        "                    surface = if (darkTheme && pureBlack) Color.Black else if (darkTheme) Color(0xFF111113) else Color.White,\n"
        "                    onSurface = if (darkTheme) Color.White else Color(0xFF1C1C1E),\n"
        "                    surfaceVariant = if (darkTheme) Color(0xFF1C1C1E) else Color(0xFFE5E5EA),\n"
        "                    onSurfaceVariant = if (darkTheme) Color(0xFFAEAEB2) else Color(0xFF636366),\n"
        "                    outline = if (darkTheme) Color(0xFF38383A) else Color(0xFFC6C6C8),\n"
        "                    outlineVariant = if (darkTheme) Color(0xFF2C2C2E) else Color(0xFFD1D1D6),\n"
        "                    surfaceDim = if (darkTheme && pureBlack) Color.Black else if (darkTheme) Color(0xFF09090B) else Color(0xFFE5E5EA),\n"
        "                    surfaceBright = if (darkTheme && pureBlack) Color.Black else if (darkTheme) Color(0xFF29292D) else Color.White,\n"
        "                    surfaceContainerLowest = if (darkTheme && pureBlack) Color.Black else if (darkTheme) Color(0xFF08080A) else Color.White,\n"
        "                    surfaceContainerLow = if (darkTheme && pureBlack) Color.Black else if (darkTheme) Color(0xFF141416) else Color(0xFFF8F8FA),\n"
        "                    surfaceContainer = if (darkTheme && pureBlack) Color.Black else if (darkTheme) Color(0xFF1C1C1E) else Color(0xFFF2F2F7),\n"
        "                    surfaceContainerHigh = if (darkTheme && pureBlack) Color.Black else if (darkTheme) Color(0xFF242426) else Color(0xFFEAEAEE),\n"
        "                    surfaceContainerHighest = if (darkTheme && pureBlack) Color.Black else if (darkTheme) Color(0xFF303034) else Color(0xFFE0E0E5),\n"
        "                )\n"
        "            } else { base }\n"
        "        }\n\n"
        "    val motionScheme = remember(hybridUiStyle) {\n"
        "        if (hybridUiStyle == HybridUiStyle.BITCHORD) MotionScheme.standard() else MotionScheme.expressive()\n"
        "    }\n"
        "    val baseTypography = MetrolistTypography()\n"
        "    val hybridUiTypography =\n"
        "        if (hybridUiStyle == HybridUiStyle.BITCHORD) {\n"
        "            baseTypography.copy(\n"
        "                displayLarge = baseTypography.displayLarge.copy(letterSpacing = (-0.55).sp),\n"
        "                displayMedium = baseTypography.displayMedium.copy(letterSpacing = (-0.35).sp),\n"
        "                headlineLarge = baseTypography.headlineLarge.copy(letterSpacing = (-0.25).sp),\n"
        "                headlineMedium = baseTypography.headlineMedium.copy(letterSpacing = (-0.15).sp),\n"
        "                titleLarge = baseTypography.titleLarge.copy(letterSpacing = (-0.1).sp),\n"
        "                bodyLarge = baseTypography.bodyLarge.copy(letterSpacing = 0.25.sp),\n"
        "            )\n"
        "        } else baseTypography\n",
        "BitChord Apple palette, typography and motion system",
    )
    replace_once(
        common_theme,
        "                typography = MetrolistTypography(),\n",
        "                typography = hybridUiTypography,\n",
        "BitChord typography selection",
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
        "        extraSmall = RoundedCornerShape(12.dp),\n"
        "        small = RoundedCornerShape(18.dp),\n"
        "        medium = RoundedCornerShape(24.dp),\n"
        "        large = RoundedCornerShape(30.dp),\n"
        "        extraLarge = RoundedCornerShape(36.dp),\n"
        "    )\n\n"
        "private val EnhancedSmallThumbnailShape = RoundedCornerShape(8.dp)\n",
        "BitChord shape tokens",
    )

    mobile_app = root / "shared/src/commonMain/kotlin/com/metrolist/shared/ui/mobile/MobileApp.kt"
    replace_once(
        mobile_app,
        "import com.metrolist.shared.settings.MiniPlayerType\n",
        "import com.metrolist.shared.settings.MiniPlayerType\n"
        "import com.metrolist.shared.settings.HybridUiStyle\n",
        "MobileApp visual mode import",
    )
    replace_once(
        mobile_app,
        """    val useFloatingNavBar = Settings.shared.floatingNavBar && adaptiveLayout.navigationSuiteType.isNavigationBar
    val floatingContentInset = if (useFloatingNavBar && routeStack.isEmpty()) floatingNavBarHeight else 0.dp
    val miniPlayerHeight =
        when (Settings.shared.miniPlayerType) {
            MiniPlayerType.MODERN -> modernMiniPlayerHeight(LocalDensity.current)
            MiniPlayerType.EXPRESSIVE -> ExpressiveMiniPlayerHeight
            else -> MiniPlayerHeight
        }""",
        """    val useBitChordUi = Settings.shared.hybridUiStyle == HybridUiStyle.BITCHORD
    val effectiveMiniPlayerType =
        if (useBitChordUi) MiniPlayerType.MODERN else Settings.shared.miniPlayerType
    val useFloatingNavBar =
        (Settings.shared.floatingNavBar || useBitChordUi) &&
            adaptiveLayout.navigationSuiteType.isNavigationBar
    val floatingContentInset = if (useFloatingNavBar && routeStack.isEmpty()) floatingNavBarHeight else 0.dp
    val miniPlayerHeight =
        when (effectiveMiniPlayerType) {
            MiniPlayerType.MODERN -> modernMiniPlayerHeight(LocalDensity.current)
            MiniPlayerType.EXPRESSIVE -> ExpressiveMiniPlayerHeight
            else -> MiniPlayerHeight
        }""",
        "BitChord floating nav and mini-player layout",
    )
    replace_once(
        mobile_app,
        """val isFloatingMiniPlayer =
                                Settings.shared.miniPlayerType == MiniPlayerType.MODERN ||
                                    Settings.shared.miniPlayerType == MiniPlayerType.EXPRESSIVE""",
        """val isFloatingMiniPlayer =
                                effectiveMiniPlayerType == MiniPlayerType.MODERN ||
                                    effectiveMiniPlayerType == MiniPlayerType.EXPRESSIVE""",
        "BitChord floating mini-player slot",
    )
    replace_once(
        mobile_app,
        "Settings.shared.miniPlayerType == MiniPlayerType.EXPRESSIVE",
        "effectiveMiniPlayerType == MiniPlayerType.EXPRESSIVE",
        "BitChord mini-player bottom inset",
    )
    replace_once(
        mobile_app,
        "style = MaterialTheme.typography.titleLargeEmphasized,",
        "style = if (useBitChordUi) MaterialTheme.typography.headlineMedium else MaterialTheme.typography.titleLargeEmphasized,",
        "BitChord title typography",
    )
    replace_once(
        mobile_app,
        """containerColor =
                                            if (pureBlack) {
                                                Color.Black
                                            } else {
                                                MaterialTheme.colorScheme.surfaceContainer
                                            },""",
        """containerColor =
                                            when {
                                                useBitChordUi -> MaterialTheme.colorScheme.surfaceContainerHigh.copy(alpha = 0.88f)
                                                pureBlack -> Color.Black
                                                else -> MaterialTheme.colorScheme.surfaceContainer
                                            },""",
        "BitChord translucent top bar",
    )

    mini_player = root / "shared/src/commonMain/kotlin/com/metrolist/shared/ui/components/MiniPlayer.kt"
    replace_once(
        mini_player,
        "import com.metrolist.shared.settings.MiniPlayerType\n",
        "import com.metrolist.shared.settings.MiniPlayerType\n"
        "import com.metrolist.shared.settings.HybridUiStyle\n",
        "MiniPlayer visual style import",
    )
    replace_once(
        mini_player,
        "    val marqueeModifier = rememberTrackMarquee(song.id, active, 3_000L)\n"
        "    if (Settings.shared.miniPlayerType == MiniPlayerType.EXPRESSIVE) {",
        "    val marqueeModifier = rememberTrackMarquee(song.id, active, 3_000L)\n"
        "    val effectiveMiniPlayerType =\n"
        "        if (Settings.shared.hybridUiStyle == HybridUiStyle.BITCHORD) MiniPlayerType.MODERN else Settings.shared.miniPlayerType\n"
        "    if (effectiveMiniPlayerType == MiniPlayerType.EXPRESSIVE) {",
        "BitChord mini-player renderer",
    )
    replace_once(
        mini_player,
        "    val isModern = Settings.shared.miniPlayerType == MiniPlayerType.MODERN",
        "    val isModern = effectiveMiniPlayerType == MiniPlayerType.MODERN",
        "BitChord mini-player capsule",
    )

    floating_nav = root / "shared/src/commonMain/kotlin/com/metrolist/shared/ui/navigation/FloatingNavigationBar.kt"
    replace_once(
        floating_nav,
        "import androidx.compose.foundation.background\n",
        "import androidx.compose.foundation.BorderStroke\n"
        "import androidx.compose.foundation.background\n",
        "glass border import",
    )
    replace_once(
        floating_nav,
        "import androidx.compose.foundation.shape.CircleShape\n",
        "import androidx.compose.foundation.shape.CircleShape\n"
        "import androidx.compose.foundation.shape.RoundedCornerShape\n",
        "glass shape import",
    )
    replace_once(
        floating_nav,
        "import com.metrolist.shared.ui.components.focusOutline\n",
        "import com.metrolist.shared.settings.HybridUiStyle\n"
        "import com.metrolist.shared.settings.Settings\n"
        "import com.metrolist.shared.ui.components.focusOutline\n",
        "glass style imports",
    )
    replace_once(
        floating_nav,
        "    val pillItems = items.filter { it.key != separateKey }\n"
        "    val separateItem = items.firstOrNull { it.key == separateKey }\n",
        "    val pillItems = items.filter { it.key != separateKey }\n"
        "    val separateItem = items.firstOrNull { it.key == separateKey }\n"
        "    val isBitChordUi = Settings.shared.hybridUiStyle == HybridUiStyle.BITCHORD\n"
        "    val glassBorder = if (isBitChordUi) BorderStroke(0.75.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.9f)) else null\n",
        "glass style state",
    )
    replace_once(
        floating_nav,
        """            shape = CircleShape,
            color = MaterialTheme.colorScheme.surfaceContainer,
            contentColor = MaterialTheme.colorScheme.onSurface,
            shadowElevation = FloatingBarShadow,""",
        """            shape = if (isBitChordUi) RoundedCornerShape(28.dp) else CircleShape,
            color = if (isBitChordUi) MaterialTheme.colorScheme.surfaceContainerHigh.copy(alpha = 0.90f) else MaterialTheme.colorScheme.surfaceContainer,
            contentColor = MaterialTheme.colorScheme.onSurface,
            border = glassBorder,
            shadowElevation = if (isBitChordUi) 12.dp else FloatingBarShadow,""",
        "glass floating bar",
    )
    replace_once(
        floating_nav,
        "                        modifier = itemModifier(item.key),\n",
        "                        modifier = itemModifier(item.key),\n"
        "                        isBitChordUi = isBitChordUi,\n",
        "glass tab item argument",
    )
    replace_once(
        floating_nav,
        """private fun <T> FloatingNavigationItem(
    item: AdaptiveNavigationItem<T>,
    selected: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
)""",
        """private fun <T> FloatingNavigationItem(
    item: AdaptiveNavigationItem<T>,
    selected: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    isBitChordUi: Boolean = false,
)""",
        "glass tab item parameter",
    )
    replace_once(
        floating_nav,
        """if (selected) MaterialTheme.colorScheme.secondaryContainer else MaterialTheme.colorScheme.secondaryContainer.copy(alpha = 0f),""",
        """if (selected && isBitChordUi) MaterialTheme.colorScheme.primary.copy(alpha = 0.16f)
        else if (selected) MaterialTheme.colorScheme.secondaryContainer
        else MaterialTheme.colorScheme.secondaryContainer.copy(alpha = 0f),""",
        "glass selected bubble",
    )
    replace_once(
        floating_nav,
        """if (selected) MaterialTheme.colorScheme.onSecondaryContainer else MaterialTheme.colorScheme.onSurfaceVariant,""",
        """if (selected && isBitChordUi) MaterialTheme.colorScheme.primary
        else if (selected) MaterialTheme.colorScheme.onSecondaryContainer
        else MaterialTheme.colorScheme.onSurfaceVariant,""",
        "glass bubble text",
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

    print("Hybrid Music identity, dual Android/Apple visual modes, floating glass-inspired navigation, About roster cleanup, and DSD/DST decoder module applied.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
