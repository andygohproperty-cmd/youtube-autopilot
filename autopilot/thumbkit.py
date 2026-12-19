"""Template thumbnails built from the deep thumbnail study (16 Dec 2026).

Study: 2,727 videos from 43 faceless explainer channels, 373 thumbnails blind-coded (223 outliers vs 150 flops),
see research/thumbnail-study-2026-12-16.md. What separated outliers from flops *within the same channels*:
  - text in the TOP band (47% of outliers vs 31-34% of flops),
  - a real, busy photo scene or a simple chart behind the text (flat light backgrounds and collages lost),
  - 1-3 words (median 3) that add to the title instead of repeating it,
  - one focal object; at most one effect (glow, arrow or stamp).
Colour, brightness and saturation did NOT separate winners from flops (measured on all 2,586 thumbnails),
so they only need to be strong enough to read at phone size, not maximised.

Each template is one concept. Three thumbnails for one video = three different templates (Test & Compare).

    python -m autopilot.thumbkit spec.json out_dir/   # renders every spec in the file + a phone-size check sheet

A spec is a dict: {"template": "scene_text" | "chart_bars" | "hero_glow" | "big_number" | "stamp_scene", ...}.
See the template functions for their fields. Every text line must be backed by the video's sources.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from .config import ASSETS_DIR

W, H = 1280, 720
SAFE = 56                                 # outer margin
BADGE = (W - 250, H - 100, W, H)          # duration badge: keep empty
FONT_CAPS = str(ASSETS_DIR / "fonts" / "Anton-Regular.ttf")        # condensed caps (HMW, EE, B1M feel)
FONT_HEAVY = "/usr/share/fonts/opentype/inter/Inter-Black.otf"     # heavy sans for lowercase lines (LA feel)
WHITE, BLACK, YELLOW, RED, GREEN = (255, 255, 255), (0, 0, 0), (255, 212, 0), (232, 32, 38), (40, 200, 90)
ACCENTS = {"yellow": YELLOW, "red": RED, "green": GREEN, "orange": (255, 122, 0), "white": WHITE}


# ---------------------------------------------------------------- helpers
def _font(path: str, size: int) -> ImageFont.FreeTypeFont:
    for f in (path, "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf", FONT_CAPS):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def fit_font(text: str, path: str, max_w: int, max_size: int, min_size: int = 40) -> ImageFont.FreeTypeFont:
    d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    for size in range(max_size, min_size, -4):
        f = _font(path, size)
        if d.textlength(text, font=f) <= max_w:
            return f
    return _font(path, min_size)


def cover(img: Image.Image, w: int = W, h: int = H, focus: tuple[float, float] = (0.5, 0.5)) -> Image.Image:
    img = img.convert("RGB")
    s = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    left = int((img.width - w) * focus[0])
    top = int((img.height - h) * focus[1])
    return img.crop((left, top, left + w, top + h))


def load_cutout(path: str) -> Image.Image:
    """PNG with alpha, or any photo (cut out with rembg if installed)."""
    img = Image.open(path)
    if img.mode != "RGBA" or img.getextrema()[3][0] > 250:
        from rembg import remove  # optional dependency, only for photos without alpha
        img = remove(img.convert("RGB"))
    a = img.split()[3].point(lambda v: 0 if v < 40 else v)
    img.putalpha(a)
    return img.crop(a.getbbox())


def scale_to(img: Image.Image, height: int) -> Image.Image:
    return img.resize((max(1, round(img.width * height / img.height)), height), Image.LANCZOS)


def glow(obj: Image.Image, color, radius: int = 48, strength: float = 1.6) -> Image.Image:
    """Coloured halo that follows the object's shape (blurred at quarter size: fast)."""
    q = obj.split()[3].resize((obj.width // 4 + 1, obj.height // 4 + 1))
    pad = radius // 2
    q = ImageOps.expand(q, border=pad, fill=0).filter(ImageFilter.GaussianBlur(radius / 4))
    q = q.point(lambda v: min(255, int(v * strength)))
    a = q.resize((q.width * 4, q.height * 4), Image.BILINEAR)
    halo = Image.new("RGBA", a.size, color + (0,))
    halo.putalpha(a)
    return halo


def paste_with_glow(base: Image.Image, obj: Image.Image, xy: tuple[int, int], color=None, shadow: bool = True):
    x, y = xy
    if color:
        h = glow(obj, color)
        base.alpha_composite(h, (x - (h.width - obj.width) // 2, y - (h.height - obj.height) // 2))
    if shadow:
        sh = Image.new("RGBA", obj.size, (0, 0, 0, 0))
        sh.putalpha(obj.split()[3].point(lambda v: int(v * 0.55)))
        sh = sh.filter(ImageFilter.GaussianBlur(14))
        base.alpha_composite(sh, (x + 10, y + 16))
    base.alpha_composite(obj, (x, y))


def text_shadowed(base: Image.Image, xy, text: str, font, fill=WHITE, stroke: int = 0, stroke_fill=BLACK,
                  shadow: int = 16, anchor: str = "la"):
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text(xy, text, font=font, fill=(0, 0, 0, 235), anchor=anchor,
                            stroke_width=stroke + 6, stroke_fill=(0, 0, 0, 235))
    sh = sh.filter(ImageFilter.GaussianBlur(shadow))
    base.alpha_composite(sh)
    ImageDraw.Draw(base).text(xy, text, font=font, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=stroke_fill)


def tape_label(base: Image.Image, xy, text: str, font, bg=YELLOW, fg=BLACK, angle: float = -2.0, pad=(22, 10)):
    """Word on a slightly rotated tape strip (EE / HMW label device)."""
    d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    l, t, r, b = d.textbbox((0, 0), text, font=font)
    strip = Image.new("RGBA", (r - l + pad[0] * 2, b - t + pad[1] * 2), bg + (255,))
    ImageDraw.Draw(strip).text((pad[0] - l, pad[1] - t), text, font=font, fill=fg)
    strip = strip.rotate(angle, expand=True, resample=Image.BICUBIC)
    sh = Image.new("RGBA", strip.size, (0, 0, 0, 0))
    sh.putalpha(strip.split()[3].point(lambda v: int(v * 0.5)))
    base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), (xy[0] + 6, xy[1] + 8))
    base.alpha_composite(strip, xy)
    return strip.size


def vignette(img: Image.Image, strength: float = 0.55) -> Image.Image:
    m = Image.new("L", (W // 8, H // 8), 0)
    ImageDraw.Draw(m).ellipse((-W // 16, -H // 16, W // 8 + W // 16, H // 8 + H // 16), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(10)).resize((W, H), Image.BILINEAR)
    dark = Image.new("RGB", (W, H))
    mask = m.point(lambda v: int(255 - (255 - v) * strength))
    return Image.composite(img.convert("RGB"), dark, mask).convert("RGBA")


def top_band_shade(img: Image.Image, height: int = 300, alpha: int = 200) -> Image.Image:
    ramp = Image.linear_gradient("L").rotate(180).resize((W, height)).point(lambda v: int(v * alpha / 255))
    shade = Image.new("RGBA", (W, height), (0, 0, 0, 0))
    shade.putalpha(ramp)
    img.alpha_composite(shade, (0, 0))
    return img


def arrow(base: Image.Image, start, end, color=RED, width: int = 22):
    """Hand-drawn-ish thick arrow with white outline (one directional cue)."""
    import math
    d = ImageDraw.Draw(base)
    ang = math.atan2(end[1] - start[1], end[0] - start[0])
    head = width * 2.6
    tip_base = (end[0] - head * 0.8 * math.cos(ang), end[1] - head * 0.8 * math.sin(ang))
    left = (end[0] - head * math.cos(ang - 0.5), end[1] - head * math.sin(ang - 0.5))
    right = (end[0] - head * math.cos(ang + 0.5), end[1] - head * math.sin(ang + 0.5))
    for w, c in ((width + 12, WHITE), (width, color)):
        d.line([start, tip_base], fill=c, width=w)
    d.polygon([end, left, right], fill=WHITE)
    inset = [(end[0] - 8 * math.cos(ang), end[1] - 8 * math.sin(ang)),
             (left[0] + 6 * math.cos(ang), left[1] + 6 * math.sin(ang)),
             (right[0] + 6 * math.cos(ang), right[1] + 6 * math.sin(ang))]
    d.polygon(inset, fill=color)


def stamp(base: Image.Image, center, text: str, color=RED, size: int = 120, angle: float = -12):
    f = _font(FONT_CAPS, size)
    d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    l, t, r, b = d.textbbox((0, 0), text, font=f)
    pad = int(size * 0.28)
    s = Image.new("RGBA", (r - l + pad * 2, b - t + pad * 2), (0, 0, 0, 0))
    sd = ImageDraw.Draw(s)
    sd.rounded_rectangle((6, 6, s.width - 6, s.height - 6), radius=18, outline=color + (255,), width=12)
    sd.text((pad - l, pad - t), text, font=f, fill=color + (255,))
    s = s.rotate(angle, expand=True, resample=Image.BICUBIC)
    base.alpha_composite(s, (int(center[0] - s.width / 2), int(center[1] - s.height / 2)))


def finish(img: Image.Image, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(dest, "JPEG", quality=92)
    return dest


# ---------------------------------------------------------------- templates
def scene_text(spec: dict) -> Image.Image:
    """Real, busy photo scene full-bleed + 1-4 words in the top band (+ optional arrow).
    Fields: background, focus [x,y], text (caps), highlight (one word on yellow tape), arrow [[x1,y1],[x2,y2]]."""
    bg = cover(Image.open(spec["background"]), focus=tuple(spec.get("focus", (0.5, 0.5))))
    if spec.get("bg_blur"):
        bg = bg.filter(ImageFilter.GaussianBlur(spec["bg_blur"]))
    bg = ImageEnhance.Color(bg).enhance(1.25)
    bg = ImageEnhance.Contrast(bg).enhance(1.12)
    img = top_band_shade(vignette(bg, 0.45), 330, 215)
    if spec.get("hero"):
        hero = scale_to(load_cutout(spec["hero"]), int(H * spec.get("hero_scale", 0.8)))
        hx = int(W * spec.get("hero_x", 0.62) - hero.width / 2)
        paste_with_glow(img, hero, (hx, H - hero.height + int(spec.get("hero_drop", 30))),
                        ACCENTS.get(spec.get("glow", ""), None))
    words = spec["text"]
    hi = spec.get("highlight")
    f = fit_font(words, FONT_CAPS, W - 2 * SAFE - (90 if hi else 0), 190)   # room for the tape padding
    if hi and hi in words:
        before = words[: words.index(hi)].strip()
        fb = f
        x = SAFE
        if before:
            text_shadowed(img, (x, 30), before, fb, stroke=6)
            x += int(ImageDraw.Draw(img).textlength(before + " ", font=fb))
        hf = _font(FONT_CAPS, int(fb.size * 0.86))
        tape_label(img, (x, 34), hi, hf, angle=spec.get("tape_angle", -2))
        after = words[words.index(hi) + len(hi):].strip()
        if after:   # words after the taped one (was dropped: "IT'S *NOT* THE BURGERS" showed "IT'S NOT")
            x += int(ImageDraw.Draw(img).textlength(hi, font=hf)) + 44 + int(ImageDraw.Draw(img).textlength(" ", font=fb))
            text_shadowed(img, (x, 30), after, fb, stroke=6)
    else:
        text_shadowed(img, (W // 2, 30), words, f, stroke=6, anchor="ma")
    if spec.get("arrow"):
        arrow(img, tuple(spec["arrow"][0]), tuple(spec["arrow"][1]), ACCENTS.get(spec.get("arrow_color", "red"), RED))
    if spec.get("stamp"):
        stamp(img, tuple(spec.get("stamp_xy", (W * 0.5, H * 0.6))), spec["stamp"], size=spec.get("stamp_size", 120))
    return img


def chart_bars(spec: dict) -> Image.Image:
    """Two (or three) honest bars. The giant bar vs the tiny bar IS the story.
    Fields: bars [{label, value, display, color}], text (top line, lowercase ok), hero (cut-out sitting on a bar),
    hero_bar (index), bg_color, source (small credit line, optional)."""
    img = Image.new("RGBA", (W, H), tuple(spec.get("bg_color", (14, 16, 22))) + (255,))
    # subtle grid
    d = ImageDraw.Draw(img)
    for y in range(160, H, 70):
        d.line([(0, y), (W, y)], fill=(255, 255, 255, 18), width=1)
    bars = spec["bars"]
    n = len(bars)
    vmax = max(b["value"] for b in bars)
    base_y, top_y = H - 70, 215
    col_w = spec.get("col_w", 300 if n == 2 else 240)
    gap = spec.get("gap", 120)
    x0 = (W - (n * col_w + (n - 1) * gap)) // 2 + spec.get("x_shift", 0)
    f_val = _font(FONT_CAPS, spec.get("value_size", 120))
    f_lab = _font(FONT_HEAVY, spec.get("label_size", 50))
    for i, b in enumerate(bars):
        x = x0 + i * (col_w + gap)
        h = max(16, int((base_y - top_y) * b["value"] / vmax))
        col = ACCENTS.get(b.get("color", "yellow"), YELLOW)
        bar = Image.new("RGBA", (col_w, h), col + (255,))
        shade = Image.linear_gradient("L").rotate(90).resize((col_w, h)).point(lambda v: int(v * 0.35))
        dark = Image.new("RGBA", (col_w, h), (0, 0, 0, 0))
        dark.putalpha(shade)
        bar.alpha_composite(dark)
        paste_with_glow(img, bar, (x, base_y - h), col if i == spec.get("glow_bar", 0) else None, shadow=False)
        d = ImageDraw.Draw(img)
        if h > 200:   # value inside the tall bar
            d.text((x + col_w // 2, base_y - h + 18), b["display"], font=f_val, fill=BLACK, anchor="ma")
            d.text((x + col_w // 2, base_y - h + 160), b["label"], font=f_lab, fill=BLACK, anchor="ma")
        else:         # value above the short bar (and above the hero sitting on it)
            lift = spec.get("hero_h", 0) if (spec.get("hero") and i == spec.get("hero_bar", n - 1)) else 0
            text_shadowed(img, (x + col_w // 2, base_y - h - lift - 200), b["display"], f_val, anchor="ma", shadow=8)
            text_shadowed(img, (x + col_w // 2, base_y - h - lift - 70), b["label"], f_lab, anchor="ma", shadow=6)
        b["_box"] = (x, base_y - h, col_w)
    if spec.get("hero"):
        hb = bars[spec.get("hero_bar", n - 1)]["_box"]
        hero = scale_to(load_cutout(spec["hero"]), spec.get("hero_h", 210))
        paste_with_glow(img, hero, (hb[0] + (hb[2] - hero.width) // 2, hb[1] - hero.height + 12), None)
    f = fit_font(spec["text"], FONT_HEAVY if spec.get("lowercase") else FONT_CAPS, W - 2 * SAFE, 150)
    text_shadowed(img, (W // 2, 22), spec["text"], f, anchor="ma", fill=ACCENTS.get(spec.get("text_color", "white"), WHITE))
    if spec.get("note"):   # small honest qualifier, e.g. "profit, 2025"
        ImageDraw.Draw(img).text((SAFE, H - 52), spec["note"], font=_font(FONT_HEAVY, 30), fill=(200, 200, 200))
    return img


def hero_glow(spec: dict) -> Image.Image:
    """One hero object, 65-80% of the height, coloured glow, dark blurred scene behind, one line on top.
    Fields: background, hero, glow, text, price_tag {old, new} (optional), hero_x."""
    bg = cover(Image.open(spec["background"])).filter(ImageFilter.GaussianBlur(10))
    bg = ImageEnhance.Brightness(bg).enhance(0.42)
    img = vignette(bg, 0.7)
    # warm floor glow (one effect)
    col = ACCENTS.get(spec.get("glow", "orange"))
    floor = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0))
    ImageDraw.Draw(floor).ellipse((W // 4 * 0.15, H // 4 * 0.55, W // 4 * 0.85, H // 4 * 1.25), fill=col + (150,))
    img.alpha_composite(floor.filter(ImageFilter.GaussianBlur(18)).resize((W, H), Image.BILINEAR))
    hero = scale_to(load_cutout(spec["hero"]), int(H * spec.get("hero_scale", 0.66)))
    hx = int(W * spec.get("hero_x", 0.5) - hero.width / 2)
    hy = H - hero.height - spec.get("hero_bottom", 40)
    paste_with_glow(img, hero, (hx, hy), col)
    if spec.get("price_tag"):
        _price_tag(img, spec["price_tag"], (hx + hero.width - 40, hy + 30))
    f = fit_font(spec["text"], FONT_HEAVY, W - 2 * SAFE, 120)
    text_shadowed(img, (W // 2, 26), spec["text"], f, anchor="ma")
    return img


def _price_tag(img: Image.Image, tag: dict, xy):
    """Paper price tag: old price struck through, new price big."""
    tw, th = 330, 250
    t = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(t)
    d.rounded_rectangle((0, 0, tw - 1, th - 1), radius=26, fill=(250, 246, 235, 255), outline=(40, 40, 40, 255), width=6)
    d.ellipse((24, 24, 52, 52), fill=(40, 40, 40, 255))
    f_old, f_new = _font(FONT_CAPS, 70), _font(FONT_CAPS, 132)
    d.text((tw // 2 + 14, 16), tag["old"], font=f_old, fill=(90, 90, 90, 255), anchor="ma")
    l, tp, r, b = d.textbbox((tw // 2 + 14, 16), tag["old"], font=f_old, anchor="ma")
    d.line([(l - 6, (tp + b) // 2 + 4), (r + 6, (tp + b) // 2 - 4)], fill=RED + (255,), width=9)
    d.text((tw // 2, 90), tag["new"], font=f_new, fill=RED + (255,), anchor="ma")
    t = t.rotate(-8, expand=True, resample=Image.BICUBIC)
    paste_with_glow(img, t, (int(xy[0]), int(xy[1])), None)


def big_number(spec: dict) -> Image.Image:
    """Huge number layered BEHIND a hero object + small label (B1M / LA -97% device).
    Fields: background, number, label, hero (optional cut-out or 'ticket'), number_color, pie (0-1, optional)."""
    bg = cover(Image.open(spec["background"]), focus=tuple(spec.get("focus", (0.5, 0.5))))
    bg = ImageEnhance.Brightness(ImageEnhance.Color(bg).enhance(1.2)).enhance(0.5)
    img = vignette(bg, 0.6)
    numcol = ACCENTS.get(spec.get("number_color", "yellow"))
    f = _font(FONT_CAPS, spec.get("number_size", 400))
    nx = spec.get("number_x", 0.36)
    text_shadowed(img, (int(W * nx), -30), spec["number"], f, fill=numcol, stroke=8, anchor="ma", shadow=22)
    if spec.get("pie") is not None:
        _pie(img, spec["pie"], (int(W * spec.get("pie_x", 0.79)), int(H * 0.52)), spec.get("pie_r", 190))
    elif spec.get("hero"):
        hero = scale_to(load_cutout(spec["hero"]), int(H * spec.get("hero_scale", 0.5)))
        paste_with_glow(img, hero, (int(W * spec.get("hero_x", 0.7) - hero.width / 2), H - hero.height - 40), numcol)
    if spec.get("label"):
        tape_label(img, (SAFE, int(H * 0.66)), spec["label"], _font(FONT_CAPS, 84), angle=-2)
    return img


def _pie(img: Image.Image, share: float, center, r: int):
    s = 4
    p = Image.new("RGBA", (r * 2 * s // 2, r * 2 * s // 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(p)
    R = p.width
    d.ellipse((0, 0, R - 1, R - 1), fill=(235, 235, 235, 255))
    d.pieslice((0, 0, R - 1, R - 1), -90, -90 + 360 * share, fill=RED + (255,))
    d.ellipse((0, 0, R - 1, R - 1), outline=WHITE + (255,), width=14)
    p = p.resize((2 * r, 2 * r), Image.LANCZOS)
    paste_with_glow(img, p, (center[0] - r, center[1] - r), RED)


def stamp_scene(spec: dict) -> Image.Image:
    """Busy real scene, one hero cut-out, and one stamp/label word over it.
    Fields: background, hero, hero_x, hero_scale, text (top band, optional), stamp, stamp_xy, glow."""
    spec = dict(spec)
    return scene_text(spec)


def ticket(text_lines: list[tuple[str, str]], w: int = 560, h: int = 300, split: bool = False) -> Image.Image:
    """A generic event ticket drawn in code (no brand marks). text_lines: [(left, right), ...]."""
    t = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(t)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=22, fill=(255, 250, 238, 255))
    for cx in (0, w):   # punched notches
        d.ellipse((cx - 30, h // 2 - 30, cx + 30, h // 2 + 30), fill=(0, 0, 0, 0))
    d.line([(w * 0.72, 20), (w * 0.72, h - 20)], fill=(160, 160, 160, 255), width=4)
    if not text_lines:   # bold, phone-readable version
        d.text((w * 0.36, h // 2), "ADMIT", font=_font(FONT_CAPS, 120), fill=(30, 30, 30, 255), anchor="mm")
        for k in range(18):
            bx = int(w * 0.76) + k * 6
            d.rectangle((bx, 50, bx + (3 if k % 3 else 1), h - 50), fill=(30, 30, 30, 255))
    else:
        d.text((28, 20), "ADMIT ONE", font=_font(FONT_CAPS, 44), fill=(30, 30, 30, 255))
    y = 90
    for left, right in text_lines:
        d.text((28, y), left, font=_font(FONT_HEAVY, 34), fill=(40, 40, 40, 255))
        d.text((w * 0.70, y), right, font=_font(FONT_HEAVY, 34), fill=RED + (255,), anchor="ra")
        y += 48
    if split:   # torn in half (for "break up?" concepts)
        left = t.crop((0, 0, w // 2, h)).rotate(8, expand=True, resample=Image.BICUBIC)
        right = t.crop((w // 2, 0, w, h)).rotate(-8, expand=True, resample=Image.BICUBIC)
        out = Image.new("RGBA", (left.width + right.width + 60, max(left.height, right.height) + 30), (0, 0, 0, 0))
        out.alpha_composite(left, (0, 0))
        out.alpha_composite(right, (left.width + 60, 30))
        return out
    return t


TEMPLATES = {"scene_text": scene_text, "chart_bars": chart_bars, "hero_glow": hero_glow,
             "big_number": big_number, "stamp_scene": stamp_scene}


def render(spec: dict, dest: Path) -> Path:
    img = TEMPLATES[spec["template"]](spec)
    for layer in spec.get("extra", []):          # extra pasted layers: {"kind": "ticket", ...}
        if layer["kind"] == "ticket":
            tk = ticket([tuple(x) for x in layer["lines"]], split=layer.get("split", False))
            tk = tk.rotate(layer.get("angle", 0), expand=True, resample=Image.BICUBIC)
            tk = scale_to(tk, layer.get("height", 300))
            paste_with_glow(img, tk, tuple(layer["xy"]), ACCENTS.get(layer.get("glow", ""), None))
        if layer["kind"] == "cutout":
            c = scale_to(load_cutout(layer["path"]), layer["height"])
            if layer.get("flip"):
                c = ImageOps.mirror(c)
            c = c.rotate(layer.get("angle", 0), expand=True, resample=Image.BICUBIC)
            paste_with_glow(img, c, tuple(layer["xy"]), ACCENTS.get(layer.get("glow", ""), None))
        if layer["kind"] == "stamp":
            stamp(img, tuple(layer["xy"]), layer["text"], size=layer.get("size", 110), angle=layer.get("angle", -12))
        if layer["kind"] == "arrow":
            arrow(img, tuple(layer["from"]), tuple(layer["to"]), ACCENTS.get(layer.get("color", "red"), RED))
    return finish(img, dest)


def phone_check(paths: list[Path], dest: Path, titles: list[str] | None = None) -> Path:
    """Sheet: each thumbnail at real phone feed size (168x94 and 246x138) + greyscale, for the squint test."""
    row_h = 170
    sheet = Image.new("RGB", (900, row_h * len(paths) + 20), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    small = _font(FONT_HEAVY, 15)
    for i, p in enumerate(paths):
        im = Image.open(p).convert("RGB")
        y = 10 + i * row_h
        sheet.paste(im.resize((246, 138), Image.LANCZOS), (10, y))
        sheet.paste(im.resize((168, 94), Image.LANCZOS), (270, y))
        sheet.paste(ImageOps.grayscale(im.resize((168, 94), Image.LANCZOS)).convert("RGB"), (450, y))
        d.text((630, y), p.stem, font=small, fill=(0, 0, 0))
        if titles:
            d.multiline_text((630, y + 24), titles[i], font=small, fill=(60, 60, 60), spacing=4)
    sheet.save(dest, "JPEG", quality=90)
    return dest


if __name__ == "__main__":
    specs = json.loads(Path(sys.argv[1]).read_text())
    out = Path(sys.argv[2])
    done = [render(s, out / f"{s['name']}.jpg") for s in specs]
    phone_check(done, out / "phone-check.jpg", [s.get("title", "") for s in specs])
    print("\n".join(str(p) for p in done))
