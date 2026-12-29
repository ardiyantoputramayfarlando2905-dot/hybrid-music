# Source and attribution

Hybrid Music is built from two GPL-3.0 Android music-player projects. **BitChord is the sole application base**; Metrolist is a pinned donor for selected features that are not already provided by BitChord.

## Primary application base — BitChord

- Upstream: https://github.com/TeamBitChord/BitChord
- Pinned source commit: `7709344e7a1210945693155a7d61649e04b7bb0e` (BitChord 1.12)
- License: GNU GPL v3.0
- Application module: `:app`
- Installed application ID after Hybrid Music preparation: `com.zeein.hybridmusic`
- Source namespace intentionally remains `com.music.bitchord` for the upstream source's generated Android `R` and `BuildConfig` references.
- Hybrid Music uses BitChord's UI, Compose screens, navigation, playback service, MediaSession, queue, local library, downloads and playback controller as its foundation.

## Feature donor — Metrolist

- Upstream: https://github.com/MetrolistGroup/Metrolist
- Pinned source commit: `b3a0193e94ffef7a6ddfdfdb2ad561d581999a6f`
- License: GNU GPL v3.0
- Metrolist is not included as a Gradle application/module. Its independent `:shared` module and Android application are not merged with BitChord's modules because both projects own incompatible application shells, dependency graphs and module names.
- Candidate donor systems include Shazam recognition, DLNA/F-Cast/Sonos casting, broad playlist import, Metrolist backup compatibility and selected music-video/lyrics behavior. Each is tracked in `integration/feature-map.json` and must be ported to BitChord's interfaces before being called integrated.

## Hybrid Music application identity

- Display name: **Hybrid Music**
- Application ID: `com.zeein.hybridmusic`
- Current public release: `7.1.2`, versionCode `164`
- Next release candidate default: `7.1.3`, versionCode `165` (subject to signing, build, data-migration and device-test gates)
- The Android namespace stays upstream-compatible; the application ID, launcher name, updater repository and release asset prefix are adapted by `scripts/prepare_bitchord_base.py`.
- Release updates are checked from this repository: https://github.com/ardiyantoputramayfarlando2905-dot/hybrid-music

## UI identity and presentation modes

- Default: native BitChord layout and component hierarchy, rebranded as Hybrid Music.
- Optional mode: BitChord Glass treatment, selectable in Settings → Appearance. Its rendering is gated by Android support; the standard BitChord presentation remains available as the low-overhead fallback.
- Auvalys/Auralys is a visual inspiration reference only. No proprietary source code, artwork, or assets are copied.
- The current source adds a partial What's New/release-history integration candidate. The requested Floating Island, Lyrics Story Generator, Animated Music Poster, expanded recap/streak, and new global glass/navigation effects remain unimplemented or partial as recorded in `integration/feature-map.json`.

## Licensing and source delivery

- Preserve the upstream GPL-3.0 license files, copyright notices and contributor credits.
- Preserve notices for separately licensed native libraries, models, fonts and other third-party assets.
- Every public APK must be accompanied by the corresponding source archive and third-party notices.
- Do not imply endorsement by MetrolistGroup, TeamBitChord, YouTube or Google.
