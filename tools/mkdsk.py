#!/usr/bin/env python3
"""An Amstrad CPC data-format disc image (CPCEMU .dsk): 40 tracks, one side, nine
512-byte sectors a track (IDs 0xC1-0xC9), a 64-entry directory in the first two
1K blocks, files from block 2; each file a binary with an AMSDOS header.

    python3 tools/mkdsk.py OUT.dsk NAME.EXT:FILE:LOAD:EXEC ...   (addresses hex)
"""
import sys

TRACKS, SECTORS, SSIZE = 40, 9, 512
INTERLEAVE = [0xC1, 0xC6, 0xC2, 0xC7, 0xC3, 0xC8, 0xC4, 0xC9, 0xC5]


def header(name, ext, data, load, exe):
    """The AMSDOS header: user 0, the name, type 2 (binary), the load address,
    length and entry, the 24-bit length, the checksum of bytes 0..66."""
    h = bytearray(128)
    h[1:9] = name.ljust(8).encode()
    h[9:12] = ext.ljust(3).encode()
    h[18] = 2
    h[21:23] = load.to_bytes(2, 'little')
    h[24:26] = len(data).to_bytes(2, 'little')
    h[26:28] = exe.to_bytes(2, 'little')
    h[64:67] = len(data).to_bytes(3, 'little')
    h[67:69] = (sum(h[:67]) & 0xFFFF).to_bytes(2, 'little')
    return bytes(h)


def build(files):
    """The disc's sectors (logical order) for files [(name, ext, data, load, exec)]."""
    logical = [bytearray(b'\xE5' * SSIZE) for _ in range(TRACKS * SECTORS)]
    dirent = []
    block = 2
    for name, ext, data, load, exe in files:
        body = header(name, ext, data, load, exe) + data
        body += b'\x1A' * (-len(body) % 128)
        recs = len(body) // 128
        blocks = []
        for off in range(0, len(body), 1024):
            chunk = body[off:off + 1024].ljust(1024, b'\x1A')
            s = 2 * block
            logical[s][:] = chunk[:512]
            logical[s + 1][:] = chunk[512:]
            blocks.append(block)
            block += 1
        assert block <= (TRACKS * SECTORS) // 2, 'disc full'
        for ex in range(0, max(1, (len(blocks) + 15) // 16)):
            e = bytearray(32)
            e[0] = 0
            e[1:9] = name.ljust(8).encode()
            e[9:12] = ext.ljust(3).encode()
            e[12] = ex
            e[15] = min(128, recs - ex * 128)
            al = blocks[ex * 16:ex * 16 + 16]
            e[16:16 + len(al)] = bytes(al)
            dirent.append(bytes(e))
    assert len(dirent) <= 64
    d = b''.join(dirent).ljust(2048, b'\xE5')
    for i in range(4):
        logical[i][:] = d[i * 512:(i + 1) * 512]
    return logical


def dsk(logical):
    """The CPCEMU image: the disc header, then each track's header and sectors in
    their physical (interleaved) order."""
    tsize = 256 + SECTORS * SSIZE
    out = bytearray(b'MV - CPCEMU Disk-File\r\nDisk-Info\r\n'.ljust(34))
    out += b'LANDER mkdsk  '[:14]
    out += bytes([TRACKS, 1]) + tsize.to_bytes(2, 'little')
    out = out.ljust(256, b'\0')
    for t in range(TRACKS):
        th = bytearray(b'Track-Info\r\n'.ljust(16, b'\0'))
        th += bytes([t, 0, 0, 0, 2, SECTORS, 0x4E, 0xE5])
        for sid in INTERLEAVE:
            th += bytes([t, 0, sid, 2, 0, 0, 0, 0])
        out += th.ljust(256, b'\0')
        for sid in INTERLEAVE:
            out += logical[t * SECTORS + sid - 0xC1]
    return bytes(out)


def main():
    out = sys.argv[1]
    files = []
    for spec in sys.argv[2:]:
        fn, path, load, exe = spec.split(':')
        name, ext = fn.split('.')
        files.append((name, ext, open(path, 'rb').read(), int(load, 16), int(exe, 16)))
    open(out, 'wb').write(dsk(build(files)))


if __name__ == '__main__':
    main()
