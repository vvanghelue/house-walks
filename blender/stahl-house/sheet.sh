#!/bin/bash
# sheet.sh 1,2,5: quick low-sample renders on one contact sheet (renders/sheet.jpg)
cd "$(dirname "$0")"; ${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender} -b *-house.blend -P render.py -- --views $1 --width ${2:-1120} --samples ${3:-28} --out renders --ext jpg 2>&1 | grep -E 'RENDERED|Error|rror:'
python3 - $1 <<'P'
import sys, glob
from PIL import Image
f = [glob.glob(f'renders/{v}-*.jpg')[0] for v in sys.argv[1].split(',')]; I = [Image.open(p) for p in f]; w, h = I[0].size; s = Image.new('RGB', (2 * w, (len(I) + 1) // 2 * h))
for i, im in enumerate(I): s.paste(im, (i % 2 * w, i // 2 * h))
s.save('renders/sheet.jpg', quality=92)
P
