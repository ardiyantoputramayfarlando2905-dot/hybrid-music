# Candidate testing status

The latest public release verified from GitHub is **v7.1.4 / versionCode 166**. This branch targets the next candidate, **v7.1.5 / versionCode 167**. It is not published, and its release gates remain pending.

## Checks required for the candidate

- Source architecture/integration audit:
  `python3 scripts/verify_integration.py --bitchord-dir upstream/bitchord --metrolist-dir upstream/metrolist`
- Prepare the pinned BitChord checkout and generate Hybrid Music patches:
  `python3 scripts/prepare_bitchord_base.py upstream/bitchord`
- Run shared JVM and Android unit tests through the baseline GitHub Actions workflow.
- Build the production APK and verify the application ID, versionName/versionCode, APK alignment, signature and SHA-256.
- Verify the permanent signing certificate against the latest public release. A baseline artifact signed with a temporary CI key is not an installable upgrade for users of the permanent release key.
- Install the exact candidate on physical Android hardware and test existing data migration before any public publishing gate is opened.

## Regression coverage added or extended

- `DailyListeningStreakTest.kt`: yesterday grace period, missed-day reset, longest run, future-day exclusion, Sunday-first calendar, 599,999/600,000 ms ten-minute threshold boundary, and today's accumulated progress.
- `ListeningRecorderAudibleTest.kt`: paused/buffering playback, zero or near-zero app volume, muted Android media stream, valid audible volume and non-finite volume. Remote sampling also checks the receiver's reported device volume.
- `OutputRoutePrecisionTest.kt`: ordinary shared USB/wired sinks must not claim packed PCM24 based only on a route advertisement; explicitly requested Float32 must negotiate to a Float32 sink when available.
- `AudioOutputStatusTest.kt`: a measured Float32 AudioTrack is shown as a fallback when PCM24 was requested; an unmeasured route remains “not confirmed”.
- Existing lyrics regression tests continue to cover automatic script direction and provider-assigned duet lanes.

The complete-update patch uses the existing monthly `ListeningStats` buckets and `ListeningRecorder` sampler. A qualifying streak day requires 10 minutes of audible playback; Home reads the same persisted ledger for a live progress display and does not maintain a second listening timer. It does not add a second database or playback service. Local paused, buffering or app-muted playback does not advance the daily streak sampler. Android system master-volume behavior and remote output audibility still require on-device verification.

The lock-screen and main player use the same shared lyric panel and playhead. Source audit can verify the shared route and synchronization callbacks, but visual parity for highlight timing, scrolling, RTL and duet cases must be checked on a physical Android device.

## Audio output reporting rules

The normal Media3 output negotiation is limited to Float32 and PCM16. The selectable 32-bit mode is IEEE-754 Float32, not 32-bit integer PCM. Integer PCM32 may be reported only when the exclusive USB sink actually opens that encoding; it is not a general Media3 selection. Packed PCM24 and integer PCM32 must not be selected from a static `AudioDeviceInfo` profile; they belong only to the exclusive USB path after its transport has opened that exact encoding. The actual active AudioTrack/USB sink callback is authoritative. If there is no callback yet, the UI must say that actual output is not confirmed. If the callback reports a lower precision than requested, the UI must report a fallback and its reason.

The Vivo V23e 4G V2116 built-in-speaker guard is retained. The source test does not replace speaker, Bluetooth, wired and USB DAC physical-route testing.

## UI and motion validation

Verify SearchField magnifier/clear press-squash, placeholder fade, clear-button expand/collapse and the reduced-animation setting. Also verify existing tab pill glide/spring, player motion and origin-aware menus. BitChord Standard remains the default, and the existing BitChord Glass mode is retained with its device-capability fallback. The upstream base already contains spring-based tab transitions, drag navigation, player press/skip motion and origin-aware menus. The requested full global Liquid Glass and expanded interaction set is not represented as complete in this candidate's feature ledger.

## Current results and limits

The v7.1.5 candidate has not yet completed its own GitHub Actions checks, production APK build, permanent-key signature verification, physical installation, upgrade/data-migration test or hardware audio-route checks. The v7.1.4 published release's previous green checks do not validate this branch.

No Stable release is created by this branch. The release workflow defaults to candidate mode and still requires the exact candidate to pass the tests above. Physical device validation must be recorded independently from CI; an automated build cannot attest that the Vivo V23e, USB DAC or other device routes have been tested.
