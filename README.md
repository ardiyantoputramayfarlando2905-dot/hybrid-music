# Hybrid Music

**Hybrid Music** is an Android music player whose primary application foundation is **BitChord**. Metrolist is retained as a pinned source of selected features that can be adapted without introducing a second app shell or playback stack.

> **Current public release: v7.1.5 (versionCode 167).** The next Stable candidate is **v7.1.6 (versionCode 168)**. The maintainer-confirmed physical-device validation dated 2027-01-01 is recorded in `integration/feature-map.json`. The source build for the preceding code commit passed; CI is rechecking the current release-manifest and workflow updates. Permanent-key signing and certificate verification are still required before public publication.

## Primary foundation

The Android application is built from BitChord's Android app module. BitChord owns the default UI/UX, screen composition, navigation, playback service, MediaSession, queue, local library, download pipeline and playback lifecycle.

The installed application ID remains `com.zeein.hybridmusic` so a future release can update the existing Hybrid Music package when signed with the same permanent key. The source namespace stays `com.music.bitchord` to avoid breaking upstream source imports.

## Display options

- **BitChord** — the default native BitChord layout and component system, rebranded as Hybrid Music.
- **BitChord Glass** — optional enhanced translucent/Liquid Glass presentation. Platform capability checks keep the standard BitChord presentation as a fallback.

The display option is persisted and does not create another playback service or reset the current queue. Standard mode is the default to protect frame pacing and battery use on mid-range Android devices.

## Metrolist feature preservation

Metrolist is checked out as a donor, not compiled as another Gradle app. Its independent Gradle modules, player, MediaSession and queue are not combined with BitChord's equivalents.

Unique Metrolist capabilities are explicitly tracked before porting:
- Shazam recognition;
- DLNA, F-Cast and Sonos casting beyond the existing BitChord casting support;
- broad playlist import and Metrolist backup compatibility;
- selected music-video, lyric and playback behavior that fills a verified gap.

These donor items remain **not yet integrated** until a source-level port, dependency/license review and tests are complete. They are not described as shipped Hybrid Music features.

## BitChord capabilities retained by the base

The BitChord base already includes playback, lyrics, local music, downloads, queue management, crossfade, equalizer, casting, backup, AutoMix, bit-perfect USB output, lossless-source modules, karaoke/vocal processing and DSD playback. Their runtime and device compatibility must still be tested in the Hybrid Music package. A source file existing upstream is not proof of correct behavior on every device.

Hybrid Music offers 16-bit PCM, packed 24-bit PCM and 32-bit-float choices. The selectable 32-bit mode is IEEE-754 Float32, not 32-bit integer PCM. The standard Media3 path is limited to explicitly selected Float32 or PCM16; packed PCM24 and integer PCM32 are reserved for the separate exclusive USB path, after the DAC transport actually opens the requested format. Integer PCM32 is not a general Media3 output selection. Status is based on the active sink callback: an unknown encoding remains “not confirmed”, and a lower actual encoding is shown as a fallback. Vivo V23e V2116 retains its built-in speaker safety guard. Route-specific behavior still requires physical-device tests.

When Search is kept as a bottom tab, its position can be adjusted among the navigation tabs without moving it to the top bar. The lock screen reuses the same timed lyric panel and playhead state as the in-app player; active-line highlighting, scrolling, lyric offset and seek targets share the same source rather than creating a second renderer.

Single-voice lyric alignment follows script direction automatically, while duet voices retain the provider-assigned lanes. An animated two-minute listening milestone remains based on accumulated playback time and does not change the existing play-count rules.

Music playback retains BitChord's existing addon, opt-in JioSaavn and YouTube Music source integrations and their quality negotiation. No additional unverified provider or duplicate resolver is introduced; availability and delivered quality remain subject to the upstream services and device/network conditions.

The existing playlist-import dialog also accepts CSV and M3U/M3U8 files. File entries are parsed in order and passed through the same track matcher and playlist-creation flow as the existing Spotify importer. YouTube Music and Apple Music playlist-link import are not added by this change.

## Hybrid Music identity and community

Hybrid Music is developed and maintained by **Putra Mayfarlando Ardiyanto**.

- WhatsApp: https://wa.me/6285864446855
- WhatsApp Channel: https://whatsapp.com/channel/0029VbDXay93mFY9Aupwqg0O
- WhatsApp Group: https://chat.whatsapp.com/LYQPjhyIRtM2hRM9gGmlWj?s=cl&p=a&iam=2
- Telegram: https://t.me/its_kaeldraven
- Instagram: https://www.instagram.com/archen_rcj0

The in-app settings include **Tentang Hybrid Music**, with maintainer details and official links. Upstream copyright and contributor attribution remain in source and legal notices.


## In-app update channels

The in-app updater checks this repository's GitHub Releases feed. In Settings, choose **Stable**, **Pre-release**, or **Both**. The saved selection applies to both the automatic check at startup and the manual Check for updates action. **Both** scans both release types and offers the newest compatible version; when stable and pre-release entries have the same version, the stable release wins. The default is **Both** so neither release channel is excluded.

APK downloads still require the published SHA-256 digest, matching package identity, a higher versionCode and a compatible installed signing certificate before Android's installer is opened.

The updater reports Android's final PackageInstaller result instead of treating download completion as installation success. The existing app remains installed unless Android completes the replacement successfully; failed installs retain the downloaded APK and surface the installer failure.

The updater also provides a version-aware What's New panel after an app upgrade and a recent release history in About. Release notes are read from the same GitHub Releases feed; unavailable metadata is shown as an explicit fallback. The maintainer-confirmed physical-device test attestation dated 2027-01-01 is recorded for the current release candidate. Automated source audit, unit tests, production build, permanent signing and APK integrity checks remain required before publication.

## Feature status for the current candidate

The What's New integration remains partial until its generated Android source passes build and unit validation. This candidate extends the existing persisted listening totals with a Home Daily Streak card (current/best streak and today's 10-minute progress) plus a Sunday-first activity calendar covering about five to six weeks. A day qualifies at 10 minutes, the existing yesterday grace period remains, and the same ListeningStats monthly buckets stay authoritative. Paused/buffering playback, app-muted volume, Android music-stream mute and zero-volume remote receivers are excluded by its sampler. It also updates Replay story header, poster, export destination and lyrics share-card branding. The listening ledger remains the source of truth; the fire lifecycle uses local calendar dates (active on days 0–2, ash with recovery on days 3–6, full reset from day 7), and the Home fire-animation switch is persisted separately from tracking. Generated-source CI and device validation for this change remain pending. The maintainer's 2027-01-01 physical-device validation applies to the previously tested release candidate, not to these new changes. The Floating Island, the expanded three-layout/four-ratio Lyrics Story Creator, Animated Music Poster, Apple Music/YouTube Music playlist-link import and global Liquid Glass/navigation enhancements are not implemented in this branch. Existing BitChord Glass, lock-screen lyric rendering and swipe navigation are retained. See [the feature ledger](docs/INTEGRATION.md) for precise status and release gates.

## Build and release

GitHub Actions checks the exact pinned BitChord and Metrolist source revisions, prepares BitChord as Hybrid Music, runs Android unit tests and builds signed production APK candidates. Baseline artifacts use a temporary CI key and **cannot update an installation signed with the permanent release key**.

The manual release workflow verifies the permanent keystore certificate against the latest published APK and checks that the new versionCode is higher. The 2027-01-01 maintainer validation is recorded in the release manifest. The next release must use v7.1.6 / versionCode 168, exceeding the latest public v7.1.5 / 167 release. Public publishing still requires the current source audit, Android tests, production build, permanent-key certificate verification, APK identity/signature checks and explicit publish-mode confirmation.

JavaScript-based GitHub Actions are pinned to Node.js 24-compatible revisions. The maintainer's device/migration validation is recorded. The fresh baseline CI run after the manifest update, permanent-key signing and release-candidate verification must still complete before publication.

## License

Hybrid Music is distributed under **GNU General Public License v3.0 (GPL-3.0)**. Keep all upstream copyright notices, contributor credits and third-party licenses. See [LICENSE](LICENSE), [SOURCE.md](SOURCE.md) and [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
