import sys, os, json
sys.path.insert(0, '.')
import render
from PIL import Image, ImageDraw
def sheet(items, out, cols=4):
    ims = []
    for k, t in items:
        p = 'test/f_%s_%.1f.png' % (k, t); render.still(k, t, p); ims.append((Image.open(p).resize((480, 270)), '%s @ %.1f' % (k, t)))
    rows = (len(ims) + cols - 1) // cols; S = Image.new('RGB', (cols * 484, rows * 292), 'white'); d = ImageDraw.Draw(S)
    for n, (im, lab) in enumerate(ims):
        x, y = (n % cols) * 484, (n // cols) * 292; S.paste(im, (x + 2, y + 2)); d.text((x + 6, y + 274), lab, fill='black')
    S.save(out)
if __name__ == '__main__':
    items = [(int(a.split(':')[0]), float(a.split(':')[1])) for a in sys.argv[2:]]
    sheet(items, sys.argv[1])
