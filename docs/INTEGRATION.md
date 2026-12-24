# Integration and feature map

## Architecture

Hybrid Music remains one Android application based on the Metrolist FOSS flavor. Metrolist FOSS is a build flavor, not another app. BitChord is a source of additional capabilities and visual design patterns; its separate application shell, playback service, MediaSession and duplicate screens are not bundled.

Runtime invariants:
- one application ID: `com.zeein.hybridmusic`;
- one primary playback service and MediaSession;
- one queue, cache identity and persistence path;
- one download and library subsystem wherever Metrolist already provides the capability;
- BitChord-only capabilities must be adapted to the existing Metrolist controller and verified before being marked integrated.

## Visual systems

| Mode | Design identity | Implemented now | Remaining gap |
|---|---|---|---|
| Metrolist · Android | Material 3 Expressive and Android-native navigation | Existing Metrolist theme, components and navigation remain the default | Regression testing after selector changes |
| BitChord · iOS + Glass | Apple-inspired palette, tighter typography, rounded geometry, floating controls and glass-like surfaces | Persistent selector changes palette, typography, motion and shapes; forces floating navigation and modern floating mini-player; top bar and controls gain translucent/elevated surfaces | Full screen-by-screen layout parity and real Android RenderEffect/backdrop blur |

The current glass treatment is **glass-inspired**, not a claim that BitChord's full Liquid Glass renderer has been ported. That renderer uses Android backdrop APIs and needs an API-level fallback before it can be integrated safely into shared Kotlin Multiplatform UI.

## Feature decisions

| Capability | Canonical source | Hybrid status | Notes |
|---|---|---|---|
| App shell, home, search, library, account | Metrolist FOSS | Retained | One navigation and account model |
| YouTube Music playback, queue, cache, MediaSession | Metrolist FOSS | Retained | Do not add BitChord's second playback service |
| Lyrics, translations and romanization | Metrolist FOSS | Retained | Keep one lyrics pipeline |
| Crossfade and equalizer | Metrolist FOSS | Duplicate excluded | Do not copy a second DSP implementation |
| Offline downloads, backup and playlist import | Metrolist FOSS | Retained | Keep one download/cache and import system |
| Artwork, dynamic theme and mini-player | Metrolist FOSS + Hybrid | Retained / enhanced | Presentation changes; media session remains shared |
| Floating navigation and modern mini-player | Hybrid integration | Integrated | Automatically enabled in BitChord visual mode |
| Glass-like navigation surfaces | Hybrid integration | Partial | Translucency, border and bubble selection are present; actual backdrop blur is not |
| DSD / DSF / DFF / DST playback | BitChord | Ported, pending device validation | Dedicated decoder uses the Metrolist extractor path; CI tests and packaging checks passed previously |
| AutoMix / loop mixing | BitChord | Candidate, not integrated | Must use Metrolist's playback controller |
| Bit-perfect USB output | BitChord | Candidate, not integrated | Requires exclusive-output routing and physical DAC/device tests |
| Lossless source upgrade | BitChord | Candidate, not integrated | Must verify actual stream format and isolate cache identity |
| Karaoke / vocal processing | BitChord | Candidate, not integrated | JNI, ONNX runtime/models, ABI and memory budget need review |
| Hi-res source/add-on systems | BitChord | Candidate, not integrated | Adapt to Metrolist's source interfaces without duplicate resolvers |
| Spotify playback / Discord Rich Presence | BitChord | Scope review | Compare existing import, account and presence behavior first |
| Chord display, ambient mode, poster export, tempo/pitch | Auvalys-inspired ideas | Candidate, not integrated | No external product assets or proprietary code copied |

## About screen and attribution

The generated About page now shows the Hybrid Music maintainer and official community channels. The upstream creator/lead/collaborator roster is removed from the in-app display so it is not mistaken for the Hybrid Music team. This does **not** remove copyright attribution: GPL license text, `SOURCE.md`, `THIRD-PARTY-NOTICES.md`, and the in-app license entry remain.

## Audio-quality policy

Do not manufacture quality tiers by relabelling bitrates, upsampling, or exposing a “lossless” option without a verified lossless source. Any quality-upgrade port must report actual stream format, codec, sample rate, bit depth and source where available, and retain a safe fallback when an upgrade is unavailable. The device DAC and output route also determine what can be delivered.

## Release gates

`release_ready` remains `false`. A release candidate still needs:
1. successful baseline and release-candidate CI for the exact commit;
2. real-device testing of DSD playback and both visual modes;
3. API-level testing of glass fallbacks, navigation insets, mini-player interactions and playback continuity;
4. validation of licensing and notices for added BitChord components;
5. signing with the permanent release key and the manual release workflow.

The feature map deliberately distinguishes implemented work from candidates so the app does not advertise unshipped features as available.
