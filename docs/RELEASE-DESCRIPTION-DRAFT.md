# HYBRID-MUSIC — GitHub Release Description (Draft)

> **DRAFT ONLY — NOT PUBLISHED.** Fill in the version and release date only after the release candidate has passed the project's release gates. Do not attach the current CI baseline artifact as a public final release: the baseline is an engineering-validation candidate and uses a temporary CI signing key.

## About

HYBRID-MUSIC is a single-application Android music player developed and maintained by **Putra Mayfarlando Ardiyanto**.

The project uses the Metrolist FOSS application shell and playback stack, with selected BitChord capabilities integrated into the same application. It is designed to keep one app, one primary playback service, one media session, and one queue.

## Included in this release

- Hybrid Music application identity and About screen with official developer and community contacts.
- DSD decoder integration for DSF/DFF audio and DST-compressed DFF (DSD64), using the existing Metrolist extractor and playback-service pipeline.
- One FOSS application package.

**Validation note:** CI build, unit-test task, APK archive, signature, alignment, and package identity checks must pass for the actual release candidate. Real-device playback validation is required before describing DSD/DST playback as fully verified.

## Not included / limitations

The following BitChord feature candidates are not yet integrated and must not be advertised as available:
- AutoMix / beat-matched loop mixing
- Bit-perfect USB exclusive output
- Karaoke / vocal processing
- Alternative high-resolution source and add-on systems

## Official developer and community information

Developed and maintained by **Putra Mayfarlando Ardiyanto**.

- **WhatsApp:** https://wa.me/628132753301
- **WhatsApp Channel:** https://whatsapp.com/channel/0029VbDXay93mFY9Aupwqg0O
- **WhatsApp Group:** https://chat.whatsapp.com/LYQPjhyIRtM2hRM9gGmlWj?s=cl&p=a&iam=2
- **Telegram:** https://t.me/its_kaeldraven
- **Instagram:** https://www.instagram.com/archen_rcj0

Thank you for using HYBRID-MUSIC!

— **Putra Mayfarlando Ardiyanto**

## Release checklist (remove this section from the public release description)

- [ ] Final release build produced from the intended commit/tag.
- [ ] APK tested on supported Android devices, including playback regression tests.
- [ ] APK signature and alignment verified; release signing key is not the temporary CI key.
- [ ] SHA-256 checksum generated and checked.
- [ ] GPL-3.0 and third-party license notices included.
- [ ] Known limitations and supported formats accurately described.
- [ ] Release asset and source archive uploaded to GitHub Releases.
