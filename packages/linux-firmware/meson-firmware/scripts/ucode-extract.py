#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
# Copyright (C) 2026-present Team LibreELEC (https://libreelec.tv)
"""Extract one decoder microcode image from an Amlogic firmware pack.

usage: ucode-extract.py video_ucode.bin NAME OUTPUT

The pack (video_ucode.bin) holds, after an optional 256 byte signature, a
256 byte package header with the magic 'PACK' and entries of a 256 byte info
header (name[32] format[32] cpu[32] length) followed by `length` bytes: a
512 byte firmware head and the microcode. The head gives the size of the
microcode at offset 200, its CRC-32 at offset 4, and at offset 224 whether
the entry is a duplicate of the one named by dup_from[16] at offset 228.

OUTPUT receives the bare microcode, the layout of the other meson/vdec
files. The CRC-32 must match: anything else is an error.
"""
import struct
import sys
import zlib

SEC_OFFSET = 256
PKG_HDR = 256
INFO_HDR = 256
FW_HDR = 512
MAGIC = b"KCAP"  # 'PACK' stored as a little endian int


def cstr(b):
    return b.split(b"\0", 1)[0].decode("ascii", "replace")


def entries(buf):
    off = 0
    if buf[:4] != MAGIC:
        if buf[SEC_OFFSET:SEC_OFFSET + 4] != MAGIC:
            raise ValueError("not a firmware pack")
        off = SEC_OFFSET
    pos = off + PKG_HDR
    while pos + INFO_HDR <= len(buf):
        name = cstr(buf[pos:pos + 32])
        cpu = cstr(buf[pos + 64:pos + 96])
        (length,) = struct.unpack_from("<i", buf, pos + 96)
        if length <= 0:
            return
        fw = buf[pos + INFO_HDR:pos + INFO_HDR + length]
        if len(fw) != length or length < FW_HDR:
            raise ValueError(f"truncated entry {name}")
        (checksum,) = struct.unpack_from("<I", fw, 4)
        (data_size,) = struct.unpack_from("<i", fw, 200)
        (duplicate,) = struct.unpack_from("<i", fw, 224)
        dup_from = cstr(fw[228:244])
        if data_size < 0 or FW_HDR + data_size > length:
            raise ValueError(f"bad size in entry {name}")
        yield dict(name=name, cpu=cpu, checksum=checksum,
                   duplicate=duplicate, dup_from=dup_from,
                   data=fw[FW_HDR:FW_HDR + data_size])
        pos += INFO_HDR + length


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    pack, name, out = sys.argv[1:]
    with open(pack, "rb") as f:
        buf = f.read()
    try:
        fws = list(entries(buf))
    except ValueError as e:
        sys.exit(f"{pack}: {e}")
    fw = next((e for e in fws if e["name"] == name), None)
    if fw is None:
        sys.exit(f"{pack}: no entry {name}")
    if fw["duplicate"]:
        # dup_from names the cpu of the entry with the same format
        suffix = name.split("_", 1)[1]
        fw = next((e for e in fws if not e["duplicate"] and
                   e["name"] == f"{fw['dup_from']}_{suffix}"), None)
        if fw is None:
            sys.exit(f"{pack}: {name} duplicates a missing entry")
    if not fw["data"] or (zlib.crc32(fw["data"]) & 0xffffffff) != fw["checksum"]:
        sys.exit(f"{pack}: {fw['name']} fails its checksum")
    with open(out, "wb") as f:
        f.write(fw["data"])
    print(f"{out}: {fw['name']} ({fw['cpu']}), {len(fw['data'])} bytes")


if __name__ == "__main__":
    main()
