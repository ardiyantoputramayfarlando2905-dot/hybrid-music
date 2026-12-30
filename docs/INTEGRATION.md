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
| What's New and release history | Hybrid Music | Partial; candidate build/device verification pending | Uses the existing updater's GitHub Releases feed. It shows the installed version's notes after an upgrade, records dismissal by version, provides a fallback when metadata is missing, and exposes recent release history in About. |
| PCM output precision | Hybrid Music | Source patch revised; CI and physical-route verification pending | The standard Media3 sink negotiates Float32 or PCM16 only. The separate exclusive USB path can send packed PCM24 or integer PCM32 only when the connected DAC descriptors and transport confirm support. Active AudioTrack/bit-perfect status is the source of truth; static device profiles and assumed 48 kHz mixer rates are not treated as measured output. |
| Automatic lyrics alignment and duet lanes | Hybrid Music | Source patch revised; CI and visual regression verification pending | Main-player and lock-screen lyrics share one panel. Single-voice text follows script direction automatically; duet lanes remain provider-assigned. The manual Left/Center/Right selector and its preference are removed. |
| Two-minute listening milestone | Hybrid Music | Retained; animation revision pending verification | The indicator still activates after 120 seconds of audible playback and survives pauses on the same track without changing play-count rules. Its updated visibility animation follows the reduced-motion setting; CI and visual validation are pending. |
| Vivo V23e audio compatibility | Hybrid Music | Integrated by feature patch; device validation pending | Model V2116 avoids Float32 on the built-in phone route and falls back through advertised packed 24-bit to PCM16 |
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
| Expanded Recap and Streak | Hybrid Music | Partial | Adds a current/best streak calculation from the existing persisted daily audible-listening totals (one-minute daily threshold) and a seven-day Replay visualization. Full period recaps, local data controls and expanded shareable recap layouts remain pending. |
| Global Liquid Glass enhancement | Hybrid Music | Not implemented | Existing optional BitChord Glass mode remains; the requested additional global material treatment was not added. |
| Liquid Glass navigation enhancement | Hybrid Music | Not implemented | Existing BitChord swipe and spring navigation remain; capsule/elastic indicator changes and their validation were not added. |
| Replay and lyrics share branding | Hybrid Music | Integrated by complete-update patch | Changes the share poster and lyrics card brand text to Hybrid Music while preserving package and application identity |
| Music source resolver | BitChord | Retained in primary base | Keep addon, opt-in JioSaavn and YouTube Music integrations and existing quality negotiation; do not add a second resolver or unverified provider |
| About Hybrid Music identity and links | Hybrid Music | Integrated by preparation patch | Upstream legal attribution remains intact |
| Indonesian localization | Hybrid Music | Partial | Existing Indonesian resources are retained; known English fall-through strings and product references are patched and require full locale review |
| Chord display, ambient mode, poster export, tempo/pitch controls | Auvalys-inspired | Future candidates | Require licensed data/assets and performance testing |

The ledger distinguishes upstream source availability from a successful Hybrid Music port.

The source audit found the existing addon, JioSaavn and YouTube Music integrations already use BitChord's source resolver and quality negotiation. This change preserves those paths and adds no new provider or dependency; provider quality and availability remain dependent on each upstream service and require device/network validation.

## Localization

The Android resource layer and Compose Multiplatform resource layer both require Indonesian translations. The preparation script rebrands product references across string resources and fixes identified English fall-through labels in the Indonesian shared UI resources. Review every Indonesian resource group and run locale/resource tests whenever upstream pins change; changing the Settings title alone is not sufficient.

## Data migration and compatibility gate

The maintainer confirmed on 2026-12-30 that the exact v7.1.3 candidate (versionCode 165) was installed and operated on a physical Android device, including the upgrade/data-migration path, and that the tested application worked normally with no bugs observed. Accordingly, `release_ready` and `data_migration_verified` are recorded as JSON `true`, with `release_validation.status: "verified"`. This is a maintainer attestation, not an independent test performed by this repository review. The final source revision must still pass the pinned-source audit, Android unit tests, production build, signing and APK integrity checks before publication.

Keeping the same application ID alone does not prove that an existing Hybrid Music installation can be upgraded safely. The current v7.1.3 verification record reflects the maintainer's confirmation that the candidate upgrade/data-migration test was completed on physical Android hardware. For future releases or migration changes, repeat the upgrade-install test with the permanent signing key and verify playlists, likes, listening history, settings and backups. Old database files must not be deleted as part of migration. Update the validation date and attestation only after the exact candidate is actually tested; never mark a gate true merely to make CI pass.

## Release gates

The public release workflow requires all of the following:

1. Both manifest gates are JSON booleans set to `true`.
2. `release_validation.status` is `verified`, its date is a valid ISO date, and its method records real-device testing on physical Android hardware.
3. The validation scope note explicitly discloses Metrolist donor features that remain unintegrated.
4. Pinned-source audit, Android unit tests and the production APK build pass.
5. The release APK has the expected package identity, alignment and valid signature; the configured permanent signing certificate matches the previous public release.
6. The new versionCode is higher than the previous published version, and the workflow's manual device-test confirmation is enabled for publish mode.
7. GPL and third-party notices are included for the exact built source revision.

The feature ledger remains authoritative about individual feature completeness. A release approval does not convert `candidate-not-integrated`, `scope-review` or `partial` items into shipped features. In particular, Metrolist donor candidates, incomplete Indonesian localization, pending feature-specific updater CI/device-install verification and pending Vivo V23e-specific physical audio validation must remain accurately disclosed and must not be advertised as completed. The maintainer's general v7.1.3 device-test attestation does not make these separately tracked incomplete features complete.

A source-audit pass is not a build pass, and a build pass is not a device-test pass. The workflow performs those checks separately and creates a public GitHub Release only when every automated gate and explicit maintainer confirmation succeeds. The exact current source is not approved for public publishing.
