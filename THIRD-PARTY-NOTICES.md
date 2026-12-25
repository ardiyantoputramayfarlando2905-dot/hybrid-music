# Third-party notices

## BitChord primary application base

- Project: https://github.com/TeamBitChord/BitChord
- Pinned source commit: \`7709344e7a1210945693155a7d61649e04b7bb0e\` (BitChord 1.12)
- License: GNU GPL v3.0. See the upstream \`LICENSE\` file.
- Hybrid Music retains the upstream source namespace for internal Android references while adapting the installed application ID, display name and release updater.
- Preserve BitChord's copyright, contributor, model, font, native-library and bundled-dependency notices from the exact pinned source tree. The source archive includes the pinned upstream checkout.

## Metrolist feature donor

- Project: https://github.com/MetrolistGroup/Metrolist
- Pinned donor commit: \`b3a0193e94ffef7a6ddfdfdb2ad561d581999a6f\`
- License: GNU GPL v3.0. See the upstream \`LICENSE\` file.
- Metrolist is not a second app in the Hybrid Music APK. Only code that is deliberately ported into BitChord may become part of the app; preserve the corresponding source attribution and any additional third-party notices.

## Legacy standalone DSD port in this repository

The repository retains the earlier standalone DSD decoder adaptation under \`dsdDecoder/\`, based on BitChord \`v1.11.1\` commit \`99f43f42ae37dedf3f5f021b1ede437662198f7b\`. It is retained for provenance and is **not** part of the BitChord-primary APK build. The BitChord 1.12 base has its own DSD implementation.

The legacy DST component derives from Peter Ross's FFmpeg DST decoder through DSD-Nexus commit \`b3f443d4c42ccf52806eb57def3b3a34805714bd\`:

- Source: https://github.com/wichers/dsd-nexus/tree/b3f443d4c42ccf52806eb57def3b3a34805714bd/libs/libdst
- License: LGPL-2.1-or-later.
- Its original \`COPYING.LGPL-2.1\` and \`NOTICE.md\` remain in the legacy module.

No claim is made that a specific DSD/DST file plays correctly on a device until the built Hybrid Music APK has been tested with that file and output route.
