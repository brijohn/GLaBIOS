#!/usr/bin/env python3
"""qx16rom.py - build the QX-16 16K ROM.

Input may be a MASM+LINK GLABIOS.EXE (the MZ header is parsed and the
C000h-FFFFh span of the load module extracted) or an existing 16K image
(a raw JWasm BIN or a previously built ROM, e.g. a release download).
Optionally embeds a payload image into the D000h slot, then stamps the
full-16K checksum byte at 3FFFh.

The D000h slot is loaded to 2000:0100 (DS/ES/SS = 2000h) and executed by
the ROM's INT 18h loader (DIP SW2 / boot failure). Any program built for
offset 0100h (.COM-style, ORG 100h) that fits the slot works.

Usage: qx16rom.py GLABIOS.EXE|IMAGE GLABIOS_QX16.ROM [--embed IMAGE.COM]
"""
import argparse
import sys

EMBED_OFFSET = 0x1000       # payload slot: ORG D000h - C000h base
ROM_SIZE = 0x4000
EMBED_MAX = 0x2000 - EMBED_OFFSET   # slot ends at E000h (upper 8K BIOS code)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", help="GLABIOS.EXE, raw 16K BIN, or existing 16K ROM")
    ap.add_argument("rom")
    ap.add_argument("--embed", metavar="FILE",
                    help=f"program image for the D000h slot (max {EMBED_MAX} bytes)")
    args = ap.parse_args()

    data = open(args.input, "rb").read()
    if data[0:2] in (b"MZ", b"ZM"):
        hdr = int.from_bytes(data[8:10], "little") * 16
        mod = data[hdr:]
        if len(mod) < 0x10000:
            sys.exit(f"ERROR: load module is {len(mod):#x} bytes; expected the "
                     "full 64K segment span (C000h content missing)")
        rom = bytearray(mod[0xC000:0x10000])
    elif len(data) == ROM_SIZE:
        rom = bytearray(data)       # raw 16K BIN or previously built ROM
    else:
        sys.exit(f"ERROR: {args.input} is neither an MZ executable nor a "
                 f"16K (16384-byte) image")

    if args.embed:
        image = open(args.embed, "rb").read()
        if len(image) > EMBED_MAX:
            sys.exit(f"ERROR: {args.embed} is {len(image)} bytes; "
                     f"slot holds at most {EMBED_MAX}")
        rom[EMBED_OFFSET:EMBED_OFFSET + len(image)] = image
        # zero the rest of the slot so no stale payload bytes survive
        rom[EMBED_OFFSET + len(image):EMBED_OFFSET + EMBED_MAX] = \
            bytes(EMBED_MAX - len(image))

    rom[-1] = 0
    rom[-1] = (-sum(rom)) & 0xFF
    assert sum(rom) & 0xFF == 0

    open(args.rom, "wb").write(bytes(rom))
    print(f"Wrote {args.rom} ({ROM_SIZE} bytes), checksum byte = {rom[-1]:#04x}"
          + (f", embedded {args.embed}" if args.embed else ", stub payload"))

if __name__ == "__main__":
    main()
