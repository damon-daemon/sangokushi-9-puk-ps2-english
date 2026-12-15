#!/bin/bash
# hname.sh image.iso outdir : headless boot -> main menu -> Register New Officers -> Register a New Officer ->
# Create -> Name -> name entry (outdir/name.png), saved as state 6 (~1.5 min). Leaves the emulator running.
# Short taps: tools/emu/htap.sh (80 ms; hpress's 250 ms auto-repeats in the letter grid).
D=$(cd "$(dirname "$0")" && pwd)
"$D/hmain.sh" "$1" "$2"
"$D/hpress.sh" /dev/null Down w Down w X w w
"$D/htap.sh" /dev/null X w w X w w w X w w
"$D/hshot.sh" "$2/name.png"
"$D/hstate.sh" save 6
