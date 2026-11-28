"""Generate the repository icon and GitHub social preview (original artwork)."""

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)

BG_TOP = (30, 64, 175)  # indigo-blue
BG_BOTTOM = (14, 116, 144)  # teal
CURTAIN = (248, 250, 252)
FOLD = (203, 213, 225)
ROD = (226, 232, 240)
BADGE = (59, 130, 246)


def gradient(size, top, bottom):
    w, h = size
    img = Image.new("RGB", size)
    px = img.load()
    for y in range(h):
        t = y / (h - 1)
        c = tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        for x in range(w):
            px[x, y] = c
    return img


def panel(draw, x0, x1, top, bottom, folds, inner_left):
    """Draw one curtain panel with a wavy hem and fold lines."""
    w = x1 - x0
    pts = [(x0, top), (x1, top)]
    steps = 60
    for i in range(steps + 1):
        t = i / steps
        x = x1 - t * w
        y = bottom + math.sin(t * math.pi * folds * 2) * w * 0.035
        pts.append((x, y))
    draw.polygon(pts, fill=CURTAIN)
    for k in range(1, folds * 2):
        fx = x0 + w * k / (folds * 2)
        draw.line([(fx, top + w * 0.06), (fx, bottom - w * 0.03)], fill=FOLD, width=max(2, int(w * 0.035)))
    # tie-back shading on the inner edge
    edge = x1 if inner_left else x0
    draw.line([(edge, top), (edge, bottom)], fill=FOLD, width=max(2, int(w * 0.03)))


def bluetooth(draw, cx, cy, s, width):
    """Bluetooth rune centred at (cx, cy), height 2*s."""
    top = (cx, cy - s)
    bot = (cx, cy + s)
    r_up = (cx + s * 0.5, cy - s * 0.5)
    r_dn = (cx + s * 0.5, cy + s * 0.5)
    l_up = (cx - s * 0.5, cy - s * 0.5)
    l_dn = (cx - s * 0.5, cy + s * 0.5)
    draw.line([l_up, r_dn, bot, top, r_up, l_dn], fill="white", width=width, joint="curve")


def icon(size):
    S = size * 4  # supersample
    img = gradient((S, S), BG_TOP, BG_BOTTOM).convert("RGBA")
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * 0.22), fill=255)
    img.putalpha(mask)
    d = ImageDraw.Draw(img)

    m = S * 0.17
    rod_y = S * 0.24
    d.rounded_rectangle([m * 0.8, rod_y - S * 0.025, S - m * 0.8, rod_y + S * 0.025], radius=int(S * 0.025), fill=ROD)
    for x in (m * 0.8, S - m * 0.8):
        d.ellipse([x - S * 0.035, rod_y - S * 0.035, x + S * 0.035, rod_y + S * 0.035], fill=ROD)

    top = rod_y + S * 0.03
    bottom = S * 0.80
    gap = S * 0.11
    mid = S / 2
    panel(d, m, mid - gap / 2, top, bottom, folds=2, inner_left=True)
    panel(d, mid + gap / 2, S - m, top, bottom, folds=2, inner_left=False)

    # Bluetooth badge
    r = S * 0.16
    cx, cy = S - S * 0.2, S - S * 0.2
    d.ellipse([cx - r - S * 0.02, cy - r - S * 0.02, cx + r + S * 0.02, cy + r + S * 0.02], fill=BG_BOTTOM)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=BADGE)
    bluetooth(d, cx, cy, r * 0.58, width=int(S * 0.022))

    return img.resize((size, size), Image.LANCZOS)


def social():
    W, H = 1280, 640
    img = gradient((W, H), BG_TOP, BG_BOTTOM).convert("RGBA")
    ic = icon(360)
    img.alpha_composite(ic, (110, (H - 360) // 2))
    d = ImageDraw.Draw(img)
    fonts = Path("C:/Windows/Fonts")
    bold = ImageFont.truetype(str(fonts / "segoeuib.ttf"), 66)
    reg = ImageFont.truetype(str(fonts / "segoeui.ttf"), 34)
    x = 530
    d.text((x, 200), "Curtain Track 4", font=bold, fill="white")
    d.text((x, 280), "for Home Assistant", font=bold, fill=(226, 232, 240))
    d.text((x, 390), "Bluetooth · no hub · encrypted · HACS", font=reg, fill=(203, 213, 225))
    return img.convert("RGB")


icon(512).save(OUT / "icon.png")
icon(256).save(OUT / "icon-256.png")
social().save(OUT / "social-preview.png")
print("ok")
