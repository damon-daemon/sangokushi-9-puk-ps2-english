#!/bin/bash
# hoff.sh image.iso out.png [tab presses] : state 2 (Info Lists menu) -> Up Up (wraps to All Items, then All Officers) -> open
# -> L1 (default once = Details tab) -> screenshot. Down presses skip; one Up from All Titles is reliable.
D=$(cd "$(dirname "$0")" && pwd)
"$D/hstate.sh" load "$1" 2 >/dev/null
"$D/hpress.sh" /dev/null Up w w
"$D/hpress.sh" /dev/null Up w w
"$D/hpress.sh" "${2%.png}_m.png" w
"$D/hpress.sh" /dev/null X w w w
for i in $(seq "${3:-1}"); do "$D/hpress.sh" /dev/null Q w w; done
"$D/hpress.sh" "$2" w w w
