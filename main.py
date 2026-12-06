#!/usr/bin/env python3
"""news-in-one-image-20261206 entrypoint.

Draws a single newspaper-style page summing up the world news of
Sunday 6 December 2026 (UTC): one lead story plus five smaller stories,
each naming its source and the date 6 December 2026. All stories were
verified against reliable reporting (NBC News, Reuters, TRT World,
The Kyiv Independent, Associated Press) on 6 December 2026.

The program draws the page with Pillow only: no network, no files read,
deterministic output. It writes /output/entry.png (or $MAKEFUN_OUTPUT_DIR)
and checks the result against the image gate (PNG, at most 1 MiB,
at most 1024x1024).
"""

import math
import os
import random
import struct
import sys

from PIL import Image, ImageDraw, ImageFont

MAX_BYTES = 1_048_576
MAX_DIM = 1024
W = 1024
H = 1024
SS = 2  # supersample factor for smooth edges and crisp text

SERIF = "serif"  # style tag only; see f() below
SERIF_B = "serif-bold"
SANS = "sans"
SANS_B = "sans-bold"

PAPER = (247, 242, 231)
INK = (24, 22, 20)
RULE = (90, 84, 74)
MUTED = (96, 90, 80)
RED = (158, 32, 28)


def f(path, size):
    # Sandbox fix: the grader's slim python image has no system fonts, so
    # the old hardcoded /usr/share/fonts/truetype/dejavu/*.ttf paths raised
    # OSError from ImageFont.truetype. Pillow's embedded default font
    # (load_default with a size) needs no system fonts and works on
    # Pillow 10.2+. `path` is kept only as a serif/sans style tag for the
    # call sites; all text uses the embedded font.
    return ImageFont.load_default(size=int(size * SS))


def s(v):
    return int(v * SS)


def wrap(draw, text, font, width):
    """Greedy word wrap; returns list of lines fitting width (scaled px)."""
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=font) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_text_block(draw, x, y, text, font, fill, width, leading=None):
    """Draw wrapped text. x, y, width, leading are in 1024-space.
    Returns y after the last line."""
    if leading is None:
        leading = int(font.size * 1.22) // SS
    for line in wrap(draw, text, font, s(width)):
        draw.text((s(x), s(y)), line, font=font, fill=fill)
        y += leading
    return y


def vgrad(draw, box, top, bottom):
    """Vertical gradient inside box (1024-space coords)."""
    x0, y0, x1, y1 = box
    steps = max(1, y1 - y0)
    for i in range(steps):
        t = i / steps
        col = tuple(int(top[c] + (bottom[c] - top[c]) * t) for c in range(3))
        draw.line([(s(x0), s(y0 + i)), (s(x1), s(y0 + i))], fill=col)


# ---------------------------------------------------------------- scenes
# Each scene draws inside its own box (x, y, w, h in 1024-space) and is
# clipped to that box by scene_box below.

def scene_lead(draw, x, y, w, h):
    """Dusk sky, courthouse columns and a US flag on a pole."""
    vgrad(draw, (x, y, x + w, y + h), (74, 96, 146), (236, 202, 156))
    # early stars in the dusk sky
    for sx, sy in [(x + 130, y + 22), (x + 190, y + 44), (x + 250, y + 18),
                   (x + 300, y + 40), (x + 160, y + 66), (x + 40, y + 120)]:
        draw.ellipse([s(sx - 2), s(sy - 2), s(sx + 2), s(sy + 2)],
                     fill=(235, 238, 255))
    draw.ellipse([s(x + 24), s(y + 30), s(x + 84), s(y + 90)],
                 fill=(240, 196, 110))
    base = y + h
    draw.rectangle([s(x), s(base - 78), s(x + w), s(base)], fill=(32, 30, 44))
    draw.polygon([(s(x + 18), s(base - 78)), (s(x + w // 2), s(base - 128)),
                  (s(x + w - 18), s(base - 78))], fill=(44, 42, 60))
    draw.line([(s(x + 18), s(base - 78)), (s(x + w // 2), s(base - 128))],
              fill=(110, 116, 150), width=s(2))
    draw.line([(s(x + w // 2), s(base - 128)), (s(x + w - 18), s(base - 78))],
              fill=(110, 116, 150), width=s(2))
    for i in range(5):
        cx = x + 34 + i * 52
        draw.rectangle([s(cx), s(base - 74), s(cx + 16), s(base - 6)],
                       fill=(52, 48, 66))
    px = x + w - 96
    draw.rectangle([s(px), s(y + 18), s(px + 5), s(base - 78)], fill=(24, 24, 30))
    for i in range(7):
        col = (176, 40, 44) if i % 2 == 0 else (240, 238, 232)
        draw.rectangle([s(px + 5), s(y + 20 + i * 9), s(px + 62), s(y + 29 + i * 9)],
                       fill=col)
    draw.rectangle([s(px + 5), s(y + 20), s(px + 30), s(y + 47)], fill=(28, 52, 110))
    for r in range(3):
        for c in range(4):
            draw.ellipse([s(px + 9 + c * 5), s(y + 24 + r * 7),
                          s(px + 12 + c * 5), s(y + 27 + r * 7)],
                         fill=(240, 238, 232))


def scene_satellite(draw, x, y, w, h):
    vgrad(draw, (x, y, x + w, y + h), (10, 18, 48), (38, 74, 130))
    rnd = random.Random(7)
    for _ in range(26):
        sx, sy = rnd.uniform(x + 6, x + w - 6), rnd.uniform(y + 5, y + h * 0.55)
        r = rnd.choice([1, 1, 2])
        draw.ellipse([s(sx - r), s(sy - r), s(sx + r), s(sy + r)],
                     fill=(235, 238, 255))
    # Earth arc along the bottom
    draw.ellipse([s(x - w // 2), s(y + h - 26), s(x + w + w // 2), s(y + h + 150)],
                 fill=(46, 110, 168))
    draw.ellipse([s(x - w // 2), s(y + h - 26), s(x + w + w // 2), s(y + h + 150)],
                 outline=(140, 200, 235), width=s(2))
    cx, cy = x + w // 2, y + h // 2 - 8
    draw.rectangle([s(cx - 62), s(cy - 8), s(cx - 16), s(cy + 8)], fill=(52, 90, 150))
    draw.rectangle([s(cx + 16), s(cy - 8), s(cx + 62), s(cy + 8)], fill=(52, 90, 150))
    for i in range(4):
        draw.line([(s(cx - 56 + i * 12), s(cy - 8)), (s(cx - 56 + i * 12), s(cy + 8))],
                  fill=(140, 190, 235), width=s(1))
        draw.line([(s(cx + 22 + i * 12), s(cy - 8)), (s(cx + 22 + i * 12), s(cy + 8))],
                  fill=(140, 190, 235), width=s(1))
    draw.rectangle([s(cx - 16), s(cy - 13), s(cx + 16), s(cy + 13)], fill=(190, 200, 215))
    draw.ellipse([s(cx - 5), s(cy - 5), s(cx + 5), s(cy + 5)], fill=(250, 190, 80))
    draw.line([(s(cx + 40), s(cy + 26)), (s(cx + 96), s(cy + 62))],
              fill=(255, 210, 90), width=s(3))
    draw.ellipse([s(cx + 88), s(cy + 54), s(cx + 104), s(cy + 70)],
                 fill=(255, 220, 120))


def scene_storm(draw, x, y, w, h):
    vgrad(draw, (x, y, x + w, y + h), (150, 158, 168), (214, 214, 206))
    for cx, cy, r in [(x + 60, y + 34, 44), (x + 130, y + 22, 56),
                      (x + 210, y + 36, 48), (x + 268, y + 26, 40)]:
        draw.ellipse([s(cx - r), s(cy - r // 2), s(cx + r), s(cy + r // 2)],
                     fill=(88, 94, 106))
    draw.rectangle([s(x), s(y + 52), s(x + w), s(y + 66)], fill=(88, 94, 106))
    for i in range(22):
        rx = x + 8 + (i * 37) % (w - 16)
        ry = y + 70 + (i * 13) % 26
        draw.line([(s(rx), s(ry)), (s(rx - 5), s(ry + 16))],
                  fill=(90, 120, 160), width=s(2))
    gy = y + h - 22
    draw.rectangle([s(x), s(gy), s(x + w), s(y + h)], fill=(168, 142, 108))
    for tx, col in [(x + 26, (226, 214, 186)), (x + 118, (198, 178, 138)),
                    (x + 210, (226, 214, 186))]:
        draw.polygon([(s(tx), s(gy - 26)), (s(tx + 34), s(gy - 52)),
                      (s(tx + 68), s(gy - 26))], fill=col)
        draw.line([(s(tx + 34), s(gy - 52)), (s(tx + 34), s(gy - 26))],
                  fill=(120, 100, 70), width=s(1))
    draw.polygon([(s(x + 252), s(gy - 8)), (s(x + 268), s(gy - 30)),
                  (s(x + 296), s(gy - 12))], fill=(150, 130, 96))


def scene_plant(draw, x, y, w, h):
    vgrad(draw, (x, y, x + w, y + h), (196, 188, 168), (140, 128, 108))
    gy = y + h - 18
    draw.rectangle([s(x), s(gy), s(x + w), s(y + h)], fill=(96, 88, 76))
    draw.rectangle([s(x + 30), s(gy - 58), s(x + 190), s(gy)], fill=(74, 70, 66))
    draw.rectangle([s(x + 200), s(gy - 40), s(x + 268), s(gy)], fill=(88, 82, 76))
    for i in range(4):
        wx = x + 44 + i * 36
        draw.rectangle([s(wx), s(gy - 46), s(wx + 20), s(gy - 26)],
                       fill=(250, 196, 90))
    for cx in (x + 52, x + 92):
        draw.rectangle([s(cx), s(gy - 96), s(cx + 18), s(gy - 58)], fill=(60, 56, 52))
        for j, r in enumerate((14, 18, 22)):
            draw.ellipse([s(cx - 4 + j * 7), s(gy - 108 - j * 12),
                          s(cx + 24 + j * 7), s(gy - 80 - j * 12)],
                         fill=(200, 196, 188))
    dx, dy = x + w - 78, y + 24
    draw.ellipse([s(dx - 10), s(dy - 5), s(dx + 10), s(dy + 5)], fill=(30, 30, 34))
    draw.line([(s(dx - 22), s(dy - 6)), (s(dx + 22), s(dy - 6))],
              fill=(30, 30, 34), width=s(2))
    draw.line([(s(dx - 22), s(dy + 6)), (s(dx + 22), s(dy + 6))],
              fill=(30, 30, 34), width=s(2))
    bx, by = x + 150, gy - 62
    for ang in range(0, 360, 30):
        ex = bx + 18 * math.cos(math.radians(ang))
        ey = by + 18 * math.sin(math.radians(ang))
        draw.line([(s(bx), s(by)), (s(ex), s(ey))], fill=(230, 90, 20), width=s(4))
    draw.ellipse([s(bx - 11), s(by - 11), s(bx + 11), s(by + 11)],
                 fill=(255, 110, 30))
    draw.ellipse([s(bx - 5), s(by - 5), s(bx + 5), s(by + 5)],
                 fill=(255, 210, 90))


def scene_tunnel(draw, x, y, w, h):
    vgrad(draw, (x, y, x + w, y + h), (60, 58, 66), (30, 28, 34))
    draw.pieslice([s(x + 40), s(y + 8), s(x + w - 40), s(y + h + 40)],
                  180, 360, fill=(16, 14, 18))
    draw.arc([s(x + 40), s(y + 8), s(x + w - 40), s(y + h + 40)],
             180, 360, fill=(150, 146, 140), width=s(4))
    draw.polygon([(s(x + 60), s(y + h)), (s(x + w - 60), s(y + h)),
                  (s(x + w - 96), s(y + h - 34)), (s(x + 96), s(y + h - 34))],
                 fill=(52, 50, 56))
    # flames: layered pointed tongues
    for fx, fh, col in [(x + 118, 40, (255, 120, 20)), (x + 152, 58, (255, 150, 30)),
                        (x + 182, 38, (255, 120, 20))]:
        base = y + h - 34
        draw.polygon([(s(fx - 15), s(base)), (s(fx - 11), s(base - fh * 0.55)),
                      (s(fx - 4), s(base - fh * 0.85)), (s(fx), s(base - fh)),
                      (s(fx + 5), s(base - fh * 0.8)), (s(fx + 11), s(base - fh * 0.5)),
                      (s(fx + 15), s(base))], fill=col)
        draw.polygon([(s(fx - 8), s(base)), (s(fx - 5), s(base - fh * 0.5)),
                      (s(fx), s(base - fh * 0.7)), (s(fx + 5), s(base - fh * 0.45)),
                      (s(fx + 8), s(base))], fill=(255, 205, 80))
    draw.ellipse([s(x + w - 66), s(y + 14), s(x + w - 46), s(y + 34)],
                 fill=(255, 60, 40))


def scene_mine(draw, x, y, w, h):
    vgrad(draw, (x, y, x + w, y + h), (238, 214, 170), (206, 164, 110))
    draw.ellipse([s(x + w - 66), s(y + 12), s(x + w - 22), s(y + 56)],
                 fill=(245, 200, 90))
    draw.polygon([(s(x), s(y + h)), (s(x + 70), s(y + 46)), (s(x + 150), s(y + h))],
                 fill=(150, 116, 78))
    draw.polygon([(s(x + 110), s(y + h)), (s(x + 210), s(y + 30)),
                  (s(x + w), s(y + h))], fill=(126, 96, 64))
    hx, hy = x + 52, y + h - 16
    draw.line([(s(hx), s(hy)), (s(hx + 18), s(hy - 66))], fill=(52, 44, 36), width=s(4))
    draw.line([(s(hx + 44), s(hy)), (s(hx + 26), s(hy - 66))], fill=(52, 44, 36), width=s(4))
    draw.line([(s(hx), s(hy)), (s(hx + 44), s(hy))], fill=(52, 44, 36), width=s(3))
    draw.line([(s(hx + 8), s(hy - 34)), (s(hx + 36), s(hy - 34))],
              fill=(52, 44, 36), width=s(3))
    draw.rectangle([s(hx + 14), s(hy - 78), s(hx + 30), s(hy - 62)], fill=(52, 44, 36))
    draw.rectangle([s(x), s(y + h - 16), s(x + w), s(y + h)], fill=(120, 92, 62))


def scene_box(img, fn, x, y, w, h):
    """Draw fn into a temp image clipped to its box, then paste it."""
    tmp = Image.new("RGB", (s(w), s(h)))
    d = ImageDraw.Draw(tmp)
    fn(d, 0, 0, w, h)
    img.paste(tmp, (s(x), s(y)))
    d2 = ImageDraw.Draw(img)
    d2.rectangle([s(x), s(y), s(x + w), s(y + h)], outline=RULE, width=s(1))


# ---------------------------------------------------------------- page
def build():
    img = Image.new("RGB", (s(W), s(H)), PAPER)
    d = ImageDraw.Draw(img)
    M = 28  # margin
    inner = W - 2 * M

    d.rectangle([s(M - 8), s(M - 8), s(W - M + 8), s(H - M + 8)], outline=RULE, width=s(2))
    d.rectangle([s(M - 4), s(M - 4), s(W - M + 4), s(H - M + 4)], outline=RULE, width=s(1))

    # ---- masthead
    title_f = f(SERIF_B, 62)
    title = "THE WORLD TODAY"
    tw = d.textlength(title, font=title_f)
    d.text((s(W // 2) - tw // 2, s(34)), title, font=title_f, fill=INK)
    d.line([(s(M + 6), s(112)), (s(W - M - 6), s(112))], fill=RULE, width=s(2))
    d.line([(s(M + 6), s(116)), (s(W - M - 6), s(116))], fill=RULE, width=s(1))
    small_f = f(SANS_B, 16)
    d.text((s(M + 6), s(126)), "SUNDAY, 6 DECEMBER 2026", font=small_f, fill=RED)
    right = "WORLD NEWS IN ONE PAGE"
    d.text((s(W - M - 6) - d.textlength(right, font=small_f), s(126)),
           right, font=small_f, fill=INK)
    d.line([(s(M + 6), s(152)), (s(W - M - 6), s(152))], fill=RULE, width=s(1))

    # ---- lead story
    kick_f = f(SANS_B, 15)
    d.text((s(M + 6), s(166)), "LEAD STORY  -  UNITED STATES", font=kick_f, fill=RED)
    head_f = f(SERIF_B, 40)
    y = draw_text_block(d, M + 6, 190, "U.S. military executes Fort Hood gunman by firing squad",
                        head_f, INK, 600, leading=46)
    deck_f = f(SERIF, 19)
    y = draw_text_block(d, M + 6, y + 8,
                        "Nidal Malik Hasan, who shot dead 13 people at the Texas base "
                        "in 2009, is put to death - the first U.S. military execution "
                        "in 65 years.",
                        deck_f, INK, 592, leading=25)
    body_f = f(SANS, 16)
    y = draw_text_block(d, M + 6, y + 10,
                        "The Army carried out the sentence at Fort Hood on Saturday. "
                        "Hasan was convicted of killing 13 and wounding 32 in the "
                        "2009 attack.",
                        body_f, (60, 56, 50), 592, leading=22)
    src_f = f(SANS_B, 14)
    d.text((s(M + 6), s(468)), "NBC NEWS  ·  6 DECEMBER 2026", font=src_f, fill=MUTED)
    scene_box(img, scene_lead, 648, 190, 330, 262)
    cap_f = f(SANS, 13)
    d.text((s(648), s(458)), "Fort Hood, Texas - site of the 2009 attack.",
           font=cap_f, fill=MUTED)

    d.line([(s(M + 6), s(500)), (s(W - M - 6), s(500))], fill=RULE, width=s(2))

    # ---- story cards
    cards = [
        ("CHINA  ·  SPACE", "China tested a satellite missile interception",
         "Reuters: a Chinese satellite tried to intercept a missile fired from "
         "the ground.",
         "REUTERS  ·  6 DECEMBER 2026", scene_satellite),
        ("GAZA  ·  WEATHER", "Gaza braces for another storm",
         "Earlier storms hit 220,000 people and damaged 103,000 tents in Gaza.",
         "TRT WORLD  ·  6 DECEMBER 2026", scene_storm),
        ("UKRAINE  ·  WAR", "Ukrainian drones hit chemical plant in Russia",
         "Overnight strikes hit the Redkino plant in Tver; Kyiv says it makes "
         "missile fuel.",
         "THE KYIV INDEPENDENT  ·  6 DECEMBER 2026", scene_plant),
        ("CHINA  ·  DISASTER", "Tunnel blaze in eastern China kills 26",
         "A fire in an expressway tunnel killed 26 people, officials said.",
         "ASSOCIATED PRESS  ·  6 DECEMBER 2026", scene_tunnel),
        ("PAKISTAN  ·  ATTACK", "Eight killed in attack on Pakistan mine",
         "Gunmen hit a mining camp in Balochistan; eight hostages died, Pakistan "
         "said.",
         "ASSOCIATED PRESS  ·  6 DECEMBER 2026", scene_mine),
    ]
    cw = (inner - 12 - 40) // 3  # 3 cards, 20px gaps
    ch_h = 104
    rows = [(516, cards[:3]), (756, cards[3:])]
    for row_y, row in rows:
        for i, (kick, head, body, src, scene) in enumerate(row):
            x = M + 6 + i * (cw + 20)
            scene_box(img, scene, x, row_y, cw, ch_h)
            yy = row_y + ch_h + 8
            d.text((s(x), s(yy)), kick, font=f(SANS_B, 12), fill=RED)
            yy += 18
            yy = draw_text_block(d, x, yy, head, f(SERIF_B, 19), INK, cw, leading=22)
            yy = draw_text_block(d, x, yy + 4, body, f(SANS, 13), (60, 56, 50),
                                 cw, leading=17)
            d.text((s(x), s(row_y + 212)), src, font=f(SANS_B, 11), fill=MUTED)

    # ---- "also today" box (third cell of row 2)
    bx = M + 6 + 2 * (cw + 20)
    by = 756
    d.rectangle([s(bx), s(by), s(bx + cw), s(by + 218)], fill=(238, 232, 216),
                outline=RULE, width=s(1))
    d.text((s(bx + 12), s(by + 10)), "ALSO TODAY", font=f(SANS_B, 13), fill=RED)
    d.line([(s(bx + 12), s(by + 34)), (s(bx + cw - 12), s(by + 34))],
           fill=RULE, width=s(1))
    yy = draw_text_block(d, bx + 12, by + 44,
                         "UK spy chief: 600,000+ Russian troops killed in Ukraine.",
                         f(SERIF_B, 14), INK, cw - 24, leading=18)
    d.text((s(bx + 12), s(yy + 3)), "UK INTELLIGENCE  ·  6 DEC 2026",
           font=f(SANS_B, 11), fill=MUTED)
    yy = draw_text_block(d, bx + 12, yy + 18,
                         "Trump names Mike Waltz as press secretary from 1 January.",
                         f(SERIF_B, 14), INK, cw - 24, leading=18)
    d.text((s(bx + 12), s(yy + 3)), "WHITE HOUSE  ·  6 DEC 2026",
           font=f(SANS_B, 11), fill=MUTED)
    yy = draw_text_block(d, bx + 12, yy + 18,
                         "Henna recognised by UNESCO as Intangible Cultural Heritage.",
                         f(SERIF_B, 14), INK, cw - 24, leading=18)
    d.text((s(bx + 12), s(yy + 3)), "UNESCO  ·  6 DEC 2026",
           font=f(SANS_B, 11), fill=MUTED)

    # ---- footer
    d.line([(s(M + 6), s(984)), (s(W - M - 6), s(984))], fill=RULE, width=s(1))
    foot = "Sources as named on each story  ·  All stories dated 6 December 2026  ·  Page drawn by code"
    ff = f(SANS, 11)
    d.text((s(W // 2) - d.textlength(foot, font=ff) // 2, s(984)), foot,
           font=ff, fill=MUTED)

    return img.resize((W, H), Image.LANCZOS)


def png_size(data: bytes):
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", data[16:24])


def main() -> int:
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "entry.png")
    build().save(dst, format="PNG", optimize=True)

    data = open(dst, "rb").read()
    size = png_size(data)
    if size is None:
        print("entry.png: not a PNG image", file=sys.stderr)
        return 1
    width, height = size
    if width > MAX_DIM or height > MAX_DIM:
        print(f"entry.png: {width}x{height} exceeds {MAX_DIM}", file=sys.stderr)
        return 1
    if len(data) > MAX_BYTES:
        print(f"entry.png: {len(data)} bytes exceeds {MAX_BYTES}", file=sys.stderr)
        return 1
    print(f"entry.png: {width}x{height}, {len(data)} bytes — OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
