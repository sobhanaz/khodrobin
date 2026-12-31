"""neon-readme drawing kit: animated, 3D, dark-neon SVG pictures for a README. Standard library only.

Rules that GitHub forces on a README picture:
- an SVG is shown as an image: CSS animation runs, but it cannot load fonts, scripts or other files
- so text uses the viewer's own fonts; leave about 15% spare room, widths differ between computers
- every picture must be complete without animation, and also in its first frame: a browser holds a picture there until
  you scroll to it, and a print or a preview never leaves it. Motion stops for "reduce motion" (all motion here is CSS)

Copy this file next to the project's art script; the project must not depend on the skill folder.
"""
import re
from pathlib import Path
from xml.sax.saxutils import escape

SANS = "-apple-system, 'Segoe UI', Inter, Helvetica, Arial, sans-serif"
MONO = "'SF Mono', SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
FARSI = "Vazirmatn, Tahoma, 'Geeza Pro', 'Noto Naskh Arabic', 'Segoe UI', sans-serif"
CYAN, BLUE, PURPLE, PINK, RED = "#22d3ee", "#3b82f6", "#a855f7", "#ec4899", "#ef4444"
ORANGE, AMBER, GREEN, TEAL, LIME = "#f97316", "#f59e0b", "#22c55e", "#14b8a6", "#84cc16"
WHITE, TEXT, SOFT, DIM, LINE, INK = "#f8fafc", "#cbd5e1", "#94a3b8", "#64748b", "#334155", "#0a0e1a"
COS, SIN = 0.866, 0.5

CSS = f"""
.sans {{ font-family: {SANS}; }} .mono {{ font-family: {MONO}; }} .fa {{ font-family: {FARSI}; }}
.run {{ animation: run 9s linear infinite; }} @keyframes run {{ to {{ stroke-dashoffset: -1000; }} }}
.live {{ animation: live 1.6s ease-in-out infinite; }} @keyframes live {{ 50% {{ opacity: .25; }} }}
.float {{ animation: float 5s ease-in-out infinite; }} @keyframes float {{ 50% {{ transform: translateY(-9px); }} }}
.caret {{ animation: caret 1s step-end infinite; }} @keyframes caret {{ 50% {{ opacity: 0; }} }}
.land {{ animation: land .7s cubic-bezier(.2,.9,.3,1.2) both; }} @keyframes land {{ from {{ transform: translateY(-40px); }} }}
.show {{ animation: show .5s ease-out both; }} @keyframes show {{ from {{ opacity: .4; }} }}
.streak {{ animation: streak 8s linear infinite; }} @keyframes streak {{ from {{ transform: translateX(1300px); }} to {{ transform: translateX(-1400px); }} }}
.glow {{ animation: glow 4s ease-in-out infinite; }} @keyframes glow {{ 50% {{ opacity: .4; }} }}
"""
REDUCED = "@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }"


def esc(text):
    return escape(str(text), {'"': "&quot;"})


def mix(a, b, t):
    """Colour between a (t=0) and b (t=1)."""
    x, y = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (a, b))
    return "#" + "".join(f"{round(p + (q - p) * t):02x}" for p, q in zip(x, y))


def picture(w, h, label, body, defs="", css=""):
    """The whole SVG. `label` is what a screen reader says: put the picture's facts in it."""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(label)}">
<style>{CSS}{css}
{REDUCED}</style>
<defs>{defs}</defs>
{body}
</svg>
"""


def tidy(svg):
    return re.sub(r"\n\s*\n", "\n", svg)


def save(folder, pictures):
    """Write {name: svg}. Old pictures that are no longer made are removed, so nothing stale stays."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.svg"):
        if old.stem not in pictures:
            old.unlink()
    for name, svg in pictures.items():
        (folder / f"{name}.svg").write_text(tidy(svg), encoding="utf-8")
    print(f"{len(pictures)} pictures, {sum(len(s.encode()) for s in pictures.values()) // 1024} KB in {folder}")


# ------------------------------------------------------------------ text

def text(x, y, value, size, fill=TEXT, weight=400, anchor="start", font="sans", spacing=0, extra=""):
    gap = f' letter-spacing="{spacing}"' if spacing else ""
    return (f'<text class="{font}" x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}"{gap} xml:space="preserve" {extra}>{esc(value)}</text>')


def fitted(value, size, width):
    """The font size at which `value` surely fits in `width` (Persian letters are about half as wide as they are tall)."""
    shown = len(value.replace("\u200c", "").replace("\u200f", ""))
    return round(min(size, width / (max(1, shown) * .6)), 1)


def rtl(x, y, value, size, fill=TEXT, weight=400, anchor="start", extra="", fit=None):
    """Right-to-left text. anchor="start" means x is its RIGHT edge; fit=pixels makes long text smaller.

    Never use letter-spacing here: it breaks the letters.
    """
    value = str(value)
    # "axum 2" with a Persian digit would be drawn back to front; a hidden mark keeps the digit in the Persian order
    value = re.sub(r"(?<=[A-Za-z])( ?)(?=[\u06f0-\u06f9])", "\\1\u200f", value)
    if fit:
        size = fitted(value, size, fit)
    return text(x, y, value, size, fill, weight, anchor, "fa", 0, f'direction="rtl" {extra}')


def gradient(name, *colors, angle=(0, 0, 1, 0)):
    x1, y1, x2, y2 = angle
    stops = "".join(f'<stop offset="{i / (len(colors) - 1):.2f}" stop-color="{c}"/>' for i, c in enumerate(colors))
    return f'<linearGradient id="{name}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{stops}</linearGradient>'


def title3d(x, y, value, size, face, side, depth=12, spacing=4, anchor="middle"):
    """A title with real thickness: dark copies behind, `face` (a colour or url(#gradient)) in front."""
    out = []
    for i in range(depth, 0, -1):
        out.append(text(x + i * .8, y + i * .8, value, size, mix(side, "#000000", .25 + .5 * i / depth), 900, anchor, spacing=spacing))
    return "".join(out) + text(x, y, value, size, face, 900, anchor, spacing=spacing)


# ------------------------------------------------------------------ frame and small parts

def frame(w, h, c1, c2):
    """Dark rounded card, two colour glows, a dot grid and a light that runs round the edge. Returns (defs, body)."""
    box = f'x="10" y="10" width="{w - 20}" height="{h - 20}"'
    edge = f'x="10.75" y="10.75" width="{w - 21.5}" height="{h - 21.5}" rx="27.5" fill="none" stroke="url(#edge)"'
    defs = f"""{gradient("edge", c1, c2, angle=(0, 0, 1, 1))}
<radialGradient id="ga" cx=".12" cy=".1" r=".7"><stop offset="0" stop-color="{c1}" stop-opacity=".32"/><stop offset="1" stop-color="{c1}" stop-opacity="0"/></radialGradient>
<radialGradient id="gb" cx=".92" cy=".95" r=".6"><stop offset="0" stop-color="{c2}" stop-opacity=".3"/><stop offset="1" stop-color="{c2}" stop-opacity="0"/></radialGradient>
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="{SOFT}" opacity=".12"/></pattern>
<clipPath id="clip"><rect {box} rx="28"/></clipPath>"""
    body = f"""<g clip-path="url(#clip)"><rect {box} fill="{INK}"/><rect {box} fill="url(#dots)"/><rect {box} fill="url(#ga)"/><rect {box} fill="url(#gb)"/></g>
<rect {edge} stroke-opacity=".55" stroke-width="1.5"/><rect class="run" {edge} stroke-width="2.5" stroke-dasharray="80 920" pathLength="1000"/>"""
    return defs, body


def streaks(colors, rows):
    """Lines of light that fly across a hero. rows: (y, length, seconds). Wrap in the frame's clip."""
    defs = "".join(f'<linearGradient id="st{i}" x1="0" x2="1"><stop offset="0" stop-color="{c}" stop-opacity="0"/><stop offset="1" stop-color="{c}"/></linearGradient>'
                   for i, c in enumerate(colors))
    out = "".join(f'<rect class="streak" style="animation-duration:{d}s;animation-delay:-{i * 1.7 % d:.1f}s" x="{i * 263 % 1100}" y="{y}" width="{n}" height="2.5" rx="1.2" fill="url(#st{i % len(colors)})"/>'
                  for i, (y, n, d) in enumerate(rows))
    return defs, f'<g clip-path="url(#clip)">{out}</g>'


def corners(w, h, color):
    paths = ("M40 66V40H66", f"M{w - 66} 40H{w - 40}V66", f"M40 {h - 66}V{h - 40}H66", f"M{w - 66} {h - 40}H{w - 40}V{h - 66}")
    return "".join(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="3" stroke-linecap="round"/>' for d in paths)


def pill(cx, cy, value, color, width, farsi=False):
    """A small label with a blinking light, centred on (cx, cy)."""
    x = cx - width / 2
    label = rtl(cx - 8, cy + 5.5, value, 15, color, 700, "middle") if farsi else text(cx + 8, cy + 4.5, value, 13, color, 700, "middle", "mono", 1.2)
    dot = x + width - 17 if farsi else x + 17
    return (f'<rect x="{x}" y="{cy - 15}" width="{width}" height="30" rx="15" fill="#0b1220" stroke="{color}" stroke-opacity=".7"/>'
            f'<circle class="live" cx="{dot}" cy="{cy}" r="4.5" fill="{color}"/>{label}')


def chips(x, y, items, right_to_left=False):
    """Rounded tags in a row. With right_to_left, x is the right edge and they flow to the left."""
    out = []
    for item in items:
        w = 26 + len(item) * 8.4
        left = x - w if right_to_left else x
        out.append(f'<rect x="{left:.0f}" y="{y}" width="{w:.0f}" height="30" rx="15" fill="#0f172a" stroke="{LINE}"/>'
                   + (rtl if re.search("[\u0600-\u06ff]", item) else text)(left + w / 2, y + 20, item, 13.5, TEXT, 500, "middle"))
        x += -(w + 10) if right_to_left else w + 10
    return "".join(out)


def badges(items):
    """The row under the hero: a small label and a coloured box. items: (label, value, colour). No outside service, so it works in a private repo."""
    sizes = [(len(label) * 10.4 + 14, len(value) * 11.6 + 30) for label, value, _ in items]
    gap, h = 26, 44
    x = (1280 - sum(a + b for a, b in sizes) - gap * (len(items) - 1)) / 2
    out = ""
    for (label, value, color), (a, b) in zip(items, sizes):
        out += text(x + a - 12, 28, label, 13.5, SOFT, 600, "end", "mono", 2)
        out += f'<rect x="{x + a:.0f}" y="6" width="{b:.0f}" height="32" rx="5" fill="{color}"/>'
        ink = "#ffffff" if sum(int(color[i:i + 2], 16) for i in (1, 3, 5)) < 400 else INK
        out += text(x + a + b / 2, 28, value, 14.5, ink, 800, "middle", "mono", 1.5)
        x += a + b + gap
    return picture(1280, h, ", ".join(f"{label} {value}" for label, value, _ in items), out)


def section(number, title, other, c1, c2, farsi=False):
    """The bar above every README section: a number, a title, and a light that travels on a line."""
    w, h = 1280, 84
    start = 100 + len(other) * 15  # the line begins after the small label
    end = w - 110 - len(title) * (19 if farsi else 25)
    css = f".dot {{ animation: dot 5s ease-in-out infinite; }} @keyframes dot {{ 50% {{ transform: translateX({end - start - 40:.0f}px); }} }}"
    defs = gradient("t", c1, c2) + f'<linearGradient id="ln" x1="{start}" x2="{end}" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{c2}" stop-opacity="0"/><stop offset="1" stop-color="{c2}"/></linearGradient>'
    draw = rtl if farsi else text
    side = "start" if farsi else "end"
    body = (text(w - 20, 53, f"{number}/" if farsi else f"/{number}", 19, c1, 700, "end", "mono")
            + draw(w - 72, 55, title, 36, "url(#t)", 900, side)
            + text(20, 51, other, 15, SOFT, 600, spacing=4, font="mono")
            + f'<rect x="{start}" y="42" width="{end - start}" height="2.5" fill="url(#ln)"/><circle cx="{end}" cy="43" r="5" fill="{c2}"/><circle class="dot" cx="{start + 20}" cy="43" r="3.5" fill="{c1}"/>')
    return picture(w, h, f"{number} {title}", body, defs, css)


def terminal(x, y, w, h, title, lines, size=16, step=28):
    """A terminal window. lines: (kind, text) with kind cmd, out, ok, bad, note, rtl, gap or caret. Lines appear one by one."""
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="#0b0f19" stroke="#1f2937"/>'
           f'<path d="M{x} {y + 36}V{y + 16}a16 16 0 0 1 16 -16H{x + w - 16}a16 16 0 0 1 16 16V{y + 36}Z" fill="#111827"/>'
           + "".join(f'<circle cx="{x + 22 + i * 18}" cy="{y + 18}" r="6" fill="{c}"/>' for i, c in enumerate((RED, AMBER, GREEN)))
           + text(x + w / 2, y + 23, title, 13, DIM, anchor="middle", font="mono")]
    at, shown = y + 68, 0
    for kind, value in lines:
        if kind == "gap":
            at += step * .5
            continue
        mark = {"cmd": ("❯ ", CYAN), "caret": ("❯ ", CYAN), "ok": ("✓ ", GREEN), "bad": ("✗ ", RED)}.get(kind)
        color = {"cmd": WHITE, "note": DIM, "bad": "#fca5a5"}.get(kind, SOFT)
        line = text(x + 24, at, mark[0], size, mark[1], 700, font="mono") if mark else ""
        if kind == "caret":
            line += f'<rect class="caret" x="{x + 48}" y="{at - size + 2}" width="{size * .55:.0f}" height="{size + 2}" fill="{CYAN}"/>'
        elif kind == "rtl":
            line = rtl(x + w - 30, at, value, size + 2, "#fde68a", 600)
        else:
            line += text(x + (48 if mark else 24), at, value, size, color, font="mono")
        out.append(f'<g class="show" style="animation-delay:{shown * .35:.2f}s">{line}</g>')
        at, shown = at + step, shown + 1
    return "".join(out)


def stats(items, farsi=False, h=176):
    """A row of glass cards. items: (number, label, small text, colour, colour)."""
    w, gap = 1280, 16
    cw = (w - gap * (len(items) + 1)) / len(items)
    draw, defs, out = (rtl if farsi else text), "", []
    for i, (number, label, small, c1, c2) in enumerate(items):
        place = len(items) - 1 - i if farsi else i  # the first card belongs on the reader's starting side
        x = gap + place * (cw + gap)
        mid = x + cw / 2
        box = f'x="{x:.1f}" y="16" width="{cw:.1f}" height="{h - 32}" rx="22"'
        defs += gradient(f"s{i}", c1, c2, angle=(0, 0, 1, 1))
        out.append(f'<g class="float" style="animation-delay:-{i * .8:.1f}s"><rect {box} fill="#0b1220"/>'
                   f'<rect class="lap" {box} fill="none" stroke="url(#s{i})" stroke-width="2.5" stroke-dasharray="60 30" pathLength="540"/>'
                   + draw(mid, 82, number, 46, f"url(#s{i})", 900, "middle") + draw(mid, 114, label, 19, WHITE, 700, "middle")
                   + draw(mid, 140, small, 14, SOFT, 400, "middle") + "</g>")
    css = ".lap { animation: lap 7s linear infinite; } @keyframes lap { to { stroke-dashoffset: -540; } }"
    return picture(w, h, "، ".join(f"{n} {l}" for n, l, *_ in items), "".join(out), defs, css)


# ------------------------------------------------------------------ 3D (isometric)

def iso(ox, oy, x, y, z=0):
    """A point in the 3D world to a point on the picture. x goes right-down, y goes left-down, z goes up."""
    return ox + (x - y) * COS, oy + (x + y) * SIN - z


def face(points, fill, extra=""):
    return f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in points)}" fill="{fill}" {extra}/>'


def prism(ox, oy, x, y, w, d, h, color, z=0, lit=False, top=""):
    """A 3D block standing on (x, y, z). `lit` adds two windows of light; `top` is extra SVG attributes of its roof."""
    p = lambda a, b, c: iso(ox, oy, a, b, c)
    out = (face([p(x, y + d, z), p(x + w, y + d, z), p(x + w, y + d, z + h), p(x, y + d, z + h)], mix(color, "#000000", .35))
           + face([p(x + w, y, z), p(x + w, y + d, z), p(x + w, y + d, z + h), p(x + w, y, z + h)], mix(color, "#000000", .58))
           + face([p(x, y, z + h), p(x + w, y, z + h), p(x + w, y + d, z + h), p(x, y + d, z + h)], mix(color, "#ffffff", .12), top))
    if lit and h > 26:
        for k in range(int((h - 12) // 14)):
            at = z + 8 + k * 14
            out += face([p(x + w * .2, y + d, at), p(x + w * .45, y + d, at), p(x + w * .45, y + d, at + 6), p(x + w * .2, y + d, at + 6)], "#fef3c7", f'opacity="{.75 if (k * 7 + int(x)) % 3 else .15}"')
            out += face([p(x + w * .6, y + d, at), p(x + w * .85, y + d, at), p(x + w * .85, y + d, at + 6), p(x + w * .6, y + d, at + 6)], "#fef3c7", f'opacity="{.6 if (k * 5 + int(y)) % 4 else .12}"')
    return out


def pedestal(cx, cy, icon, color, size=64, height=34, delay=0.0):
    """An icon that floats over a glowing 3D block. cy is the middle of the roof."""
    half = size / 2
    return (f'<ellipse cx="{cx}" cy="{cy + height + size * .5:.0f}" rx="{size}" ry="{size * .32:.0f}" fill="{color}" opacity=".18"/>'
            + prism(cx, cy + height, -half, -half, size, size, height, color)
            + f'<g class="float" style="animation-delay:-{delay:.1f}s"><text x="{cx}" y="{cy - 4}" font-size="{size * .72:.0f}" text-anchor="middle">{icon}</text></g>')


def steps(items, c1, c2, x, w, mid, farsi=False, box=62, gap=18):
    """A column of boxes with light dropping from one to the next. items: (icon, title, small text)."""
    top = mid - (len(items) * box + (len(items) - 1) * gap) / 2
    out = []
    for i, (icon, title, small) in enumerate(items):
        y, color = top + i * (box + gap), mix(c1, c2, i / max(1, len(items) - 1))
        ix = x + w - 54 if farsi else x + 12
        tx = x + w - 70 if farsi else x + 70
        draw = rtl if farsi else text
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{box}" rx="14" fill="#0b1020" stroke="{color}" stroke-opacity=".75" stroke-width="1.5"/>'
                   f'<rect class="lamp" style="animation-delay:{i * .9:.1f}s" x="{x}" y="{y}" width="{w}" height="{box}" rx="14" fill="{color}" opacity="0"/>'
                   f'<rect x="{ix}" y="{y + box / 2 - 21}" width="42" height="42" rx="10" fill="{color}" fill-opacity=".16" stroke="{color}" stroke-opacity=".5"/>'
                   f'<text x="{ix + 21}" y="{y + box / 2 + 7}" font-size="21" text-anchor="middle">{icon}</text>'
                   + draw(tx, y + box / 2 - 5, title, 18, WHITE, 700) + draw(tx, y + box / 2 + 18, small, 14, SOFT))
        if i < len(items) - 1:
            out.append(f'<circle class="drop" style="animation-delay:-{i * .4:.1f}s" cx="{ix + 21}" cy="{y + box + 3}" r="3.5" fill="{color}"/>')
    css = (f".drop {{ animation: drop 1.6s ease-in infinite; }} @keyframes drop {{ 100% {{ transform: translateY({gap - 6}px); opacity: .2; }} }}"
           f" .lamp {{ animation: lamp {len(items) * .9:.1f}s ease-out infinite; }} @keyframes lamp {{ 0% {{ opacity: .3; }} 25%, 100% {{ opacity: 0; }} }}")
    return "".join(out), css


# ------------------------------------------------------------------ whole pictures
# farsi=True mirrors the layout and writes right to left.

def card(kicker, title, lines, facts, tools, c1, c2, items, farsi=False):
    """An explaining card: words, numbers and tags on one side, steps on the other. Best with 3 to 5 steps.

    lines: 2-3 short lines. facts: (number, label), at most 2. tools: tags. items: (icon, title, small text).
    """
    w, h = 1280, 460
    draw, x, sign = (rtl, 1222, -1) if farsi else (text, 58, 1)
    defs, body = frame(w, h, c2 if farsi else c1, c1 if farsi else c2)
    defs += gradient("t", *((c2, c1) if farsi else (c1, c2)))
    column, css = steps(items, c1, c2, 56 if farsi else 664, 560, h / 2, farsi, 66, 14)
    body += column + text(x, 76, kicker, 15, c1, 700, "end" if farsi else "start", "mono", 3)
    body += draw(x, 142, title, fitted(title, 48, 640 if farsi else 620), "url(#t)", 900)
    for n, line in enumerate(lines):
        body += draw(x, 194 + n * 33, line, 20)
    for n, (value, label) in enumerate(facts):
        body += draw(x + sign * n * 190, 344, value, 36, WHITE, 900) + draw(x + sign * n * 190, 372, label, 15, SOFT)
    body += chips(x, 396, tools, right_to_left=farsi)
    return picture(w, h, f"{title}: " + ", ".join(f"{name} ({small})" for _, name, small in items), body, defs, css)


def shelf(title, small, items, c1, c2, farsi=False, arrows=False):
    """A row of icons on 3D blocks: folders, stages of a method, products. items: (icon, name, about). Best with 4 to 6."""
    w, h, step = 1280, 350, 1160 / len(items)
    defs, body = frame(w, h, c1, c2)
    draw, x = (rtl, 1220) if farsi else (text, 60)
    body += draw(x, 78, title, 34, WHITE, 900) + draw(x, 110, small, 18, SOFT)
    for i, (icon, name, about) in enumerate(items):
        color, side = mix(c1, c2, i / max(1, len(items) - 1)), -1 if farsi else 1
        cx = (1220 if farsi else 60) + side * step * (i + .5)
        body += pedestal(cx, 196, icon, color, 60, 24, i * .6)
        body += text(cx, 284, name, 17, WHITE, 700, "middle", "mono") if name.isascii() else rtl(cx, 284, name, 19, WHITE, 700, "middle")
        body += draw(cx, 310, about, 14.5, SOFT, 400, "middle")
        if arrows and i + 1 < len(items):
            body += "".join(f'<circle class="walk" style="animation-delay:{i * .5 + n * .15:.2f}s" cx="{cx + side * (step / 2 - 14 + n * 14)}" cy="206" r="4" fill="{color}"/>' for n in range(3))
    css = f".walk {{ animation: walk {len(items) * .5:.1f}s linear infinite; }} @keyframes walk {{ 0%, 30% {{ opacity: .25; }} 10% {{ opacity: 1; }} 100% {{ opacity: .25; }} }}"
    return picture(w, h, title + ": " + ", ".join(f"{name} ({about})" for _, name, about in items), body, defs, css)


def stairs(title, small, items, runner="🚀", farsi=False):
    """3D towers that grow: versions, milestones, phases. items: (short label for the roof, title, small text). 4 to 9."""
    w, h, ground = 1280, 560, 432
    colors = [ORANGE, AMBER, LIME, GREEN, TEAL, CYAN, BLUE, PURPLE, PINK]
    defs, body = frame(w, h, ORANGE, GREEN)
    draw, x = (rtl, 1220) if farsi else (text, 60)
    body += draw(x, 84, title, 38, WHITE, 900) + draw(x, 122, small, 20, SOFT)
    step = 1152 / len(items)
    roofs = []
    for i, (label, name, about) in enumerate(items):
        cx, tall = 64 + (i + .5) * step, 40 + i * 200 / max(1, len(items) - 1)
        body += f'<g class="land" style="animation-delay:{i * .15:.2f}s">' + prism(cx, ground, -31, -31, 62, 62, tall, colors[i % 9], lit=True)
        body += text(cx, ground - tall + 7, label, 21, INK, 900, "middle", "mono") + "</g>"
        body += draw(cx, ground + 60, name, fitted(name, 16, step - 4), WHITE, 700, "middle") + draw(cx, ground + 84, about, 14, SOFT, 400, "middle")
        roofs.append((cx, ground - tall - 24))
    n, frames = len(roofs), ""
    for i, (a, b) in enumerate(roofs):
        at = i / n * 100
        frames += f"{at:.1f}%, {at + 54 / n:.1f}% {{ transform: translate({a:.0f}px, {b:.0f}px); }} "
        if i + 1 < n:
            frames += f"{at + 77 / n:.1f}% {{ transform: translate({a + step / 2:.0f}px, {roofs[i + 1][1] - 34:.0f}px); }} "
    last = f"transform: translate({roofs[-1][0]:.0f}px, {roofs[-1][1]:.0f}px);"
    css = f".hop {{ {last} animation: hop {n * 1.45:.0f}s ease-in-out infinite; }} @keyframes hop {{ {frames} 100% {{ {last} }} }}"
    body += f'<g class="hop"><text x="0" y="0" font-size="40" text-anchor="middle">{runner}</text></g>'
    return picture(w, h, f"{title}: " + ", ".join(f"{a} {b} ({c})" for a, b, c in items), body, defs, css)


def layers(title, small, floors, legend=("request", "answer"), farsi=False):
    """An architecture drawn as floating 3D floors, top one nearest to people. Up to 5 floors.

    floors: (name, 2 short lines, tags, colour, 1-3 icons)
    """
    size, gap, top, w, cx = 196, 114, 178, 1280, 640
    h = 260 + len(floors) * gap
    draw, x, side = (rtl, 1222, 1) if farsi else (text, 58, -1)
    defs, body = frame(w, h, BLUE, ORANGE)
    body += draw(x, 80, title, 42, WHITE, 900) + draw(x, 116, small, 19, SOFT)
    half, wide = size / 2, size * COS
    for i in reversed(range(len(floors))):  # the lowest floor first, so the upper ones cover it
        name, about, tags, color, icons = floors[i]
        mid = top + i * gap + half * .5
        body += f'<g class="land" style="animation-delay:{(len(floors) - 1 - i) * .18:.2f}s">'
        body += prism(cx, mid, -half, -half, size, size, 14, color, top='fill-opacity=".82" stroke="#fff" stroke-opacity=".25"')
        for n, icon in enumerate(icons):
            ix = cx + (n - (len(icons) - 1) / 2) * (86 if i == 0 else 70)
            iy = mid + (0 if i == 0 else 40)  # the floor above hides the back of this one
            body += prism(ix, iy - 10, -17, -17, 34, 34, 14, mix(color, "#ffffff", .25))
            body += f'<g class="float" style="animation-delay:-{n + i * .5:.1f}s"><text x="{ix}" y="{iy - 16}" font-size="34" text-anchor="middle">{icon}</text></g>'
        body += "</g>"
        y = mid - 14
        for s in (-1, 1):
            body += f'<path d="M{cx + s * (wide - 4):.0f} {y:.0f}h{s * 38}" stroke="{color}" stroke-width="2" stroke-dasharray="4 4"/>'
        body += f'<circle cx="{cx + side * (wide - 4):.0f}" cy="{y:.0f}" r="4" fill="{color}"/>' + draw(x, y - 14, name, 25, mix(color, "#ffffff", .25), 900)
        for n, line in enumerate(about):
            body += draw(x, y + 14 + n * 26, line, 17)
        body += chips(56 if farsi else 1222, y - 15, tags, right_to_left=not farsi)
    for i in range(len(floors) - 1):
        y = top + i * gap + size * .25 + 58
        body += "".join(f'<circle class="{name}" style="animation-delay:-{i * .35:.2f}s" cx="{cx + s}" cy="{y}" r="5" fill="{c}"/>' for s, name, c in ((-58, "down", AMBER), (58, "up", GREEN)))
    for lx, color, word in ((80 if farsi else 980, AMBER, legend[0]), (260 if farsi else 1110, GREEN, legend[1])):
        body += f'<circle cx="{lx}" cy="{h - 40}" r="5" fill="{color}"/>' + (rtl(lx + 16, h - 34, word, 16, SOFT, anchor="end") if farsi else text(lx + 14, h - 34, word, 16, SOFT))
    css = (".down { animation: down 1.8s ease-in-out infinite; } @keyframes down { from { transform: translateY(-34px); opacity: 0; } 50% { opacity: 1; } to { transform: translateY(34px); opacity: 0; } }"
           " .up { animation: up 1.8s ease-in-out infinite; } @keyframes up { from { transform: translateY(34px); opacity: 0; } 50% { opacity: 1; } to { transform: translateY(-34px); opacity: 0; } }")
    return picture(w, h, f"{title}: " + ", ".join(f"{name} ({' '.join(about)})" for name, about, *_ in floors), body, defs, css)


def city(title, small, note, rows, flag="release", farsi=False):
    """One 3D tower for every item (lesson, module, endpoint, test suite), one street per group. Light walks through them in order.

    rows, first one in front: (name, colour, colour, [flag text or None for every tower]). Up to 10 rows of 12.
    """
    streets, longest = len(rows), max(len(flags) for *_, flags in rows)
    w, cell, oy = 1280, 47, 258
    h = round(oy + (streets + longest) * cell * SIN + 36)
    left = streets * cell * COS
    ox = max(100, (w - 230 - left - longest * cell * COS) / 2) + left  # 230: room for the street names
    defs, body = frame(w, h, CYAN, ORANGE)
    draw, edge = (rtl, "start") if farsi else (text, "end")
    body += draw(1220, 80, title, 46, WHITE, 900, edge) + draw(1220, 118, small, 20, SOFT, 400, edge)
    ground = [iso(ox, oy, a, b) for a, b in ((-8, -8), (longest * cell + 8, -8), (longest * cell + 8, streets * cell + 8), (-8, streets * cell + 8))]
    body += face(ground, "#0f172a", 'stroke="#334155" stroke-width="1.5"')
    towers, poles, n, total = [], "", 0, sum(len(flags) for *_, flags in rows)
    for i, (name, c1, c2, flags) in enumerate(rows):
        street = streets - 1 - i
        for j, label in enumerate(flags):
            n += 1
            column, tall = longest - 1 - j, 16 + n * 122 / total
            x, y = column * cell + 5, street * cell + 5
            roof = [iso(ox, oy, a, b, tall) for a, b in ((x, y), (x + 35, y), (x + 35, y + 35), (x, y + 35))]
            delay = n * 2.5 / total
            towers.append((column + street, f'<g class="land tower" data-row="{i}" style="animation-delay:{delay:.2f}s">{prism(ox, oy, x, y, 35, 35, tall, mix(c1, c2, j / max(1, len(flags) - 1)), lit=True)}'
                           + face(roof, "#ffffff", f'class="wave" style="animation-delay:{n * 8 / total:.2f}s" opacity="0"') + "</g>"))
            if label:
                fx, fy = iso(ox, oy, x + 17, y + 17, tall)
                wide = 20 + len(label) * 9
                poles += (f'<g class="show pole" style="animation-delay:{delay + .5:.2f}s"><line x1="{fx:.0f}" y1="{fy:.0f}" x2="{fx:.0f}" y2="{fy - 30:.0f}" stroke="{WHITE}" stroke-width="2"/>'
                          f'<rect x="{fx - wide / 2:.0f}" y="{fy - 54:.0f}" width="{wide}" height="25" rx="12.5" fill="{INK}" stroke="{AMBER}" stroke-width="2"/>'
                          + text(fx, fy - 36, label, 15, "#fde68a", 700, "middle", "mono") + "</g>")
        lx, ly = iso(ox, oy, longest * cell + 26, street * cell + 24)
        body += draw(lx, ly + 8, name, 17, mix(c1, "#ffffff", .35), 700, "end" if farsi else "start")
    body += "".join(tower for _, tower in sorted(towers, key=lambda t: t[0])) + poles
    body += pill(150, h - 58, flag, AMBER, 150, farsi=farsi) + draw(1220, h - 52, note, 18, SOFT, 400, edge)
    css = ".wave { animation: wave 10s linear infinite; } @keyframes wave { 0%, 6% { opacity: 0; } 2% { opacity: .95; } 100% { opacity: 0; } }"
    return picture(w, h, f"{title}: " + ", ".join(f"{name} ({len(flags)})" for name, *_, flags in rows), body, defs, css)


if __name__ == "__main__":  # self-check: every picture is valid XML, moves, and stops for "reduce motion"
    import sys
    import xml.dom.minidom
    demo = {}
    for farsi in (False, True):
        items = [("🧪", "Test", "one two"), ("🚀", "Ship", "three"), ("🔎", "Look", "four"), ("📦", "Pack", "five")]
        demo |= {f"{name}-{'fa' if farsi else 'en'}": svg for name, svg in {
            "section": section("01", "نقشه" if farsi else "THE PRODUCT", "ROADMAP", CYAN, PURPLE, farsi),
            "badges": badges([("RELEASE", "V1.2.0", CYAN), ("TESTS", "PASSING", GREEN), ("LICENCE", "MIT", PURPLE)]),
            "stats": stats([("12", "tests", "all green", CYAN, BLUE), ("3", "apps", "web & cli", PINK, AMBER)], farsi),
            "card": card("ONE FLOW", "How it works", ["First line of text,", "second line."], [("12 ms", "per call"), ("0", "secrets")], ["Go", "Redis"], CYAN, PINK, items, farsi),
            "shelf": shelf("Folders", "What is where", items, AMBER, GREEN, farsi, True),
            "stairs": stairs("Releases", "Every one works", [(f"0.{i}", f"Version {i}", "June") for i in range(1, 6)], farsi=farsi),
            "layers": layers("Architecture", "Three floors", [("People", ["browser", "phone"], ["Vue"], CYAN, ["🌐", "📱"]), ("API", ["rules", "auth"], ["Go"], PURPLE, ["🛡️"]), ("Data", ["tables", "files"], ["SQL"], GREEN, ["🗄️"])], farsi=farsi),
            "city": city("City", "One tower, one test", "light = order", [("Core", CYAN, BLUE, [None, None, "v1"]), ("Web", PINK, RED, [None] * 5)], farsi=farsi)}.items()}
    for name, svg in demo.items():
        xml.dom.minidom.parseString(svg.encode())
        assert "@keyframes" in svg and "prefers-reduced-motion" in svg and "http" not in svg.replace("http://www.w3.org/2000/svg", ""), name
    if len(sys.argv) > 1:
        save(sys.argv[1], demo)
    print(f"ok: {len(demo)} pictures")
