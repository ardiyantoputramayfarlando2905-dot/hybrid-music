# Hybrid Music

**Hybrid Music** is a single-application Android music player built on the Metrolist FOSS foundation with carefully reviewed BitChord capabilities.

> **Development status: integration in progress. This branch is not a final APK release.**

## One app, two visual systems

Hybrid Music keeps one application ID, one playback service, one MediaSession, one queue and one library.

- **Metrolist · Android:** the default Material 3 Expressive design and familiar Android navigation.
- **BitChord · iOS + Glass:** an Apple-inspired palette, tighter typography, rounded geometry, floating navigation, a modern floating mini-player and translucent glass-like control surfaces.

Switch styles from **Settings → Appearance → Gaya tampilan HYBRID-MUSIC**. Changing visual mode does not reset the queue or replace the active playback session.

The current glass treatment is translucent and layered. Full RenderEffect/backdrop blur and complete BitChord screen-by-screen layout parity are still under development; the app does not claim the upstream Liquid Glass renderer has already been fully ported.

## Feature integration

Metrolist remains canonical for playback, queue, lyrics, crossfade, equalizer, library, downloads, artwork and backup/import features. Existing features are retained rather than copied a second time.

The first BitChord-only port is DSD playback for DSF/DFF and DST-compressed DFF, wired into Metrolist's existing extractor pipeline. CI previously passed decoder unit tests and APK packaging/signature/alignment checks; real-device playback verification is still required.

These BitChord capabilities remain under engineering review and are **not yet advertised as available**: AutoMix/loop mixing, bit-perfect USB output, lossless source upgrades, karaoke/vocal processing and additional hi-res source/add-on systems. Quality options will only be expanded when the resolver can deliver and verify those formats—no artificial upsampling or invented lossless labels.

Auvalys-inspired ideas for later exploration include synchronized chord display, ambient visuals, music poster export and tempo/pitch controls. These are roadmap candidates, not current features.

See [docs/INTEGRATION.md](docs/INTEGRATION.md) for the feature-by-feature integration ledger.

## Hybrid Music identity and community

Hybrid Music is developed and maintained by **Putra Mayfarlando Ardiyanto**.

- WhatsApp: https://wa.me/628132753301
- WhatsApp Channel: https://whatsapp.com/channel/0029VbDXay93mFY9Aupwqg0O
- WhatsApp Group: https://chat.whatsapp.com/LYQPjhyIRtM2hRM9gGmlWj?s=cl&p=a&iam=2
- Telegram: https://t.me/its_kaeldraven
- Instagram: https://www.instagram.com/archen_rcj0

The About screen presents this app's maintainer and support links without repeating the upstream creator/lead/collaborator roster. Required copyright and contributor attributions remain in source and legal notices.

## Build and release

GitHub Actions checks pinned upstream sources and builds one Metrolist-FOSS-based Hybrid Music APK. The baseline workflow uses a temporary CI signing key and produces an integration artifact; it is not a public release.

The manual release workflow requires a permanent signing keystore stored only in GitHub Actions Secrets, explicit real-device test confirmation, APK/source validation and a successful release workflow. Ordinary pushes and pull requests do not publish a release automatically.

## License

Hybrid Music is distributed under **GNU General Public License v3.0 (GPL-3.0)**. Upstream copyright notices, contributor credits and third-party licenses must remain intact. See [LICENSE](LICENSE), [SOURCE.md](SOURCE.md) and [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
