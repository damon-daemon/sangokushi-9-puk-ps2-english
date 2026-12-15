#!/bin/bash
# hmenu.sh image.iso outdir : headless boot -> title -> main menu (menu.png) -> scenario list
# (scenario.png). ~1 min. Leaves the emulator running (tools/emu/headless.sh stop).
D=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$2"
"$D/headless.sh" stop >/dev/null; timeout 2 tail -f /dev/null
"$D/headless.sh" "$1"
timeout 45 tail -f /dev/null
for i in 1 2 3; do "$D/hpress.sh" /dev/null Return w w w; done   # movie -> title -> main menu
"$D/hshot.sh" "$2/menu.png"
"$D/hpress.sh" "$2/scenario.png" X w w w                        # new game -> scenario list
