#!/usr/bin/env python3
"""Scene parts for Core figures: solid objects, walls, tunnels, and thick flows.

A scene shows the thing itself (a wall traffic hits, a pipe it travels in), not a
box naming it. Strong colour goes to the part the figure is about; the rest stays
quiet. Compose with svg_figure.py on a 470-wide canvas; rules are in
references/visual-language.md. Stdlib only; no network.
"""
from __future__ import annotations

from svg_figure import INK, _head, icon, router, switch, text

# solid carries the emphasis, mid the detail, tint the ground, ink the words.
GREEN = dict(solid="#26785A", mid="#6FA98A", tint="#E7F4EC", ink="#2F4F3C")
NAVY = dict(solid="#1F3A5F", mid="#8FA8BE", tint="#EEF3F8", ink="#1F3A5F")
PURPLE = dict(solid="#6A4FB0", mid="#9B8AB8", tint="#EFE9FA", ink="#3E3357")
ORANGE = dict(solid="#C2541B", mid="#DBAC7E", tint="#FBEFE3", ink="#5C4023")
GREY = dict(solid="#5B6B7A", mid="#C9D3DD", tint="#FFFFFF", ink="#1F2933")
AMBER = "#F4C542"  # the one highlight: bait, or the spot to look at first
WHITE = "#FFFFFF"


def rect(x: float, y: float, w: float, h: float, fill: str, rx: float = 0, stroke: str = "none",
         sw: float = 1.5, dash: bool = False) -> str:
    d = ' stroke-dasharray="6 5"' if dash else ""
    return (f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{rx:g}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw:g}"{d}/>')


def disc(cx: float, cy: float, r: float, fill: str, stroke: str = "none", sw: float = 1.5) -> str:
    return f'<circle cx="{cx:g}" cy="{cy:g}" r="{r:g}" fill="{fill}" stroke="{stroke}" stroke-width="{sw:g}"/>'


def shape(d: str, fill: str, stroke: str = "none", sw: float = 1.5) -> str:
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw:g}" stroke-linejoin="round"/>'


# --- words ---------------------------------------------------------------
def title(s: str) -> str:
    """The figure's one takeaway, stated as a claim, at the top left."""
    return text(0, 15, s, 14.5, NAVY["ink"], "start", "bold")


def name(cx: float, y: float, s: str, *under: str, c: dict = GREY, size: float = 12.5, anchor: str = "middle") -> str:
    """An object's course term in bold, then short plain lines under it."""
    return text(cx, y, s, size, c["ink"], anchor, "bold") + "".join(
        text(cx, y + 14.5 + i * 13.5, row, 11, INK, anchor) for i, row in enumerate(under))


def pill(cx: float, cy: float, s: str, c: dict = PURPLE, size: float = 11, w: float | None = None) -> str:
    """A solid label: a verdict (ALLOW, DENY) or a control type."""
    w = w or len(s) * size * 0.62 + 16
    return rect(cx - w / 2, cy - size * 0.85, w, size * 1.7, c["solid"], size * 0.85) + text(
        cx, cy + size * 0.36, s, size, WHITE, "middle", "bold")


def bubble(x: float, y: float, w: float, h: float, tip: tuple[float, float], rows: list[str], c: dict = ORANGE) -> str:
    """What a party claims, in a speech bubble whose tail reaches `tip`."""
    tx = min(max(tip[0], x + 16), x + w - 16)
    base = y + h if tip[1] > y else y
    out = shape(f"M{tx - 8:g},{base:g} L{tip[0]:g},{tip[1]:g} L{tx + 8:g},{base:g} z", WHITE, c["solid"], 1.8)
    out += rect(x, y, w, h, WHITE, 9, c["solid"], 1.8)
    out += rect(tx - 7, base - 2, 14, 4, WHITE)
    first = y + h / 2 - (len(rows) - 1) * 7 + 4
    return out + "".join(text(x + w / 2, first + i * 14, r, 11.5, c["ink"], "middle", "bold") for i, r in enumerate(rows))


# --- objects (centred on cx, cy) -----------------------------------------
def tile(cx: float, cy: float, icon_name: str, c: dict = NAVY, size: float = 44) -> str:
    """A solid rounded square holding a white icon."""
    k = min(32, size * 0.62)
    return rect(cx - size / 2, cy - size / 2, size, size, c["solid"], size * 0.24) + icon(
        icon_name, cx - k / 2, cy - k / 2, k, WHITE)


def server(cx: float, cy: float, c: dict = GREEN, w: float = 34, h: float = 46) -> str:
    x, y, u, k = cx - w / 2, cy - h / 2, h / 3, w / 34
    out = rect(x, y, w, h, c["solid"], 5 * k)
    for i in range(3):
        out += rect(x + 4 * k, y + (i + 0.23) * u, w - 8 * k, u * 0.54, WHITE, 2 * k)
        if w >= 24:  # too small to see below that
            out += disc(x + 9 * k, y + (i + 0.5) * u, 1.9 * k, c["solid"])
            out += rect(x + 15 * k, y + (i + 0.5) * u - 1, w - 23 * k, 2, c["mid"], 1)
    return out


def laptop(cx: float, cy: float, c: dict = NAVY, w: float = 54) -> str:
    h = w * 0.6
    x, y = cx - w * 0.39, cy - h * 0.62
    return (rect(x, y, w * 0.78, h, c["solid"], 4) + rect(x + 4, y + 4, w * 0.78 - 8, h - 8, c["tint"], 1.5)
            + shape(f"M{cx - w / 2:g},{y + h + 1:g} H{cx + w / 2:g} L{cx + w / 2 - 4:g},{y + h + 6:g} "
                    f"H{cx - w / 2 + 4:g} z", c["solid"]))


def cloud(cx: float, cy: float, c: dict = GREY, w: float = 78) -> str:
    k = w / 78
    p = lambda dx, dy: f"{cx + dx * k:.1f},{cy + dy * k:.1f}"
    r = lambda v: f"{v * k:.1f}"
    return shape(f"M{p(-24, 18)} A{r(13)},{r(13)} 0 0 1 {p(-26, -7)} A{r(17)},{r(17)} 0 0 1 {p(5, -17)} "
                 f"A{r(14)},{r(14)} 0 0 1 {p(26, -5)} A{r(12)},{r(12)} 0 0 1 {p(26, 18)} z", c["solid"])


def person(cx: float, cy: float, c: dict = NAVY, s: float = 1.0) -> str:
    return disc(cx, cy - 11 * s, 8.5 * s, c["solid"]) + shape(
        f"M{cx - 16 * s:.1f},{cy + 18 * s:.1f} v{-4 * s:.1f} a{16 * s:.1f},{14 * s:.1f} 0 0 1 {32 * s:.1f},0 "
        f"v{4 * s:.1f} z", c["solid"])


def attacker(cx: float, cy: float, c: dict = ORANGE, s: float = 1.0) -> str:
    """A hooded figure: the same face for the attacker in every figure of the course."""
    q = lambda dx, dy: f"{cx + dx * s:.1f},{cy + dy * s:.1f}"
    hood = shape(f"M{q(-22, 24)} C{q(-23, 8)} {q(-17, 2)} {q(-14, -3)} C{q(-16, -18)} {q(-8, -26)} {q(0, -28)} "
                 f"C{q(8, -26)} {q(16, -18)} {q(14, -3)} C{q(17, 2)} {q(23, 8)} {q(22, 24)} z", c["solid"])
    face = shape(f"M{q(-9, -7)} C{q(-9, -17)} {q(9, -17)} {q(9, -7)} C{q(9, 1)} {q(4, 6)} {q(0, 6)} "
                 f"C{q(-4, 6)} {q(-9, 1)} {q(-9, -7)} z", INK)
    return hood + face + disc(cx - 3.8 * s, cy - 7 * s, 1.7 * s, WHITE) + disc(cx + 3.8 * s, cy - 7 * s, 1.7 * s, WHITE)


def packet(cx: float, cy: float, c: dict = NAVY, w: float = 34) -> str:
    """A packet or message as a sealed envelope."""
    h = w * 0.64
    x, y = cx - w / 2, cy - h / 2
    return rect(x, y, w, h, c["solid"], 3) + (
        f'<path d="M{x + 2:g},{y + 3:g} L{cx:g},{y + h * 0.58:g} L{x + w - 2:g},{y + 3:g}" fill="none" '
        f'stroke="{WHITE}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')


def lock(cx: float, cy: float, fill: str = WHITE, s: float = 1.0) -> str:
    return (f'<path d="M{cx - 4.5 * s:.1f},{cy - 1 * s:.1f} v{-4 * s:.1f} a{4.5 * s:.1f},{4.5 * s:.1f} 0 0 1 {9 * s:.1f},0 '
            f'v{4 * s:.1f}" fill="none" stroke="{fill}" stroke-width="{2.2 * s:.1f}"/>'
            + rect(cx - 7.5 * s, cy - 1.5 * s, 15 * s, 11 * s, fill, 2.5 * s))


def router_disc(cx: float, cy: float, r: float = 23, c: dict = NAVY) -> str:
    return router(cx, cy, r, dict(fill=c["solid"], stroke=WHITE, ink=WHITE))


def switch_box(cx: float, cy: float, w: float = 58, h: float = 36, c: dict = NAVY) -> str:
    return switch(cx, cy, w, h, dict(fill=c["solid"], stroke=WHITE, ink=WHITE))


def hexagon(cx: float, cy: float, r: float, fill: str = AMBER, stroke: str = WHITE, sw: float = 3) -> str:
    pts = [(0, -1), (0.866, -0.5), (0.866, 0.5), (0, 1), (-0.866, 0.5), (-0.866, -0.5)]
    return shape("M" + " L".join(f"{cx + a * r:.1f},{cy + b * r:.1f}" for a, b in pts) + " z", fill, stroke, sw)


# --- structure -----------------------------------------------------------
def wall(x: float, y: float, w: float, h: float, c: dict = PURPLE, brick: float = 12,
         gates: tuple[tuple[float, float], ...] = ()) -> str:
    """A firewall drawn as a brick wall. Each gate is an opening (from, to) along the long side."""
    out, upright = rect(x, y, w, h, c["solid"], 2), h >= w
    courses = max(1, round(h / brick))
    step = h / courses
    for i in range(1, courses):
        out += rect(x, y + i * step - 0.7, w, 1.4, WHITE)
    span = max(brick * 2, w / max(1, round(w / (brick * 2.2))))
    for i in range(courses):
        k = x + (span / 2 if i % 2 else span)
        while k < x + w - 2:
            out += rect(k - 0.7, y + i * step, 1.4, step, WHITE)
            k += span
    for a, b in gates:
        out += rect(x - 1, a, w + 2, b - a, WHITE) if upright else rect(a, y - 1, b - a, h + 2, WHITE)
    return out


def tunnel(x1: float, x2: float, cy: float, c: dict = PURPLE, h: float = 24, label: str = "") -> str:
    """An encrypted tunnel or a trunk: a pipe with an open mouth at each end."""
    r = h / 2
    out = rect(x1, cy - r, x2 - x1, h, c["solid"])
    for x in (x1, x2):
        out += (f'<ellipse cx="{x:g}" cy="{cy:g}" rx="{h * 0.24:.1f}" ry="{r:g}" fill="{c["mid"]}" '
                f'stroke="{c["solid"]}" stroke-width="2"/>')
    return out + (text((x1 + x2) / 2, cy + 4, label, 11, WHITE, "middle", "bold") if label else "")


def ground(x: float, y: float, w: float, h: float, c: dict, label: str = "", dash: bool = False) -> str:
    """A zone: a flat tinted area named in its top-left corner, with no outline to compete."""
    out = rect(x, y, w, h, c["tint"], 10, c["mid"] if dash or c["tint"] == WHITE else "none", 1.6, dash)
    return out + (text(x + 12, y + 18, label, 12, c["ink"], "start", "bold") if label else "")


def flow(points: list[tuple[float, float]], c: dict = NAVY, w: float = 4, dash: bool = False, head: bool = True) -> str:
    """Traffic: a thick line in the colour of its meaning, with a matching arrowhead."""
    (ax, ay), (bx, by) = points[-2], points[-1]
    n = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5 or 1
    s = min(w * 1.55, n / 1.5)  # a short hop keeps its head in front of its tail
    end = (bx - (bx - ax) / n * s * 1.4, by - (by - ay) / n * s * 1.4) if head else (bx, by)
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in [*points[:-1], end])
    style = f' stroke-dasharray="{w * 2:g} {w * 1.7:g}"' if dash else ""
    line = (f'<path d="{d}" fill="none" stroke="{c["solid"]}" stroke-width="{w:g}" stroke-linejoin="round" '
            f'stroke-linecap="{"butt" if dash or head else "round"}"{style}/>')
    return line + (_head(bx, by, bx - ax, by - ay, c["solid"], s) if head else "")


def stop(cx: float, cy: float, r: float = 12, c: dict = ORANGE) -> str:
    """Blocked: a solid disc with a white cross."""
    k = r * 0.42
    return disc(cx, cy, r, c["solid"], WHITE, 2) + "".join(
        f'<path d="M{cx - k:.1f},{cy - s * k:.1f} L{cx + k:.1f},{cy + s * k:.1f}" stroke="{WHITE}" fill="none" '
        f'stroke-width="{r * 0.26:.1f}" stroke-linecap="round"/>' for s in (1, -1))


def ok(cx: float, cy: float, r: float = 12, c: dict = GREEN) -> str:
    """Allowed: a solid disc with a white tick."""
    return disc(cx, cy, r, c["solid"], WHITE, 2) + (
        f'<path d="M{cx - r * .45:.1f},{cy + r * .05:.1f} L{cx - r * .1:.1f},{cy + r * .4:.1f} L{cx + r * .48:.1f},{cy - r * .35:.1f}" '
        f'fill="none" stroke="{WHITE}" stroke-width="{r * 0.26:.1f}" stroke-linecap="round" stroke-linejoin="round"/>')


__all__ = [n for n in dir() if not n.startswith("_") and n not in {"annotations", "icon", "router", "switch"}]
