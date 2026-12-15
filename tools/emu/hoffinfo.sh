#!/bin/bash
# hoffinfo.sh image.iso outdir : state 2 (Info Lists menu) -> All Officers -> X on the first officer = officer
# Info dialog (standalone panel 0x26B480) -> outdir/t0.png, then Right + X through the tabs -> t1..t6.png.
D=$(cd "$(dirname "$0")" && pwd)
"$D/hstate.sh" load "$1" 2 >/dev/null
"$D/hpress.sh" /dev/null Up w w
"$D/hpress.sh" /dev/null Up w w
"$D/hpress.sh" "$2/m.png" w
"$D/hpress.sh" /dev/null X w w w
"$D/hpress.sh" "$2/t0.png" X w w w
for i in 1 2 3 4 5 6; do
  "$D/hpress.sh" /dev/null Right w
  "$D/hpress.sh" "$2/t$i.png" X w w
done
