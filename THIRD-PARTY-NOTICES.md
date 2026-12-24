# Third-party notices

## BitChord DSD playback integration

The DSD parser, DSF/DFF extractor, and DSD-to-PCM decimator are adapted from the BitChord project at:

- https://github.com/kushagrasinghx/BitChord
- Pinned source: `v1.11.1` (`99f43f42ae37dedf3f5f021b1ede437662198f7b`)
- Project license: GNU GPL v3.0; see the repository `LICENSE`.

The original package was changed to `com.metrolist.android.playback.dsd` and the JNI library names were changed to `hybrid_dsd` and `hybrid_dst` to integrate the decoder as one library inside Hybrid Music. The original decoder behavior and source comments are retained.

## DST decoder

The DST decoder in `dsdDecoder/src/main/cpp/dst` derives from Peter Ross's FFmpeg DST decoder through DSD-Nexus, commit `b3f443d4c42ccf52806eb57def3b3a34805714bd`.

- Upstream source: https://github.com/wichers/dsd-nexus/tree/b3f443d4c42ccf52806eb57def3b3a34805714bd/libs/libdst
- License: LGPL-2.1-or-later.
- The original `COPYING.LGPL-2.1` and `NOTICE.md` are preserved in the module.

The DST decoder is built as its own shared library (`libhybrid_dst.so`) so its LGPL-licensed component remains replaceable independently of the GPL application. The DSD decimator is built separately as `libhybrid_dsd.so`.

No DSD playback capability is claimed on a device until the application build succeeds and the resulting APK contains both native libraries.
