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
| Metrolist backup compatibility | Metrolist | Candidate, not integrated | Map playlists, likes, history and settings without overwriting BitChord state |
| Additional Metrolist video/lyrics behavior | Metrolist | Scope review | Avoid duplicate resolver and presentation pipelines |
| Display mode selector | Hybrid Music | Integrated by preparation patch | Standard BitChord and optional BitChord Glass |
| Hybrid in-app updates | Hybrid Music | Partial; CI and device verification pending | Uses this repository's GitHub Releases feed; verifies SHA-256, package identity, versionCode and installed signing certificate; PackageInstaller success removes the temporary APK. |
| PCM output precision | Hybrid Music | Integrated by feature patch | Offers 16-bit PCM, packed 24-bit PCM and 32-bit float; uses active direct profiles/route capabilities and reports actual output and fallback |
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
| About Hybrid Music identity and links | Hybrid Music | Integrated by preparation patch | Upstream legal attribution remains intact |
| Indonesian localization | Hybrid Music | Partial | Existing Indonesian resources are retained; known English fall-through strings and product references are patched and require full locale review |
| Chord display, ambient mode, poster export, tempo/pitch controls | Auvalys-inspired | Future candidates | Require licensed data/assets and performance testing |

The ledger distinguishes upstream source availability from a successful Hybrid Music port.

## Localization

The Android resource layer and Compose Multiplatform resource layer both require Indonesian translations. The preparation script rebrands product references across string resources and fixes identified English fall-through labels in the Indonesian shared UI resources. Review every Indonesian resource group and run locale/resource tests whenever upstream pins change; changing the Settings title alone is not sufficient.

## Data migration and compatibility gate

A BitChord base switch changes database, preferences and cache implementations. Keeping the same application ID alone does not prove existing Metrolist-based Hybrid Music user data is migrated. Before public release, test an upgrade install with the permanent signing key and verify import of playlists, likes, listening history, settings and backups. Old database files must not be deleted as part of migration.

The feature map therefore keeps both `release_ready` and `data_migration_verified` false. The manual publishing workflow refuses to publish until both are explicitly verified.

## Release gates

`release_ready` remains `false` until:
1. pinned-source audit, Android unit tests and APK build pass;
2. existing Hybrid Music user-data migration is tested on an upgrade install;
3. playback, downloads, lyrics, casting, DSD, USB output and both visual modes pass real-device tests;
4. Metrolist donor candidates are either ported and tested or clearly documented as unavailable;
5. GPL and third-party notices are complete for the exact built source revision;
6. APK signing, package identity, alignment and source-archive checks pass.
