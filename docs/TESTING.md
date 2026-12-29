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

## Current results and limits

The source audit and patch generation can be run locally. This session did not complete the Android Gradle build, generated app unit tests, APK signing/verification, PackageInstaller flow or physical-device checks. Accordingly, the current candidate is not release-ready; do not treat source generation as proof of feature behavior. Device testing must cover upgrade detection versus fresh install, dismissal persistence, release-history offline/error states, playback continuity, and Android 13 install flow.

The requested Floating Island, lyrics story/video export, animated poster export, expanded recap/streak, and new Liquid Glass/navigation behavior have no functional implementation or passing tests in this candidate.
