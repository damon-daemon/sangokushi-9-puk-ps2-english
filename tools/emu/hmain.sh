#!/bin/bash
# hmain.sh image.iso outdir : headless boot -> title -> main menu (outdir/menu.png), saved as state 7
# (main menu: Start a New Game / Load / Tutorial / Challenge / Register New Officers and Items / Edit
# Officers / Gallery ...). ~1 min. Then: hstate.sh load image.iso 7. Leaves the emulator running.
D=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$2"
"$D/headless.sh" stop >/dev/null; timeout 2 tail -f /dev/null
"$D/headless.sh" "$1"
timeout 45 tail -f /dev/null
for i in 1 2 3; do "$D/hpress.sh" /dev/null Return w w w; done   # movie -> title -> main menu
"$D/hshot.sh" "$2/menu.png"
"$D/hstate.sh" save 7
