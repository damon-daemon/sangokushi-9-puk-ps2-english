#!/bin/bash
# hgallery.sh image.iso outdir : hmain.sh (boot -> main menu, state 7), then unlock every movie and item of the
# Gallery by PINE writes (system object [0x74EC68] + 0x34F8: item-obtained bitset 5 words (156 items),
# + 0x3C movie-seen bits 0-17), open View the Gallery and save state 8 (Watch Movies / Listen to BGM / View the
# Item Collection: Down x 0 / 1 / 2 + X). Counts above the real totals ("50/20") come from the extra bits.
D=$(cd "$(dirname "$0")" && pwd); PY="$D/../../.venv/bin/python"
"$D/hmain.sh" "$1" "$2"
b=$("$PY" "$D/pine.py" read 0x74EC68 4 | awk '{print strtonum("0x"$4$3$2$1)}')
a=$((b + 0x34f8))
for o in 0 4 8 12; do "$PY" "$D/pine.py" write $((a + o)) ffffffff; done
"$PY" "$D/pine.py" write $((a + 16)) ffffff0f
"$PY" "$D/pine.py" write $((a + 0x3c)) ffff0300
for i in 1 2 3 4 5 6; do "$PY" "$D/vpad.py" hold Down 80 >/dev/null; timeout 0.8 tail -f /dev/null; done
"$D/hpress.sh" "$2/gallery.png" X w w
"$D/hstate.sh" save 8
