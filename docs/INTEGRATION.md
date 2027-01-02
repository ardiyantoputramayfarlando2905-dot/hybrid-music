# Integration and feature ledger

## Architecture

**BitChord is the primary Android application base.** Metrolist is a feature donor only; it is not compiled or bundled as a second application.

Runtime invariants:
- one installed application ID: `com.zeein.hybridmusic`;
- one BitChord application shell and navigation graph;
- one playback service, MediaSession, queue, cache and persistence owner;
- one audio output pipeline;
- Metrolist code is ported only where it fills a verified functional gap;
- never copy a second playback service, queue, download manager or settings database into the app.

The two upstream projects have different Gradle module names, Kotlin package structures and dependency graphs. Merging their roots directly would create module and runtime ownership conflicts. Metrolist features must be adapted to BitChord's existing contracts.

## UI/UX

| Mode | Status | Behavior |
|---|---|---|
| BitChord | Default | Uses BitChord's screen composition, navigation, components, typography, motion and layout. Rebranded as Hybrid Music. |
| BitChord Glass | Optional | Uses the same BitChord screens with its translucent/Liquid Glass rendering when the platform supports it. |
| Unsupported glass devices | Fallback | Standard BitChord presentation remains available; Glass is not forced on unsupported API levels. |

The selector is in Settings → Appearance. Standard BitChord mode is the default to reduce additional GPU work; users can opt into the enhanced glass treatment.

Auvalys/Auralys is a design inspiration reference, not a source-code or asset dependency.

## Feature ledger

| Capability | Canonical owner | Hybrid status | Notes |
|---|---|---|---|
| App shell, navigation, screens, Compose components | BitChord | Retained as primary base | Not a Metrolist renderer with recolored surfaces |
| Playback service, MediaSession, queue and playback lifecycle | BitChord | Retained as primary base | Do not add a second player |
| Lyrics, library, artwork, downloads, local playback | BitChord | Retained as primary base | Consider Metrolist variants only when they fill a verified gap |
| Crossfade and equalizer | BitChord | Retained as primary base | One DSP/output pipeline |
| Google Cast and Listen Together | BitChord | Retained as primary base | Additional Metrolist cast protocols remain donor candidates |
| DSD/DSF/DFF/DST | BitChord | Retained in base | Validate actual playback and supported formats on devices |
| AutoMix / loop mixing | BitChord | Retained in base | Verify model download, thermal and memory behavior |
| Bit-perfect USB output | BitChord | Retained in base | Requires compatible USB DAC and exclusive-output tests |
| Karaoke / vocal processing | BitChord | Retained in base | Verify JNI, ONNX model licensing, ABI coverage and memory budget |
| Lossless source modules | BitChord | Retained in base | Report actual codec/bit depth/sample rate; no invented lossless labels |
| DLNA / F-Cast / Sonos | Metrolist | Candidate, not integrated | Port discovery, session and device control to BitChord casting contracts |
| Shazam recognition | Metrolist | Candidate, not integrated | Adapt audio capture, permissions, lifecycle and requests |
| Broad playlist import | Metrolist | Candidate, not integrated | Preserve supported clients/services, ordering and duplicate semantics |
| CSV/M3U file import | Hybrid Music | Partial | Selects CSV or M3U/M3U8, preserves parsed order and uses the existing Spotify track matcher and playlist-creation path. Apple Music and YouTube Music link import are still pending. |
| Metrolist backup compatibility | Metrolist | Candidate, not integrated | Map playlists, likes, history and settings without overwriting BitChord state |
| Additional Metrolist video/lyrics behavior | Metrolist | Scope review | Avoid duplicate resolver and presentation pipelines |
| Display mode selector | Hybrid Music | Integrated by preparation patch | Standard BitChord and optional BitChord Glass |
| Hybrid in-app updates | Hybrid Music | Partial; CI and device verification pending | Checks stable/pre-release release feeds, accepts only uploaded HTTPS APK assets with a valid 64-character SHA-256 and positive size, verifies the downloaded bytes, package ID, increasing versionCode and installed signing certificate, then reports PackageInstaller completion. The cached APK is removed only after confirmed success. |
| What's New and release history | Hybrid Music | Partial; baseline build passed, dedicated updater verification pending | Uses the existing updater's GitHub Releases feed. It shows the installed version's notes after an upgrade, records dismissal by version, provides a fallback when metadata is missing, and exposes recent release history in About. Baseline run #172 passed the source audit and production APK build; dedicated unit, installer and updater checks remain outstanding. |
| Shared SearchField motion | Hybrid Music | Source patch merged; baseline build passed, visual verification pending | Search and clear actions use spring press-squash, placeholder/clear transitions expand/fade, and the shared field animates size changes. It consumes the existing AppSettings.reduceAnimation preference through a composition local. Existing tab-pill glide, player and origin-aware menu motions are retained. The full requested interaction catalogue and global Liquid Glass redesign are not complete. |
| PCM output precision | Hybrid Music | Source patch merged; baseline build passed, physical-route verification pending | The standard Media3 sink negotiates Float32 only when explicitly selected, otherwise PCM16. Packed PCM24 and integer PCM32 remain exclusive-USB-only and require the actual USB sink to open that encoding. The active sink callback, not a static profile or assumed mixer rate, determines reported format; an unknown actual format remains unconfirmed. |
| Lock-screen lyric synchronization, automatic alignment and duet lanes | BitChord base + Hybrid Music audit | Shared source path retained; baseline build passed, targeted visual verification pending | Lock-screen and main-player screens call the same LyricsPanel/playhead state; script-direction alignment, timed highlighting, scrolling/seek offsets and duet lanes are shared. This preserves one renderer/state owner rather than introducing a second lyrics system. |
| Two-minute listening milestone | Hybrid Music | Retained; baseline build passed, visual animation verification pending | The indicator still activates after 120 seconds of audible playback and survives pauses on the same track without changing play-count rules. Its updated visibility animation follows the reduced-motion setting; CI and visual validation are pending. |
| Vivo V23e audio compatibility | Hybrid Music | Integrated by feature patch; device validation pending | Model V2116 avoids Float32 on the built-in phone route and conservatively uses PCM16. Actual speaker/USB route reporting still needs device verification. |
| Manual update check | Hybrid Music | Integrated by feature patch | Adds a check action in About without removing startup checking |
| Update release channels | Hybrid Music | Integrated by update-channel patch | Saves Stable / Pre-release / Both; the same choice drives automatic and manual checks. Both considers both release types and selects the newest compatible version, preferring Stable on a version tie. |
| Custom font and accent appearance | Hybrid Music | Integrated by feature patch | Imports TTF/OTF privately; supports accent, Glass/Solid and bold-text choices |
| Listening routines and Hybrid Volume | Hybrid Music | Integrated by feature patch | Applies EQ, playback speed and app gain; app gain does not alter Android system volume and is adjustable from the player overflow menu |
| Synced lyrics editor and Ke Reff | Hybrid Music | Integrated by feature patch | Edits LRC, inserts playback timestamps, saves custom per-track lyrics and jumps to a marked/repeated section |
| Lock-screen styles | Hybrid Music | Integrated by feature patch | Cinema, Vinyl, Poster, Minimal, Giant and a Custom mode built from clock/artwork controls |
| Equalizer Basic/Pro | BitChord | Integrated by feature patch | Labels the existing tone-pad and seven-band modes; keeps the same DSP |
| Search navigation placement | Hybrid Music | Integrated by feature patch | Search can remain in the bottom navigation and be positioned at any of its five slots; the existing combined top-bar option remains available |
| Swipe tabs and smooth transitions | BitChord | Retained in primary base | Horizontal tab-bar dragging and spring transitions are already present, with reduced-motion support |
| Floating Island | Hybrid Music | Not implemented | No overlay service, MediaSession control surface, permission flow or fallback mini-player was added. |
| Lyrics Story Generator | Hybrid Music | Partial | The upstream lyrics share sheet already renders still cards and synchronized MP4 clips. The requested expanded creator with Focus/Lyrics/Player Card layouts, four aspect ratios and Glass/Solid/Blur/Gradient backgrounds is not implemented. |
| Animated Music Poster | Hybrid Music | Not implemented | No poster studio or shared image/video rendering pipeline was added. |
| Daily listening streak on Home and Replay calendar | Hybrid Music | Lifecycle patch merged; baseline audit/build passed; maintainer release-candidate device validation recorded | Uses the same persisted monthly ListeningStats buckets and single audible PlaybackService recorder. A day qualifies after 10 minutes; the flame is active on local-date gaps 0–2, ash on gaps 3–6, recovers after another 10-minute qualifying listen, and fully resets at gap 7. The previous count is preserved during recovery. The Home fire-animation switch is persisted separately, and system Reduce Motion suppresses animation without changing tracking. Paused/buffering playback, app-muted output, Android media-stream mute and zero-volume remote receivers are excluded. Persistence remains local; no backend streak service is present. Baseline run #172 passed source audit and Android production APK build. The 2027-01-02 maintainer attestation records physical-device verification for the tested production candidate; it does not claim an exhaustive USB-DAC or audio-route matrix. |
| Global Liquid Glass enhancement | Hybrid Music | Not implemented | Existing optional BitChord Glass mode remains; the requested additional global material treatment was not added. |
| Liquid Glass navigation enhancement | Hybrid Music | Not implemented | Existing BitChord swipe and spring navigation remain; capsule/elastic indicator changes and their validation were not added. |
| Replay and lyrics share branding | Hybrid Music | Source patch merged; baseline build passed, visual/export verification pending | Changes the Replay story header, poster, export folder/filename and lyrics share-card wordmark to Hybrid Music; keeps application identity, upstream mark artwork and attribution text intact. |
| Music source resolver | BitChord | Retained in primary base | Keep addon, opt-in JioSaavn and YouTube Music integrations and existing quality negotiation; do not add a second resolver or unverified provider |
| About Hybrid Music identity and links | Hybrid Music | Integrated by preparation patch | Upstream legal attribution remains intact |
| Indonesian localization | Hybrid Music | Partial | Existing Indonesian resources are retained; known English fall-through strings and product references are patched and require full locale review |
| Chord display, ambient mode, poster export, tempo/pitch controls | Auvalys-inspired | Future candidates | Require licensed data/assets and performance testing |

The ledger distinguishes upstream source availability from a successful Hybrid Music port.

The source audit found the existing addon, JioSaavn and YouTube Music integrations already use BitChord's source resolver and quality negotiation. This change preserves those paths and adds no new provider or dependency; provider quality and availability remain dependent on each upstream service and require device/network validation.

## Localization

The Android resource layer and Compose Multiplatform resource layer both require Indonesian translations. The preparation script rebrands product references across string resources and fixes identified English fall-through labels in the Indonesian shared UI resources. Review every Indonesian resource group and run locale/resource tests whenever upstream pins change; changing the Settings title alone is not sufficient.

## Data migration and compatibility gate

The latest public Stable release is v7.1.6 (versionCode 168), published on 2027-01-01 from release commit `5121184479c741ed8da4131e8ca7e4efb9587bb724f26c8ffda25e57d922717c`. The current `main` commit is newer: `c4e844229c5e2b40ceb7f9968cbb6df796cd3e32a3ba3f5dd1153caf37cde877`, which merges the Daily Streak fire-lifecycle update. Baseline workflow run `53301348266` (#172) completed successfully on that current commit: the pinned-source audit and Android production APK build both passed.

On 2027-01-02, the maintainer recorded real-device validation of the verified production release candidate using the maintainer's own physical Android smartphone. The maintainer reports that application installation, data migration, playback, audio output, user interface and application functionality were tested directly on the device, with no blocking errors, crashes or critical issues observed. Accordingly, `release_ready` and `data_migration_verified` are JSON `true`, and `release_validation.status` is `"verified"` in `integration/feature-map.json`. This is a maintainer-provided hardware-test attestation, not a test independently performed by this documentation update.

The attestation approves the verified candidate for public Stable distribution, but it does not change the already-published v7.1.6 APK or tag. A subsequent Stable release must use a versionCode higher than 168 and run the release workflow against the exact candidate commit. Publishing still requires the workflow's fresh production build, permanent-keystore match against the prior public release, APK identity/signature/alignment checks, versionCode check and explicit publish-mode confirmation. Keep normal backups and do not delete old database files during an upgrade. The feature ledger remains authoritative: release approval does not turn partial or unimplemented items into shipped features.

## Release gates

The public release workflow requires all of the following:

1. Both manifest gates are JSON booleans set to `true`.
2. `release_validation.status` is `verified`, its date is a valid ISO date, and its method records real-device testing on physical Android hardware.
3. The validation scope note is non-empty, and all Metrolist donor features remain explicitly excluded by their statuses in the feature ledger.
4. Pinned-source audit, Android unit tests and the production APK build pass.
5. The release APK has the expected package identity, alignment and valid signature; the configured permanent signing certificate matches the previous public release.
6. The new versionCode is higher than the previous published version, and the workflow's manual device-test confirmation is enabled for publish mode.
7. GPL and third-party notices are included for the exact built source revision.

The feature ledger remains authoritative about individual feature completeness. A release approval does not convert `candidate-not-integrated`, `scope-review` or `partial` items into shipped features. In particular, Metrolist donor candidates, incomplete Indonesian localization, pending feature-specific updater CI/device-install verification and route-specific audio validation not covered by the maintainer's device test must remain accurately disclosed and must not be advertised as completed.

A source-audit pass is not a build pass, and a build pass is not a device-test pass. For current `main`, baseline run #172 passed both the pinned-source audit and Android production APK build; the maintainer's 2027-01-02 physical-device and data-migration attestation is recorded separately in the release manifest. The latest public Stable tag remains v7.1.6, which predates the current main commit. A subsequent release still requires the dedicated release workflow to pass permanent-signing compatibility, APK and version checks, plus explicit maintainer confirmation before publishing.
