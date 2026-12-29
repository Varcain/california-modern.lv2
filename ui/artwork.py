# Generate the native and MOD panel layers from one 1760 by 510 design.
import io, subprocess, base64
from pathlib import Path
from math import sin, cos, pi
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
import numpy as np
from PIL import Image
from functools import lru_cache

W, H = 1760, 510


def add(s):
    out.append(s)


def group(x=0, y=0, rot=0, attr=""):
    add(f'<g transform="translate({x} {y}) rotate({rot})" {attr}>')


def end():
    add("</g>")


def ink(c):
    return "url(#" + c + ")" if c[0] == "_" else c


def shape(o, f, stroke="none", s=0, attr=""):
    add(f'<{o} fill="{ink(f)}" stroke="{ink(stroke)}" stroke-width="{s}" {attr}/>')


def box(x, y, w, h, r, c, st="none", s=0, attr=""):
    shape(f'rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"', c, st, s, attr)


def dot(x, y, r, c, st="none", s=0, attr=""):
    shape(f'circle cx="{x}" cy="{y}" r="{r}"', c, st, s, attr)


def path(d, c, st="none", s=0, attr=""):
    shape(f'path d="{d}"', c, st, s, attr)


def line(a, b, c, d, st, s=1):
    path(f"M{a},{b} L{c},{d}", "none", st, s)


def grad(n, colors, v=0):
    if v == "r":
        a = "radialGradient"
        t = ""
    else:
        a = "linearGradient"
        u = ["100%", "0%", "100%"][v]
        w = ["0%", "100%", "100%"][v]
        t = f'x2="{u}" y2="{w}"'
    add(f'<{a} id="_{n}" {t}>')
    for i, c in enumerate(colors.split()):
        part = c.split("/")
        p, k = part[0].split(":") if ":" in part[0] else (i / (len(colors.split()) - 1), part[0])
        op = part[1] if len(part) > 1 else "1"
        add(f'<stop offset="{p}" stop-color="#{k}" stop-opacity="{op}"/>')
    add(f"</{a}>")


def use(n, a=""):
    add(f'<use xlink:href="#{n}" {a}/>')


@lru_cache(None)
def font(fn):
    f = TTFont("/usr/share/fonts/gsfonts/" + fn + ".otf")
    return f.getGlyphSet(), f.getBestCmap(), f["hmtx"].metrics, f["OS/2"].sCapHeight


def text(
    x,
    y,
    t,
    h,
    fn="NimbusSans-Bold",
    fill="#f1eddf",
    space=0.8,
    scale=1,
    maxw=999,
    stroke="none",
    s=0,
):
    g, m, met, cap = font(fn)
    ids = [m[ord(c)] for c in t]
    sy = h / cap
    natural = sum(met[k][0] for k in ids)
    sp = space * (len(t) - 1)
    sx = min(sy * scale, (maxw - sp) / natural)
    pos = x - (natural * sx + sp) / 2
    pen = SVGPathPen(g, ntos=lambda v: str(round(v, 2)))
    for k in ids:
        g[k].draw(TransformPen(pen, (sx, 0, 0, -sy, pos, y + h / 2)))
        pos += met[k][0] * sx + space
    path(pen.getCommands(), fill, stroke, s)


def texture(name, arr, sz):
    data = io.BytesIO()
    Image.fromarray(arr.astype("uint8")).save(data, format="PNG")
    b64 = base64.b64encode(data.getvalue()).decode()
    w, h = sz
    add(
        f'<pattern id="_{name}" patternUnits="userSpaceOnUse" width="{w}" height="{h}"><image width="{w}" height="{h}" preserveAspectRatio="none" xlink:href="data:image/png;base64,{b64}"/></pattern>'
    )


def materials():
    rng = np.random.default_rng(591)

    def grain(n, sh):
        a = rng.standard_normal(sh)
        for k in range(n):
            a = (
                np.roll(a, 1, 1) + np.roll(a, -1, 1) + np.roll(a, 1, 0) + np.roll(a, -1, 0) + a * 2
            ) / 6
        return a / (a.std() + 1.0e-6)

    sh = (512, 512)
    v = grain(5, sh) + 0.78 * grain(1, sh) + 0.4 * grain(16, sh)
    light = np.roll(v, -1, 0) - np.roll(v, 1, 0) + 0.5 * (np.roll(v, -1, 1) - np.roll(v, 1, 1))
    a = 16 + np.clip(light * 5, -9, 15) + 12 * np.maximum(0, light - 1.6) + grain(0, sh) * 1.8
    texture("vinyl", np.clip(a, 0, 110), (256, 256))
    a = 19 + 4.4 * grain(0, sh) + 2.4 * grain(1, sh)
    texture("coat", np.clip(np.stack([a, a + 0.8, a + 1.6], 2), 0, 100), (256, 256))
    v = grain(0, sh)
    a = 130 + 8 * v + 14 * grain(0, (512, 1)) + 8 * sum(np.roll(v, i, 1) for i in range(17)) / 4
    texture("grain", np.clip(a, 0, 255), (256, 256))


def panel_materials():
    add("<defs>")
    materials()
    grad("steel", "0a0b0c 212225 303134 1d1e20 232426 17181a 2a2b2d 212224 0c0d0e")
    grad("reflection", "010103/.64 .1:000000/.08 .52:ffffff/.022 .94:010103/.15 000001/.62", 1)
    grad("chrome", "2c2d30 6f7378 ffffff c0c3c4 505256 222427 878b8f fffcfa 676a6d 161819")
    grad("ledrim", "272728 bbbbbb 707377 333438 171819 040405", 1)
    grad("light", "ffffff/.035 ffffff/0 000000/.12", 1)
    grad("shade", "000000/.20 .045:000000/.03 .48:000000/0 .95:000000/.02 000000/.19")
    grad("shadow", "000000/.97 .65:000000/.86 .8:000000/.56 000000/0", "r")
    grad("rim", "b3b5b8 4c5054 27292c 797b7c 242528 090a0d", 2)
    grad("gun", "0e0e0f 24262a 606366 313336 18191c 0a0b0c 222326 474849 323437 0a0a0b")
    grad("indicator", "fffdf3 d1cdc0 d9d5cb", 1)
    grad("blackrim", "6c6d6c 3c3e3d 191a19 252625 080809 030303", 2)
    grad("red", "fffacf ff9c71 ff3920 e31b08 a40b03 510603", "r")
    grad("glow", "ff481c/.66 ed2a0a/.24 ff1e0e/0", "r")
    grad("glass", "5c6061 383839 161615 090a0a", 1)
    # The tip catches the same overhead light in every switch position.
    add('<radialGradient id="_tip" cx=".32" cy=".19" r=".86">')
    for offset, color in [
        (0, "9a9da0"),
        (0.25, "535559"),
        (0.45, "343637"),
        (0.58, "101112"),
        (0.73, "23262b"),
        (0.89, "575a5e"),
        (1, "151619"),
    ]:
        add(f'<stop offset="{offset}" stop-color="#{color}"/>')
    add("</radialGradient>")
    grad("tread", "020304 101113 0b0c0d 040505 020305 080a0b 040507 0c0e0e")
    grad("facet", "16171a 484b50 616469 242528 131315 343538 222325 131415 323436")
    grad("ridge", "808287 4e4f54 313337 1a1b1c 0a0b0c", 1)
    grad("glint", "979b9e/.17 96999e/.64 515255/.22 68696b/.45 85898c/.41")
    grad("blade", "010202 232428 70767d 444649 08090b 09090c 3c4047 292a2b 101114")
    grad("slot", "040404 141414 515253 1f2021", 1)
    grad("label", "222425 101113 121315 060708", 1)
    add('<clipPath id="face"><rect x="42" y="28" width="1676" height="454" rx="8"/></clipPath>')
    add('<clipPath id="plate"><rect x="42" y="28" width="1676" height="216"/></clipPath>')
    add('<g id="lug">')
    # The pressed diamond flares into a round boss at the centre.
    bevel = "M-42,0 Q-26,-5 -8,-7 Q0,-14 8,-7 Q26,-5 42,0"
    blade = bevel + " Q26,5 8,7 Q0,14 -8,7 Q-26,5 -42,0Z"
    path(blade, "#000000", attr='transform="translate(0 2.2) scale(1.04 1.18)" opacity=".65"')
    path(blade, "_tread", "#101113", 0.85)
    path("M-40,0 Q-22,-3 -8,-4 Q0,-10 8,-4 Q23,-3 40,0 L7,5 Q0,10 -7,5Z", "_facet")
    path("M-40,0 L-7,-2 Q0,-6 7,-2 L40,0 L7,3 Q0,7 -7,3Z", "_ridge")
    path("M-37,-1 Q-22,-4 -8,-5 Q-3,-9 2,-8 Q-4,-7 -7,-4Z", "#92959b")
    path("M-6,4 Q0,9 7,4 L36,1 Q20,5 8,6 Q0,13 -6,4Z", "_glint")
    end()
    add('<g id="highlight">')
    path(bevel + " L8,-2 Q0,-1 -8,-2Z", "_glint")
    end()
    add("</defs>")


def screw(x, y, r, angle):
    group(x, y)
    dot(0, 1.7, r + 1.5, "#030304", "#737474", 0.6)
    dot(0, 0, r, "_blackrim", "#131313", 1)
    dot(0, 0, 0.79 * r, "_glass")
    dot(-2.2, -4, 1.64, "#acacad")
    group(rot=angle)
    for k in range(2):
        box(-0.56 * r, -0.14 * r, 1.12 * r, 0.28 * r, 1, "#020202")
        line(-0.5 * r, 0.14 * r, 0.5 * r, 0.14 * r, "#797977", 0.6)
        add('<g transform="rotate(90)">')
    end()
    end()
    end()
    end()


def step(x, width):
    u = np.clip(0.5 + x / (2 * width), 0, 1)
    return u * u * (3 - 2 * u)


def strip(x, lo, hi, soft):
    return step(x - lo, soft) * step(hi - x, soft)


def metal(i):
    # Polished domed face, with studio panels reflected in a convex surface.
    n = 460
    px = np.arange(n) * 2 / n - 1 + 1 / n
    x, y = np.meshgrid(px, px)
    r = np.hypot(x, y)
    side = (i - 4) / 4
    m = np.minimum(r, 0.9999)
    theta = 0.47 * m + 0.23 * m**4 + 0.43 * m**12 + 0.4 * m**55
    h = np.sin(2 * theta) / np.maximum(0.001, r)
    u = x * h
    v = y * h
    z = np.cos(2 * theta)
    ang = np.arctan2(u, z)
    pitch = np.arcsin(np.clip(v, -1, 1))
    a = ang + 0.20 * side
    b = pitch - 0.025 * side - 0.06 * u
    # A broad overhead light and lower fill blend across the domed face.
    light = np.exp(-((u + 0.32 + side * 0.13) ** 2 / 0.52 + (v + 0.52) ** 2 / 0.12)) * step(z, 0.42)
    edge = step(-z - 0.05, 0.34)
    fill = np.exp(-((u - 0.17) ** 2 / 0.64 + (v - 0.55) ** 2 / 0.12)) * step(z, 0.39)
    value = 155 + 31 * np.tanh(-3 * b) + 52 * light + 45 * fill
    value += 11 * np.cos(2.6 * a - 0.24) + 9 * np.sin(a * 4.4 + 0.34)
    # Keep strong reflections near the rim and a continuous gradient through the centre.
    value += 29 * strip(b, -0.8, -0.21, 0.12) * strip(a, -0.5, 0.50, 0.17)
    value += 35 * strip(b, 0.49, 0.75, 0.14) * strip(a, -0.5, 0.59, 0.17)
    value += 30 * strip(b, 0.64, 0.96, 0.084) * strip(a, -0.14, 0.85, 0.12)
    value -= 38 * np.exp(-((a + 0.85) ** 2 / 0.057 + b**2 / 0.42))
    value += 89 * strip(a, -1.49, -1.04, 0.09) * strip(b, -0.54, 0.44, 0.09)
    value += 47 * strip(a, -0.63, -0.52, 0.097) * strip(b, -0.56, 0.24, 0.20)
    value -= 43 * np.exp(-((a - 0.89) ** 2 / 0.052 + b**2 / 0.56))
    value += 62 * strip(a, 1.02, 1.21, 0.055) * strip(b, -0.45, 0.50, 0.11)
    value += 30 * strip(a, 0.3, 0.49, 0.08) * strip(b, -0.68, 0.18, 0.13)
    value = (
        value * (1 - edge) + (117 - 35 * y + 35 * np.sin(7 * a + 0.25) + 14 * np.cos(9 * a)) * edge
    )
    value += 42 * np.exp(-(((m - 0.944) / 0.027) ** 2)) + 62 * np.exp(-(((m - 0.994) / 0.006) ** 2))
    value -= 41 * np.exp(-(((m - 0.981) / 0.014) ** 2))
    value += np.random.default_rng(i).standard_normal(r.shape) * 2
    # Compress the reflections into a black nickel finish.
    value = 5 + .12*value + .13*np.maximum(value-118, 0) + .16*np.maximum(value-223, 0)
    value += 31*np.exp(-((m-.945)/.022)**2) + 52*np.exp(-((m-.994)/.007)**2)
    value += np.random.default_rng(i).standard_normal(r.shape)*1.25
    rgb = np.stack([value*.94, value*.968, value*1.04], 2)
    texture("c" + str(i), np.clip(rgb, 0, 255), (100, 100))


def hardware_materials():
    add("<defs>")
    for i in range(8):
        metal(i)
    grad("leather", "86878a .14:505154 .28:1c1d21 .39:222226 .49:47474b .58:17181b 040506", 2)
    grad(
        "sheen",
        "09090a/.68 .013:ffffff/.07 .044:000000/.06 .061:000000/.64 .1:000000/.1 .9:000000/.15 .94:000000/.67 .973:ffffff/.04 000000/.85",
        1,
    )
    grad(
        "side",
        "080809/.85 .004:ffffff/.08 .012:ffffff/.0 .022:000000/.4 .028:000000/.72 .035:000000/0 .965:000000/0 .972:000000/.72 .978:000000/.45 .988:ffffff/0 .996:ffffff/.07 000000/.83",
    )
    grad("knurl", "08090a 2a2d30 404448 282c2f 6c7174 414346 272a2e 3d4044 101113", 0)
    grad("pinhole", "020203 09090b 0e1010 1f2020", 1)
    add(
        '<clipPath id="cylinder"><path d="M-50,0 A50,50 0 0,1 50,0 L50,11 A50,50 0 0,1 -50,11 Z"/></clipPath>'
    )
    add('<g id="grip">')
    group(attr='clip-path="url(#cylinder)"')
    box(-51, -52, 102, 102, 0, "_knurl")
    # Project the diamond knurling around the knob rim.
    for j in range(7):
        for k in range(-19, 20):
            angle = (k + (j % 2) * 0.5) * pi / 38
            x = 50 * sin(angle)
            y = 2.9 * j - 50 * cos(angle)
            group(x, y)
            add(f'<g transform="matrix({cos(angle)} {sin(angle)} 0 1 0 0)">')
            path("M-2,0 L0,-2.9 2,0 0,2.9Z", "#17191c")
            path("M-2,0 L0,-2.8 2,0 0,0.6Z", "#8d9095")
            path("M0,0.7 L2,0 0,2.9Z", "#35373b")
            end()
            end()
    box(-51, -52, 102, 102, 0, "_knurl", attr='opacity=".40"')
    end()
    end()
    add("</defs>")


def chassis():
    box(6, 5, W - 12, H - 10, 38, "_vinyl")
    box(6, 5, W - 12, H - 10, 38, "_sheen", "#09090a", 1)
    box(6, 5, W - 12, H - 10, 38, "_side")
    # Both panels sit flush against the same opening in the vinyl.
    group(attr='clip-path="url(#face)"')
    box(42, 244, 1676, 238, 0, "_coat")
    box(42, 244, 1676, 238, 0, "_light")
    group(attr='clip-path="url(#plate)"')
    box(42, 28, 1676, 216, 0, "_steel")
    box(42, 28, 1676, 216, 0, "_reflection")
    # Parallel treads in each row, offset half a pitch in the opposing rows.
    pitch = 100
    for row in range(-3, 4):
        y = 135 + row * pitch // 2
        direction = 1 if row % 2 else -1
        start = (W // 2 + row * pitch // 2) % pitch
        for x in range(start, W, pitch):
            group(x, y, direction * 45)
            use("lug")
            # Reflections move across opposing bevels as the viewing angle changes.
            side = direction * (2 * x / W - 1)
            use("highlight", a=f'opacity="{0.5 - 0.46 * side}"')
            use("highlight", a=f'transform="scale(1 -1)" opacity="{0.62 + 0.36 * side}"')
            end()
    box(42, 28, 1676, 216, 0, "_grain", attr='opacity=".043"')
    end()
    # Match the centre seam around the opening. Inset each stroke by half
    # its width so the shadow and faceplate edge share the same corner centres.
    gap, edge = "#030304", "#444447"
    box(44, 30, 1672, 450, 6, "none", gap, 4)
    box(46.5, 32.5, 1667, 445, 3.5, "none", edge, 1)
    box(42, 242, 1676, 4, 0, gap)
    box(46, 246, 1668, 1, 0, edge)
    box(42, 28, 1676, 454, 0, "_shade")
    end()
    for left, angles in [(True, (78, 22)), (False, (9, 71))]:
        for top, angle in zip([True, False], angles):
            add(
                f'<g transform="translate({0 if left else W} {0 if top else H}) scale({1 if left else -1} {1 if top else -1})">'
            )
            # Wrap the corner guard around the cabinet edge.
            d = "M4,81 Q1,79 1,62 C0,17 14,1 58,1 Q73,0 85,6 L85,9 C62,10 48,12 42,25 Q38,39 31,41 C15,42 9,40 8,64 L8,81 Z"
            path(d, "#060607", attr='transform="translate(2 2)"')
            path(d, "_leather", "#090909", 1.4)
            path(d, "_vinyl", attr='opacity=".33"')
            path(
                "M7,80 C5,45 9,37 24,38 C37,40 39,31 41,24 Q47,8 84,8 Q59,11 49,19 C43,23 46,36 36,42 C29,47 14,38 11,54 Z",
                "#18181a",
            )
            path("M6,67 Q6,32 25,38 C47,43 30,11 73,8", "none", "#818288", 1.6, 'opacity=".51"')
            path("M2,62 C1,19 14,2 62,2", "none", "#88888b", 1.2, 'opacity=".54"')
            path("M12,31 Q17,11 40,7 Q19,14 12,31Z", "#99999a", attr='opacity=".35"')
            end()
            screw(26 if left else W - 26, 26 if top else H - 26, 8.8, angle)


def led(x, y, on):
    if on:
        dot(x, y, 24, "_glow")
    dot(x, y, 8, "_ledrim", "#020202", 1.6)
    dot(x, y, 6, "_red" if on else "_glass", "#090a0a", 0.6)
    dot(x - 1.6, y - 2, 1.65, "#fff", attr=f'opacity="{0.86 if on else 0.22}"')


def toggle(x, y, direction):
    group(x, y)
    dot(2, 9, 36, "_shadow")
    dot(0, 0, 26, "_gun", "#030404", 2)
    dot(0, 0, 24, "_rim", "#000", 1)
    dot(0, 0, 22, "_gun")
    for j in range(6):
        group(rot=60 * j)
        path(
            "M-12,-19.8 L12,-19.8 L9,-16 L-9,-16Z",
            ("#909091", "#57565a", "#32323a", "#19191c", "#444449", "#717173")[j],
            "#0c0c0c",
            0.6,
        )
        end()
    dot(0, 0, 17.4, "_gun", "#0a0a0a", 1)
    dot(0, 0, 14, "_slot", "#c3c4c6", 1.35)
    dot(0, 0, 10, "_rim", "#090a0b", 1.25)
    dx, dy = (-4, 32 * direction)
    length = np.hypot(dx, dy)
    angle = np.degrees(np.arctan2(-dx, dy))
    dot(dx + 4, dy + 6, 21, "_shadow")
    group(rot=angle)
    path(f"M-5.8,0 Q0,-7 5.8,0 L9.4,{length} H-9.4 Z", "_blade", "#08090a", 1.15)
    end()
    group(dx, dy)
    dot(0, 0, 9.7, "_tip", "#18191a", 0.45)
    path("M-8,3 Q-9,-3 -5,-7 Q-7,-3 -8,3Z", "#66676a")
    path("M-5,-5 Q-2,-10 4,-6 Q-2,-7 -5,-5Z", "#78797c")
    path("M-3,8 Q4,8 8,3 Q4,10 -3,8Z", "#656666")
    end()
    end()


def knob(x, y, i):
    group(x, y - 10)
    for xx, yy, r in ((3, 24, 76), (0, 17, 68), (0, 6, 66)):
        dot(xx, yy, r, "_shadow")
    dot(0, 0, 53, "#0b0b0e", "#060607", 1.5)
    use("grip")
    group(0, 11)
    dot(0, 0, 50.2, "_rim", "#121212", 0.85)
    dot(50, 50, 49.7, "_c" + str(i), attr='transform="translate(-50,-50)"')
    end()
    end()


def badge():
    group(880, 134)
    for i in range(13, 0, -1):
        box(-238-i, -63-i, 476+2*i, 140+2*i, 9, "#000", attr='opacity=".10"')
    box(-238, -66, 476, 140, 9, "#050608", "#0b0b0b", 2)
    box(-238, -70, 476, 140, 7, "_chrome", "#0a0a0a", 2)
    box(-235, -67, 470, 134, 6, "_label", "#000", 1.4)
    box(-233, -65, 466, 130, 4, "_coat", attr='opacity=".52"')
    box(-229, -61, 458, 122, 3, "none", "#c7c7c2", 1.65)
    text(0, -11, "CALIFORNIA", 44, "URWBookman-Demi", "#000", 1.1, .96,
         maxw=412, stroke="#000", s=3)
    text(0, -15, "CALIFORNIA", 44, "URWBookman-Demi", "#f6f2e7", 1.1, .96, maxw=412)
    text(1, 33, "MODERN", 17, fill="#e4ddd0", space=7.1)
    for k in (-1, 1):
        line(k*95, 33, k*198, 33, "#9f9e99", 1.4)
    end()


def marker(x, y, value):
    group(x, y, 270*value-135)
    add('<g transform="scale(1.12)">')
    dot(0, -43, 7.3, "_rim", "#040506", 1.2)
    dot(0, -43, 6, "_pinhole", "#1d1d1c", .65)
    dot(0, -43, 4.35, "_indicator", "#d6c6a8", .65)
    dot(-1, -44, 1.8, "#ffffff")
    end()
    end()


def power(x, y, on):
    group(x, y)
    group(-13, -3)
    add('<g transform="scale(1.03)">')
    toggle(0, 0, 1 if on else -1)
    end()
    end()
    led(32, -3, on)
    end()


def panel():
    chassis()
    badge()
    text(160, 289, "POWER", 14.4, space=1.6)
    line(106, 307, 214, 307, "#a19f96", .9)
    line(251, 285, 251, 435, "#989892", 1)
    for i, name in enumerate("INPUT GAIN BASS MID TREBLE PRESENCE MASTER OUTPUT".split()):
        x = 341 + i * 176
        group(x, 358)
        add('<g transform="scale(1.12)">')
        knob(0, -1, i)
        end()
        end()
        text(x, 439, name, 15.7, space=1.25, maxw=149)


def render(name, width=W, height=H, scale=1):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
           f'viewBox="0 0 {width} {height}">' + "".join(out) + "</svg>")
    subprocess.run(["rsvg-convert", "-w", str(round(width*scale)),
                    "-o", dest / (name + ".png")], input=svg.encode(), check=True)


dest = Path(__file__).parent / "art"
dest.mkdir(exist_ok=True)
out = []
panel_materials()
hardware_materials()
defs = len(out)
panel()
render("panel", scale=1.5)
render("mod-panel", scale=.5)
power(160, 357, True)
for i, v in enumerate([1, .770, .752, .298, .769, 1, .50, .70]):
    marker(341 + i * 176, 358, v)
render("mod-screenshot", scale=.5)
render("thumbnail", scale=.2)

# Native editors rotate only the pointer. MOD uses a horizontal filmstrip.
del out[defs:]
marker(64, 64, .5)
render("pointer", 128, 128, 2)
del out[defs:]
for i in range(101):
    marker(64 + i*128, 64, i/100)
render("dial", 128*101, 128, .5)
del out[defs:]
for i in range(2):
    power(70+i*140, 60, i)
render("power", 280, 120, 2)
render("mod-power", 280, 120, .5)
