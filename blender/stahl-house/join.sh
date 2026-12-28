#!/bin/bash
cd "$(dirname "$0")"; ${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender} -b --factory-startup -P build.py -- join stahl-house.blend parts/house.blend parts/site.blend parts/forest.blend parts/city.blend 2>&1 | grep -E 'Error|PART'
