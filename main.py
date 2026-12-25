#!/usr/bin/env python3
"""Wordless deadpan illustration: a proud cat beside its obvious crime scene.
Pure standard library, deterministic, 1024x1024 PNG. Rendered at 2x and
box-downsampled for smooth edges. No text anywhere in the picture."""
import math, os, struct, zlib

SS = 2
W = H = 1024 * SS
buf = bytearray(W * H * 3)

def C(hexs):
    return tuple(int(hexs[i:i+2], 16) for i in (0, 2, 4))

INK    = C("3a2418")   # warm dark outline
WALL_T = C("f6e7c8"); WALL_B = C("ecd3a8")
FLOOR  = C("b97c4f"); FLOOR_D = C("9d6338")
RUG    = C("2e7d78"); RUG_IN = C("35938c"); RUG_RING = C("f2c14e")
CAT    = C("ee9433"); CAT_D = C("d97a1f"); CAT_DD = C("b85e12")
CREAM  = C("fff1d6"); PINK = C("e56b7f"); PINK_D = C("c94f64")
POT    = C("c65a35"); POT_D = C("a54426"); POT_L = C("dd7a4e")
SOIL   = C("4a2e1c"); SOIL_L = C("6b452a")
LEAF   = C("3e8e4f"); LEAF_D = C("2c6e3a"); LEAF_L = C("57ab66")
FLOWER = C("e56b9f"); FLOWER_C = C("f7c948")
COFFEE = C("5a3620"); CUP = C("f4f6f8"); CUP_D = C("c9d4dc")

def put(x, y, col):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i+3] = bytes(col)

def blend(x, y, col, a):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        for k in range(3):
            buf[i+k] = int(buf[i+k] * (1 - a) + col[k] * a)

def bbox(x0, y0, x1, y1):
    return (max(0, int(x0*SS)), max(0, int(y0*SS)),
            min(W-1, int(x1*SS)+1), min(H-1, int(y1*SS)+1))

def ellipse(cx, cy, rx, ry, col, rot=0.0, alpha=1.0):
    if rot == 0.0:  # scanline fill: one span per row
        y0, y1 = bbox(cx-rx, cy-ry, cx+rx, cy+ry)[1::2]
        cb = bytes(col)
        for y in range(y0, y1+1):
            v = (y / SS - cy) / ry
            if abs(v) > 1.0: continue
            half = rx * math.sqrt(1.0 - v*v)
            xa = max(0, int((cx-half)*SS)); xb = min(W-1, int((cx+half)*SS))
            if alpha >= 1.0:
                i = (y*W + xa) * 3
                buf[i:(y*W + xb + 1)*3] = cb * (xb - xa + 1)
            else:
                for x in range(xa, xb+1):
                    blend(x, y, col, alpha)
        return
    r = max(rx, ry)
    x0, y0, x1, y1 = bbox(cx-r, cy-r, cx+r, cy+r)
    ca, sa = math.cos(rot), math.sin(rot)
    for y in range(y0, y1+1):
        py = y / SS - cy
        for x in range(x0, x1+1):
            px = x / SS - cx
            u = (px*ca + py*sa) / rx
            v = (-px*sa + py*ca) / ry
            if u*u + v*v <= 1.0:
                if alpha >= 1.0: put(x, y, col)
                else: blend(x, y, col, alpha)

def ring(cx, cy, rx, ry, width, col, rot=0.0):
    # axis-aligned elliptical band via outer/inner scanline spans
    y0, y1 = bbox(cx-rx, cy-ry, cx+rx, cy+ry)[1::2]
    cb = bytes(col)
    for y in range(y0, y1+1):
        v = (y / SS - cy) / ry
        if abs(v) > 1.0: continue
        half = rx * math.sqrt(1.0 - v*v)
        vi = (y / SS - cy) / max(1.0, ry - width)
        half_i = (rx - width) * math.sqrt(max(0.0, 1.0 - vi*vi)) if abs(vi) <= 1.0 else 0.0
        for xa_f, xb_f in ((cx-half, cx-half_i), (cx+half_i, cx+half)):
            xa = max(0, int(xa_f*SS)); xb = min(W-1, int(xb_f*SS))
            if xb >= xa:
                buf[(y*W+xa)*3:(y*W+xb+1)*3] = cb * (xb-xa+1)

def polygon(pts, col, alpha=1.0):
    ys = [p[1] for p in pts]
    y0, y1 = bbox(0, min(ys), 0, max(ys))[1::2]
    n = len(pts); cb = bytes(col)
    for y in range(y0, y1+1):
        py = y / SS
        nodes = []
        j = n - 1
        for i in range(n):
            xi, yi = pts[i]; xj, yj = pts[j]
            if (yi > py) != (yj > py):
                nodes.append(xi + (py-yi) * (xj-xi) / (yj-yi))
            j = i
        nodes.sort()
        for a, b in zip(nodes[::2], nodes[1::2]):
            xa = max(0, int(a*SS)); xb = min(W-1, int(b*SS))
            if alpha >= 1.0:
                buf[(y*W+xa)*3:(y*W+xb+1)*3] = cb * (xb-xa+1)
            else:
                for x in range(xa, xb+1):
                    blend(x, y, col, alpha)

def capsule(xa, ya, xb, yb, r, col, alpha=1.0):
    x0, y0, x1, y1 = bbox(min(xa, xb)-r, min(ya, yb)-r, max(xa, xb)+r, max(ya, yb)+r)
    dx, dy = xb-xa, yb-ya
    L2 = dx*dx + dy*dy or 1.0
    for y in range(y0, y1+1):
        py = y / SS
        for x in range(x0, x1+1):
            px = x / SS
            t = max(0.0, min(1.0, ((px-xa)*dx + (py-ya)*dy) / L2))
            ex, ey = px-(xa+t*dx), py-(ya+t*dy)
            if ex*ex + ey*ey <= r*r:
                if alpha >= 1.0: put(x, y, col)
                else: blend(x, y, col, alpha)

def polyline(pts, r, col, alpha=1.0):
    step = max(2.0, r * 0.9)
    kept = [pts[0]]
    for p in pts[1:-1]:
        if math.hypot(p[0]-kept[-1][0], p[1]-kept[-1][1]) >= step:
            kept.append(p)
    kept.append(pts[-1])
    for a, b in zip(kept, kept[1:]):
        capsule(a[0], a[1], b[0], b[1], r, col, alpha)

def quad(p0, p1, p2, n=40):
    pts = []
    for i in range(n+1):
        t = i / n
        pts.append(((1-t)**2*p0[0] + 2*(1-t)*t*p1[0] + t*t*p2[0],
                    (1-t)**2*p0[1] + 2*(1-t)*t*p1[1] + t*t*p2[1]))
    return pts

def cubic(p0, p1, p2, p3, n=60):
    pts = []
    for i in range(n+1):
        t = i / n; u = 1-t
        pts.append((u**3*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*p3[0],
                    u**3*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*p3[1]))
    return pts

def outlined_ellipse(cx, cy, rx, ry, col, ow=5, rot=0.0):
    ellipse(cx, cy, rx+ow, ry+ow, INK, rot)
    ellipse(cx, cy, rx, ry, col, rot)

def outlined_polygon(pts, col, ow=5):
    polygon(pts, col)
    polyline(pts + [pts[0]], ow/2 + 1, INK)

# ---------------------------------------------------------------- background
for y in range(H):
    t = y / H
    if t < 0.665:  # wall gradient
        f = t / 0.665
        col = tuple(int(WALL_T[k] + (WALL_B[k]-WALL_T[k]) * f) for k in range(3))
    else:          # floor
        f = (t - 0.665) / 0.335
        col = tuple(int(FLOOR[k] + (FLOOR_D[k]-FLOOR[k]) * f * 0.55) for k in range(3))
    row = bytes(col) * W
    buf[y*W*3:(y+1)*W*3] = row

# skirting board + floor plank seams
polygon([(0, 668), (1024, 668), (1024, 690), (0, 690)], C("d9b988"))
polyline([(0, 668), (1024, 668)], 2.5, INK)
for i, fx in enumerate(range(-200, 1300, 210)):  # perspective plank joints
    polyline([(fx + 130, 690), (fx, 1024)], 2, FLOOR_D)
for fy in (760, 855, 960):
    polyline([(0, fy), (1024, fy)], 1.6, FLOOR_D)

# soft wall glow behind the cat (halo of innocence)
ellipse(375, 470, 320, 340, C("fbeecd"), alpha=0.35)
ellipse(375, 470, 245, 265, C("fdf3d8"), alpha=0.35)

# rug
ellipse(512, 872, 452, 118, INK)
ellipse(512, 868, 452, 118, RUG)
ring(512, 868, 408, 98, 7, RUG_RING)
ellipse(512, 868, 372, 82, RUG_IN)
ring(512, 868, 300, 60, 4, RUG)

# ground shadows
ellipse(385, 892, 235, 42, C("1d4f4b"), alpha=0.45)
ellipse(745, 858, 215, 38, C("1d4f4b"), alpha=0.45)

# ================================================================ THE MESS
# --- soil spill: a generous dark mound flowing from the pot mouth to the cat
ellipse(655, 862, 245, 58, SOIL)
ellipse(545, 878, 175, 46, SOIL)
ellipse(720, 845, 150, 42, SOIL_L)
ellipse(620, 838, 125, 38, SOIL_L)
ellipse(795, 888, 105, 34, SOIL)
for (sx, sy, sr) in [(455, 895, 22), (505, 855, 16), (660, 902, 24), (745, 885, 18),
                     (565, 912, 18), (820, 852, 14), (430, 862, 13), (625, 812, 12),
                     (705, 815, 10), (535, 822, 9), (865, 905, 16), (480, 922, 14),
                     (905, 868, 11), (585, 935, 12)]:
    ellipse(sx, sy, sr, sr*0.62, SOIL)
for (sx, sy, sr) in [(560, 862, 8), (650, 855, 7), (605, 882, 9), (725, 862, 6),
                     (510, 878, 7), (685, 830, 6), (780, 900, 7)]:
    ellipse(sx, sy, sr, sr*0.7, C("8a5f3a"))

# --- overturned flowerpot, lying on its side, mouth facing the cat
# body (tapered trapezoid, slightly tilted)
pot_body = [(652, 618), (858, 652), (858, 800), (652, 828)]
outlined_polygon(pot_body, POT, 6)
# shading + highlight bands along the body
polygon([(652, 760), (858, 738), (858, 800), (652, 828)], POT_D)
polygon([(652, 618), (858, 652), (858, 686), (652, 652)], POT_L)
polyline([(652, 652), (858, 686)], 3, POT_D)
# base end (right)
outlined_ellipse(858, 726, 30, 76, POT_D, 5)
ellipse(858, 726, 17, 58, C("8f3a20"))
# rim (left, the open mouth)
outlined_ellipse(652, 723, 52, 108, POT_L, 6)
ellipse(652, 723, 38, 92, C("7a341e"))
ellipse(640, 760, 30, 62, SOIL)          # soil still inside the mouth
ellipse(632, 795, 24, 40, SOIL_L)
# broken shard on the rug
outlined_polygon([(876, 902), (942, 876), (926, 920)], POT, 5)
polyline([(892, 900), (924, 888)], 3, POT_D)

# --- the plant, flopped out of the mouth onto the soil, leaves up where
#     everyone can see them
for (p0, p1, p2, p3) in [((645, 715), (585, 625), (540, 625), (515, 695)),
                          ((650, 755), (590, 735), (555, 775), (545, 835)),
                          ((652, 695), (620, 595), (575, 565), (540, 600))]:
    polyline(cubic(p0, p1, p2, p3), 6, LEAF_D)
leaves = [(515, 695, -0.9), (545, 835, -0.4), (540, 600, -1.1), (575, 655, -0.6),
          (590, 760, 0.15), (605, 615, -1.25), (560, 790, 0.45), (625, 700, -0.95),
          (520, 755, -0.2)]
for (lx, ly, lr) in leaves:
    ellipse(lx, ly, 48, 21, INK, lr)
    ellipse(lx, ly, 44, 18, LEAF, lr)
    capsule(lx - 37*math.cos(lr), ly - 37*math.sin(lr),
            lx + 37*math.cos(lr), ly + 37*math.sin(lr), 2.5, LEAF_L)
# one brave flower, face-down in the dirt in front of the pot mouth
for a in range(6):
    ang = a * math.pi / 3
    ellipse(712 + 30*math.cos(ang), 878 + 22*math.sin(ang), 27, 17, FLOWER, ang)
ellipse(712, 878, 17, 15, FLOWER_C)
ellipse(712, 878, 8, 7, C("d99a16"))

# muddy paw prints are stamped last, in front of everything (see below)

# ================================================================ THE CAT
# sitting bolt upright, chest out, chin high: innocence itself.
# tail, curled primly around the base with a striped tip
tail = cubic((545, 800), (640, 845), (615, 915), (470, 918)) + \
       cubic((470, 918), (380, 920), (300, 905), (262, 862))[1:]
polyline(tail, 34, INK)
polyline(tail, 27, CAT)
for t in (0.06, 0.16, 0.27):
    i = int(t * (len(tail)-1)); x, y = tail[i]
    capsule(x-4, y-24, x+10, y+24, 8, CAT_DD)
ellipse(262, 862, 30, 26, CAT_D)                   # tail tip

# haunches
outlined_ellipse(258, 778, 88, 118, CAT, 6, 0.25)
outlined_ellipse(502, 778, 88, 118, CAT, 6, -0.25)
for sx in (222, 538):                              # haunch stripes
    polyline(quad((sx, 712), (sx-14 if sx < 380 else sx+14, 762), (sx, 812)), 9, CAT_D)

# body: a proud pear
outlined_ellipse(380, 648, 168, 228, CAT, 6)
ellipse(380, 690, 118, 168, CREAM)                 # cream chest/belly
ellipse(380, 640, 92, 120, C("fff7e6"))
# side stripes peeking past the chest
for (sx, sy, d) in [(238, 600, 1), (232, 668, 1), (522, 600, -1), (528, 668, -1)]:
    polyline(quad((sx, sy), (sx + 34*d, sy + 12), (sx + 58*d, sy + 34)), 10, CAT_D)

# front legs, straight as columns, paws together
for lx in (322, 438):
    capsule(lx, 700, lx, 862, 34, INK)
    capsule(lx, 700, lx, 862, 27, CAT)
    outlined_ellipse(lx, 878, 42, 26, CAT, 5)
    for toe in (-15, 0, 15):
        polyline([(lx+toe, 862), (lx+toe, 884)], 3.5, CAT_DD)
# the guilty paw: caked in soil, held perfectly still
ellipse(438, 884, 34, 19, SOIL, alpha=0.85)
ellipse(420, 872, 16, 10, SOIL_L, alpha=0.9)
ellipse(458, 894, 14, 8, SOIL_L, alpha=0.9)
ellipse(322, 892, 20, 10, SOIL, alpha=0.45)

# ears
for (ex, flip) in [(268, 1), (492, -1)]:
    ear = [(ex, 300), (ex + 18*flip, 158), (ex + 108*flip, 248)]
    outlined_polygon(ear, CAT, 6)
    inner = [(ex + 22*flip, 282), (ex + 30*flip, 192), (ex + 84*flip, 252)]
    polygon(inner, PINK)
    polyline([(ex + 34*flip, 214), (ex + 60*flip, 252)], 4, PINK_D)

# head, held high
outlined_ellipse(380, 378, 172, 156, CAT, 6)
# forehead stripes
for (sx, ln) in [(322, 52), (380, 64), (438, 52)]:
    polyline(quad((sx, 238), (sx, 238+ln*0.6), (sx, 238+ln)), 11, CAT_D)
for (sx, d) in [(228, 1), (532, -1)]:              # cheek stripes
    polyline(quad((sx, 408), (sx + 36*d, 420), (sx + 62*d, 440)), 9, CAT_D)
    polyline(quad((sx+6*d, 452), (sx + 38*d, 466), (sx + 58*d, 486)), 8, CAT_D)
# muzzle
ellipse(380, 452, 96, 66, CREAM)
ellipse(380, 430, 70, 44, C("fff7e6"))
# serene closed eyes: two smug downward arcs, lashes of contentment
for ex in (302, 458):
    polyline(quad((ex-42, 372), (ex, 402), (ex+42, 372)), 9, INK)
    polyline([(ex-42, 372), (ex-54, 360)], 6, INK)
    polyline([(ex+42, 372), (ex+54, 360)], 6, INK)
# raised, unbothered brows
for ex in (302, 458):
    polyline(quad((ex-38, 330), (ex, 314), (ex+38, 330)), 6, CAT_DD)
# nose + the tiniest self-satisfied mouth
outlined_polygon([(362, 428), (398, 428), (380, 448)], PINK, 4)
polyline([(380, 448), (380, 460)], 5, INK)
polyline(quad((380, 460), (362, 478), (340, 468)), 6, INK)   # left lip
polyline(quad((380, 460), (404, 482), (430, 464)), 6, INK)   # smirk, deeper right
# blush of pure innocence
ellipse(262, 448, 30, 16, PINK, alpha=0.35)
ellipse(498, 448, 30, 16, PINK, alpha=0.35)
# whiskers, immaculate
for (wy, tilt) in [(428, -16), (448, 0), (468, 16)]:
    polyline(quad((292, wy), (205, wy+tilt*0.4), (128, wy+tilt)), 3.5, C("8a6a4a"))
    polyline(quad((468, wy), (555, wy+tilt*0.4), (632, wy+tilt)), 3.5, C("8a6a4a"))

# a single leaf stuck to the cat's shoulder. It has no idea how it got there.
ellipse(516, 566, 40, 17, INK, -0.8)
ellipse(516, 566, 36, 14, LEAF, -0.8)
capsule(492, 586, 540, 546, 2.5, LEAF_L)
# soil speckles on the cream chest
for (sx, sy, sr) in [(352, 612, 6), (404, 648, 5), (368, 700, 7), (420, 724, 4), (338, 748, 5)]:
    ellipse(sx, sy, sr, sr*0.75, SOIL_L, alpha=0.8)

# --- muddy paw prints: the evidence trail across the rug, pot -> cat
def pawprint(cx, cy, s, rot):
    ca, sa = math.cos(rot), math.sin(rot)
    def tr(dx, dy):
        return (cx + dx*ca - dy*sa, cy + dx*sa + dy*ca)
    x, y = tr(0, 9*s); ellipse(x, y, 16*s, 12*s, SOIL, rot)
    for dx in (-19, -7, 7, 19):
        x, y = tr(dx*s, -11*s); ellipse(x, y, 6.5*s, 9*s, SOIL, rot)
# soil texture clumps on top of the spill
for (sx, sy, sr) in [(640, 848, 13), (760, 838, 11), (575, 868, 10), (820, 872, 12),
                     (690, 905, 9), (610, 895, 8)]:
    ellipse(sx, sy, sr, sr*0.6, SOIL_L)
pawprint(775, 942, 1.25, 0.55)
pawprint(668, 966, 1.25, -0.45)
pawprint(568, 948, 1.2, 0.5)

# ---------------------------------------------------------------- PNG out
def downsample():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2*y) * W * 3; r1 = (2*y+1) * W * 3; ro = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6*x; i1 = r1 + 6*x; io = ro + 3*x
            for k in range(3):
                out[io+k] = (buf[i0+k] + buf[i0+3+k] + buf[i1+k] + buf[i1+3+k] + 2) // 4
    return bytes(out)

def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y*3072:(y+1)*3072] for y in range(1024))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

def main():
    rgb = downsample()
    for d in ("/output", "out"):
        try:
            os.makedirs(d, exist_ok=True)
            n = write_png(os.path.join(d, "entry.png"), rgb)
            print(f"wrote {d}/entry.png ({n} bytes)")
            return
        except OSError:
            continue
    raise SystemExit("no writable output directory")

if __name__ == "__main__":
    main()
