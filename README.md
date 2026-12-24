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

GitHub Actions validates the pinned upstream sources and builds a **Metrolist-FOSS-based Hybrid Music foundation APK** as a CI artifact. That baseline APK is for engineering validation only; it is not the completed three-source integration.

A public GitHub Release must not be created until:
1. selected BitChord capabilities have been ported into the single app;
2. overlapping services, players, queues, downloads, and UI implementations have been removed or deliberately excluded;
3. Android build, unit tests, package metadata, APK signature, alignment, and source-archive checks pass;
4. GPL-3.0 and third-party notices are preserved; and
5. the release workflow completes successfully.

A copy-ready release description is maintained in [docs/RELEASE-DESCRIPTION-DRAFT.md](docs/RELEASE-DESCRIPTION-DRAFT.md). It is a draft and does not indicate that a public release has been published.

## License

Hybrid Music is distributed under **GNU General Public License v3.0 (GPL-3.0)**. Upstream copyright notices, contributor credits, and third-party licenses must remain intact. See [LICENSE](LICENSE) and [SOURCE.md](SOURCE.md).
