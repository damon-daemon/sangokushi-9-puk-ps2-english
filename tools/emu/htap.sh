#!/bin/bash
# htap.sh out.png key... : short taps (80 ms), keys as hpress (X = Circle)
D=$(cd "$(dirname "$0")" && pwd); PY="$D/../../.venv/bin/python"
for k in "${@:2}"; do
  case "$k" in
    X) b=Circle;; Z) b=Cross;; S) b=Triangle;; A) b=Square;; Return) b=Start;; BackSpace) b=Select;;
    Q) b=L1;; W) b=R1;; *) b=$k;;
  esac
  "$PY" "$D/vpad.py" hold "$b" 80 >/dev/null; timeout 0.35 tail -f /dev/null
done
timeout 0.5 tail -f /dev/null
[ "$1" = /dev/null ] || "$D/hshot.sh" "$1"
