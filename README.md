# Hybrid Music

**Hybrid Music** is an Android music player whose primary application foundation is **BitChord**. Metrolist is retained as a pinned source of selected features that can be adapted without introducing a second app shell or playback stack.

> **Current public release: v7.1.2 (versionCode 164).** The v7.1.3 candidate (versionCode 165) has maintainer-confirmed physical Android installation, normal operation, and upgrade/data-migration verification dated 2026-12-30, with no bugs reported. The final source revision still must pass its GitHub Actions source audit, Android tests/build, signing and APK integrity checks before a public v7.1.3 release.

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

Hybrid Music's output selector offers 16-bit PCM, packed 24-bit PCM and 32-bit float. Output negotiation uses active direct profiles and route capabilities, with a clear PCM16 fallback when a device cannot open the requested format. The Vivo V23e (V2116) uses a conservative non-float phone-output path; actual device testing remains part of release validation. Hybrid Volume is available both in Settings and the player's overflow menu.

When Search is kept as a bottom tab, its position can be adjusted among the navigation tabs without moving it to the top bar. Lock-screen lyrics reuse the shared synchronized lyric panel and highlight behavior, with a refined text gutter.

The shared lyric panel offers saved left, center and right alignment choices in both the player and lock-screen lyrics; duet lyrics preserve their automatic left/right voice lanes. An animated two-minute listening milestone appears after 120 seconds of audible playback and remains on the same track through pauses, without changing the existing play-count rules.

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

The updater also provides a version-aware What's New panel after an app upgrade and a recent release history in About. Release notes are read from the same GitHub Releases feed; unavailable metadata is shown as an explicit fallback. The maintainer has confirmed physical-device testing of the v7.1.3 candidate; automated source audit, unit tests, production build, signing and APK integrity checks must still pass before publication.

## Feature status for the current candidate

The What's New integration remains partial until its generated Android source passes build and unit validation. This branch adds CSV/M3U playlist-file import, a daily listening streak derived from persisted audible-listening totals, a seven-day Replay grid and Hybrid Music branding on Replay/lyrics share artwork. These additions still require the CI build and unit tests to pass. The Floating Island, the expanded three-layout/four-ratio Lyrics Story Creator, Animated Music Poster, Apple Music/YouTube Music playlist-link import and global Liquid Glass/navigation enhancements are not implemented in this branch. Existing BitChord Glass, lock-screen lyric rendering and swipe navigation are retained. See [the feature ledger](docs/INTEGRATION.md) for precise status and release gates.

## Build and release

GitHub Actions checks the exact pinned BitChord and Metrolist source revisions, prepares BitChord as Hybrid Music, runs Android unit tests and builds signed production APK candidates. Baseline artifacts use a temporary CI key and **cannot update an installation signed with the permanent release key**.

The manual release workflow verifies the permanent keystore certificate against the latest published APK and checks that the new versionCode is higher. The maintainer-confirmed data-migration gate is recorded for v7.1.3; public publishing still requires the current pinned-source audit, Android unit tests, production build, APK identity/signature checks, and explicit publish-mode confirmation.

JavaScript-based GitHub Actions are pinned to Node.js 24-compatible revisions. The migration verification is recorded for v7.1.3 based on maintainer confirmation. Public publication remains blocked until the automated build and release-integrity checks pass.

## License

Hybrid Music is distributed under **GNU General Public License v3.0 (GPL-3.0)**. Keep all upstream copyright notices, contributor credits and third-party licenses. See [LICENSE](LICENSE), [SOURCE.md](SOURCE.md) and [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
