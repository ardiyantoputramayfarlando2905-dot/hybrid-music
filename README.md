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

Initial BitChord candidates for technical evaluation include its beat-matched AutoMix, bit-perfect USB output, karaoke processing, and alternative high-resolution source/add-on system. These are **not yet claimed as integrated**.

## Build and release policy

GitHub Actions validates the pinned upstream sources and builds a **Metrolist-FOSS-based Hybrid Music foundation APK** as a CI artifact. That baseline APK is for engineering validation only; it is not the completed three-source integration.

A public GitHub Release must not be created until:
1. selected BitChord capabilities have been ported into the single app;
2. overlapping services, players, queues, downloads, and UI implementations have been removed or deliberately excluded;
3. Android build, unit tests, package metadata, APK signature, alignment, and source-archive checks pass;
4. GPL-3.0 and third-party notices are preserved; and
5. the release workflow completes successfully.

## License

Hybrid Music is distributed under **GNU General Public License v3.0 (GPL-3.0)**. Upstream copyright notices, contributor credits, and third-party licenses must remain intact. See [LICENSE](LICENSE) and [SOURCE.md](SOURCE.md).
