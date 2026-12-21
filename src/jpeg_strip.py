# Copyright (c) 2025-2026 Fran Rudes (@Erothan-11)
# SPDX-License-Identifier: GPL-3.0-or-later
# src/jpeg_strip.py
"""Lossless removal of metadata segments from JPEG data.

Only the container is rewritten: the compressed image data is copied as-is,
so there is no quality loss.

Removed: APP1 (EXIF, XMP), APP2 multi-picture (MPF) data, APP3-APP13
(IPTC/Photoshop and vendor data), APP15 and COM (comments).
Kept: APP0 (JFIF), APP2 ICC_PROFILE (colour profile) and APP14 (Adobe
colour transform), because removing them can change how colours render.
"""

SOI = b"\xff\xd8"
_KEEP_APP = {0xE0, 0xEE}  # APP0 JFIF, APP14 Adobe


def _keep_segment(marker, payload):
    if marker == 0xFE:  # COM
        return False
    if 0xE0 <= marker <= 0xEF:
        if marker in _KEEP_APP:
            return True
        if marker == 0xE2 and payload.startswith(b"ICC_PROFILE\x00"):
            return True
        return False
    return True


def strip_jpeg_metadata(data):
    """Return (new_bytes, changed). If data is not a parseable JPEG,
    the original bytes are returned with changed=False."""
    if not data.startswith(SOI):
        return data, False
    out = bytearray(SOI)
    i = 2
    n = len(data)
    changed = False
    while i < n:
        if data[i] != 0xFF:
            return data, False  # unexpected layout, leave untouched
        # skip fill bytes
        while i < n and data[i] == 0xFF:
            i += 1
        if i >= n:
            return data, False
        marker = data[i]
        i += 1
        if marker == 0xD9:  # EOI
            out += b"\xff\xd9"
            break
        if 0xD0 <= marker <= 0xD7 or marker == 0x01:  # no length field
            out += bytes((0xFF, marker))
            continue
        if i + 2 > n:
            return data, False
        seglen = int.from_bytes(data[i:i + 2], "big")
        if seglen < 2 or i + seglen > n:
            return data, False
        payload = data[i + 2:i + seglen]
        if marker == 0xDA:  # SOS: rest of the file is image data
            out += b"\xff\xda" + data[i:]
            i = n
            break
        if _keep_segment(marker, payload):
            out += bytes((0xFF, marker)) + data[i:i + seglen]
        else:
            changed = True
        i += seglen
    return bytes(out), changed


def has_jpeg_metadata(data):
    """True if the JPEG still contains segments that strip_jpeg_metadata
    would remove."""
    return strip_jpeg_metadata(data)[1]
