"""Bonus save: give the four hidden women with blank G_FACE slots (688 / 689 / 692 / 693) custom-officer portraits.

  find  = list the EE RAM words holding pid, face (+0x38, +0x3C) = (n, n) for the four officers
  set   = write the new face id (+0x3C) into the registered-officer objects (not the scenario person array)
Run with the play-data save loaded (Register New Officer menu, 40/100), then Save in the game. JP vaddrs.
"""
import os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'emu'))
import pine

FACES = {688: 800, 689: 790, 692: 808, 693: 815}   # 720-819 = player portraits (women 790-819); 820+ stay locked in the editor
PERSONS = (0x776F40, 0x776F40 + 0x375 * 0x148)
LO, HI = 0x493D00, 0x1F00000

def find():
    ram = pine.dump(LO, HI - LO)
    out = []
    for pid, face in FACES.items():
        for f in (pid, face):
            pat, p = struct.pack('<ii', pid, f), -1
            while (p := ram.find(pat, p + 1)) >= 0:
                if p % 4 == 0:
                    out.append((pid, f, LO + p - 0x38, struct.unpack_from('<I', ram, p - 0x38)[0]))
    return out

if __name__ == '__main__':
    for pid, face, obj, vt in find():
        arr = PERSONS[0] <= obj < PERSONS[1]
        print(pid, 'face', face, 'obj %x vtable %x' % (obj, vt), 'person array' if arr else '')
        if sys.argv[1] == 'set' and not arr and face == pid:
            pine.write32(obj + 0x3C, FACES[pid])
            print('  ->', pine.read32(obj + 0x3C))
