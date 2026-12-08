"""Build soft skin / hair / eye masks for each portrait from the MediaPipe
segmentation and face landmarks, plus reference colours (Lab)."""
import sys, json
import numpy as np
import cv2
from PIL import Image
sys.path.insert(0, sys.argv[4])
from colour import rgb2lab

up, seg, out = sys.argv[1:4]
N = 384
LIPS_OUT = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185]
LIPS_IN = [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308, 415, 310, 311, 312, 13, 82, 81, 80, 191]
EYE_R = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
EYE_L = [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466]
BROW_R = [70, 63, 105, 66, 107, 55, 65, 52, 53, 46]
BROW_L = [300, 293, 334, 296, 336, 285, 295, 282, 283, 276]
OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400,
        377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
# 'others' class counted as hair: 'top' (above the brows), 'all', or 'none'.
OTHERS = {10: 'none', 11: 'all', 18: 'all', 29: 'all', 38: 'all', 44: 'all'}
NO_HAIR = {30}          # hijab: nothing to recolour
BEARD = {2: 1.0, 4: 1.0, 6: 1.0, 9: 1.0, 10: 1.0, 14: 1.0, 15: 1.0, 19: 1.0, 21: 1.0, 23: 1.0,
         1: 0.6, 7: 0.6, 11: 0.6, 16: 0.6, 18: 0.7, 22: 0.6, 25: 0.6}


def poly(lm, idx, grow=0):
    m = np.zeros((N, N), np.uint8)
    cv2.fillPoly(m, [np.round(lm[idx]).astype(np.int32)], 255)
    if grow:
        m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1,) * 2))
    return m.astype(np.float32) / 255


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def blur(m, k=3):
    return cv2.GaussianBlur(m, (0, 0), k)


meta = {}
for n in range(1, 51):
    rgb = np.asarray(Image.open(f'{up}/p{n:02d}.png').convert('RGB')).astype(np.float64) / 255
    lab = rgb2lab(rgb)
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    chroma = np.hypot(A, B)
    conf = np.load(f'{seg}/seg{n:02d}.npz')['conf'].astype(np.float32)[..., 0]
    bg, hair_c, body, face, clothes, others = conf
    lm = np.load(f'{seg}/lm{n:02d}.npy') * N
    yy = np.mgrid[0:N, 0:N][0].astype(np.float32)

    brow_y = lm[BROW_R + BROW_L][:, 1].mean()
    eyes_open = np.maximum(poly(lm, EYE_R, 2), poly(lm, EYE_L, 2))
    mouth_in = poly(lm, LIPS_IN, 1)
    lips = np.clip(poly(lm, LIPS_OUT, 1) - mouth_in, 0, 1)
    brows = np.maximum(poly(lm, BROW_R, 5), poly(lm, BROW_L, 5))

    # Hair: hair class plus 'others' where it is hair (buzz cuts, locs).
    mode = OTHERS.get(n, 'top')
    extra = others * (smooth(-yy, -brow_y, -brow_y + 25) if mode == 'top' else 1.0) if mode != 'none' else 0
    hair = np.clip(hair_c + extra, 0, 1)

    skin_seg = np.clip(face + body, 0, 1)
    # Skin reference: cheeks and forehead core.
    core = (skin_seg > 0.85) & (eyes_open == 0) & (brows == 0) & (lips == 0) & (mouth_in == 0)
    face_zone = poly(lm, OVAL) > 0
    upper = yy < lm[1][1]
    ref_px = lab[core & face_zone & upper]
    skin_ref = np.median(ref_px, 0)

    # Dark, desaturated-against-skin pixels on the face are hair (brows,
    # beard, stubble).
    # Local skin lightness (shading varies a lot across a face): a blurred
    # average of skin pixels that are not much darker than the skin tone.
    chroma_ref = np.hypot(skin_ref[1], skin_ref[2])
    w = (skin_seg * (L > skin_ref[0] - 30) * (chroma > 0.55 * chroma_ref)).astype(np.float32)
    num = cv2.GaussianBlur((L * w).astype(np.float32), (0, 0), 14)
    den = cv2.GaussianBlur(w, (0, 0), 14)
    Lloc = np.where(den > 1e-3, num / np.maximum(den, 1e-3), skin_ref[0])
    head = hair_c > 0.85
    hair_L = float(np.median(L[head])) if head.sum() > 50 else 10.0
    # How much of the pixel is covered by dark hair over the local skin.
    darker = np.clip((Lloc - L - 6) / max(float(skin_ref[0]) - hair_L, 15), 0, 1)
    brow_hair = brows * darker * 0.6   # brows only take part of the hair colour
    beard = np.zeros_like(L)
    if n in BEARD:
        full = BEARD[n] >= 1.0
        oval = poly(lm, OVAL, 12 if full else 2)
        lower = smooth(yy, lm[1][1] - 4, lm[1][1] + 6)  # below the nose tip
        beard = (oval * skin_seg * lower * darker
                 * (1 - lips) * (1 - mouth_in) * (1 - eyes_open))
        beard = blur(beard, 1.2)
    face_hair = np.clip(np.maximum(brow_hair, beard), 0, 1)
    if n in NO_HAIR:
        hair = np.zeros_like(hair)
    hair_all = np.clip(np.maximum(hair, face_hair * skin_seg), 0, 1)

    # Eyes: iris discs from the landmarks, inside the open eye, minus sclera
    # and specular highlights.
    xx = np.mgrid[0:N, 0:N][1].astype(np.float32)
    ring = np.zeros((N, N), np.float32)
    for c, rim in ((468, [469, 470, 471, 472]), (473, [474, 475, 476, 477])):
        cx, cy = lm[c]
        r = np.mean(np.linalg.norm(lm[rim] - lm[c], axis=1)) * 1.2
        d = np.hypot(xx - cx, yy - cy) / r
        # dark pupil in the middle, coloured iris, darker rim
        ring = np.maximum(ring, smooth(d, 0.32, 0.5) * (1 - smooth(d, 0.78, 1.02)))
    highlight = smooth(L, 35, 60)
    eyes = ring * poly(lm, EYE_R, 1) + ring * poly(lm, EYE_L, 1)
    eyes = np.clip(eyes, 0, 1) * (1 - highlight)
    eyes = blur(eyes, 0.6)

    skin = skin_seg * (1 - eyes_open) * (1 - mouth_in) * (1 - hair_all) * (1 - 0.3 * lips)
    skin = np.clip(skin, 0, 1)

    hair_core = hair > 0.85
    if hair_core.sum() < 500:
        hair_core = hair_all > 0.6
    hair_ref = np.median(lab[hair_core], 0) if hair_core.sum() > 50 else np.array([20.0, 0, 0])
    eye_core = eyes > 0.6
    eye_ref = np.median(lab[eye_core], 0) if eye_core.sum() > 5 else np.array([35.0, 5, 15])

    m = np.stack([skin, hair_all, eyes], -1)
    Image.fromarray((m * 255 + 0.5).astype(np.uint8)).save(f'{out}/m{n:02d}.png')
    meta[n] = {'skin': [round(float(v), 1) for v in skin_ref],
               'hair': [round(float(v), 1) for v in hair_ref],
               'eyes': [round(float(v), 1) for v in eye_ref],
               'hairPx': int(hair_core.sum()), 'eyePx': int(eye_core.sum())}
json.dump(meta, open(f'{out}/meta.json', 'w'), indent=1)
print('ok')
