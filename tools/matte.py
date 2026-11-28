"""Clean cut-outs of the character for the hero.

The background-removed PNG loses thin hair strands and has rough edges, so the transparency is
rebuilt here: solid areas come from the PNG, thin dark strands are recovered from the original
picture (flat grey backdrop), and edge colours are un-mixed from the backdrop so there is no halo.
The "pop" layer keeps only face, hair and hands (no clothes) so they can sit in front of the letters.
"""
import os

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
NOBG = os.path.join(HERE, "art", "wallhaven-ml2j69-nobg.png")
ORIG = os.path.join(HERE, "art", "wallhaven-ml2j69.jpg")
BG = 235.0


def build():
    """Returns (full, pop) as float arrays (H, W, 4) in the size of the background-removed PNG."""
    rb = Image.open(NOBG).convert("RGBA")
    W, H = rb.size
    pix = np.asarray(Image.open(ORIG).convert("RGB").resize((W, H), Image.LANCZOS)).astype(np.float32)
    a_rb = np.asarray(rb)[..., 3].astype(np.float32) / 255.0
    r, g, b = pix[..., 0], pix[..., 1], pix[..., 2]
    sat0 = pix.max(axis=2) - pix.min(axis=2)
    web = ((b - r) > 45) & (b > 150) & (g > 130) & (sat0 > 62)
    # the glowing node of the web and the line near the top need a looser test, only there
    yy0, xx0 = np.mgrid[0:H, 0:W]
    near_node = (xx0 < 420 * W / 2952.0) & (yy0 > 950 * H / 1352.0)
    near_top = (xx0 > 230 * W / 2952.0) & (xx0 < 400 * W / 2952.0) & (yy0 < 260 * H / 1352.0)
    web |= ((b - r) > 28) & (b > 150) & (near_node | near_top)
    web = cv2.dilate(web.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    pix = cv2.inpaint(np.clip(pix, 0, 255).astype(np.uint8), web.astype(np.uint8) * 255, 5, cv2.INPAINT_TELEA).astype(np.float32)
    r, g, b = pix[..., 0], pix[..., 1], pix[..., 2]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    sat = pix.max(axis=2) - pix.min(axis=2)
    orange = ((r - b) > 50) & (r > g + 12) & (g > b - 4)
    cyan = (b > 205) & (g > 185) & ((b - r) > 60)

    # thin dark strands from the original: darkness against the flat backdrop is the alpha
    a_d = np.clip((BG - lum) / (BG - 55.0), 0, 1)
    a_d[(sat > 60) | orange | cyan | (lum > 218)] = 0
    alpha = np.maximum(a_rb, a_d)

    # light fringe left by the removal tool: backdrop-coloured pixels hugging the edge
    near_edge = cv2.dilate((a_rb < 0.5).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    alpha[(lum > 224) & (sat < 14) & near_edge & (a_d < 0.05)] = 0
    alpha[web & (a_rb < 0.9)] = 0

    # un-mix the backdrop from partly transparent pixels
    partial = (alpha < 0.98) & (alpha > 0.02) & ~orange
    fg = pix.copy()
    for c in range(3):
        v = (pix[..., c] - (1 - alpha) * BG) / np.maximum(alpha, 0.05)
        fg[..., c] = np.where(partial, np.clip(v, 0, 255), pix[..., c])
    full = np.dstack([fg, alpha * 255.0])

    # pop layer: face, hair and hands only (no clothes), inside hand-placed soft regions
    flum = 0.2126 * fg[..., 0] + 0.7152 * fg[..., 1] + 0.0722 * fg[..., 2]
    fsat = fg.max(axis=2) - fg.min(axis=2)
    teal = ((fg[..., 2] - fg[..., 0]) > 14) & (flum < 125)
    forange = ((fg[..., 0] - fg[..., 2]) > 40) & (fg[..., 0] > fg[..., 1] + 10)
    skin = (flum >= 125) & (fsat < 60) & ~forange
    hair = (flum < 125) & ~teal & ~forange

    def poly(pts):
        m = np.zeros((H, W), np.uint8)
        cv2.fillPoly(m, [np.array([(x * 2 * W / 2952.0, y * 2 * H / 1352.0) for x, y in pts], np.int32)], 255)
        return cv2.GaussianBlur(m.astype(np.float32) / 255.0, (0, 0), 14 * W / 2952.0)

    head = poly([(60, 0), (860, 0), (860, 300), (700, 350), (480, 345), (330, 345), (310, 250), (60, 230)])
    point = poly([(100, 270), (250, 250), (330, 330), (470, 420), (470, 676), (100, 676)])
    raised = poly([(930, 280), (1110, 280), (1120, 676), (930, 676)])

    def clean(m):
        k = max(3, int(9 * W / 2952.0) | 1)
        m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
        # fill small holes (dark outlines, eye highlights) so each part is one solid piece
        inv = (1 - m).astype(np.uint8)
        n, lab, stats, _ = cv2.connectedComponentsWithStats(inv, 4)
        for i in range(1, n):
            x0, y0, w0, h0, area = stats[i]
            touches = x0 == 0 or y0 == 0 or x0 + w0 == W or y0 + h0 == H
            if not touches and area < 6000 * (W / 2952.0) ** 2:
                m[lab == i] = 1
        n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
        out = np.zeros_like(m)
        for i in range(1, n):
            if stats[i, cv2.CC_STAT_AREA] > 1500 * (W / 2952.0) ** 2:
                out[lab == i] = 1
        return cv2.GaussianBlur(out.astype(np.float32), (0, 0), 1.0)

    # the face area as one soft round piece, collar included (as in the earlier version)
    sx, sy = W / 2952.0, H / 1352.0
    rr = np.hypot(xx0 - 1070 * sx, yy0 - 585 * sy) / (430 * sx)
    face = np.clip((1.0 - rr) / 0.4, 0, 1) * cv2.GaussianBlur((~forange).astype(np.float32), (0, 0), 1.0)
    keep = np.maximum.reduce([clean(hair | skin) * head, face, clean(skin) * point, clean(skin) * raised])
    pop = full.copy()
    pop[..., 3] = full[..., 3] * np.clip(keep, 0, 1)
    return full, pop


def to_image(arr, w, h, crop_h=None):
    """Premultiplied, halo-free resize of an (H, W, 4) array, optionally cropping to the top crop_h rows."""
    if crop_h is not None:
        arr = arr[:crop_h]
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA").convert("RGBa")
    return im.resize((w, h), Image.LANCZOS).convert("RGBA")
