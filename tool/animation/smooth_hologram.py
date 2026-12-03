"""Turn the 16 key poses of the ChatGPT hologram GIF into a smooth loop.

Usage (needs: pip install opencv-python-headless numpy pillow):
    python tool/animation/smooth_hologram.py hologram.gif out/hologram [fps] [upscale]
Writes out/hologram.webp (for the app), out/hologram.gif (preview) and a
few sample frames.

- Motion-compensated in-betweens (DIS optical flow, both directions).
- Eased timing per move: wave, double biceps, turn to the back and return
  to the front so the loop is seamless.
- Breathing (tiny vertical scale anchored at the feet) and a lub-dub
  heartbeat glow on the red heart and arteries.

The storyboard below expects the 16-frame layout of the first render:
0-4 standing, 5-7 wave, 8-9 standing, 10-11 double biceps, 12-13 turning,
14-15 back view. Adjust it if a new render has different key poses.
"""
import math
import sys

import cv2
import numpy as np
from PIL import Image, ImageSequence

SRC, OUT = sys.argv[1], sys.argv[2]
FPS = int(sys.argv[3]) if len(sys.argv) > 3 else 24
SCALE = int(sys.argv[4]) if len(sys.argv) > 4 else 1

keys = []
for frame in ImageSequence.Iterator(Image.open(SRC)):
    im = cv2.cvtColor(np.asarray(frame.convert('RGB')), cv2.COLOR_RGB2BGR)
    if SCALE != 1:
        im = cv2.resize(im, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_LANCZOS4)
    keys.append(im.astype(np.float32))
H, W = keys[0].shape[:2]

dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
dis.setFinestScale(0)
dis.setVariationalRefinementIterations(10)
_flow_cache = {}


def flow(a, b):
    key = (a, b)
    if key not in _flow_cache:
        ga = cv2.cvtColor(keys[a].astype(np.uint8), cv2.COLOR_BGR2GRAY)
        gb = cv2.cvtColor(keys[b].astype(np.uint8), cv2.COLOR_BGR2GRAY)
        _flow_cache[key] = dis.calc(ga, gb, None)
    return _flow_cache[key]


gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))


def sample(img, fx, fy):
    return cv2.remap(img, fx, fy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def between(a, b, t):
    """Frame at fraction t from key a to key b."""
    if t <= 0:
        return keys[a]
    if t >= 1:
        return keys[b]
    fab, fba = flow(a, b), flow(b, a)
    from_a = sample(keys[a], gx - t * fab[..., 0], gy - t * fab[..., 1])
    from_b = sample(keys[b], gx - (1 - t) * fba[..., 0], gy - (1 - t) * fba[..., 1])
    # Favour the nearer key a little more than linear for crisper poses.
    w = t * t * (3 - 2 * t)
    return from_a * (1 - w) + from_b * w


def ease(x):
    return x * x * (3 - 2 * x)


# (from, to, seconds, active) - active moves raise the heart rate.
IDLE, MOVE = False, True
story = [
    # Breathing idle.
    (0, 1, .8, IDLE), (1, 2, .8, IDLE), (2, 3, .8, IDLE), (3, 4, .8, IDLE),
    # Wave: arm up, two waves, arm down.
    (4, 5, .45, MOVE), (5, 6, .4, MOVE), (6, 7, .3, MOVE), (7, 6, .3, MOVE),
    (6, 7, .3, MOVE), (7, 6, .3, MOVE), (6, 5, .4, MOVE), (5, 8, .5, MOVE),
    (8, 9, .8, IDLE),
    # Double biceps: raise, flex pulse twice, release.
    (9, 10, .5, MOVE), (10, 11, .35, MOVE), (11, 11, .3, MOVE), (11, 10, .3, MOVE),
    (10, 11, .3, MOVE), (11, 11, .35, MOVE), (11, 10, .35, MOVE), (10, 9, .5, MOVE),
    (9, 9, .4, IDLE),
    # Turn round for the back pose, hold, flex, turn back to the front.
    (9, 12, .55, MOVE), (12, 13, .45, MOVE), (13, 14, .45, MOVE), (14, 15, .4, MOVE),
    (15, 15, .4, MOVE), (15, 14, .35, MOVE), (14, 15, .35, MOVE), (15, 15, .3, MOVE),
    (15, 14, .4, MOVE), (14, 13, .45, MOVE), (13, 12, .45, MOVE), (12, 0, .55, MOVE),
]

# Heart and arteries mask per key (red, saturated, bright).
def red_mask(img):
    hsv = cv2.cvtColor(img.astype(np.uint8), cv2.COLOR_BGR2HSV)
    m = (((hsv[..., 0] < 10) | (hsv[..., 0] > 165)) & (hsv[..., 1] > 100) & (hsv[..., 2] > 90))
    m = cv2.dilate(m.astype(np.float32), np.ones((3, 3), np.uint8))
    return cv2.GaussianBlur(m, (0, 0), 2.5 * SCALE)


def lub_dub(p):
    p %= 1.0
    bump = lambda at, wdt: math.exp(-((p - at) / wdt) ** 2)
    return min(1.0, bump(.1, .055) + .6 * bump(.3, .06))


frames = []
phase = 0.0
t_total = 0.0
for a, b, secs, active in story:
    n = max(1, round(secs * FPS))
    for k in range(n):
        x = ease(k / n)
        img = between(a, b, x) if a != b else keys[a].copy()
        # Breathing: tiny vertical stretch anchored at the feet.
        breath = math.sin(2 * math.pi * t_total / 3.6)
        sy = 1 + .006 * breath
        M = np.float32([[1, 0, 0], [0, sy, (1 - sy) * (H * .97)]])
        img = cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REPLICATE)
        # Heartbeat glow.
        bpm = 88 if active else 70
        phase += bpm / 60 / FPS
        beat = lub_dub(phase)
        mask = red_mask(img)[..., None]
        glow = cv2.GaussianBlur(mask, (0, 0), 5 * SCALE)[..., None]
        img = img + (mask * .45 + glow * .9) * beat * np.float32([70, 40, 255])
        frames.append(np.clip(img, 0, 255).astype(np.uint8))
        t_total += 1 / FPS

print(f'{len(frames)} frames, {t_total:.1f} s at {FPS} fps, {W}x{H}')
pil = [Image.fromarray(cv2.cvtColor(f, cv2.COLOR_BGR2RGB)) for f in frames]
pil[0].save(f'{OUT}.webp', save_all=True, append_images=pil[1:], duration=round(1000 / FPS),
            loop=0, quality=80, method=6)
gif = [p.convert('P', palette=Image.ADAPTIVE, colors=192) for p in pil]
gif[0].save(f'{OUT}.gif', save_all=True, append_images=gif[1:], duration=round(1000 / FPS),
            loop=0, optimize=True)
for i in [0, 40, 90, 110, 180, 215, 260, 300]:
    if i < len(pil):
        pil[i].save(f'{OUT}_frame{i:03d}.png')
