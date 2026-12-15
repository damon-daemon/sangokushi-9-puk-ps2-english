#!/bin/bash
# hgame.sh image.iso outdir : headless boot -> scenario 1 (184) -> force list -> Zhang Jiao ->
# settings (difficulty 上級, which adds the expert page) -> game start -> advisor talk.
# Screenshots: list.png (force list), start.png (first map screen), sheet.png (8 more Circle
# presses: advisor speech boxes with names). ~4 min. Leaves the emulator running.
# Pad (hpress.sh names): X = Circle, Z = Cross, A = Triangle (quick confirm 即決), L2 = list.
# Single presses with waits: two presses of the same direction in one hpress call often count once.
D=$(cd "$(dirname "$0")" && pwd)
"$D/hmenu.sh" "$1" "$2"
"$D/hpress.sh" /dev/null X w w                          # scenario 1 -> description
"$D/hpress.sh" /dev/null X w w                          # -> force menu
"$D/hpress.sh" /dev/null X w w                          # -> force map
"$D/hpress.sh" "$2/list.png" L2 w w                     # -> force list
"$D/hpress.sh" /dev/null Right w X w w                  # Zhang Jiao selected (1/8)
"$D/hpress.sh" /dev/null A w w w                        # -> force menu
"$D/hpress.sh" /dev/null A w w w                        # -> settings
"$D/hpress.sh" /dev/null Right w w                      # difficulty 上級
"$D/hpress.sh" /dev/null A w w w                        # -> expert settings
"$D/hpress.sh" /dev/null A w w w w w w w w w w w w w w   # -> memory-card check -> map
"$D/hpress.sh" "$2/start.png" X w w w
"$D/hsteps.sh" "$2/sheet.png" 8 X
