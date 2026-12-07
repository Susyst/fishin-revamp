"""A LunarVeil-flavoured finishing pass (mood reference only): richer saturation, hue-tinted outlines
instead of flat black, a rim light on the upper-left edges, and a soft glow bleeding off bright accents."""
import colorsys
from PIL import Image


def _hls(c):
    return colorsys.rgb_to_hls(c[0] / 255, c[1] / 255, c[2] / 255)


def _rgb(h, l, s, a):
    r, g, b = colorsys.hls_to_rgb(h, max(0.0, min(1.0, l)), max(0.0, min(1.0, s)))
    return (int(r * 255), int(g * 255), int(b * 255), a)


def stylize_item(im):
    im = im.convert('RGBA')
    w, h = im.size
    src = im.load()
    out = im.copy()
    px = out.load()
    op = lambda x, y: 0 <= x < w and 0 <= y < h and src[x, y][3] >= 128
    # the item's dominant hue (from its most colourful pixels) tints outlines and rim light
    hues = [_hls(src[x, y]) for y in range(h) for x in range(w) if src[x, y][3] >= 128]
    vivid = sorted(hues, key=lambda q: -q[2] * (1 - abs(q[1] - 0.5) * 2))[:max(1, len(hues) // 5)]
    hue = sum(q[0] for q in vivid) / len(vivid) if vivid else 0.66
    for y in range(h):
        for x in range(w):
            c = src[x, y]
            if c[3] == 0:
                continue
            hh, l, s = _hls(c)
            edge = any(not op(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if edge and l < 0.2:
                px[x, y] = _rgb(hue, 0.13, 0.65, c[3])          # coloured ink outline
                continue
            s = min(1.0, s * 1.3 + 0.05)
            l = (l - 0.5) * 1.12 + 0.5
            lit = (not op(x - 1, y) or not op(x, y - 1)) or (_hls(src[x - 1, y])[1] < 0.2 if x > 0 else False)
            if lit and l > 0.25:
                l = l + 0.16
                hh = hh * 0.8 + hue * 0.2 if abs(hh - hue) < 0.5 else hh
            px[x, y] = _rgb(hh, l, s, c[3])
    # glow: transparent pixels touching a bright, saturated accent take a faint wash of it
    for y in range(h):
        for x in range(w):
            if src[x, y][3] != 0:
                continue
            best = None
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if op(x + dx, y + dy):
                        q = _hls(src[x + dx, y + dy])
                        if q[1] > 0.6 and q[2] > 0.45 and (best is None or q[1] > best[1]):
                            best = q
            if best:
                px[x, y] = _rgb(best[0], min(0.85, best[1] + 0.1), min(1.0, best[2] + 0.1), 72)
    return out


def stylize_skin(im):
    im = im.convert('RGBA')
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            c = px[x, y]
            if c[3] == 0:
                continue
            hh, l, s = _hls(c)
            s = min(1.0, s * 1.25 + 0.04)
            if l < 0.3:                      # shadows lean cool and violet
                hh = hh * 0.6 + 0.72 * 0.4
                s = min(1.0, s + 0.12)
            elif l > 0.7:                    # highlights glow a little
                l = min(0.97, l + 0.05)
            l = (l - 0.5) * 1.1 + 0.5
            px[x, y] = _rgb(hh, l, s, c[3])
    return im
