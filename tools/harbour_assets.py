#!/usr/bin/env python3
"""Generate wps/Harbour/*.bmp from the Harbour design tokens (harbour docs/SPEC.md section 3).

Run from the repo root: python3 tools/harbour_assets.py
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "wps" / "Harbour"
SS = 4  # supersampling factor

GROUND = (0x08, 0x10, 0x18)  # #0D1117 snapped to RGB565 so bitmaps match skin fills
SURFACE = (0x16, 0x1B, 0x22)
TILE = (0x1C, 0x1F, 0x2B)
RAISED = (0x22, 0x30, 0x3B)
HERO = (0x10, 0x20, 0x28)  # #13202A snapped to RGB565
TEXT = (0xF2, 0xEF, 0xE9)
MUTED = (0xA3, 0xAC, 0xB8)
ACCENT = (0x7F, 0xD6, 0xC8)
WARN = (0xF2, 0xB6, 0x6D)
DIVIDER = (0x26, 0x2D, 0x36)
MAGENTA = (255, 0, 255)

# Shared geometry, mirrored in wps/Harbour.wps and wps/Harbour.sbs.
CARD = (12, 30, 296, 136, 16)        # x, y, w, h, radius on the WPS
ART = (24, 42, 112, 12)               # x, y, size, radius on the WPS
MINI_CARD = (8, 2, 304, 46, 14)       # inside the 320x50 mini-player strip
MINI_ART = (16, 7, 32, 8)             # absolute x, y offset in strip, size, radius
USB_CARD = (12, 150, 296, 74, 16)     # Last.fm and battery card on the USB screen


class Canvas:
    """Supersampled RGBA drawing surface flattened onto a solid background."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def s(self, v):
        return [round(x * SS) for x in v]

    def rrect(self, box, r, fill=None, outline=None, width=1):
        x, y, w, h = box
        self.d.rounded_rectangle(self.s((x, y, x + w - 1 / SS, y + h - 1 / SS)), radius=r * SS,
                                 fill=fill, outline=outline, width=round(width * SS))

    def poly(self, pts, fill):
        self.d.polygon([(px * SS, py * SS) for px, py in pts], fill=fill)

    def line(self, pts, fill, width):
        self.d.line([(px * SS, py * SS) for px, py in pts], fill=fill, width=round(width * SS),
                    joint="curve")

    def arc(self, box, start, end, fill, width):
        self.d.arc(self.s(box), start, end, fill=fill, width=round(width * SS))

    def ellipse(self, box, fill=None, outline=None, width=1):
        self.d.ellipse(self.s(box), fill=fill, outline=outline, width=round(width * SS))

    def flatten(self, bg):
        small = self.im.resize((self.w, self.h), Image.LANCZOS)
        base = Image.new("RGBA", small.size, bg + (255,))
        return Image.alpha_composite(base, small).convert("RGB")


def save(img, name):
    OUT.mkdir(parents=True, exist_ok=True)
    img.save(OUT / name)


def stack(frames):
    w, h = frames[0].size
    out = Image.new("RGB", (w, h * len(frames)))
    for i, f in enumerate(frames):
        out.paste(f, (0, i * h))
    return out


# --- Backdrops ---------------------------------------------------------------

def wps_backdrop():
    c = Canvas(320, 240)
    x, y, w, h, r = CARD
    c.rrect((x, y, w, h), r, fill=HERO + (255,))
    save(c.flatten(GROUND), "wpsBackdrop.bmp")


def usb_backdrop():
    c = Canvas(320, 240)
    x, y, w, h, r = USB_CARD
    c.rrect((x, y, w, h), r, fill=HERO + (255,))
    save(c.flatten(GROUND), "usbBackdrop.bmp")


def miniplayer_bg():
    c = Canvas(320, 50)
    x, y, w, h, r = MINI_CARD
    c.rrect((x, y, w, h), r, fill=HERO + (255,))
    save(c.flatten(GROUND), "miniplayer_bg.bmp")


def corner_mask(size, radius, bg, name):
    """Magenta interior with bg-coloured corners, drawn over album art."""
    big = Image.new("L", (size * SS, size * SS), 0)
    ImageDraw.Draw(big).rounded_rectangle((0, 0, size * SS - 1, size * SS - 1),
                                          radius=radius * SS, fill=255)
    alpha = big.resize((size, size), Image.LANCZOS)
    out = Image.new("RGB", (size, size), MAGENTA)
    px, ap = out.load(), alpha.load()
    for yy in range(size):
        for xx in range(size):
            if ap[xx, yy] < 128:
                px[xx, yy] = bg
    save(out, name)


def album_placeholder():
    s = ART[2]
    c = Canvas(s, s)
    c.rrect((0, 0, s, s), ART[3], fill=TILE + (255,))
    # Single music note in muted ink.
    cx, cy = s * 0.52, s * 0.5
    c.ellipse((cx - 16, cy + 6, cx - 2, cy + 18), fill=MUTED + (255,))
    c.line([(cx - 3, cy + 12), (cx - 3, cy - 20)], MUTED + (255,), 3)
    c.poly([(cx - 3, cy - 20), (cx + 14, cy - 14), (cx + 14, cy - 7), (cx - 3, cy - 13)], MUTED + (255,))
    save(c.flatten(HERO), "albumPlaceholder.bmp")


# --- Glyphs ------------------------------------------------------------------

def transport_frames(bg, ink, name, size=20):
    def frame(kind):
        c = Canvas(size, size)
        k = size / 20
        col = ink + (255,)
        if kind == "stop":
            c.rrect((5 * k, 5 * k, 10 * k, 10 * k), 2 * k, fill=col)
        elif kind == "pause":
            c.rrect((5 * k, 3.5 * k, 3.6 * k, 13 * k), 1.2 * k, fill=col)
            c.rrect((11.4 * k, 3.5 * k, 3.6 * k, 13 * k), 1.2 * k, fill=col)
        elif kind == "play":
            c.poly([(6 * k, 3.5 * k), (16.5 * k, 10 * k), (6 * k, 16.5 * k)], col)
        elif kind == "ff":
            c.poly([(2.5 * k, 5 * k), (10 * k, 10 * k), (2.5 * k, 15 * k)], col)
            c.poly([(10 * k, 5 * k), (17.5 * k, 10 * k), (10 * k, 15 * k)], col)
        return c.flatten(bg)
    save(stack([frame(f) for f in ("stop", "pause", "play", "ff")]), name)


def battery_frames(bg, name):
    frames = []
    for i in range(10):
        charging = i >= 5
        level = (i % 5) / 4.0
        c = Canvas(27, 19)
        c.rrect((2, 5, 21, 11), 3, outline=MUTED + (255,), width=1.2)
        c.rrect((23.2, 8, 2, 5), 1, fill=MUTED + (255,))
        fill_w = max(2.0, 17 * max(level, 0.12))
        col = ACCENT if charging else (WARN if i == 0 else TEXT)
        c.rrect((4, 7, fill_w, 7), 1.5, fill=col + (255,))
        if charging:
            c.poly([(14.5, 6), (10, 11), (13, 11), (12, 15), (16.5, 10), (13.5, 10)], GROUND + (255,))
        frames.append(c.flatten(bg))
    save(stack(frames), name)


def busy_frames(bg, name):
    frames = []
    for i in range(16):
        c = Canvas(9, 9)
        c.arc((0.8, 0.8, 8.2, 8.2), 0, 360, DIVIDER + (255,), 1.6)
        start = i * 22.5
        c.arc((0.8, 0.8, 8.2, 8.2), start, start + 110, ACCENT + (255,), 1.6)
        frames.append(c.flatten(bg))
    save(stack(frames), name)


def lock_frames(bg, name):
    frames = []
    for locked in (False, True):
        c = Canvas(9, 12)
        col = (TEXT if locked else MUTED) + (255,)
        c.rrect((0.5, 5, 8, 6.5), 1.5, fill=col)
        c.arc((1.8, 0.6, 7.2, 8.5), 180, 360, col, 1.3)
        c.line([(1.8, 4.6), (1.8, 5.5)], col, 1.3)
        c.line([(7.2, 4.6), (7.2, 5.5)], col, 1.3)
        frames.append(c.flatten(bg))
    save(stack(frames), name)


def check_icon(bg, name):
    c = Canvas(10, 9)
    c.line([(1.2, 4.8), (3.8, 7.3), (8.8, 1.6)], ACCENT + (255,), 1.7)
    save(c.flatten(bg), name)


def sleep_icon(bg, name):
    c = Canvas(9, 12)
    c.ellipse((0.5, 2, 8.5, 10), fill=MUTED + (255,))
    c.ellipse((3, 0.8, 10.5, 8.3), fill=bg + (255,))
    save(c.flatten(bg), name)


def pill_bar(w, h, col, bg, name):
    c = Canvas(w, h)
    c.rrect((0, 0, w, h), h / 2, fill=col + (255,))
    save(c.flatten(bg), name)


def speaker(bg, name, waves):
    c = Canvas(19, 17)
    col = MUTED + (255,)
    c.poly([(2, 6), (5.5, 6), (10, 2), (10, 15), (5.5, 11), (2, 11)], col)
    if waves:
        c.arc((7, 4.5, 15, 12.5), -50, 50, col, 1.4)
        c.arc((7, 1.5, 18, 15.5), -50, 50, col, 1.4)
    else:
        c.line([(12.5, 6), (17, 11)], col, 1.4)
        c.line([(17, 6), (12.5, 11)], col, 1.4)
    save(c.flatten(bg), name)


# --- Quick Settings ------------------------------------------------------------

def qs_assets():
    c = Canvas(92, 92)
    c.ellipse((1, 1, 91, 91), fill=SURFACE + (255,), outline=DIVIDER + (255,), width=1)
    c.ellipse((31, 31, 61, 61), fill=GROUND + (255,), outline=DIVIDER + (255,), width=1)
    save(c.flatten(GROUND), "qs_wheel.bmp")
    pill_bar(176, 6, ACCENT, GROUND, "qs_bar_fill.bmp")
    pill_bar(176, 6, DIVIDER, GROUND, "qs_bar_track.bmp")
    for name, rays, core in (("qs_sun_max.bmp", 8, 2.6), ("qs_sun_min.bmp", 8, 2.0)):
        c = Canvas(14, 14)
        c.ellipse((7 - core, 7 - core, 7 + core, 7 + core), fill=TEXT + (255,))
        long = name == "qs_sun_max.bmp"
        for i in range(rays):
            a = i * math.pi / 4
            r0, r1 = 4.4, 6.4 if long else 5.4
            c.line([(7 + r0 * math.cos(a), 7 + r0 * math.sin(a)),
                    (7 + r1 * math.cos(a), 7 + r1 * math.sin(a))], TEXT + (255,), 1.2)
        save(c.flatten(GROUND), name)



def recolor_iconset(src, dst):
    """Re-ink the Apple2026 red iconset in Harbour accent, anti-aliased against ground."""
    im = Image.open(src).convert("RGB")
    px = im.load()
    for yy in range(im.size[1]):
        for xx in range(im.size[0]):
            r, g, b = px[xx, yy]
            if (r, g, b) == MAGENTA:
                continue
            t = max(0.0, min(1.0, (255 - g) / (255 - 45)))
            if t < 0.08:
                px[xx, yy] = MAGENTA
                continue
            px[xx, yy] = tuple(round(GROUND[i] + (ACCENT[i] - GROUND[i]) * t) for i in range(3))
    im.save(dst)


def main():
    wps_backdrop()
    miniplayer_bg()
    usb_backdrop()
    corner_mask(ART[2], ART[3], HERO, "wpsArtCorners.bmp")
    corner_mask(MINI_ART[2], MINI_ART[3], HERO, "art_mask.bmp")
    album_placeholder()
    transport_frames(GROUND, TEXT, "playerStatusLarge.bmp")
    transport_frames(HERO, TEXT, "miniStatus.bmp")
    battery_frames(GROUND, "batteryStatus.bmp")
    busy_frames(GROUND, "busyIndicator.bmp")
    lock_frames(GROUND, "holdSlider.bmp")
    check_icon(HERO, "check.bmp")
    sleep_icon(GROUND, "sleep.bmp")
    pill_bar(192, 4, ACCENT, GROUND, "pb.bmp")
    pill_bar(192, 4, DIVIDER, GROUND, "pb_backdrop.bmp")
    pill_bar(192, 4, ACCENT, GROUND, "vb.bmp")
    pill_bar(192, 4, DIVIDER, GROUND, "vb_backdrop.bmp")
    speaker(GROUND, "speaker_mute.bmp", False)
    speaker(GROUND, "speaker_loud.bmp", True)
    qs_assets()
    root = OUT.parents[1]
    recolor_iconset(root / "icons" / "Apple2026Icons.bmp", root / "icons" / "HarbourIcons.bmp")
    print(f"Wrote {len(list(OUT.glob('*.bmp')))} assets to {OUT}")


if __name__ == "__main__":
    main()
