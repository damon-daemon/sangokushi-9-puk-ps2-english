"""ISO 9660 + UDF access for the PS2 disc: read files, write a patched copy.

Two kinds of files:
  - ISO files, opened by name by the BIOS / IOP (SYSTEM.CNF, the ELF, MODULES/*.IMG|IRX):
    each has an ISO directory record and a UDF File Entry (one short_ad), which follow the
    file when it changes place or size;
  - virtual files, which the game reads by absolute LBA from the file table in the ELF
    (tools/filetable.py): members of SAN9PK.BIN, GR_TRI*, scenario files... The ISO tree
    does not matter for them.
The clean disc is empty (all zero) from LBA 2715 to 400000: FREE. Anything that no longer
fits its sectors moves there: a grown virtual file (its table record is patched by the
caller) or an ISO file that stands in the way of the growing ELF (IOPRP300.IMG).
The image size and every untouched sector stay as on the clean disc; old copies of moved
files are left in place (smaller patch).
"""
import binascii, os, shutil, struct

SECTOR = 2048
ELF_NAME = 'SLPM_656.73'
FREE = (2720, 400000)           # empty on the clean disc (checked by Layout.write)

def sectors(n):
    return (n + SECTOR - 1) // SECTOR

class Record:
    def __init__(self, path, rec_off, lba, size, is_dir):
        self.path, self.rec_off, self.lba, self.size, self.is_dir = path, rec_off, lba, size, is_dir

    @property
    def sectors(self):
        return sectors(self.size)

def _read_dir(f, lba, size, prefix, out):
    f.seek(lba * SECTOR)
    data = f.read(size)
    pos = 0
    while pos < len(data):
        n = data[pos]
        if n == 0:                      # records never cross sectors; skip to next
            pos = (pos // SECTOR + 1) * SECTOR
            continue
        ext, length = struct.unpack_from('<I4xI', data, pos + 2)
        flags, nlen = data[pos + 25], data[pos + 32]
        name = data[pos + 33:pos + 33 + nlen]
        if name not in (b'\0', b'\1'):
            name = name.decode('ascii').split(';')[0]
            rec = Record(prefix + name, lba * SECTOR + pos, ext, length, bool(flags & 2))
            out[rec.path] = rec
            if rec.is_dir:
                _read_dir(f, ext, length, rec.path + '/', out)
        pos += n
    return out

def records(path):
    """{'SLPM_656.73': Record, 'MODULES/IOPRP300.IMG': Record, ...}"""
    with open(path, 'rb') as f:
        f.seek(16 * SECTOR)
        pvd = f.read(SECTOR)
        assert pvd[1:6] == b'CD001', 'not an ISO 9660 image'
        ext, length = struct.unpack_from('<I4xI', pvd, 156 + 2)
        return _read_dir(f, ext, length, '', {})

def read_file(path, name, recs=None):
    rec = (recs or records(path))[name]
    return read_sectors(path, rec.lba, rec.size)

def read_sectors(path, lba, size):
    with open(path, 'rb') as f:
        f.seek(lba * SECTOR)
        return f.read(size)

# --- UDF ---------------------------------------------------------------------

def _udf_layout(f, last):
    """(partition start, {ISO LBA: FE sector}); File Entries lie between the partition
    start and `last` (the first file's LBA)."""
    part = None
    for s in range(32, 48):                             # main volume descriptor sequence
        f.seek(s * SECTOR)
        d = f.read(SECTOR)
        if struct.unpack_from('<H', d)[0] == 5:         # partition descriptor
            part = struct.unpack_from('<I', d, 188)[0]
    assert part, 'no UDF partition descriptor'
    fes = {}
    for s in range(part, last):
        f.seek(s * SECTOR)
        d = f.read(SECTOR)
        if struct.unpack_from('<H', d)[0] != 261 or d[16 + 11] != 5:   # File Entry of a file
            continue
        l_ea, l_ad = struct.unpack_from('<II', d, 168)
        assert l_ad == 8 and d[16 + 18] & 7 == 0, 'FE %d: expected one short_ad' % s
        fes[struct.unpack_from('<I', d, 176 + l_ea + 4)[0] + part] = s
    return part, fes

def _udf_set(f, fe_sector, part_start, lba, size):
    f.seek(fe_sector * SECTOR)
    d = bytearray(f.read(SECTOR))
    l_ea = struct.unpack_from('<I', d, 168)[0]
    struct.pack_into('<QQ', d, 56, size, sectors(size))
    struct.pack_into('<II', d, 176 + l_ea, size, lba - part_start)
    crc_len = struct.unpack_from('<H', d, 10)[0]
    struct.pack_into('<H', d, 8, binascii.crc_hqx(bytes(d[16:16 + crc_len]), 0))
    d[4] = sum(d[0:4] + d[5:16]) & 0xFF
    f.seek(fe_sector * SECTOR)
    f.write(d)

# --- layout ---------------------------------------------------------------------

class Layout:
    """Plan of a patched image. Virtual files first (their LBAs go into the ELF), then the
    ISO files, then write()."""

    def __init__(self, clean):
        self.clean = clean
        self.recs = records(clean)
        self.next = FREE[0]
        self.extents = []               # (lba, bytes, sectors to clear)
        self.iso = {}                   # name -> (lba, bytes)
        self.moved = []

    def alloc(self, n):
        lba = self.next
        if lba + n > FREE[1]:
            raise RuntimeError('no room left in the free area')
        self.next += n
        return lba

    def virtual(self, name, data, lba, have, move=False):
        """Place a file-table member (now at lba, `have` sectors). Returns (lba, sectors)."""
        need = max(sectors(len(data)), 1)
        if need > have or move:
            lba = self.alloc(need)
            self.moved.append(name)
            have = need
        self.extents.append((lba, data, have))
        return lba, need

    def files(self, files):
        """Place changed ISO files ({name: bytes}): in place when they fit; a grown ELF
        stays where it is and the small files behind it move to the free area."""
        recs = self.recs
        place = {n: (r.lba, r.sectors) for n, r in recs.items() if not r.is_dir}
        for name, data in sorted(files.items(), key=lambda kv: kv[0] != ELF_NAME):
            lba, have = place[name]
            need = max(sectors(len(data)), 1)
            if need > have and name != ELF_NAME:
                lba = self.alloc(need)
                self.moved.append(name)
            elif need > have:
                for n, (l, k) in list(place.items()):
                    if n != name and l < lba + need and l + k > lba:
                        assert n.startswith('MODULES/') and n not in files, '%s would overrun %s' % (name, n)
                        place[n] = (self.alloc(k), k)
                        self.iso[n] = (place[n][0], read_file(self.clean, n, recs))
                        self.moved.append(n)
            place[name] = (lba, need)
            self.iso[name] = (lba, data)

    def write(self, out):
        tmp = out + '.part'
        shutil.copyfile(self.clean, tmp)
        with open(tmp, 'r+b') as f:
            f.seek(FREE[0] * SECTOR)
            assert not f.read((self.next - FREE[0]) * SECTOR).strip(b'\0'), 'free area is not empty'
            part, fes = _udf_layout(f, min(r.lba for r in self.recs.values() if not r.is_dir))
            for lba, data, clear in self.extents:
                f.seek(lba * SECTOR)
                f.write(data + bytes(clear * SECTOR - len(data)))
            for name, (lba, data) in self.iso.items():
                rec = self.recs[name]
                clear = max(sectors(len(data)), rec.sectors if lba == rec.lba else 0)
                f.seek(lba * SECTOR)
                f.write(data + bytes(clear * SECTOR - len(data)))
                f.seek(rec.rec_off + 2)
                f.write(struct.pack('<I', lba) + struct.pack('>I', lba) +
                        struct.pack('<I', len(data)) + struct.pack('>I', len(data)))
                _udf_set(f, fes[rec.lba], part, lba, len(data))
        os.replace(tmp, out)

    def verify(self, out):
        """Read every ISO file back through the ISO tree and the UDF tree (pycdlib) and the
        virtual files by LBA; raise on any mismatch."""
        import io, pycdlib
        for lba, data, _ in self.extents:
            assert read_sectors(out, lba, len(data)) == data, 'LBA %d differs' % lba
        recs = records(out)
        cd = pycdlib.PyCdlib()
        cd.open(out)
        try:
            udf = {}
            for root, _, names in cd.walk(udf_path='/'):
                for n in names:
                    path = root.rstrip('/') + '/' + n
                    udf[path.upper()] = path
            for name, (lba, data) in self.iso.items():
                assert recs[name].lba == lba and read_file(out, name, recs) == data, '%s: ISO copy differs' % name
                buf = io.BytesIO()
                cd.get_file_from_iso_fp(buf, udf_path=udf['/' + name.upper()])
                assert buf.getvalue() == data, '%s: UDF copy differs' % name
        finally:
            cd.close()
