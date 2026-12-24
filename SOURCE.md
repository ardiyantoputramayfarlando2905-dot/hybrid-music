# Source and attribution

Hybrid Music combines work derived from the following GPL-3.0 projects. Their original authors and contributors retain their respective copyrights.

## Metrolist

- Upstream: https://github.com/MetrolistGroup/Metrolist
- Pinned source commit: `73aa21a0c40b58cd248aaaccd2338f1deb96ad26`
- License: GNU GPL v3.0
- Selected base: Android FOSS product flavor (`:androidApp:assembleFossRelease`)
- The FOSS build is a flavor of the same Metrolist codebase, not a separate application to bundle.

## BitChord

- Upstream: https://github.com/kushagrasinghx/BitChord
- Pinned source tag: `v1.11.1`
- Tag commit: `99f43f42ae37dedf3f5f021b1ede437662198f7b`
- License: GNU GPL v3.0
- Selected source material: only capabilities that are not already provided by the canonical Metrolist implementation, subject to a source-level port and tests.

## Community build references

- Metrolist community-build configuration: https://github.com/ardiyantoputramayfarlando2905-dot/metrolist
- BitChord community-build configuration: https://github.com/ardiyantoputramayfarlando2905-dot/bitchord

Those repositories contain community build scripts and workflows. They are not treated as separate application modules in Hybrid Music.

## Integrated BitChord source

The first integrated BitChord capability is the DSD playback module from the pinned `v1.11.1` source: `app/src/main/java/com/music/bitchord/playback/dsd/` and `app/src/main/cpp/dsd/`. Its package and JNI library names are adapted for Hybrid Music. The DST decoder retains its separate LGPL-2.1-or-later license and original notices. See [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

## Compliance requirements

- Preserve upstream copyright, author, and contributor notices.
- Preserve GPL-3.0 and supply the complete corresponding source for every published APK.
- Preserve notices for bundled native libraries, ONNX models, fonts, and other third-party assets; their individual licenses may differ from the main application license.
- Mark community modifications and record the exact upstream revisions used for every build.
- Do not imply endorsement by MetrolistGroup, BitChord, YouTube, or Google.
