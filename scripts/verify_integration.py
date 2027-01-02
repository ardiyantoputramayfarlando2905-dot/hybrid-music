#!/usr/bin/env python3
"""Fail-closed source and architecture audit for BitChord-primary Hybrid Music."""
from __future__ import annotations

import argparse
import json
from datetime import date as date_type
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BITCHORD_PIN = "7709344e7a1210945693155a7d61649e04b7bb0e"
METROLIST_PIN = "b3a0193e94ffef7a6ddfdfdb2ad561d581999a6f"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"FAIL: {message}")


def has_gpl3(path: Path) -> bool:
    if not path.is_file():
        return False
    content = path.read_text(encoding="utf-8", errors="replace").lower()
    return "gnu general public license" in content and "version 3" in content


def check_paths(root: Path, paths: tuple[str, ...], label: str) -> None:
    for relative in paths:
        require((root / relative).is_file(), f"{label} source file missing: {relative}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bitchord-dir", type=Path)
    parser.add_argument("--metrolist-dir", type=Path)
    args = parser.parse_args()

    manifest = json.loads(
        (ROOT / "integration/feature-map.json").read_text(encoding="utf-8")
    )
    app = manifest["application"]
    require(app["name"] == "Hybrid Music", "application name must be Hybrid Music")
    require(app["application_id"] == "com.zeein.hybridmusic", "application ID changed")
    require(app["architecture"] == "single-android-app", "one app shell is required")
    require(app["primary_base"] == "BitChord Android", "BitChord must be the primary base")
    release_ready = app["release_ready"]
    migration_verified = app["data_migration_verified"]
    require(isinstance(release_ready, bool), "release_ready must be boolean")
    require(isinstance(migration_verified, bool), "data_migration_verified must be boolean")
    validation = app.get("release_validation", {})
    if release_ready and migration_verified:
        require(
            validation.get("status") == "verified",
            "release readiness requires release_validation.status='verified'",
        )
        validation_date = validation.get("date")
        require(
            isinstance(validation_date, str) and bool(validation_date),
            "release validation date is missing",
        )
        try:
            date_type.fromisoformat(validation_date)
        except ValueError:
            require(False, "release validation date must use ISO YYYY-MM-DD format")
        method = validation.get("method", "")
        require(
            isinstance(method, str)
            and "real-device" in method.lower()
            and "physical android" in method.lower(),
            "release readiness requires a maintainer-recorded physical Android device test",
        )
        scope_note = validation.get("scope_note", "")
        features = manifest.get("features", [])
        donor_features = [
            feature for feature in features
            if isinstance(feature, dict) and feature.get("owner") == "metrolist"
        ] if isinstance(features, list) else []
        donor_features_excluded = (
            bool(donor_features)
            and all(
                feature.get("status") in {
                    "candidate-not-integrated",
                    "scope-review",
                    "not-implemented",
                }
                for feature in donor_features
            )
        )
        require(
            isinstance(scope_note, str)
            and bool(scope_note.strip())
            and donor_features_excluded,
            "release validation requires a non-empty scope note and excludes unintegrated donor features in the feature ledger",
        )
    else:
        require(
            release_ready is False
            and migration_verified is False
            and validation.get("status") == "pending-verification",
            "unverified release gates must remain false with pending-verification status",
        )
    require(
        manifest["sources"]["bitchord"]["repository"] == "TeamBitChord/BitChord",
        "canonical BitChord repository changed",
    )
    require(
        manifest["sources"]["bitchord"]["ref"] == BITCHORD_PIN,
        "BitChord source pin changed",
    )
    require(
        manifest["sources"]["metrolist"]["repository"] == "MetrolistGroup/Metrolist",
        "canonical Metrolist donor repository changed",
    )
    require(
        manifest["sources"]["metrolist"]["ref"] == METROLIST_PIN,
        "Metrolist donor source pin changed",
    )
    require(
        manifest["sources"]["bitchord"]["role"] == "primary-android-base",
        "BitChord source must be marked primary",
    )
    require(
        manifest["sources"]["metrolist"]["role"] == "feature-donor-only",
        "Metrolist source must be marked donor-only",
    )

    allowed = {
        "retained",
        "duplicate-excluded",
        "candidate-not-integrated",
        "scope-review",
        "integrated",
        "partial",
        "not-implemented",
    }
    for feature in manifest["features"]:
        require(
            feature["status"] in allowed,
            f"unknown status for feature {feature['id']}",
        )
        if feature["status"] in {"integrated", "partial"}:
            implementation = feature.get("implementation")
            require(
                implementation is not None,
                f"{feature['id']} has no implementation path",
            )
            require(
                (ROOT / implementation).is_file(),
                f"implementation missing for {feature['id']}: {implementation}",
            )

    for file in (
        "LICENSE",
        "SOURCE.md",
        "THIRD-PARTY-NOTICES.md",
        "README.md",
        "docs/INTEGRATION.md",
        "docs/TESTING.md",
        "scripts/prepare_bitchord_base.py",
        "scripts/apply_hybrid_music_patches.py",
        "scripts/apply_hybrid_music_features.py",
        "scripts/apply_hybrid_music_update_channels.py",
        "scripts/apply_hybrid_music_whats_new.py",
        "scripts/apply_hybrid_music_complete_update.py",
        "scripts/upgrade_bitchord_toolchain.py",
        "scripts/ci_baseline_build.sh",
        "scripts/patch_indonesian_localization.py",
        ".github/workflows/baseline.yml",
        ".github/workflows/release.yml",
    ):
        require((ROOT / file).is_file(), f"required project file missing: {file}")
    require(has_gpl3(ROOT / "LICENSE"), "Hybrid Music project license is not GPL-3.0")

    workflow = (ROOT / ".github/workflows/baseline.yml").read_text(encoding="utf-8")
    require("upstream/bitchord" in workflow, "baseline must check out the BitChord source")
    require("upstream/metrolist" in workflow, "baseline must pin the Metrolist donor")
    require(":app:assembleProdRelease" in workflow, "baseline must build BitChord's app module")
    require(":androidApp:assembleFossRelease" not in workflow, "baseline still builds Metrolist as base")
    require("prepare_bitchord_base.py" in workflow, "BitChord preparation step is missing")

    prepare = (ROOT / "scripts/prepare_bitchord_base.py").read_text(encoding="utf-8")
    for token in (
        "com.zeein.hybridmusic",
        "Hybrid Music",
        "RELEASE_REPO",
        "hybrid_music_about",
        "hybrid_ui_mode",
        "SettingsCategory.ABOUT",
        "patch_indonesian_localization.py",
        "upgrade_bitchord_toolchain.py",
        "resValues = true",
        '"app/build.gradle.kts", "tv/build.gradle.kts", "wearos/build.gradle.kts"' ,
        "for locale_dir in sorted(app_res.glob(\"values-*\")):",
        "apply_hybrid_music_patches.py",
        "apply_hybrid_music_complete_update.py",
    ):
        require(token in prepare, f"BitChord preparation patch lacks {token}")

    require(
        "https://wa.me/6285864446855" in prepare,
        "About must use the maintainer-provided WhatsApp number",
    )
    require(
        'old_whatsapp = "https://wa.me/628132753301"' in prepare
        and 'text = text.replace(old_whatsapp, "https://wa.me/6285864446855", 1)' in prepare,
        "bootstrap must rewrite the obsolete WhatsApp URL before generating the About page",
    )
    for token in (
        "external HTTPS links visibility",
        "android.intent.action.VIEW",
        'android:scheme="https"',
    ):
        require(token in prepare, f"About external-link visibility patch lacks {token}")
    require(
        "manifest_source.count(old_queries) != 1" in prepare
        and "manifest_source.replace(old_queries, new_queries, 1)" in prepare
        and "manifest_source = replace_once(" not in prepare,
        "bootstrap manifest patch must not call helpers outside its own scope",
    )


    updater_patch = (ROOT / "scripts/apply_hybrid_music_patches.py").read_text(encoding="utf-8")
    for token in (
        "ardiyantoputramayfarlando2905-dot/hybrid-music",
        "mandatory GitHub asset checksum verification",
        "isValidSha256",
        "isSecureAssetUrl",
        "assetDigestAndUrlValidationFailClosed",
        "selection_test_file",
        "release asset selection fixtures must include valid GitHub integrity metadata",
        "assets without a valid SHA-256 are not selectable",
        "assets without HTTPS URLs are not selectable",
        "PackageInstaller.SessionParams",
        "HybridMusicInstallReceiver",
        "areSignerDigestsCompatible",
        "isNewerVersionCode",
        "DownloadState.Installing",
        "STATUS_PENDING_USER_ACTION",
        "STATUS_SUCCESS",
    ):
        require(token in updater_patch, f"Hybrid Music in-app updater patch is missing {token}")

    feature_patch = (ROOT / "scripts/apply_hybrid_music_features.py").read_text(encoding="utf-8")
    for token in (
        "patch_float_output(root)",
        "patch_audio_route_precision_truth(root)",
        "patch_output_status_accuracy(root)",
        "patch_lyrics_alignment(root)",
        "patch_two_minute_listening_milestone(root)",
        "handle final installer states in the TV updater dialog",
        "patch_manual_update_check(root)",
        "patch_custom_appearance(root)",
        "patch_hybrid_volume(root)",
        "patch_routines(root)",
        "patch_lock_screen_styles(root)",
        "patch_synced_lyrics_editor(root)",
        "patch_equalizer_basic_pro(root)",
        "patch_search_navigation(root)",
        "apply_hybrid_music_update_channels.py",
        "apply_hybrid_music_whats_new.py",
        "AppSettings.hybridVolume.collect",
        "AppSettings.setSeparateSearchTab",
        "PCM_24(\"24-bit PCM\")",
        "internal fun alignsRight",
        "automatic script and duet alignment",
        "twoMinuteMilestone",
        "hasReachedTwoMinuteMilestone",
        "listening_milestone_two_minutes",
        "showHybridVolume = fromPlayer && !fromQueue",
        "searchTabPosition",
        "model: String = Build.MODEL.orEmpty()",
        "manufacturer: String = Build.MANUFACTURER.orEmpty()",
        "deviceModel: String = Build.MODEL.orEmpty()",
        "deviceManufacturer: String = Build.MANUFACTURER.orEmpty()",
        "isVivoV23e",
        "LyricReffNavigator.nextTimeMs",
        "Hybrid routine settings import",
        "lock-screen style settings import",
        "content = content,\n    )\n}\n",
    ):
        require(token in feature_patch, f"Hybrid Music feature integration is missing {token}")
    require(
        feature_patch.count(
            "fun explicitPcm24RequestFallsBackWhenOnlySharedSinkAdvertisesPackedPcm24()"
        ) == 1,
        "PCM24 shared-route regression must be inserted exactly once",
    )
    require(
        'if "explicitPcm24RequestFallsBackWhenOnlySharedSinkAdvertisesPackedPcm24()" not in negotiator_tests:'
        in feature_patch,
        "PCM24 test insertion must be idempotent",
    )
    require(
        "The standard Media3 sink does not select packed PCM24 from direct" in feature_patch
        and "Priority 3B: Exclusive USB direct PCM24" not in feature_patch,
        "ordinary Media3 output must not select packed PCM24 from direct profiles",
    )
    require(
        "normal direct AudioTrack PCM24 profile fallback regressions" in feature_patch
        and "bluetoothHiResCodecRespectsExplicitPcm16Preference" in feature_patch
        and "Bluetooth missing Float32 sink fallback case" in feature_patch,
        "audio precision regressions must distinguish Media3 fallback from exclusive USB PCM24",
    )
    require(
        "effectiveLyricsTextAlignment" not in feature_patch
        and "LyricsTextAlignment.entries" not in feature_patch
        and "lyricsTextAlignment" not in feature_patch,
        "shared lyrics must not expose the removed manual alignment selector",
    )
    lyric_alignment_test = (ROOT / "integration/templates/LyricsTextAlignmentTest.kt").read_text(encoding="utf-8")
    require(
        "singleVoiceUsesItsScriptDirectionAutomatically" in lyric_alignment_test
        and "duetVoicesKeepTheirProviderAssignedPhysicalLanes" in lyric_alignment_test,
        "automatic lyric direction and duet lane regressions must be covered",
    )

    channel_patch = (ROOT / "scripts/apply_hybrid_music_update_channels.py").read_text(encoding="utf-8")
    for token in (
        "HybridUpdateChannel",
        "AppSettings.updateReleaseChannel.value",
        "findPhoneUpdate",
        "findTvUpdate",
        "HybridUpdateChannel.STABLE",
        "HybridUpdateChannel.PRE_RELEASE",
        "HybridUpdateChannel.BOTH",
        "releaseChannelsSelectStablePreReleaseOrBoth",
        "bothChannelPrefersStableWhenVersionNumbersTie",
        "hybrid_update_channel_stable",
    ):
        require(token in channel_patch, f"Hybrid Music update-channel patch is missing {token}")
    whats_new_patch = (
        ROOT / "scripts/apply_hybrid_music_whats_new.py"
    ).read_text(encoding="utf-8")
    for token in (
        "loadWhatsNewIfNeeded",
        "loadReleaseHistory",
        "releaseNotesFrom",
        "dismissWhatsNew",
        "whatsNewResolved",
        "import androidx.compose.foundation.rememberScrollState",
        "import androidx.compose.foundation.verticalScroll",
        "KEY_LAST_SHOWN_VERSION",
        "firstInstallTime",
        "Release metadata for",
    ):
        require(token in whats_new_patch, f"What's New integration is missing {token}")

    require(
        feature_patch.count(
            "val searchTabPosition by AppSettings.searchTabPosition.collectAsStateWithLifecycle()"
        ) == 2,
        "Search tab position must be observed in both SettingsSheet and MainActivity",
    )
    for template in (
        "integration/templates/CustomSyncedLyrics.kt",
        "integration/templates/LyricReffNavigator.kt",
        "integration/templates/LyricReffNavigatorTest.kt",
        "integration/templates/AudioOutputStatusTest.kt",
        "integration/templates/OutputRoutePrecisionTest.kt",
        "integration/templates/LyricsTextAlignmentTest.kt",
        "integration/templates/ListeningRecorderMilestoneTest.kt",
        "integration/templates/SyncedLyricsEditorActivity.kt",
        "integration/templates/WhatsNewReleaseNotesTest.kt",
    ):
        require((ROOT / template).is_file(), f"Hybrid Music feature template is missing: {template}")
    lyric_editor = (ROOT / "integration/templates/SyncedLyricsEditorActivity.kt").read_text(
        encoding="utf-8"
    )
    require("import com.music.bitchord.R" in lyric_editor, "synced lyrics editor must import the app R class")


    complete_patch = (
        ROOT / "scripts/apply_hybrid_music_complete_update.py"
    ).read_text(encoding="utf-8")
    for token in (
        "patch_playlist_file_import(root)",
        "PlaylistFileImporter.parse",
        "ActivityResultContracts.OpenDocument",
        "patch_daily_streak(root)",
        "MIN_STREAK_LISTENING_MS = 10 * 60_000L",
        "calculateListeningStreak(activeDays, today, todayListenedMs)",
        "patch_recap_branding(root)",
        'canvas.drawText("Hybrid Music"',
    ):
        require(token in complete_patch, f"complete update patch is missing {token}")
    for template in (
        "integration/templates/PlaylistFileImporter.kt",
        "integration/templates/PlaylistFileImporterTest.kt",
        "integration/templates/DailyListeningStreak.kt",
        "integration/templates/DailyListeningStreakTest.kt",
        "integration/templates/DailyStreakCard.kt",
        "integration/templates/HomeDailyStreakCard.kt",
        "integration/templates/StreakFireGlyph.kt",
        "integration/templates/ListeningRecorderAudibleTest.kt",
    ):
        require((ROOT / template).is_file(), f"complete update template is missing {template}")
    playlist_tests = (
        ROOT / "integration/templates/PlaylistFileImporterTest.kt"
    ).read_text(encoding="utf-8")
    require(
        "parsesCsvHeadersAndQuotedCommas" in playlist_tests
        and "parsesM3uExtInfAndPlainEntriesInOrder" in playlist_tests,
        "CSV/M3U import parser regressions must be covered",
    )
    streak_tests = (
        ROOT / "integration/templates/DailyListeningStreakTest.kt"
    ).read_text(encoding="utf-8")
    require(
        "keepsYesterdayStreakAliveBeforeTodaysFirstListen" in streak_tests
        and "resetsAfterMissedDayAndIgnoresFutureDates" in streak_tests
        and "calendarIsSundayFirstAndIncludesToday" in streak_tests
        and "dailyGoalRequiresAtLeastTenMinutes" in streak_tests
        and "returnsTodaysAccumulatedListeningForHomeProgress" in streak_tests
        and "turnsToAshOnThirdInactiveCalendarDayAndKeepsPreviousCount" in streak_tests
        and "fireRemainsRecoverableThroughSixthInactiveCalendarDay" in streak_tests
        and "tenMinuteRecoveryRestoresFireAndPreservesPriorStreakCount" in streak_tests
        and "resetsOnSeventhInactiveCalendarDay" in streak_tests
        and "listeningAfterFullResetStartsFromOne" in streak_tests,
        "daily streak ten-minute, calendar, ash, recovery and reset regressions must be covered",
    )
    require(
        "dailyStreakFireAnimation" in complete_patch
        and "setDailyStreakFireAnimation" in complete_patch
        and "dailyStreakFireAnimationEnabled" in complete_patch
        and "StreakFireGlyph.kt" in complete_patch,
        "Daily Streak animation must use a shared glyph and a persisted Home control",
    )
    audible_tests = (
        ROOT / "integration/templates/ListeningRecorderAudibleTest.kt"
    ).read_text(encoding="utf-8")
    require(
        "pausedOrBufferingPlaybackDoesNotCount" in audible_tests
        and "mutedOutputDoesNotCount" in audible_tests
        and "systemMutedOutputDoesNotCount" in audible_tests
        and "invalidVolumeDoesNotCount" in audible_tests,
        "audible-only daily streak sampling regressions must be covered",
    )
    precision_tests = (
        ROOT / "integration/templates/OutputRoutePrecisionTest.kt"
    ).read_text(encoding="utf-8")
    require(
        "normalUsbAudioTrackNeverSelectsPackedPcm24FromDirectProfile" in precision_tests
        and "normalAudioTrackNeverSelectsPackedPcm24FromSharedRouteAdvertisement" in precision_tests
        and "explicitFloatRequestUsesOnlyNegotiatedFloatOrTruthfulFallback" in precision_tests,
        "route precision must distinguish shared format advertisements from an opened sink",
    )
    feature_patch = (
        ROOT / "scripts/apply_hybrid_music_features.py"
    ).read_text(encoding="utf-8")
    require(
        "def patch_audio_route_precision_truth(root: Path)" in feature_patch
        and "Shared Media3 output never selects packed PCM24" in feature_patch
        and "OutputRoutePrecisionTest.kt" in feature_patch
        and "def patch_search_field_motion(root: Path)" in feature_patch
        and "LocalSearchFieldReduceMotion provides reduceSearchMotion" in feature_patch,
        "precision patch must reserve PCM24 for exclusive USB and install route regression tests",
    )
    complete_patch = (
        ROOT / "scripts/apply_hybrid_music_complete_update.py"
    ).read_text(encoding="utf-8")
    require(
        "def patch_daily_streak(root: Path)" in complete_patch
        and "ListeningRecorder.shouldRecordAudiblePlayback" in complete_patch
        and "DailyStreakCard.kt" in complete_patch
        and "HomeDailyStreakCard.kt" in complete_patch
        and "HomeDailyStreakState" in complete_patch
        and "ReplayStories.kt" in complete_patch,
        "complete patch must extend the existing audible recorder, streak and Replay branding",
    )

    release_workflow = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
    for token in (
        'default: "7.1.6"',
        "default: 168",
        "VERSION_CODE < 168",
        "Release date (UTC): $release_date",
        "Release channel: $release_channel",
        "### New Features",
        "### Improvements",
        "### Bug Fixes",
        "### Other Changes",
    ):
        require(token in release_workflow, f"release metadata/changelog generation is missing {token}")
    require(
        "https://wa.me/6285864446855" in release_workflow
        and "https://wa.me/628132753301" not in release_workflow,
        "release notes must use the current official WhatsApp contact",
    )

    toolchain = (ROOT / "scripts/upgrade_bitchord_toolchain.py").read_text(encoding="utf-8")
    for token in (
        'GRADLE_VERSION = "9.8.1"',
        'AGP_VERSION = "9.4.1"',
        'KOTLIN_VERSION = "2.5.0"',
        'COMPOSE_VERSION = "1.12.1"',
        'id("com.android.kotlin.multiplatform.library")',
        "androidLibrary",
        "distributionSha256Sum",
        'kotlin.directories += "../wearos/protocol"',
        'java.srcDir("../app/src/main/java"); kotlin.directories += "../app/src/main/java"',
        'java.srcDir("../app/src/debug/java"); kotlin.directories += "../app/src/debug/java"',
        'kotlin.directories += "protocol"',
        'compileSdk = 37',
    ):
        require(token in toolchain, f"toolchain migration is missing {token}")

    baseline_build = (ROOT / "scripts/ci_baseline_build.sh").read_text(encoding="utf-8")
    for token in (
        'cat > "$project_dir/keystore.properties" <<EOF',
        "storeFile=",
        "storePassword=",
        "keyAlias=",
        "keyPassword=",
        "trap cleanup_signing EXIT",
        "apksigner",
    ):
        require(token in baseline_build, f"baseline signing/verification setup is missing {token}")
    require(
        "ORG_GRADLE_PROJECT_storeFile" not in baseline_build,
        "baseline still passes signing only through unread Gradle project-property variables",
    )

    release_workflow = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
    for token in (
        "id: release_gate",
        "previous_fingerprint",
        "current_fingerprint",
        "steps.release_gate.outputs.publish_allowed != 'true'",
        "steps.release_gate.outputs.publish_allowed == 'true'",
    ):
        require(token in release_workflow, f"release workflow safety check missing {token}")
    for token in (
        "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",
        "actions/setup-java@b6effb05e454b25005698d916606bdc6ffcbf961",
        "gradle/actions/setup-gradle@e8fca55a592a1b6a1217db26eec54c8faaf5aceb",
        "android-actions/setup-android@be39fa834029ff78f1a44aa3bb0819b8fc2bd8fd",
        "actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9",
    ):
        require(token in workflow or token in release_workflow, f"Node 24 GitHub Action pin missing: {token}")

    if args.bitchord_dir:
        base = args.bitchord_dir.resolve()
        check_paths(
            base,
            (
                "settings.gradle.kts",
                "build.gradle.kts",
                "gradlew",
                "gradle/wrapper/gradle-wrapper.properties",
                "shared/build.gradle.kts",
                "sharedUi/build.gradle.kts",
                "tv/build.gradle.kts",
                "wearos/build.gradle.kts",
                "app/build.gradle.kts",
                "app/src/main/AndroidManifest.xml",
                "app/src/main/java/com/music/bitchord/MainActivity.kt",
                "app/src/main/java/com/music/bitchord/ui/screens/SettingsSheet.kt",
                "app/src/main/java/com/music/bitchord/data/AppUpdateChecker.kt",
                "app/src/main/res/values/strings.xml",
                "app/src/main/res/values-id/strings.xml",
                "sharedUi/src/commonMain/composeResources/values-id/strings.xml",
                "app/src/main/java/androidx/media3/decoder/ffmpeg/FfmpegAudioRenderer.java",
                "app/src/main/java/androidx/media3/decoder/ffmpeg/FfmpegLibrary.java",
                "app/src/main/java/com/music/bitchord/playback/PlaybackService.kt",
                "app/src/main/java/com/music/bitchord/playback/dsd/DsdExtractor.kt",
                "LICENSE",
            ),
            "BitChord",
        )
        app_gradle = (base / "app/build.gradle.kts").read_text(encoding="utf-8")
        require(
            'applicationId = "com.music.bitchord"' in app_gradle,
            "unexpected BitChord upstream applicationId; review identity patch",
        )
        require(
            'namespace = "com.music.bitchord"' in app_gradle,
            "unexpected BitChord upstream namespace",
        )
        lockscreen_lyrics = (
            base / "sharedUi/src/androidMain/kotlin/com/music/bitchord/ui/player/LockScreenNowPlaying.kt"
        ).read_text(encoding="utf-8")
        shared_lyrics = (
            base / "sharedUi/src/jvmSharedMain/kotlin/com/music/bitchord/ui/player/PlayerLyrics.kt"
        ).read_text(encoding="utf-8")
        require(
            "rememberLyricPlayhead(position)" in lockscreen_lyrics
            and "LyricsPanel(" in lockscreen_lyrics
            and "position.advancing" in lockscreen_lyrics
            and "adjustedLyricsSeekTarget" in lockscreen_lyrics,
            "lock-screen lyrics must reuse the active playhead, advancing state and shared seek offset",
        )
        require(
            "internal fun LyricsPanel(" in shared_lyrics
            and "internal fun rememberLyricPlayhead(position: PlaybackPosition)" in shared_lyrics,
            "main and lock-screen lyrics must share one synchronized panel/playhead implementation",
        )
        require(has_gpl3(base / "LICENSE"), "BitChord upstream license is not GPL-3.0")

    if args.metrolist_dir:
        donor = args.metrolist_dir.resolve()
        check_paths(
            donor,
            (
                "settings.gradle.kts",
                "androidApp/build.gradle.kts",
                "shared/src/commonMain/kotlin/com/metrolist/shared/recognition/ShazamRecognitionClient.kt",
                "shared/src/commonMain/kotlin/com/metrolist/shared/cast/CastSession.kt",
                "shared/src/commonMain/kotlin/com/metrolist/shared/backup/BackupDatabaseValidation.kt",
                "androidApp/src/main/kotlin/com/metrolist/android/ui/screens/settings/PlaylistImportScreen.kt",
                "shared/src/commonMain/kotlin/com/metrolist/shared/api/musicvideo/MusicVideoResolver.kt",
                "LICENSE",
            ),
            "Metrolist donor",
        )
        require(
            has_gpl3(donor / "LICENSE"),
            "Metrolist donor license is not GPL-3.0",
        )

    print(f"PASS: {len(manifest['features'])} documented feature decisions.")
    print("PASS: BitChord is the primary Android app base; Metrolist is donor-only.")
    print("PASS: single app/player invariants and GPL source notices are tracked.")
    if args.bitchord_dir and args.metrolist_dir:
        print("PASS: both pinned upstream source trees contain the reviewed integration targets.")
    if release_ready and migration_verified:
        print("GATE: release_ready=true and data_migration_verified=true by maintainer-confirmed Android device test.")
    else:
        print("GATE: release blocked; Android build, tests, migration, and device validation remain unverified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
