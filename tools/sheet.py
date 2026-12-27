# Contact sheet of screenshots: python3 tools/sheet.py out.jpg columns cell-width a.png b.png ...
import sys; from PIL import Image
out, n, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); I = [Image.open(f).convert('RGB') for f in sys.argv[4:]]; h = round(w * I[0].height / I[0].width)
S = Image.new('RGB', (n * w, h * -(-len(I) // n)))
for i, m in enumerate(I): S.paste(m.resize((w, h), Image.LANCZOS), (i % n * w, i // n * h))
S.save(out, quality=88)
