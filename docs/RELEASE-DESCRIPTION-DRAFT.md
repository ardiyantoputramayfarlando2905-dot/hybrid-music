# HYBRID-MUSIC — GitHub Release Description (Draft)

> **DRAFT ONLY — NOT PUBLISHED.** This is a copy-ready description template. The public Release must be created by the manual `Publish Hybrid Music Release` workflow after permanent signing secrets are configured and the exact release candidate has been tested on a real Android device. Never attach the baseline workflow artifact: it is signed with a temporary CI key.

## About

HYBRID-MUSIC is a single-application Android music player developed and maintained by **Putra Mayfarlando Ardiyanto**.

The project uses the Metrolist FOSS application shell and playback stack, with selected BitChord capabilities integrated into the same application. It is designed to keep one app, one primary playback service, one media session, and one queue.

## Included

- Hybrid Music application identity and About screen with official developer and community contacts.
- DSD decoder integration for DSF/DFF audio and DST-compressed DFF (DSD64), using the existing Metrolist extractor and playback-service pipeline.
- One FOSS Android application package.
- Source archive, license notices, build information, and SHA-256 checksums.

**Validation note:** The release workflow runs DSD decoder unit tests and verifies the APK archive, permanent signature, alignment, package identity, and required native libraries. Real-device playback testing is required before publication.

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
