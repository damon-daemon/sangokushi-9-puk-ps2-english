#!/bin/bash
# hlist.sh image.iso N out.png [tab presses] : load state 2 (Info Lists menu, from hinfo.sh), N Downs
# (0 = All Titles; All Units is skipped while greyed), open the list, press L1 (default once = the last
# tab, Details), screenshot.
D=$(cd "$(dirname "$0")" && pwd)
"$D/hstate.sh" load "$1" 2 >/dev/null
for i in $(seq "$2"); do "$D/hpress.sh" /dev/null Down w w; done   # two waits: one skipped presses
"$D/hpress.sh" "${3%.png}_m.png" w
"$D/hpress.sh" /dev/null X w w w
for i in $(seq "${4:-1}"); do "$D/hpress.sh" /dev/null Q w w; done
"$D/hpress.sh" "$3" w w w
