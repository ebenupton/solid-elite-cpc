#!/usr/bin/env python3
"""An Amstrad CPC data-format disc image (CPCEMU .dsk): 40 tracks, one side, nine
512-byte sectors a track (IDs 0xC1-0xC9), a 64-entry directory in the first two
1K blocks, files from block 2; each file a binary with an AMSDOS header.

    python3 tools/mkdsk.py OUT.dsk NAME.EXT:FILE:LOAD:EXEC ...   (addresses hex)
    python3 tools/mkdsk.py --game OUT.dsk [IMAGE ENTRY]

--game writes the playable disc: src/loader.asm as ELITE.BIN (RUN"ELITE) and the game's
starting image (all 128K: banks 0-7, as emu/cpce builds it from build/out and the
reference's init images; cpce INITDUMP=file writes it, which --game runs unless IMAGE and
ENTRY (hex) are given) in the files the loader reads.  The game keeps its commanders on
tracks 35-39 (tools/ovr.d/11_disc.py): the files end before them, and a hidden read-only
entry, CMDRS.SYS, holds those blocks so that AMSDOS never writes there.
"""
import os
import subprocess
import sys
import tempfile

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


CMDR_BLOCK = 157     # the first block that holds a sector of tracks 35-39 (the commanders)


def build(files, reserve=False):
    """The disc's sectors (logical order) for files [(name, ext, data, load, exec)]; with
    reserve, the files must end before the commanders' tracks, which CMDRS.SYS holds."""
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
    if reserve:
        assert block <= CMDR_BLOCK, 'the files reach the commanders\' tracks'
        blocks = list(range(CMDR_BLOCK, (TRACKS * SECTORS) // 2))
        for ex in range(0, (len(blocks) + 15) // 16):
            e = bytearray(32)
            e[1:9] = b'CMDRS   '
            e[9:12] = bytes([ord('S') | 0x80, ord('Y') | 0x80, ord('S')])   # read-only, system (hidden)
            e[12] = ex
            al = blocks[ex * 16:ex * 16 + 16]
            e[15] = 8 * len(al)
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


def game(out, image=None, entry=None):
    """The playable disc (see the docstring)."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
    tmp = tempfile.mkdtemp()
    if image is None:
        image = tmp + '/init.img'
        env = dict(os.environ, ELITE_ROOT=os.environ.get('ELITE_ROOT', root), INITDUMP=image)
        r = subprocess.run(['./cpce'], cwd=root + 'emu', env=env, capture_output=True, text=True)
        entry = [int(l.split()[-1], 16) for l in r.stderr.splitlines() if l.startswith('INITDUMP entry')]
        assert entry, 'cpce INITDUMP failed: ' + r.stderr[-300:]
        entry = entry[0]
    img = open(image, 'rb').read()
    assert len(img) == 0x20000
    bank = [img[k * 0x4000:(k + 1) * 0x4000] for k in range(8)]
    # what the loader assumes of the image: bank 1's blocks 0-6 (visible part) and the tail's room are zero
    for k in range(7):
        assert not any(bank[1][k * 0x800:k * 0x800 + 0x600]), f'bank 1 block {k} is not zero'
    assert not any(bank[0][0x3D40:0x3E00]), 'the loader tail\'s room (&3D40-&3DFF) is not zero'
    sj = os.environ.get('SJASMPLUS', '/Users/ebenupton/lander_cpc/tools/bin/sjasmplus')
    r = subprocess.run([sj, '--nologo', '--msg=war', f'-DENTRY=0x{entry:X}', '--raw=' + tmp + '/loader.bin',
                        root + 'src/loader.asm'], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    loader = open(tmp + '/loader.bin', 'rb').read()
    staged = bank[2][0x1C00:0x4000] + bank[0][0:0x100]
    files = [('ELITE', 'BIN', loader, 0x9C00, 0x9C00),
             ('B0', 'BIN', bank[0][0x100:], 0x0100, 0),
             ('B1', 'BIN', bank[1], 0x4000, 0),
             ('B2', 'BIN', bank[2][:0x1C00], 0x8000, 0),
             ('B3', 'BIN', bank[3], 0xC000, 0)]
    files += [(f'B{k}', 'BIN', bank[k], 0x4000, 0) for k in range(4, 8)]
    files += [(f'S{k}', 'BIN', staged[k * 0x600:(k + 1) * 0x600], 0x4000 + k * 0x800, 0) for k in range(7)]
    open(out, 'wb').write(dsk(build(files, reserve=True)))
    print(f'{out}: loader {len(loader)} bytes, entry &{entry:04X}')


def main():
    if sys.argv[1] == '--game':
        a = sys.argv[2:]
        game(a[0], *(a[1:2] + [int(a[2], 16)] if len(a) > 2 else []))
        return
    out = sys.argv[1]
    files = []
    for spec in sys.argv[2:]:
        fn, path, load, exe = spec.split(':')
        name, ext = fn.split('.')
        files.append((name, ext, open(path, 'rb').read(), int(load, 16), int(exe, 16)))
    open(out, 'wb').write(dsk(build(files)))


if __name__ == '__main__':
    main()
