#!/bin/bash
cd "$(dirname "$0")"; ${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender} -b --factory-startup -P build.py -- join fallingwater.blend parts/house.blend parts/rocks.blend parts/forest.blend 2>&1 | grep -E 'Error|PART'
