# Hybrid Music

**Hybrid Music** is a single-application Android music-player integration project.

> **Development status: integration in progress. No final APK or release has been published.**

## Integration direction

- **Application shell and primary playback stack:** Metrolist FOSS.
- **Additional capabilities:** selected BitChord features, ported into the existing Hybrid Music application after dependency and overlap review.
- **Metrolist FOSS:** a product flavor of Metrolist, not a third independent application to bundle.
- **One installed app:** one Android application ID, one primary media session, one playback service, and one shared queue/cache path.

The goal is to integrate distinct capabilities—not copy three projects into separate folders, embed a second application, or ship multiple APKs as one product.

## Feature policy

Existing Metrolist implementations remain canonical where both projects already provide the same capability. The integration map in [docs/INTEGRATION.md](docs/INTEGRATION.md) records what is retained, what is considered duplicate, and which BitChord capabilities still need a real port.

**First BitChord feature port:** a dedicated DSD decoder module now handles DSF/DFF audio and DST-compressed DFF (DSD64), converting to 176.4 kHz float PCM while keeping the Metrolist playback service and extractor pipeline. Its C++ decoder is built as two isolated native libraries; the DST component keeps its separate LGPL notices. This feature passes the current CI build and APK checks; real-device playback validation is still required. AutoMix, bit-perfect USB output, karaoke processing, and alternative high-resolution source/add-on systems remain candidates and are not yet integrated.

## Official developer and community contacts

Hybrid Music is developed and maintained by **Putra Mayfarlando Ardiyanto**.

- **WhatsApp:** https://wa.me/628132753301
- **WhatsApp Channel:** https://whatsapp.com/channel/0029VbDXay93mFY9Aupwqg0O
- **WhatsApp Group:** https://chat.whatsapp.com/LYQPjhyIRtM2hRM9gGmlWj?s=cl&p=a&iam=2
- **Telegram:** https://t.me/its_kaeldraven
- **Instagram:** https://www.instagram.com/archen_rcj0

The same official information and clickable contact links are included in the app's About screen.

## Build and release policy

GitHub Actions validates pinned upstream sources and builds a **Metrolist-FOSS-based Hybrid Music APK**. The baseline workflow is for engineering validation and uses a temporary CI signing key; it must not be published as the final app.

The manual release workflow is documented in [docs/RELEASE-SETUP.md](docs/RELEASE-SETUP.md). It requires a permanent signing keystore stored only in GitHub Actions Secrets, an explicit device-test confirmation, APK and source validation, and a successful release workflow. Ordinary pushes and pull requests never publish a Release automatically.

A copy-ready release description is maintained in [docs/RELEASE-DESCRIPTION-DRAFT.md](docs/RELEASE-DESCRIPTION-DRAFT.md).

## License

Hybrid Music is distributed under **GNU General Public License v3.0 (GPL-3.0)**. Upstream copyright notices, contributor credits, and third-party licenses must remain intact. See [LICENSE](LICENSE) and [SOURCE.md](SOURCE.md).
