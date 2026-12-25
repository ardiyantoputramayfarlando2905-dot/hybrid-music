#!/usr/bin/env python3
"""Deprecated compatibility entry point.

Hybrid Music no longer prepares Metrolist as its application base.
Use scripts/prepare_bitchord_base.py <BitChord checkout>.
"""


def main() -> int:
    raise SystemExit(
        "Metrolist is a feature donor, not the app base. "
        "Run scripts/prepare_bitchord_base.py with the pinned BitChord checkout."
    )


if __name__ == "__main__":
    main()
