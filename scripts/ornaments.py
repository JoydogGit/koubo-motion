"""Parameterised commercial overlays. Coordinates are in 1080x1920 space."""
import math
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
GOLD = (255, 198, 66)
GOLD_LIGHT = (255, 233, 170)
GOLD_DEEP = (206, 132, 42)
WHITE = (255, 253, 246)
DARK_WARM = (22, 13, 6)
SOFT_RED = (255, 112, 78)
SUB_Y = 1535
HERO_Y = 270
class Scene:
    def __init__(self, roi):
        self.roi = tuple(roi)
        self.x0, self.y0, self.x1, self.y1 = roi
        self.w, self.h = self.x1 - self.x0, self.y1 - self.y0
        self.S = 1
        self.img = Image.new('RGBA', (self.w * self.S, self.h * self.S), (0, 0, 0, 0))

    def pt(self, x, y):
        return ((x - self.x0) * self.S, (y - self.y0) * self.S)

    def pts(self, pts):
        return [self.pt(x, y) for x, y in pts]

    def add(self, fn, glow=0, glow_gain=0.62, alpha_mul=1.0):
        layer = Image.new('RGBA', self.img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        fn(layer, d)
        if alpha_mul < 0.999:
            layer.putalpha(layer.getchannel('A').point(lambda a: int(a * alpha_mul)))
        if glow and glow > 0:
            g = layer.filter(ImageFilter.GaussianBlur(glow * self.S))
            if glow_gain != 1.0:
                g.putalpha(g.getchannel('A').point(lambda a: min(255, int(a * glow_gain))))
            self.img.alpha_composite(g)
        self.img.alpha_composite(layer)

    def finish(self):
        return self.img.resize((self.w, self.h), Image.Resampling.LANCZOS)


def col(rgb, a=255):
    return (int(rgb[0]), int(rgb[1]), int(rgb[2]), int(max(0, min(255, a))))


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def partial_polyline(pts, p):
    if p >= 1:
        return pts
    if p <= 0 or len(pts) < 2:
        return pts[:1]
    seg = [math.dist(pts[k], pts[k + 1]) for k in range(len(pts) - 1)]
    total = sum(seg)
    if total <= 1e-6:
        return pts[:1]
    target = total * clamp(p)
    out = [pts[0]]
    acc = 0
    for k, L in enumerate(seg):
        if acc + L <= target:
            out.append(pts[k + 1])
            acc += L
        else:
            r = (target - acc) / max(L, 1e-6)
            out.append((pts[k][0] + (pts[k + 1][0] - pts[k][0]) * r,
                        pts[k][1] + (pts[k + 1][1] - pts[k][1]) * r))
            break
    return out


def pts_from(sc, pts):
    return sc.pts(pts)


def draw_star(sc, cx, cy, r, alpha=255, color=GOLD_LIGHT, rot=0.0, glow=0):
    if r <= 0 or alpha <= 0:
        return
    def fn(im, d):
        ps = []
        for k in range(8):
            ang = rot + k * math.pi / 4
            rr = r if k % 2 == 0 else r * 0.28
            ps.append(sc.pt(cx + math.cos(ang) * rr, cy + math.sin(ang) * rr))
        d.polygon(ps, fill=col(color, alpha))
    sc.add(fn, glow=glow)


def draw_diamond(sc, cx, cy, r, alpha=255, color=GOLD, glow=0):
    if r <= 0 or alpha <= 0:
        return
    def fn(im, d):
        ps = sc.pts([(cx, cy - r), (cx + r * .72, cy), (cx, cy + r), (cx - r * .72, cy)])
        d.polygon(ps, fill=col(color, alpha))
    sc.add(fn, glow=glow)


def draw_polyline(sc, pts, width=6, alpha=255, color=GOLD, progress=1.0, glow=8, cap=True, close=False):
    if progress <= 0:
        return
    pp = partial_polyline(pts, progress)
    if close and progress >= 1:
        pp = pp + [pts[0]]
    if len(pp) < 2:
        return
    def fn(im, d):
        ps = sc.pts(pp)
        wpx = max(1, int(round(width * sc.S)))
        d.line(ps, fill=col(color, alpha), width=wpx, joint='curve')
        if cap:
            rr = wpx / 2
            for x, y in (ps[0], ps[-1]):
                d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=col(color, alpha))
    sc.add(fn, glow=glow)


def draw_ellipse_arc(sc, cx, cy, rx, ry, start_deg=-90, sweep_deg=360, width=6, alpha=255, color=GOLD, glow=8, progress=1.0):
    if progress <= 0 or rx <= 0 or ry <= 0:
        return
    sweep = sweep_deg * clamp(progress)
    if abs(sweep) < 0.2:
        return
    def fn(im, d):
        x0, y0 = sc.pt(cx - rx, cy - ry)
        x1, y1 = sc.pt(cx + rx, cy + ry)
        d.arc((x0, y0, x1, y1), start_deg, start_deg + sweep, fill=col(color, alpha),
              width=max(1, int(round(width * sc.S))))
    sc.add(fn, glow=glow)


def draw_dot(sc, cx, cy, r, alpha=255, color=GOLD, glow=6):
    if r <= 0 or alpha <= 0:
        return
    def fn(im, d):
        x0, y0 = sc.pt(cx - r, cy - r)
        x1, y1 = sc.pt(cx + r, cy + r)
        d.ellipse((x0, y0, x1, y1), fill=col(color, alpha))
    sc.add(fn, glow=glow)


def draw_underline_center(sc, cx, half, y, prog, width=7, alpha=255, glow=10, second=False):
    for sgn in (-1, 1):
        pts = [(cx, y), (cx + sgn * half * 0.55, y + 1), (cx + sgn * half, y)]
        draw_polyline(sc, pts, width=width, alpha=alpha, color=GOLD, progress=prog, glow=glow)
        if prog > .82:
            draw_diamond(sc, cx + sgn * half, y, 10, alpha, GOLD_LIGHT, glow=5)
    if second:
        p2 = clamp((prog - .25) / .75)
        if p2 > 0:
            draw_polyline(sc, [(cx - half * .72, y + 15), (cx + half * .72, y + 15)],
                          width=3, alpha=int(alpha * .8), color=GOLD_LIGHT, progress=p2, glow=5)


def draw_coin(sc, cx, cy, r, alpha=255, phase=0.0):
    if r <= 0 or alpha <= 0:
        return
    def fn(im, d):
        x0, y0 = sc.pt(cx - r, cy - r)
        x1, y1 = sc.pt(cx + r, cy + r)
        w = max(1, int(r * .16 * sc.S))
        d.ellipse((x0, y0, x1, y1), fill=col(GOLD_DEEP, alpha), outline=col(GOLD_LIGHT, alpha), width=w)
        rr = r * .68
        xa, ya = sc.pt(cx - rr, cy - rr)
        xb, yb = sc.pt(cx + rr, cy + rr)
        d.ellipse((xa, ya, xb, yb), outline=col(GOLD_LIGHT, int(alpha * .95)), width=max(1, int(r * .08 * sc.S)))
        # embossed diamond slot
        ps = sc.pts([(cx, cy - r * .38), (cx + r * .30, cy), (cx, cy + r * .38), (cx - r * .30, cy)])
        d.polygon(ps, fill=col(GOLD_LIGHT, int(alpha * .9)))
        # moving glint
        ang = phase
        gx = cx + math.cos(ang) * r * .55
        gy = cy + math.sin(ang) * r * .55
        draw_star(sc, gx, gy, r * .20, int(alpha * .8), (255, 248, 220), phase)
    sc.add(fn, glow=7, glow_gain=.45)


# ---------- Cue drawing ----------
def draw_hero_cue(cue, i, n):
    sc = Scene((0, 15, 1080, 545))
    info = cue
    size = info['size']
    width = info['width']
    cx, cy = 540, HERO_Y
    xL = max(38, cx - width / 2 - 18)
    xR = min(1042, cx + width / 2 + 18)
    upy = cy + size * 0.60 + 27
    p = ease((i + 1) / 13)
    pulse = 0.5 + 0.5 * math.sin(i * 0.22)
    variant = cue['kind']
    # soft warm halo behind text
    def halo(im, d):
        b = sc.pts([(xL - 12, cy - size * .58), (xR + 12, upy - 26)])
        d.ellipse((b[0][0], b[0][1], b[1][0], b[1][1]), fill=col((255, 186, 66), int(22 + 10 * pulse)))
    sc.add(halo, glow=26, glow_gain=.55)
    if variant == 'hero_spark':
        draw_underline_center(sc, cx, (xR - xL) / 2, upy, p, width=8, glow=12)
        for sgn in (-1, 1):
            sx = cx + sgn * (width / 2 + 58)
            if 40 < sx < 1040:
                tw = 12 + 7 * math.sin(i * .33 + (0 if sgn < 0 else 1.3))
                draw_star(sc, sx, cy - size * .34, tw * ease(i / 8), 235, GOLD_LIGHT, i * .05, glow=8)
        # rising motes
        rng = np.random.default_rng(11)
        for k in range(10):
            side = -1 if k % 2 == 0 else 1
            bx = cx + side * (width / 2 + 26 + rng.uniform(8, 56))
            if not (40 < bx < 1040):
                continue
            ph = rng.uniform(0, 1)
            tt = ((i / max(n, 1)) * 1.4 + ph) % 1.0
            yy = upy - 14 - tt * (size + 62)
            aa = int(210 * math.sin(math.pi * tt) * clamp(i / 6))
            draw_diamond(sc, bx, yy, 4 + 2 * (k % 2), aa, GOLD_LIGHT, glow=4)
    elif variant == 'hero_brackets':
        yT = cy - size * .55 - 8
        yB = upy - 14
        bl = 34 * p
        for sgn in (-1, 1):
            xx = xL if sgn < 0 else xR
            dx = sgn * 1
            draw_polyline(sc, [(xx + dx * bl, yT), (xx, yT), (xx, yB), (xx + dx * bl, yB)],
                          width=5, alpha=235, color=GOLD_LIGHT, progress=clamp((i + 1) / 9), glow=8)
        draw_underline_center(sc, cx, (xR - xL) / 2 * .86, upy, p, width=7, glow=11, second=True)
        for k in range(4):
            xx = xL + (xR - xL) * (k + .5) / 4
            aa = int(170 * (0.5 + 0.5 * math.sin(i * .25 + k)))
            draw_dot(sc, xx, cy - size * .56 - 26, 3.2, aa, GOLD_LIGHT, glow=3)
    elif variant == 'hero_coins':
        draw_underline_center(sc, cx, (xR - xL) / 2, upy, p, width=8, glow=12)
        # moving bright glint along underline
        gx = xL + (xR - xL) * ((i / max(n, 1) * 1.3) % 1.0)
        draw_star(sc, gx, upy, 12, 210, (255, 250, 225), i * .18, glow=6)
        # coin stacks at lower left/right
        for j, sgn in enumerate((-1, 1)):
            bx = cx + sgn * min(width / 2 + 28, 480)
            bx = max(86, min(994, bx))
            rise = ease((i - 2 - j * 2) / 10)
            if rise <= 0:
                continue
            for k in range(2):
                xx = bx + sgn * (k * 26 - 13)
                yy = upy + 58 - k * 15 - (1 - rise) * 22
                draw_coin(sc, xx, yy, 31, int(235 * rise), phase=i * .16 + k + j)
    elif variant == 'hero_ripple':
        draw_underline_center(sc, cx, (xR - xL) / 2 * .92, upy, p, width=7, glow=11)
        for sgn in (-1, 1):
            base_x = cx + sgn * (width / 2 + 38)
            for k in range(3):
                rr = 28 + k * 22 + 8 * ease(i / 14)
                aa = int(190 * (1 - k * .22) * clamp((i + 3) / 10) * (.72 + .28 * pulse))
                bx = base_x
                if not (30 < bx < 1050):
                    continue
                if sgn < 0:
                    draw_ellipse_arc(sc, bx, cy, rr * .52, rr, 130, -80, width=4, alpha=aa,
                                     color=GOLD_LIGHT, glow=5, progress=clamp((i + 1) / 10))
                else:
                    draw_ellipse_arc(sc, bx, cy, rr * .52, rr, -50, 80, width=4, alpha=aa,
                                     color=GOLD_LIGHT, glow=5, progress=clamp((i + 1) / 10))
        # small echo dots
        for k in range(5):
            yy = cy - size * .58 - 20 - k * 7
            aa = int(160 * max(0, math.sin(i * .22 - k * .6)))
            draw_diamond(sc, cx, yy, 4, aa, GOLD, glow=3)
    elif variant == 'hero_ring':
        rx = (xR - xL) / 2 + 10
        ry = size * .70
        draw_ellipse_arc(sc, cx, cy, rx, ry, -95, 360, width=5, alpha=225, color=GOLD_LIGHT,
                         glow=9, progress=clamp((i + 1) / 14))
        draw_ellipse_arc(sc, cx, cy, rx + 14, ry + 8, 80, -190, width=2.5, alpha=150, color=GOLD,
                         glow=5, progress=clamp((i + 2) / 16))
        # radial tick marks
        for k in range(8):
            ang = math.pi * 2 * k / 8 + 0.2
            r1 = 1.0
            r2 = 1.08
            if k % 2 == 0:
                r2 = 1.14
            x1, y1 = cx + math.cos(ang) * rx * r1, cy + math.sin(ang) * ry * r1
            x2, y2 = cx + math.cos(ang) * rx * r2, cy + math.sin(ang) * ry * r2
            draw_polyline(sc, [(x1, y1), (x2, y2)], width=3.5, alpha=int(190 * clamp((i - 4) / 8)),
                          color=GOLD_LIGHT, progress=1, glow=4)
        draw_underline_center(sc, cx, (xR - xL) / 2 * .58, upy, p, width=5, glow=8)
    elif variant == 'hero_ribbon':
        # flowing ribbons left/right behind text
        for j, off in enumerate((-1, 1)):
            pts = []
            for k in range(13):
                tt = k / 12
                xx = xL - 30 + (xR - xL + 60) * tt
                yy = cy + off * (size * .66 + 10) + 9 * math.sin(tt * math.pi * 3 + i * .18 + j)
                pts.append((xx, yy))
            draw_polyline(sc, pts, width=4.5 if j == 0 else 3, alpha=175 if j == 0 else 135,
                          color=GOLD_LIGHT if j == 0 else GOLD, progress=p, glow=7)
        draw_underline_center(sc, cx, (xR - xL) / 2 * .7, upy, p, width=7, glow=11)
        for k in range(6):
            sgn = -1 if k % 2 == 0 else 1
            sx = cx + sgn * (width / 2 + 20 + (k // 2) * 18)
            if 35 < sx < 1045:
                aa = int(180 * max(0, math.sin(i * .23 + k * 1.1)))
                draw_star(sc, sx, cy + (-1 if k < 2 else 1) * size * .58, 7 + (k % 2) * 3, aa,
                          GOLD_LIGHT, i * .07, glow=4)
    return sc.finish()


def draw_sub_cue(cue, i, n):
    sc = Scene((0, 1455, 1080, 1700))

    info = cue
    size = info['size']
    cy = SUB_Y
    kind = cue['kind']
    x0, x1 = cue['span']
    w = max(1, x1 - x0)
    cx = (x0 + x1) / 2
    uy = cy + size * 0.56 + 7
    p = ease((i + 1) / 10)
    pl = ease((i + 1) / 14)
    if kind == 'underline':
        draw_polyline(sc, [(x0 - 4, uy), (x1 + 4, uy)], width=6, alpha=240, color=GOLD,
                      progress=p, glow=9)
        if p > .85:
            draw_diamond(sc, x0 - 10, uy, 6, 230, GOLD_LIGHT, glow=4)
            draw_diamond(sc, x1 + 10, uy, 6, 230, GOLD_LIGHT, glow=4)
        # tiny inner highlight
        if p > .55:
            draw_polyline(sc, [(x0 + 5, uy + 1), (x1 - 5, uy + 1)], width=1.8, alpha=190,
                          color=GOLD_LIGHT, progress=clamp((p - .55) / .45), glow=2)
    elif kind == 'underline_ticks':
        draw_polyline(sc, [(x0 - 2, uy), (x1 + 2, uy)], width=5.5, alpha=235, color=GOLD,
                      progress=p, glow=8)
        for k in range(3):
            lx = x0 + w * (k + 1) / 4
            aa = int(210 * clamp((i - 5 - k) / 5))
            if aa > 0:
                draw_diamond(sc, lx, uy + 14, 4.5, aa, GOLD_LIGHT, glow=4)
    elif kind == 'bracket':
        yT = cy - size * .54
        yB = cy + size * .45
        xx0, xx1 = x0 - 16, x1 + 16
        b = 18 * p
        draw_polyline(sc, [(xx0 + b, yT), (xx0, yT), (xx0, yB)], width=5, alpha=235,
                      color=GOLD_LIGHT, progress=clamp((i + 1) / 8), glow=7)
        draw_polyline(sc, [(xx1 - b, yT), (xx1, yT), (xx1, yB)], width=5, alpha=235,
                      color=GOLD_LIGHT, progress=clamp((i + 1) / 8), glow=7)
        draw_polyline(sc, [(xx0 + w * .12, yB + 8), (xx1 - w * .12, yB + 8)], width=3.5,
                      alpha=200, color=GOLD, progress=pl, glow=5)
    elif kind == 'burst':
        cp = ease((i + 1) / 12)
        for k in range(9):
            ang = -math.pi * .95 + k * (math.pi * 1.9 / 8)
            if abs(math.sin(ang)) < .05:
                continue
            r1 = (size * .50) + 8 * cp
            r2 = r1 + 10 + 15 * cp * (1 - .25 * (k % 2))
            px, py = cx + math.cos(ang) * w * .34, cy + math.sin(ang) * size * .30
            xa, ya = px + math.cos(ang) * 6 * cp, py + math.sin(ang) * 6 * cp
            xb, yb = px + math.cos(ang) * (r2 - r1 + 8), py + math.sin(ang) * (r2 - r1 + 8)
            aa = int(220 * math.sin(math.pi * clamp((i + 1) / 15)))
            draw_polyline(sc, [(xa, ya), (xb, yb)], width=3.2, alpha=aa, color=GOLD_LIGHT,
                          progress=1, glow=4)
        draw_polyline(sc, [(x0, uy), (x1, uy)], width=5, alpha=int(220 * clamp((i - 2) / 8)),
                      color=GOLD, progress=pl, glow=7)
        if i > 7:
            draw_star(sc, x1 + 15, uy - 3, 9 + 2 * math.sin(i * .4), 220, GOLD_LIGHT, i * .12, glow=5)
    elif kind == 'dots4':
        ticks = cue['rel_ticks']
        for k, rf in enumerate(ticks):
            age = i - rf
            if age < 0:
                # small baseline dot guide? keep clean
                continue
            pp = ease((age + 1) / 7)
            # positions of marked characters
            tx0, tx1 = cue['targets'][k]
            tcx = (tx0 + tx1) / 2
            r = 6.5 * pp
            draw_diamond(sc, tcx, uy + 10, r, 235, GOLD_LIGHT if k % 2 == 0 else GOLD, glow=5)
            draw_ellipse_arc(sc, tcx, uy + 10, 16 + 9 * pp, 10 + 6 * pp, 0, 360, width=2,
                             alpha=int(140 * (1 - pp * .6)), color=GOLD, glow=3, progress=pp)
    elif kind == 'ring':
        rx = w / 2 + 24
        ry = size * .60
        # hand-drawn slightly irregular ellipse
        draw_ellipse_arc(sc, cx, cy - 2, rx, ry, -104, 380, width=5.5, alpha=238,
                         color=GOLD, glow=9, progress=pl)
        draw_polyline(sc, [(x0 - 6, uy + 2), (x1 + 8, uy - 1)], width=4.5, alpha=int(230 * clamp((i - 6) / 6)),
                      color=GOLD_LIGHT, progress=clamp((i - 5) / 8), glow=6)
        if i > 8:
            tw = 10 + 3 * math.sin(i * .35)
            draw_star(sc, x1 + rx * .72, cy - ry * .86, tw, 220, GOLD_LIGHT, i * .12, glow=5)
            draw_diamond(sc, x0 - rx * .5, uy + 8, 5, 210, GOLD_LIGHT, glow=4)
    elif kind == 'swash':
        pts = []
        for k in range(9):
            tt = k / 8
            xx = x0 - 6 + (w + 12) * tt
            yy = uy + 3 * math.sin(tt * math.pi) + 2
            pts.append((xx, yy))
        draw_polyline(sc, pts, width=5.5, alpha=235, color=GOLD, progress=p, glow=8)
        if p > .65:
            draw_polyline(sc, [(x1 + 4, uy + 1), (x1 - 8, uy - 8)], width=3.5, alpha=220,
                          color=GOLD_LIGHT, progress=clamp((p - .65) / .35), glow=4)
            draw_diamond(sc, x0 - 8, uy + 3, 5, 220, GOLD_LIGHT, glow=4)
    elif kind == 'globe':
        rx = w / 2 + 28
        ry = size * .72
        draw_ellipse_arc(sc, cx, cy - 1, rx, ry, -92, 360, width=4.5, alpha=230,
                         color=GOLD_LIGHT, glow=8, progress=clamp((i + 1) / 12))
        draw_ellipse_arc(sc, cx, cy - 1, rx * .50, ry, -90, 360, width=2.5, alpha=165,
                         color=GOLD, glow=4, progress=clamp((i + 2) / 13))
        # latitude arc
        draw_ellipse_arc(sc, cx, cy - 1, rx, ry * .40, 0, 360, width=2.5, alpha=165,
                         color=GOLD, glow=4, progress=clamp((i + 3) / 14))
        draw_polyline(sc, [(x0 - 4, uy + 7), (x1 + 4, uy + 7)], width=4.5, alpha=230,
                      color=GOLD, progress=clamp((i - 2) / 9), glow=7)
    elif kind == 'swaparrows':
        # two curved arrows above gold phrase showing change/swap
        yA = cy - size * .62
        for sgn in (-1, 1):
            pts = []
            for k in range(7):
                tt = k / 6
                xx = cx + sgn * (-w * .42 + w * .84 * tt)
                yy = yA - 10 * math.sin(tt * math.pi) - (0 if sgn > 0 else 5)
                pts.append((xx, yy))
            draw_polyline(sc, pts, width=4, alpha=225, color=GOLD_LIGHT if sgn > 0 else GOLD,
                          progress=p, glow=6)
            if p > .75:
                ex, ey = pts[-1]
                draw_polyline(sc, [(ex - 10 * sgn, ey - 6), (ex, ey), (ex - 10 * sgn, ey + 6)],
                              width=3.5, alpha=220, color=GOLD_LIGHT if sgn > 0 else GOLD,
                              progress=1, glow=4)
        draw_polyline(sc, [(x0, uy), (x1, uy)], width=4.5, alpha=225, color=GOLD,
                      progress=clamp((i - 3) / 8), glow=7)
    elif kind == 'ticks3':
        for k, rf in enumerate(cue['rel_ticks']):
            age = i - rf
            if age < 0:
                continue
            pp = ease((age + 1) / 6)
            # place under the three gold characters
            cxa = x0 + w * (k + .5) / 3
            draw_diamond(sc, cxa, uy + 10, 6 * pp, 238, GOLD_LIGHT if k % 2 == 0 else GOLD, glow=5)
            if age < 8:
                draw_ellipse_arc(sc, cxa, uy + 10, 14 + 8 * pp, 9 + 5 * pp, 0, 360, width=2,
                                 alpha=int(150 * (1 - pp * .6)), color=GOLD, glow=3, progress=pp)
        draw_polyline(sc, [(x0, uy), (x1, uy)], width=4, alpha=int(190 * clamp((i - 1) / 8)),
                      color=GOLD, progress=clamp((i - 1) / 10), glow=6)
    elif kind == 'ring_burst':
        rx = w / 2 + 24
        ry = size * .62
        draw_ellipse_arc(sc, cx, cy - 1, rx, ry, -100, 372, width=5, alpha=232,
                         color=GOLD, glow=8, progress=clamp((i + 1) / 11))
        bp = clamp((i - 5) / 12)
        if bp > 0:
            for k in range(7):
                ang = -math.pi * .85 + k * (math.pi * 1.7 / 6)
                cxr = cx + math.cos(ang) * (w * .72)
                cyr = cy + math.sin(ang) * (size * .66)
                ex = cxr + math.cos(ang) * 17 * ease(bp)
                ey = cyr + math.sin(ang) * 12 * ease(bp)
                aa = int(215 * math.sin(math.pi * bp))
                draw_polyline(sc, [(cxr, cyr), (ex, ey)], width=3, alpha=aa, color=GOLD_LIGHT,
                              progress=1, glow=4)
        if i > 9:
            tw = 10 + 3 * math.sin(i * .4)
            draw_star(sc, x1 + rx * .63, cy - ry * .9, tw, 230, GOLD_LIGHT, i * .15, glow=5)
    elif kind == 'wave':
        # animated twin sine waves under the phrase
        for row, (amp, wd, alpha) in enumerate(((5.5, 4.5, 230), (3.5, 3, 175))):
            pts = []
            for k in range(21):
                tt = k / 20
                xx = x0 - 16 + (w + 32) * tt
                yy = uy + 9 + row * 11 + amp * math.sin(tt * math.pi * 5 - i * .38 + row * 1.1)
                pts.append((xx, yy))
            draw_polyline(sc, pts, width=wd, alpha=alpha, color=GOLD if row == 0 else GOLD_LIGHT,
                          progress=clamp((i + 1) / 8), glow=6)
        for k in range(3):
            ph = (i * .045 + k * .33) % 1.0
            bx = x0 + w * (.2 + .3 * k) + 12 * math.sin(i * .15 + k)
            by = cy + size * .30 - ph * 22
            aa = int(150 * math.sin(math.pi * ph))
            if aa > 4:
                draw_dot(sc, bx, by, 2.6, aa, GOLD_LIGHT, glow=3)
    elif kind == 'ring_wait':
        rx = w / 2 + 24
        ry = size * .63
        prog = clamp((i + 1) / 32)
        draw_ellipse_arc(sc, cx, cy - 1, rx, ry, -90, 360, width=4.5, alpha=230,
                         color=GOLD, glow=8, progress=prog * .82)
        # clock hand tick
        if prog > .08:
            ang = -math.pi / 2 + prog * math.pi * 2 * .82
            hx = cx + math.cos(ang) * rx
            hy = cy - 1 + math.sin(ang) * ry
            draw_diamond(sc, hx, hy, 7, 245, GOLD_LIGHT, glow=6)
            # little inner hand
            draw_polyline(sc, [(cx, cy - 1), (cx + math.cos(ang) * rx * .55, cy + math.sin(ang) * ry * .55)],
                          width=2.5, alpha=int(180 * prog), color=GOLD_LIGHT, progress=1, glow=3)
        draw_polyline(sc, [(x0, uy + 2), (x1, uy + 2)], width=4, alpha=int(210 * clamp((i - 4) / 8)),
                      color=GOLD, progress=clamp((i - 3) / 9), glow=6)
    elif kind == 'dissolve':
        rng = np.random.default_rng(23)
        N = 26
        dur = max(1, n)
        for k in range(N):
            delay = rng.uniform(0, .18) * dur
            life = rng.uniform(.45, .85) * dur
            age = i - delay
            if age < 0 or age > life:
                continue
            tt = age / life
            bx = x0 + rng.uniform(0, w)
            vx = rng.uniform(-18, 26)
            vy = rng.uniform(-34, 12)
            xx = bx + vx * tt * 2
            yy = uy - 2 + vy * tt * 1.8
            aa = int(225 * (1 - tt) * min(1, tt * 7))
            if k % 3 == 0:
                draw_star(sc, xx, yy, 4.5 + 3 * (1 - tt), aa, GOLD_LIGHT, age * .1, glow=3)
            elif k % 3 == 1:
                draw_diamond(sc, xx, yy, 4.2, aa, GOLD, glow=3)
            else:
                draw_dot(sc, xx, yy, 2.4 + 1.6 * (1 - tt), aa, GOLD_LIGHT, glow=3)
        draw_polyline(sc, [(x0, uy), (x1, uy)], width=4.5, alpha=int(220 * max(0, 1 - i / max(1, dur * .8))),
                      color=GOLD, progress=clamp((i + 1) / 7), glow=7)
        # end wisp
        if i > dur * .5:
            tt = (i - dur * .5) / (dur * .5)
            draw_diamond(sc, x1 + (x1 - x0) * .14 * tt, uy - 2 - 12 * tt, 5 * (1 - tt), int(170 * (1 - tt)),
                         GOLD_LIGHT, glow=3)
    return sc.finish()


def draw_chart_cue(cue, i, n):
    sc = Scene((0, 35, 1080, 545))
    # glass panel at top right
    px0, py0, px1, py1 = 590, 108, 1022, 438
    pa = clamp((i + 1) / 6)
    def panel(im, d):
        r = 26 * sc.S
        b = sc.pts([(px0, py0), (px1, py1)])
        d.rounded_rectangle((b[0][0], b[0][1], b[1][0], b[1][1]), radius=r,
                            fill=col((22, 15, 9), int(132 * pa)),
                            outline=col(GOLD, int(155 * pa)), width=int(2.5 * sc.S))
    sc.add(panel, glow=0)
    # grid
    for gy in (194, 266, 338):
        draw_polyline(sc, [(px0 + 28, gy), (px1 - 28, gy)], width=1.2, alpha=int(42 * pa),
                      color=GOLD_LIGHT, progress=1, glow=0, cap=False)
    # descending candles
    rng = [182, 204, 238, 272, 312, 350]
    xs = [640, 701, 762, 823, 884, 945]
    for k in range(6):
        st = 2 + k * 2.2
        pp = ease((i - st + 2) / 6)
        if pp <= 0:
            continue
        x = xs[k]
        ymid = rng[k]
        bh = 24 + (k % 2) * 8
        top = ymid - bh / 2
        bot = ymid + bh / 2 - 2
        c = GOLD_LIGHT if k < 4 else SOFT_RED
        # wick
        draw_polyline(sc, [(x, top - 12), (x, bot + 12)], width=2.2, alpha=int(185 * pp), color=c, progress=1, glow=2)
        def candle(im, d, x=x, top=top, bot=bot, pp=pp, c=c):
            b = sc.pts([(x - 9, top), (x + 9, bot)])
            d.rounded_rectangle((b[0][0], b[0][1], b[1][0], b[1][1]), radius=4 * sc.S,
                                fill=col(c, int(220 * pp)))
        sc.add(candle, glow=5, glow_gain=.4)
    # zigzag trend line descending
    trend = [(630, 156), (684, 188), (724, 176), (780, 234), (820, 224), (884, 292), (930, 326), (978, 376)]
    pr = ease((i + 1) / 22)
    draw_polyline(sc, trend, width=5, alpha=230, color=GOLD, progress=pr, glow=9)
    if pr > .9:
        ex, ey = trend[-1]
        draw_polyline(sc, [(ex - 18, ey - 4), (ex, ey), (ex - 8, ey - 17)], width=5, alpha=235,
                      color=GOLD_LIGHT, progress=1, glow=6)
        draw_star(sc, ex - 4, ey + 2, 10 + 3 * math.sin(i * .5), 230, GOLD_LIGHT, i * .18, glow=6)
    # label dots top-left of panel
    for k in range(3):
        draw_dot(sc, px0 + 28 + k * 13, py0 + 24, 3.2, int(170 * pa), GOLD_LIGHT, glow=2)
    return sc.finish()
