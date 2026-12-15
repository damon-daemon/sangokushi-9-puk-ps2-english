#!/bin/bash
# hdlg.sh image.iso outdir ups [downs] : state 2 (Info Lists menu) -> N Ups (+ M Downs) -> open the list ->
# X on the first row = the list's Info dialog (standalone panel layout) -> outdir/d0.png (outdir/m.png = menu).
D=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$2"
"$D/hstate.sh" load "$1" 2 >/dev/null
for i in $(seq "${3:-0}"); do "$D/hpress.sh" /dev/null Up w w; done
for i in $(seq "${4:-0}"); do "$D/hpress.sh" /dev/null Down w w; done
"$D/hpress.sh" "$2/m.png" w
"$D/hpress.sh" "$2/l.png" X w w w
"$D/hpress.sh" "$2/d0.png" X w w w
