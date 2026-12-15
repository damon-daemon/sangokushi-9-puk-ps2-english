#!/bin/bash
# hstate.sh save SLOT            : save the running headless PCSX2 to a state slot
# hstate.sh load image.iso SLOT  : (re)start the headless PCSX2 on image, load the slot (~35 s)
# States are per ELF CRC (build/pcsx2h/PCSX2/sstates/SLPM-65673 (CRC).SLOT.p2s) and hold the
# game RAM (M_MSG, segment...): a state is only valid for the build that made it. After a rebuild:
# hgame.sh once, then hstate.sh save 1. Slot 1 = in game after hgame.sh (map, advisor talk).
D=$(cd "$(dirname "$0")" && pwd); PY="$D/../../.venv/bin/python"
case "$1" in
  save) "$PY" "$D/pine.py" save "$2"; timeout 5 tail -f /dev/null ;;
  load)
    "$D/headless.sh" stop >/dev/null; timeout 2 tail -f /dev/null
    "$D/headless.sh" "$2"
    timeout 25 tail -f /dev/null
    "$PY" "$D/pine.py" load "$3"; timeout 5 tail -f /dev/null ;;
  *) sed -n 2,6p "$0"; exit 1 ;;
esac
exit 0
