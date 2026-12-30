# Candidate testing status

The current branch targets Hybrid Music `7.1.3` / versionCode `165`. The last published release verified from GitHub is `v7.1.2` / versionCode `164`.

## Checks available in this repository

- Source architecture and integration audit:
  `python3 scripts/verify_integration.py --bitchord-dir upstream/bitchord --metrolist-dir upstream/metrolist`
- Prepare the pinned BitChord checkout and generate Hybrid Music patches:
  `python3 scripts/prepare_bitchord_base.py upstream/bitchord`
- The baseline GitHub workflow runs source audit, shared JVM tests, app unit tests and production APK assembly.
- The release workflow checks package ID, version name/code, signing certificate, APK integrity/alignment and release assets.

## What's New tests

`integration/templates/WhatsNewReleaseNotesTest.kt` is copied into the generated Android app test source set. It covers release metadata parsing, published fields, draft filtering and malformed tags. The source patcher also reports whether it added the automatic upgrade prompt and About history UI.

## New playlist and streak tests

The complete-update patch copies PlaylistFileImporterTest.kt and DailyListeningStreakTest.kt into the Android unit-test source set. The parser tests cover quoted CSV fields, semicolon-delimited CSV, M3U #EXTINF metadata, plain M3U entries, ordering and invalid/empty files. The streak tests cover the yesterday grace period, resets after a missed day, the longest run and future-date exclusion. The Replay streak reads the existing daily listening totals and counts a day after at least one minute of audible playback.

## Current results and limits

The source audit and patch generation can be run locally. This session has not completed the Android Gradle build, generated app unit tests, APK signing/verification, PackageInstaller flow or physical-device checks. Accordingly, source generation is not proof of build success or runtime behavior. The PR's GitHub Actions run must pass the pinned-source audit, shared tests, app unit tests and production build before its generated Kotlin changes can be considered build-verified.

The Floating Island, expanded Lyrics Story Creator layouts/ratios/backgrounds, animated Music Poster studio, Apple Music and YouTube Music playlist-link import, global Liquid Glass treatment and elastic navigation enhancement are not implemented in this branch. The upstream lyrics share sheet already supports still-image and synchronized MP4 sharing; this PR does not claim to add that existing capability. Physical Android testing is still required for the finished APK, overlay permissions when added in a later change, audio routes and device-specific behavior.
