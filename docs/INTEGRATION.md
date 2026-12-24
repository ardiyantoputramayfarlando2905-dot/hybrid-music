# Integration map

## Architecture decision

Hybrid Music uses one Android application based on Metrolist's FOSS flavor. Metrolist FOSS is a build flavor of Metrolist, so it is not copied in as another app. BitChord is a source of additional capabilities; its separate application shell, playback service, media session, and duplicate user-facing features are not to be embedded.

The intended runtime has one owner for each cross-cutting concern:

- one app entry point and navigation shell;
- one primary playback service and MediaSession;
- one queue and queue persistence model;
- one download/offline storage implementation;
- one local-library index where the feature is already supported;
- one lyrics presentation pipeline for each supported lyrics mode;
- one equalizer/DSP owner for each effect stage.

## Feature decisions

| Capability | Metrolist baseline | BitChord source | Hybrid decision |
|---|---|---|---|
| Android app shell and navigation | Present | Separate app shell | Keep Metrolist shell; do not bundle BitChord app UI |
| FOSS distribution | Native FOSS product flavor | GPL-3.0 app | Build one FOSS APK |
| YouTube Music playback and media session | Present | Present | Keep one Metrolist playback/session owner |
| Queue and background playback | Present | Present | Keep one queue and service |
| Crossfade | Present in Metrolist playback | Present in BitChord | Do not add a second crossfade controller |
| Equalizer / audio DSP | Present in Metrolist | Present in BitChord | Keep one DSP chain; evaluate only missing processors |
| Lyrics and synchronized display | Present | Present | Keep one lyrics pipeline; port only demonstrably unique behavior |
| Animated artwork / dynamic theme | Present | Present | Keep one artwork and theme system |
| Offline downloads | Present | Present | Keep one downloader and storage format |
| Beat-matched AutoMix / loop mixing | Queue-source references exist in Metrolist; equivalent BitChord engine needs comparison | Dedicated analyzer, models, loop-mix and transition code | Candidate for a source-level port; not integrated yet |
| Bit-perfect USB exclusive output | No matching implementation confirmed in the inspected Metrolist source paths | Dedicated USB / exclusive-output path | Candidate for a source-level port; not integrated yet |
| DSD file playback (DSF/DFF/DST) | No DSD extractor found in the inspected Metrolist source paths | Dedicated DSF/DFF extractor, DSD-to-PCM decimator, and DST decoder | **Integrated** as an isolated `:dsdDecoder` library wired into the existing extractor factory; no second player or service |\n| DSD file playback (DSF/DFF/DST) | No DSD extractor found in the inspected Metrolist source paths | Dedicated DSF/DFF extractor, DSD-to-PCM decimator, and DST decoder | **Ported in this branch** as an isolated `:dsdDecoder` library wired into the existing extractor factory; no second player or service |\n| Karaoke / vocal processing | No matching end-to-end feature confirmed in the inspected Metrolist source paths | Karaoke processing and ONNX assets | Candidate; check model and asset licensing and device cost before porting |
| High-resolution and add-on sources | Metrolist has its own stream/source stack | BitChord has a module/add-on source system and additional provider paths | Candidate; adapt to Metrolist's source contracts rather than duplicate its stream stack |
| Spotify account playback | Metrolist contains Spotify playlist-import functionality | BitChord advertises Spotify integration | Scope differs; inspect auth/API and playback behavior before deciding what to port |
| Discord presence | Metrolist contains Discord integration surfaces | BitChord has Discord Rich Presence code | Compare the actual mobile behavior before porting; do not ship two presence clients |

## Porting rules

1. Compare behavior and dependencies, not only filenames.
2. Prefer a small adapter around the Metrolist interfaces over copying BitChord's app-level playback and UI stack.
3. Do not port a BitChord implementation when the same behavior is already covered by Metrolist.
4. Keep BitChord-specific native libraries and models isolated behind a capability boundary; preserve their notices and licenses.
5. A feature is not “integrated” until it is reachable from the Hybrid Music app, uses the single playback/session owner, and has automated tests or a documented device test.
6. Do not publish an APK as the completed Hybrid Music merge while any release-required capability remains only a candidate.

## Current state

The first BitChord-only feature port is DSD playback. It is implemented as an isolated decoder library attached to Metrolist's existing `ExtractorsFactory`; it does not add a second playback service, queue, or player. The PR workflow must compile the Kotlin/JNI/native parts and pass the DSD format tests before this feature is considered validated. AutoMix, bit-perfect USB, karaoke, and the alternative source system remain unintegrated.
