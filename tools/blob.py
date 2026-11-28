"""Chunky, rounded, touching letters: the giant wordmark silhouette from the reference.

The word is set in the heavy display face, overlapped, fattened and rounded with
morphology, then traced back to one vector outline so it can clip an image.
"""
import cv2
import numpy as np
from fontTools.pens.basePen import BasePen
from fontTools.pens.transformPen import TransformPen

import lib


class _Flat(BasePen):
    def __init__(self, gs):
        super().__init__(gs)
        self.contours, self.cur = [], None

    def _moveTo(self, p):
        self.cur = [p]

    def _lineTo(self, p):
        self.cur.append(p)

    def _curveToOne(self, a, b, c):
        p0 = self.cur[-1]
        for t in np.linspace(0, 1, 16)[1:]:
            u = 1 - t
            self.cur.append((u**3 * p0[0] + 3 * u * u * t * a[0] + 3 * u * t * t * b[0] + t**3 * c[0],
                             u**3 * p0[1] + 3 * u * u * t * a[1] + 3 * u * t * t * b[1] + t**3 * c[1]))

    def _qCurveToOne(self, a, b):
        p0 = self.cur[-1]
        for t in np.linspace(0, 1, 12)[1:]:
            u = 1 - t
            self.cur.append((u * u * p0[0] + 2 * u * t * a[0] + t * t * b[0],
                             u * u * p0[1] + 2 * u * t * a[1] + t * t * b[1]))

    def _closePath(self):
        if self.cur:
            self.contours.append(self.cur)
        self.cur = None

    _endPath = _closePath


def blob_path(word, x, y, w, h, track=-0.1, fatten=6, close=16, open_=26, size=400, S=2, weight="900"):
    """Returns an SVG path 'd' of the rounded word, fitted exactly into the box (x, y, w, h)."""
    fc = lib.FACES[weight]
    k = size / fc.upm
    pad = int(size * 0.3)
    total = lib.measure(word, size, weight, track)
    W, H = int(total + 2 * pad), int(size * 1.3 + 2 * pad)
    base = pad + size * 0.98
    mask = np.zeros((H * S, W * S), np.uint8)
    pen_x = pad
    for ch in word:
        flat = _Flat(fc.gs)
        fc.gs[fc.cmap[ord(ch)]].draw(TransformPen(flat, (k * S, 0, 0, -k * S, pen_x * S, base * S)))
        letter = np.zeros_like(mask)
        for c in flat.contours:
            tmp = np.zeros_like(mask)
            cv2.fillPoly(tmp, [np.round(np.array(c)).astype(np.int32)], 255)
            letter ^= tmp
        mask |= letter
        pen_x += fc.adv(ch) * k + track * size

    def ell(r):
        r = max(1, int(r * S))
        return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))

    mask = cv2.dilate(mask, ell(fatten))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, ell(close))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, ell(open_))
    ys, xs = np.nonzero(mask)
    bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    cnts, _ = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    parts = []
    for c in cnts:
        c = cv2.approxPolyDP(c, 0.8 * S, True)[:, 0, :].astype(np.float64)
        if len(c) < 3:
            continue
        px = (c[:, 0] - bx0) / (bx1 - bx0) * w + x
        py = (c[:, 1] - by0) / (by1 - by0) * h + y
        pts = ["%.1f %.1f" % (a, b) for a, b in zip(px, py)]
        parts.append("M" + "L".join(pts) + "Z")
    return "".join(parts)


def tall_path(word, x, y, w, h, gap, weight="900"):
    """Tall, narrow letters that fill the box (x, y, w, h) edge to edge, with `gap` between them."""
    from fontTools.pens.boundsPen import BoundsPen
    from fontTools.pens.svgPathPen import SVGPathPen

    fc = lib.FACES[weight]
    items = []
    for ch in word:
        g = fc.gs[fc.cmap[ord(ch)]]
        bp = BoundsPen(fc.gs)
        g.draw(bp)
        items.append((g,) + tuple(bp.bounds))
    ytop = max(i[4] for i in items)
    ybot = min(i[2] for i in items)
    sx = (w - gap * (len(items) - 1)) / sum(i[3] - i[1] for i in items)
    sy = h / (ytop - ybot)
    cur, out = x, []
    for g, x0, y0, x1, y1 in items:
        pen = SVGPathPen(fc.gs, ntos=lambda v: ("%.1f" % v).rstrip("0").rstrip("."))
        g.draw(TransformPen(pen, (sx, 0, 0, -sy, cur - x0 * sx, y + h + ybot * sy)))
        out.append(pen.getCommands())
        cur += (x1 - x0) * sx + gap
    return "".join(out)
