#!/bin/bash
# hbio.sh image.iso outdir : hgame.sh, then advisor talk -> START -> Info Lists -> All Officers ->
# NOTE: the menu presses are timing-sensitive (landed on Forces / Items / Titles in 3 of 4 runs): check
# info.png / bio.png and steer by hand with hpress.sh if needed (All Officers = 5 Downs from All Titles).
# first officer -> Bio tab (bio.png). ~6 min. Leaves the emulator running.
D=$(cd "$(dirname "$0")" && pwd)
"$D/hgame.sh" "$1" "$2"
for i in $(seq 12); do "$D/hpress.sh" /dev/null X w w; done   # rest of the advisor talk (opens a command)
for i in 1 2 3 4; do "$D/hpress.sh" /dev/null Z w w; done      # back to the map
"$D/hpress.sh" /dev/null w w w Return w w w                      # START menu
"$D/hpress.sh" "$2/info.png" X w w w w                         # Info Lists
for i in 1 2 3 4 5; do "$D/hpress.sh" /dev/null Down w; done   # All Officers (All Units is skipped)
"$D/hpress.sh" /dev/null X w w w                               # officer list
"$D/hpress.sh" "$2/officer.png" X w w w                        # officer info
for i in 1 2 3 4 5 6; do "$D/hpress.sh" /dev/null Right w; done
"$D/hpress.sh" "$2/bio.png" X w w                              # Bio tab
