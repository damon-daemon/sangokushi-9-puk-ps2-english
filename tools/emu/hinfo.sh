#!/bin/bash
# hinfo.sh image.iso outdir : hgame.sh, hstate.sh save 1 (map), rest of the advisor talk -> START ->
# Info Lists menu, hstate.sh save 2 (shot info.png). ~5 min. Leaves the emulator running at the menu.
# Then e.g.: hpress.sh /dev/null Down w (x N), hpress.sh /dev/null X w w w (open), Q = L1 (Details tab).
D=$(cd "$(dirname "$0")" && pwd)
"$D/hgame.sh" "$1" "$2"
"$D/hstate.sh" save 1
for i in $(seq 12); do "$D/hpress.sh" /dev/null X w w; done   # rest of the advisor talk (opens a command)
for i in 1 2 3 4; do "$D/hpress.sh" /dev/null Z w w; done      # back to the map
"$D/hpress.sh" /dev/null w w w Return w w w                      # START menu
"$D/hpress.sh" "$2/info.png" X w w w w                         # Info Lists
"$D/hstate.sh" save 2
