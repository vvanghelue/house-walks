#!/bin/bash
# build.sh [house site forest city]: rebuild the given parts (all by default) one after the other, then join them.
cd "$(dirname "$0")"; B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}; mkdir -p parts
for p in ${@:-house site forest city}; do $B -b --factory-startup -P build.py -- $p parts/$p.blend > parts/$p.log 2>&1; done
grep -hE 'Error|error:|PART|patches|shrubs|triangles|city' parts/*.log
./join.sh
