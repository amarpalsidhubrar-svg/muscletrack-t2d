"""Write the app assets: portraits as lossy WebP, masks as lossless WebP
quantised to 32 levels (red = skin, green = hair, blue = eyes coverage)."""
import sys
import numpy as np
from PIL import Image

up, masks, out = sys.argv[1:4]
for n in range(1, 51):
    Image.open(f'{up}/p{n:02d}.png').convert('RGB').save(f'{out}/p{n:02d}.webp', 'WEBP', quality=88, method=6)
    m = np.asarray(Image.open(f'{masks}/m{n:02d}.png').convert('RGB')).astype(np.int32)
    q = np.where(m < 8, 0, np.where(m > 247, 255, (m // 8) * 8 + 4)).astype(np.uint8)
    Image.fromarray(q).save(f'{out}/m{n:02d}.webp', 'WEBP', lossless=True, method=6, quality=100)
print('exported')
