#!/bin/bash
# build.sh [house rocks forest]: rebuild the given parts (all by default) at the same time, then join them.
cd "$(dirname "$0")"; B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}; mkdir -p parts
for p in ${@:-house rocks forest}; do $B -b --factory-startup -P build.py -- $p parts/$p.blend > parts/$p.log 2>&1 & done; wait
grep -hE 'Error|error:|PART|stones|rocks|patches|shrubs' parts/*.log
./join.sh
