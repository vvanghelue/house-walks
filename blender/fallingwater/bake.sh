#!/bin/sh
# Every light bake, strictly one Blender at a time and one job per process: several at once fill the memory and can crash macOS (GPU driver panic).
# Finished jobs are skipped, so it can be stopped and started again. ./bake.sh [samples]   Logs in bake/log-*.txt.
B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}; cd "$(dirname "$0")" || exit 1
if ! mkdir bake/lock 2>/dev/null; then
  if kill -0 "$(cat bake/lock/pid 2>/dev/null)" 2>/dev/null; then echo "already running"; exit 1; fi
fi
echo $$ > bake/lock/pid; trap 'rm -rf bake/lock' EXIT; trap 'exit 1' INT TERM; rm -f bake/finished
calm() {                                             # wait until enough memory is free
  n=0; while [ "$(memory_pressure | awk '/free percentage/{print $NF+0}')" -lt "${MINFREE:-45}" ]; do n=$((n+1)); [ $n -gt 60 ] && { echo "not enough free memory, stopped" >> bake/log-run.txt; exit 1; }; sleep 10; done
}
job() {                                              # job state last-output
  [ -f "bake/$3.npy" ] && return; calm
  $B -b bake/web.blend -P web_bake.py -- --out bake --mode "$2" --samples "$S" --jobs "$1" >> "bake/log-$2.txt" 2>&1
  [ -f "bake/$3.npy" ] || { echo "job $1 $2 failed" >> bake/log-run.txt; exit 1; }
}
S=${1:-96}
job floor day floor; job albedo day albedo; job tex day tex_boulder
for m in day dusk; do for j in C S ground rock fall A B; do job $j $m ${j}_$m; done; job plants $m wood_$m; job env $m envin_$m; job pano $m pano_$m; done
echo done > bake/finished
