"""Crop the 50 portraits from the sheet at native size (square, above the
number label), then upscale each to SIZE with EDSR x4 and with bicubic."""
import sys
import numpy as np
import cv2
from PIL import Image

src, raw_dir, up_dir, model = sys.argv[1:5]
SIZE = 384
sheet = cv2.cvtColor(np.asarray(Image.open(src).convert('RGB')), cv2.COLOR_RGB2BGR)
cols = [(3, 184), (188, 359), (363, 524), (528, 689), (693, 854), (858, 1023), (1027, 1188), (1192, 1351), (1354, 1513), (1517, 1670)]
rows = [(3, 218), (221, 424), (428, 615), (618, 789), (793, 941)]
sr = cv2.dnn_superres.DnnSuperResImpl_create()
sr.readModel(model)
sr.setModel('edsr', 4)


def upsample(img):
    return sr.upsample(img)
n = 0
for (y0, y1) in rows:
    for (x0, x1) in cols:
        n += 1
        tile = sheet[y0:y1, x0:x1].copy()
        h, w = tile.shape[:2]
        band = tile[h - 42:h]
        ys, xs = np.nonzero(band.min(axis=2) > 185)
        top = h - 42 + max(0, ys.min() - 9) if len(xs) else h
        s = min(w, top - 2)
        cx = w // 2
        sq = tile[0:s, max(0, cx - s // 2):max(0, cx - s // 2) + s]
        cv2.imwrite(f'{raw_dir}/p{n:02d}.png', sq)
        big = upsample(sq)
        cv2.imwrite(f'{up_dir}/p{n:02d}.png', cv2.resize(big, (SIZE, SIZE), interpolation=cv2.INTER_AREA))
        cv2.imwrite(f'{up_dir}/b{n:02d}.png', cv2.resize(sq, (SIZE, SIZE), interpolation=cv2.INTER_CUBIC))
        print(n, s, flush=True)
