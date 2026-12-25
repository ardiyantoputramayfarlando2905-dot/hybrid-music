#!/usr/bin/env python3
"""Prepare the pinned BitChord Android source as the Hybrid Music application.

The Android namespace stays com.music.bitchord because source files reference
that generated R/BuildConfig namespace. The installed application ID changes
to Hybrid Music's existing package so future same-key releases can update it.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

RELEASE_REPO = "ardiyantoputramayfarlando2905-dot/hybrid-music"
APPLICATION_ID = "com.zeein.hybridmusic"
VERSION_CODE = 159
VERSION_NAME = "4.0.0"


def replace_once(source: str, before: str, after: str, label: str) -> str:
    count = source.count(before)
    if count != 1:
        raise SystemExit(f"{label}: expected one exact patch anchor, found {count}")
    return source.replace(before, after, 1)


def set_string(xml: str, key: str, value: str, label: str) -> str:
    pattern = re.compile(
        rf'(<string name="{re.escape(key)}"[^>]*>)(.*?)(</string>)',
        re.DOTALL,
    )
    updated, count = pattern.subn(
        lambda match: f"{match.group(1)}{value}{match.group(3)}",
        xml,
        count=1,
    )
    if count != 1:
        raise SystemExit(f"{label}: expected one string named {key}, found {count}")
    return updated


def add_strings(path: Path, entries: list[tuple[str, str]]) -> None:
    xml = path.read_text(encoding="utf-8")
    for key, _ in entries:
        if re.search(rf'<string name="{re.escape(key)}"', xml):
            raise SystemExit(f"{path}: resource {key} already exists; review the patch")
    anchor = re.search(r'<string name="app_name"[^>]*>.*?</string>', xml, re.DOTALL)
    if anchor is None:
        raise SystemExit(f"{path}: app_name resource anchor is missing")
