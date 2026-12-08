"""sRGB <-> CIELAB (D65), the same formulas the app uses."""
import numpy as np

M = np.array([[0.4124564, 0.3575761, 0.1804375],
              [0.2126729, 0.7151522, 0.0721750],
              [0.0193339, 0.1191920, 0.9503041]])
MI = np.linalg.inv(M)
WHITE = np.array([0.95047, 1.0, 1.08883])


def to_lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def _f(t):
    return np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16 / 116)


def _fi(t):
    return np.where(t > 0.206893, t ** 3, (t - 16 / 116) / 7.787)


def rgb2lab(rgb):  # rgb float 0..1, (..., 3)
    xyz = to_lin(rgb) @ M.T / WHITE
    fx, fy, fz = _f(xyz[..., 0]), _f(xyz[..., 1]), _f(xyz[..., 2])
    return np.stack([116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)], -1)


def lab2rgb(lab):
    fy = (lab[..., 0] + 16) / 116
    fx = fy + lab[..., 1] / 500
    fz = fy - lab[..., 2] / 200
    xyz = np.stack([_fi(fx), _fi(fy), _fi(fz)], -1) * WHITE
    return to_srgb(xyz @ MI.T)


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def recolour(rgb, masks, refs, targets):
    """rgb float (H,W,3); masks name->(H,W) coverage 0..1; refs/targets Lab.
    Lightness moves by coverage * (target - reference). Colour: when the
    reference has a clear hue, rotate the hue and scale the chroma; when it
    is near grey (black hair, dark eyes), paint the target hue."""
    lab = rgb2lab(rgb)
    for name in ('skin', 'hair', 'eyes'):
        t = targets.get(name)
        if t is None:
            continue
        r = np.array(refs[name], float); t = np.array(t, float)
        m = masks[name]
        L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
        dL = t[0] - r[0]
        nL = L + dL
        if name == 'hair':
            nL = nL + smooth(m, 0.85, 1.0) * (nL - t[0]) * 0.6 * np.clip(dL / 60, 0, 1)
        nL = np.clip(nL, 0, 100)
        rC, tC = np.hypot(r[1], r[2]), np.hypot(t[1], t[2])
        if name == 'skin':
            # skin always has a clear hue: rotate it and scale the chroma
            ang = np.arctan2(t[2], t[1]) - np.arctan2(r[2], r[1])
            s = tC / max(rC, 1e-6)
            na = (a * np.cos(ang) - b * np.sin(ang)) * s
            nb = (a * np.sin(ang) + b * np.cos(ang)) * s
        else:
            # hair / eyes: how much of the reference hue the pixel has
            # (projection), or, for a near-grey reference, its lightness
            w = smooth(rC, 12, 22)
            par = np.clip((a * r[1] + b * r[2]) / max(rC * rC, 1e-6), 0, 1.5)
            q = np.clip(nL / max(t[0], 1), 0, 1) * (1 - 0.6 * smooth(nL, 85, 100))
            p = w * par + (1 - w) * q
            ta = t[1]
            if name == 'hair' and t[2] > 0:
                # hair over skin (beards, stubble, the hairline) reads warmer
                ta = ta + 0.25 * t[2] * smooth(masks['skin'], 0, 0.3)
            na, nb = ta * p, t[2] * p
        lab[..., 0] = L + m * (nL - L)
        lab[..., 1] = a + m * (na - a)
        lab[..., 2] = b + m * (nb - b)
    return lab2rgb(lab)
