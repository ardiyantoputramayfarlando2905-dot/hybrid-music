# HYBRID-MUSIC — GitHub Release Description (Draft)

> **DRAFT ONLY — NOT PUBLISHED. Target release: v7.1.3 / versionCode 165.** The public Release must be created by the manual workflow after permanent signing, source/build checks, data-migration verification and real-device testing. Never attach an artifact signed with a temporary CI key.

## About

HYBRID-MUSIC is a single-application Android music player developed and maintained by **Putra Mayfarlando Ardiyanto**.

The Android application is based on the BitChord 1.12 app shell, UI/UX, navigation and playback architecture. Metrolist is a pinned feature donor only; its independent app shell and playback service are not bundled.

## Build toolchain

The candidate uses Gradle 9.8.1, Android Gradle Plugin 9.4.1, Kotlin 2.5.0 and Compose Multiplatform 1.12.1.

## Included in the migration candidate

- Version-aware What's New panel shown once after an app upgrade, with release date/version metadata and a browsable release history in About. Metadata is sourced from the same Hybrid Music Releases feed used by the updater; unavailable metadata has an explicit fallback.
- Hybrid Music application identity and **Tentang Hybrid Music** page with official developer and community contacts.
- BitChord's native Android UI, component hierarchy, navigation, player, queue, MediaSession and settings as the primary foundation.
- Standard BitChord display mode by default, with optional BitChord Glass presentation when supported.
- Indonesian Android and shared Compose resource updates for the identified English fallback strings.
- Source archive, GPL notices, build information and SHA-256 checksums.

**Validation note:** This is a draft. The What's New candidate has not yet passed the Android build or device tests. Do not publish until the exact candidate passes CI and physical-device update, playback, migration, output-device and UI-mode tests.

## Metrolist feature donor status

Metrolist source is pinned for potential ports. Shazam recognition, DLNA/F-Cast/Sonos casting, broad playlist import and backup compatibility are not advertised as integrated until each feature is ported to BitChord and tested.

## Compatibility and data

The app keeps the existing application ID so an update can use the same permanent signing key. The internal database, preferences and cache models differ between the two upstream applications. **Do not install this candidate over an existing user installation until upgrade/data migration is verified.**

## Official developer and community information

Developed and maintained by **Putra Mayfarlando Ardiyanto**.

- **WhatsApp:** https://wa.me/6285864446855
- **WhatsApp Channel:** https://whatsapp.com/channel/0029VbDXay93mFY9Aupwqg0O
- **WhatsApp Group:** https://chat.whatsapp.com/LYQPjhyIRtM2hRM9gGmlWj?s=cl&p=a&iam=2
- **Telegram:** https://t.me/its_kaeldraven
- **Instagram:** https://www.instagram.com/archen_rcj0

Thank you for using HYBRID-MUSIC!

— **Putra Mayfarlando Ardiyanto**
