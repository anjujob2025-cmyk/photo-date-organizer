"""Minimal, dependency-free EXIF DateTimeOriginal reader for JPEG files."""
from __future__ import annotations
import struct
from datetime import datetime
from pathlib import Path

def read_datetime_original(path: Path) -> datetime | None:
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if len(data) < 4 or data[0:2] != b"\xff\xd8":
        return None
    i = 2
    while i + 4 <= len(data):
        if data[i] != 0xFF:
            break
        marker, size = data[i + 1], struct.unpack(">H", data[i + 2:i + 4])[0]
        segment = data[i + 4:i + 2 + size]
        if marker == 0xE1 and segment[:6] == b"Exif\x00\x00":
            return _parse_tiff(segment[6:])
        i += 2 + size
    return None

def _parse_tiff(tiff: bytes) -> datetime | None:
    try:
        endian = "<" if tiff[0:2] == b"II" else ">"
        ifd0_off = struct.unpack(endian + "I", tiff[4:8])[0]
        exif_off = _find_tag(tiff, ifd0_off, 0x8769, endian)
        if exif_off is None:
            return None
        raw = _find_tag_value(tiff, exif_off, 0x9003, endian)
        if raw is None:
            return None
        return datetime.strptime(raw.decode("ascii", "ignore").strip("\x00 "), "%Y:%m:%d %H:%M:%S")
    except Exception:
        return None

def _entries(tiff, off, endian):
    n = struct.unpack(endian + "H", tiff[off:off + 2])[0]
    for k in range(n):
        e = tiff[off + 2 + k * 12: off + 2 + (k + 1) * 12]
        tag, typ, cnt, val = struct.unpack(endian + "HHII", e)
        yield tag, typ, cnt, val, e[8:12]

def _find_tag(tiff, off, wanted, endian):
    for tag, typ, cnt, val, _ in _entries(tiff, off, endian):
        if tag == wanted:
            return val
    return None

def _find_tag_value(tiff, off, wanted, endian):
    sizes = {1:1,2:1,3:2,4:4,5:8,7:1,9:4,10:8}
    for tag, typ, cnt, val, raw4 in _entries(tiff, off, endian):
        if tag == wanted:
            total = sizes.get(typ, 1) * cnt
            return tiff[val:val + total] if total > 4 else raw4[:total]
    return None
