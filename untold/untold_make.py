#!/usr/bin/env python3
"""Untold History Shorts renderer.

Usage: python3 untold_make.py spec.json out.mp4 [--preview DIR]

Spec:
{
 "scenes": [
   {"dur": 5, "kicker": "BOSTON · JANUARY 15, 1919", "head": ["A WAVE OF", "MOLASSES"],
    "art": "wave", "caption": ["It killed 21 people."], "counter": {"to": 21, "label": "DEAD"}},
   ...
 ]
}
art: city, tank, wave, train, crowd, court, ship, plane, clock, fire, mountains, sea, document, bomb, none
Last scene automatically gets the FOLLOW pill.
"""
import json, math, os, random, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
PAPER = (233, 220, 192)
INK = (38, 27, 18)
RED = (150, 28, 28)
BROWN = (92, 52, 22)
FONTS = "/usr/share/fonts"


def font(name, size):
    import glob
    hits = glob.glob(f"{FONTS}/**/{name}", recursive=True)
    return ImageFont.truetype(hits[0], size) if hits else ImageFont.load_default()


F_HEAD = font("Anton-Regular.ttf", 150)
F_HEAD_S = font("Anton-Regular.ttf", 118)
F_KICK = font("CrimsonText-SemiBold.ttf", 46)
F_CAP = font("CrimsonText-Regular.ttf", 58)
F_CAP_B = font("CrimsonText-SemiBold.ttf", 58)
F_NUM = font("Anton-Regular.ttf", 230)
F_SMALL = font("CrimsonText-SemiBold.ttf", 40)


def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def clamp(x):
    return max(0.0, min(1.0, x))


# ---------- background ----------
random.seed(7)
_bg = Image.new("RGB", (W, H), PAPER)
_n = Image.effect_noise((W // 2, H // 2), 22).resize((W, H)).convert("L")
_bg = Image.composite(Image.new("RGB", (W, H), (205, 188, 155)), _bg, _n.point(lambda v: int(max(0, v - 120) * 0.9)))
_vig = Image.new("L", (W, H), 0)
_vd = ImageDraw.Draw(_vig)
for i in range(60):
    a = int(255 * (i / 60) ** 2.2)
    _vd.rectangle([i * 9, i * 14, W - i * 9, H - i * 14], outline=255 - a, width=16)
_vig = _vig.filter(ImageFilter.GaussianBlur(60))
BG = Image.composite(Image.new("RGB", (W, H), (120, 95, 62)), _bg, _vig)
GRAINS = [Image.effect_noise((W // 3, H // 3), 40).resize((W, H)).convert("L").point(lambda v: 255 if v > 205 else 0) for _ in range(4)]


# ---------- art (drawn into region y 760..1460) ----------
GY = 1380  # ground line


def city(d, p, x0=0):
    rnd = random.Random(3)
    x = -40 + x0
    while x < W + 40:
        w = rnd.randint(70, 150)
        h = rnd.randint(120, 330)
        d.rectangle([x, GY - h, x + w, GY], fill=INK)
        if rnd.random() < 0.4:
            d.polygon([(x, GY - h), (x + w // 2, GY - h - 50), (x + w, GY - h)], fill=INK)
        for wy in range(GY - h + 25, GY - 30, 45):
            for wx in range(x + 14, x + w - 20, 32):
                if rnd.random() < 0.55:
                    d.rectangle([wx, wy, wx + 12, wy + 20], fill=PAPER if rnd.random() < 0.3 else (90, 70, 50))
        x += w + rnd.randint(4, 20)
    d.rectangle([0, GY, W, GY + 8], fill=INK)


def tank(d, p, crack=0.0):
    cx, top, bot, r = 540, 860, GY, 230
    d.rectangle([cx - r, top, cx + r, bot], fill=(70, 50, 32), outline=INK, width=8)
    d.ellipse([cx - r, top - 50, cx + r, top + 50], fill=(95, 70, 45), outline=INK, width=8)
    for y in range(top + 60, bot, 70):
        d.line([cx - r, y, cx + r, y], fill=INK, width=4)
        for rx in range(cx - r + 20, cx + r, 40):
            d.ellipse([rx - 4, y - 4, rx + 4, y + 4], fill=INK)
    if crack > 0:
        pts = [(cx + 10, bot)]
        rnd = random.Random(5)
        y = bot
        while y > bot - (bot - top) * crack:
            y -= 40
            pts.append((cx + rnd.randint(-40, 40), y))
        d.line(pts, fill=(20, 12, 6), width=12)
    d.rectangle([0, GY, W, GY + 8], fill=INK)


def wave(d, p):
    city(d, p)
    front = -250 + 1150 * ease(p)
    pts = [(-10, H)]
    for x in range(-10, int(front) + 10, 20):
        hgt = 250 * clamp((front - x) / 600) + 30 * math.sin(x / 40 + p * 20)
        pts.append((x, GY + 10 - hgt))
    pts.append((front + 60, GY + 10))
    pts.append((front + 60, H))
    d.polygon(pts, fill=BROWN)
    for x in range(0, int(front), 70):
        y = GY - 220 * clamp((front - x) / 600) + 15 * math.sin(x / 33 + p * 30)
        d.arc([x, y, x + 80, y + 50], 180, 330, fill=(150, 95, 45), width=7)


def train(d, p):
    y = 1080
    for x in range(0, W, 130):
        d.rectangle([x + 50, y + 30, x + 75, GY], fill=INK)
    d.rectangle([0, y, W, y + 34], fill=INK)
    tilt = 25 * ease(p)
    car = Image.new("RGBA", (520, 190), (0, 0, 0, 0))
    cd = ImageDraw.Draw(car)
    cd.rounded_rectangle([0, 0, 519, 170], 18, fill=(60, 42, 28), outline=INK, width=8)
    for wx in range(30, 480, 90):
        cd.rectangle([wx, 30, wx + 60, 90], fill=PAPER)
    cd.ellipse([60, 150, 110, 189], fill=INK)
    cd.ellipse([410, 150, 460, 189], fill=INK)
    car = car.rotate(-tilt, expand=True, resample=Image.BICUBIC)
    d._image.paste(car, (int(280 + 80 * ease(p)), int(y - 175 + 140 * ease(p))), car)
    d.rectangle([0, GY, W, GY + 8], fill=INK)


def crowd(d, p):
    rnd = random.Random(9)
    for row in range(3):
        for i in range(12):
            x = i * 95 + rnd.randint(-10, 10) + row * 40 - 40
            yb = GY - row * 70
            hgt = rnd.randint(170, 220)
            d.ellipse([x + 20, yb - hgt - 50, x + 70, yb - hgt], fill=INK)
            d.rounded_rectangle([x + 5, yb - hgt + 5, x + 85, yb], 30, fill=INK)
    d.rectangle([0, GY, W, GY + 8], fill=INK)


def court(d, p):
    d.polygon([(200, 940), (540, 800), (880, 940)], fill=INK)
    d.rectangle([180, 940, 900, 980], fill=INK)
    for x in range(230, 860, 125):
        d.rectangle([x, 1000, x + 50, 1320], fill=INK)
    d.rectangle([160, 1320, 920, 1380], fill=INK)
    # gavel
    a = -0.6 + 0.6 * abs(math.sin(p * math.pi * 3))
    cx, cy = 760, 1150
    hx, hy = cx + 200 * math.cos(a), cy + 200 * math.sin(a)
    d.line([cx, cy, hx, hy], fill=RED, width=22)


def ship(d, p):
    sea(d, p)
    x = 160 + 120 * p
    d.polygon([(x, 1220), (x + 760, 1220), (x + 680, 1320), (x + 60, 1320)], fill=INK)
    d.rectangle([x + 200, 1110, x + 560, 1220], fill=INK)
    for i, fx in enumerate([x + 250, x + 380, x + 510]):
        d.rectangle([fx, 980, fx + 55, 1110], fill=INK)
        d.rectangle([fx, 980, fx + 55, 1000], fill=RED)


def plane(d, p):
    x = -200 + 1400 * p
    y = 1000 + 80 * math.sin(p * 3)
    d.polygon([(x, y), (x + 360, y - 20), (x + 420, y), (x + 360, y + 20)], fill=INK)
    d.polygon([(x + 150, y), (x + 260, y - 140), (x + 300, y - 140), (x + 240, y)], fill=INK)
    d.polygon([(x + 150, y), (x + 260, y + 140), (x + 300, y + 140), (x + 240, y)], fill=INK)
    d.polygon([(x, y), (x + 40, y - 80), (x + 70, y - 80), (x + 60, y)], fill=INK)
    for i in range(6):
        d.ellipse([x - 60 - i * 60, y - 10 + i * 4, x - 30 - i * 60, y + 20 + i * 4], outline=(110, 90, 70), width=4)


def clock(d, p):
    cx, cy, r = 540, 1110, 250
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=PAPER, outline=INK, width=14)
    for k in range(12):
        a = k * math.pi / 6
        d.line([cx + (r - 40) * math.cos(a), cy + (r - 40) * math.sin(a), cx + (r - 15) * math.cos(a), cy + (r - 15) * math.sin(a)], fill=INK, width=10)
    am = -math.pi / 2 + p * math.pi * 2
    d.line([cx, cy, cx + 190 * math.cos(am), cy + 190 * math.sin(am)], fill=INK, width=12)
    d.line([cx, cy, cx + 120 * math.cos(-math.pi / 2 + p * 0.6), cy + 120 * math.sin(-math.pi / 2 + p * 0.6)], fill=RED, width=16)
    d.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=INK)


def fire(d, p):
    city(d, p)
    rnd = random.Random(int(p * 40))
    for i in range(14):
        x = i * 80 + rnd.randint(-20, 20)
        h = rnd.randint(150, 380)
        d.polygon([(x, GY), (x + 45, GY - h), (x + 90, GY)], fill=(190, 70, 25))
        d.polygon([(x + 20, GY), (x + 45, GY - h * 0.55), (x + 70, GY)], fill=(225, 150, 50))


def mountains(d, p):
    d.polygon([(-50, GY), (250, 900), (520, GY)], fill=INK)
    d.polygon([(300, GY), (640, 820), (1000, GY)], fill=(70, 52, 36))
    d.polygon([(640, 820), (580, 920), (700, 920)], fill=PAPER)
    d.polygon([(700, GY), (980, 980), (1200, GY)], fill=INK)
    d.rectangle([0, GY, W, GY + 8], fill=INK)


def sea(d, p):
    for k in range(7):
        y = 1240 + k * 30
        pts = [(x, y + 12 * math.sin(x / 60 + p * 8 + k)) for x in range(0, W + 20, 20)]
        d.line(pts, fill=INK if k % 2 == 0 else (90, 70, 50), width=6)


def document(d, p):
    d.rectangle([250, 820, 830, 1380], fill=(245, 235, 210), outline=INK, width=8)
    for y in range(900, 1300, 50):
        w = 480 if (y // 50) % 3 else 300
        d.line([300, y, 300 + w * ease(p * 1.5), y], fill=INK, width=10)
    d.ellipse([620, 1230, 770, 1360], outline=RED, width=10)


def bomb(d, p):
    city(d, p)
    r = 80 + 520 * ease(p)
    d.ellipse([540 - r, 900 - r * 0.7, 540 + r, 900 + r * 0.7], fill=(240, 225, 190), outline=(200, 120, 50), width=10)
    d.rectangle([500, 900, 580, GY], fill=(200, 180, 150))


ART = dict(city=city, tank=lambda d, p: tank(d, p), crack=lambda d, p: tank(d, p, crack=ease(p * 1.3)), wave=wave,
           train=train, crowd=crowd, court=court, ship=ship, plane=plane, clock=clock, fire=fire,
           mountains=mountains, sea=sea, document=document, bomb=bomb, none=lambda d, p: None)


# ---------- text ----------
def text_center(d, y, s, f, fill, stroke=0, sfill=None):
    w = d.textlength(s, font=f)
    d.text(((W - w) / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill)


def fit(lines, big, small):
    return big if all(ImageDraw.Draw(BG).textlength(l, font=big) < W - 120 for l in lines) else small


def render_scene_frame(sc, t, is_last):
    img = BG.copy()
    d = ImageDraw.Draw(img)
    p = clamp(t / sc["dur"])
    # art with ken burns
    art = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ad = ImageDraw.Draw(art)
    ART.get(sc.get("art", "none"), ART["none"])(ad, p)
    z = 1.0 + 0.05 * p
    art = art.resize((int(W * z), int(H * z)), Image.BICUBIC).crop((int(W * (z - 1) / 2), int(H * (z - 1) * 0.7), int(W * (z - 1) / 2) + W, int(H * (z - 1) * 0.7) + H))
    a_in = ease(t / 0.6)
    art.putalpha(art.getchannel("A").point(lambda v: int(v * a_in)))
    img.paste(art, (0, 0), art)
    d = ImageDraw.Draw(img)
    # kicker
    if sc.get("kicker"):
        k = sc["kicker"]
        kw = d.textlength(k, font=F_KICK)
        d.rectangle([(W - kw) / 2 - 24, 250, (W + kw) / 2 + 24, 318], fill=RED)
        text_center(d, 254, k, F_KICK, PAPER)
    # headline with pop
    head = sc.get("head", [])
    fh = fit(head, F_HEAD, F_HEAD_S)
    y = 360
    for i, line in enumerate(head):
        q = ease((t - 0.15 - i * 0.25) / 0.35)
        if q <= 0:
            y += fh.size * 1.08
            continue
        layer = Image.new("RGBA", (W, int(fh.size * 1.4)), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        text_center(ld, 0, line, fh, RED if i == len(head) - 1 and sc.get("red_last", True) else INK, 3, PAPER)
        s = 0.7 + 0.3 * q
        lw, lh = layer.size
        layer = layer.resize((int(lw * s), int(lh * s)), Image.BICUBIC)
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * q)))
        img.paste(layer, (int((W - layer.size[0]) / 2), int(y + (lh - layer.size[1]) / 2)), layer)
        y += fh.size * 1.08
    d = ImageDraw.Draw(img)
    # counter
    if sc.get("counter"):
        c = sc["counter"]
        v = int(round(c["to"] * ease((t - 0.5) / 1.6)))
        s = f"{v:,}{c.get('suffix', '')}"
        cy = int(y + 10)
        text_center(d, cy, s, F_NUM, RED, 4, PAPER)
        text_center(d, cy + 300, c.get("label", ""), F_KICK, INK)
    # caption
    cap = sc.get("caption", [])
    cq = ease((t - 0.9) / 0.5)
    if cap and cq > 0:
        box_h = len(cap) * 72 + 40
        top = 1470
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.rounded_rectangle([70, top, W - 70, top + box_h], 26, fill=(30, 20, 12, int(225 * cq)))
        for i, l in enumerate(cap):
            text_center(od, top + 18 + i * 72, l, F_CAP_B if i == 0 else F_CAP, (245, 232, 205, int(255 * cq)))
        img.paste(ov, (0, 0), ov)
        d = ImageDraw.Draw(img)
    if is_last:
        q = ease((t - 1.5) / 0.5)
        if q > 0:
            s = "FOLLOW FOR UNTOLD HISTORY"
            fw = d.textlength(s, font=F_SMALL)
            y0 = int(y + 20)
            d.rounded_rectangle([(W - fw) / 2 - 40, y0, (W + fw) / 2 + 40, y0 + 86], 43, fill=RED)
            text_center(d, y0 + 18, s, F_SMALL, PAPER)
    text_center(d, 175, "UNTOLD HISTORY", F_SMALL, (110, 80, 50))
    # grain + flicker
    g = GRAINS[int(t * FPS) % len(GRAINS)]
    img.paste((60, 45, 30), (0, 0), g.point(lambda v: v // 6))
    return img


def build(spec, out, preview=None):
    scenes = spec["scenes"]
    if preview:
        os.makedirs(preview, exist_ok=True)
        for i, sc in enumerate(scenes):
            render_scene_frame(sc, sc["dur"] * 0.8, i == len(scenes) - 1).save(f"{preview}/s{i}.jpg", quality=80)
        return
    tmp = tempfile.mkdtemp()
    vid = f"{tmp}/v.mp4"
    pr = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "24",
                           "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
    cuts = []
    tt = 0
    for i, sc in enumerate(scenes):
        cuts.append(tt)
        n = int(sc["dur"] * FPS)
        for f in range(n):
            pr.stdin.write(render_scene_frame(sc, f / FPS, i == len(scenes) - 1).tobytes())
        tt += sc["dur"]
    pr.stdin.close()
    pr.wait()
    total = tt
    # music: low drone + pulse + hits at scene cuts
    hits = "".join(f"[h{i}]" for i in range(len(cuts)))
    hit_srcs = []
    filt = []
    for i, c in enumerate(cuts):
        hit_srcs += ["-f", "lavfi", "-i", f"sine=f=55:d=1.2"]
        filt.append(f"[{3 + i}]volume=0.9,afade=t=out:st=0:d=1.2,adelay={int(c * 1000)}|{int(c * 1000)}[h{i}]")
    fc = (f"[0]volume=0.45[a];[1]volume=0.25,tremolo=f=0.5:d=0.6[b];[2]volume=0.12,tremolo=f=2:d=0.9[c];"
          + ";".join(filt) + f";[a][b][c]{hits}amix=inputs={3 + len(cuts)}:normalize=0,lowpass=f=900,"
          f"aecho=0.8:0.6:400:0.3,afade=t=in:d=1,afade=t=out:st={total - 1.5}:d=1.5,alimiter,volume=0.9[out]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error",
                    "-f", "lavfi", "-i", f"sine=f=73.42:d={total}", "-f", "lavfi", "-i", f"sine=f=110:d={total}",
                    "-f", "lavfi", "-i", f"sine=f=146.83:d={total}", *hit_srcs,
                    "-filter_complex", fc, "-map", "[out]", "-c:a", "aac", "-b:a", "128k", f"{tmp}/a.m4a"], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vid, "-i", f"{tmp}/a.m4a", "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-shortest", "-movflags", "+faststart", out], check=True)
    print("wrote", out, os.path.getsize(out))


if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    pv = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    build(spec, sys.argv[2], pv)
