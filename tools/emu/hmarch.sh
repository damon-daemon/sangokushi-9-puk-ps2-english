#!/bin/bash
# hmarch.sh image.iso outdir : state 1 (map) -> Zhang Jiao marches from Ping Yuan to Ji (34 days) -> end the
# Strategy Phase (Triangle, OK) -> one Action Phase -> next Strategy Phase with the unit on the map, saved as
# state 3 (outdir/m*.png check shots). ~2 min. Info Lists > All Units is then enabled (state 3 -> Start, X,
# 5 Downs). Navigation is timing-sensitive: check the shots (m2 = target list with Ji selected).
D=$(cd "$(dirname "$0")" && pwd); H="$D/hpress.sh"
mkdir -p "$2"
"$D/hstate.sh" load "$1" 1 >/dev/null
$H /dev/null X w X w X w w                       # advisor talk
$H /dev/null X w; $H /dev/null Down X w          # command menu -> Army
$H /dev/null X w w; $H /dev/null X w w           # March -> Officers
$H /dev/null X w; $H /dev/null A w w             # Zhang Jiao, quick confirm
$H "$2/m1.png" Up w                              # -> OK
$H /dev/null X w w w; $H /dev/null L2 w w        # target list
$H /dev/null Down w; $H "$2/m2.png" Down w       # usually Ji, sometimes Ye (key repeat): either gives a unit
$H /dev/null X w w; $H /dev/null X w w; $H /dev/null Up w; $H /dev/null X w w w
$H "$2/m3.png" X w; $H /dev/null Z w Z w w Z w   # departure speech
$H /dev/null A w w; $H /dev/null Left w; $H /dev/null X   # end the Strategy Phase
for i in $(seq 10); do $H /dev/null w; done
$H /dev/null Z w Z w w Z w w
$H "$2/m4.png"
"$D/hstate.sh" save 3
