#!/usr/bin/env bash
# Records each demo step's real colored output and duration into runs/, for the replay page.
#   bash docs/course/soa/demo-replay/record.sh [steps...]   default: 1 2 3 4 5 6
set -u
here=$(cd "$(dirname "$0")" && pwd); out=$here/runs; mkdir -p "$out"
steps=("$@"); [ ${#steps[@]} = 0 ] && steps=(1 2 3 4 5 6)
for n in "${steps[@]}"; do
  t0=$(date +%s.%N)
  DEMO_COLOR=1 bash "$here/../demo.sh" --auto "$n" > "$out/step$n.ansi" 2>&1
  t1=$(date +%s.%N)
  python -c "print(round($t1-$t0,1))" > "$out/step$n.seconds"
  echo "step $n: $(cat "$out/step$n.seconds") s"
done
date -Iseconds > "$out/recorded-at"
