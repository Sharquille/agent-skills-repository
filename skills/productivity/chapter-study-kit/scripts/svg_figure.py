#!/usr/bin/env python3
"""Primitives for Core figures: palette colours, labels, boxes, circles, arrows.

Import this from a scratch script, compose one figure per idea, and write it
beside the section notes as an .svg. validate_kit.py checks the result (palette,
accessibility, no scripts or links, numbers that the notes or ledger supply).
Stdlib only; no network.
"""
from __future__ import annotations

import json
from functools import lru_cache
import re
from pathlib import Path

# Same meaning, same colour, in every figure (references/visual-language.md).
GREEN = dict(fill="#E7F4EC", stroke="#6FA98A", ink="#2F4F3C")        # population, parameter, descriptive
NAVY = dict(fill="#EEF3F8", stroke="#1F3A5F", ink="#1F3A5F")         # sample, statistic
PURPLE = dict(fill="#EFE9FA", stroke="#9B8AB8", ink="#3E3357")       # variable hub, individuals
PURPLE_LEAF = dict(fill="#F8F4FD", stroke="#B9A9D1", ink="#4A3D63")  # variable leaves
PEACH = dict(fill="#FBEFE3", stroke="#C98F5A", ink="#5C4023")        # inferential, traps, errors
WHITE = dict(fill="#FFFFFF", stroke="#C9D3DD", ink="#1F2933")
INK, MUTED, ARROW = "#1F2933", "#5B6B7A", "#1F3A5F"


def esc(value: str) -> str:
    return value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def text(x: float, y: float, s: str, size: float = 12, ink: str = INK, anchor: str = "middle",
         weight: str = "normal", italic: bool = False) -> str:
    style = ' font-style="italic"' if italic else ""
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{ink}" text-anchor="{anchor}" '
            f'font-weight="{weight}"{style}>{esc(s)}</text>')


def lines(x: float, y: float, rows: list[str], size: float = 12, ink: str = INK, anchor: str = "middle",
          weight: str = "normal", gap: float | None = None) -> str:
    gap = gap or size + 3
    return "".join(text(x, y + i * gap, row, size, ink, anchor, weight) for i, row in enumerate(rows))


def box(x: float, y: float, w: float, h: float, c: dict, rx: float = 6, dash: bool = False, sw: float = 1.4) -> str:
    d = ' stroke-dasharray="5 4"' if dash else ""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{c["fill"]}" '
            f'stroke="{c["stroke"]}" stroke-width="{sw}"{d}/>')


def circle(cx: float, cy: float, r: float, c: dict, dash: bool = False, sw: float = 1.6) -> str:
    d = ' stroke-dasharray="6 4"' if dash else ""
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{c["fill"]}" stroke="{c["stroke"]}" stroke-width="{sw}"{d}/>'


def arrow(x1: float, y1: float, x2: float, y2: float, ink: str = ARROW, dash: bool = False, sw: float = 1.5) -> str:
    d = ' stroke-dasharray="5 4"' if dash else ""
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{ink}" stroke-width="{sw}"{d} '
            f'marker-end="url(#ah)"/>')


def figure(w: float, h: float, body: str, label: str) -> str:
    """A whole SVG document; label is what a screen reader says and must describe the idea."""
    if not label.strip():
        raise ValueError("a figure needs a label that states its idea")
    defs = ('<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{ARROW}"/></marker></defs>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" '
            f'aria-label="{esc(label)}">{defs}{body}</svg>\n')


def write(path: Path, svg: str) -> Path:
    path = Path(path)
    if path.suffix != ".svg":
        raise ValueError("figures are .svg files beside the section notes")
    path.write_text(svg)
    return path



# Layout patterns (references/visual-language.md#layout-patterns).
BADGE_MAX = 6


def badge(cx: float, cy: float, n: int, r: float = 9) -> str:
    """A navy numbered disc that indexes a key; only where part labels would collide."""
    if not 1 <= n <= BADGE_MAX:
        raise ValueError(f"use one to {BADGE_MAX} badges; split a busier figure")
    return circle(cx, cy, r, dict(fill=ARROW, stroke=ARROW)) + text(cx, cy + 4, str(n), 11, "#FFFFFF", weight="bold")


def key(x: float, y: float, terms: list[str], size: float = 10.5, gap: float = 20) -> str:
    """The numbered key for badges, inside the same figure: one course term per number."""
    if not 1 <= len(terms) <= BADGE_MAX:
        raise ValueError(f"a key holds one to {BADGE_MAX} terms")
    return "".join(badge(x + 9, y + i * gap, i + 1) + text(x + 24, y + i * gap + 4, term, size, INK, "start")
                   for i, term in enumerate(terms))


def zone(x: float, y: float, w: float, h: float, c: dict, title: str) -> str:
    """A dashed containment boundary named inside its top-left corner. Draw outer zones first."""
    return box(x, y, w, h, c, rx=4, dash=True) + text(x + 10, y + 17, title, 11, c["ink"], "start", "bold")


def bracket(x: float, y1: float, y2: float, label: str, side: str = "right") -> str:
    """An owner bracket spanning one continuous run of layers, labelled outside the stack."""
    if side not in {"right", "left"} or y2 <= y1:
        raise ValueError("a bracket needs side right or left and y2 below y1")
    tip, tx, anchor = (-7, x + 10, "start") if side == "right" else (7, x - 10, "end")
    path = (f'<path d="M{x + tip},{y1} H{x} V{y2} H{x + tip}" fill="none" '
            f'stroke="{MUTED}" stroke-width="1.4"/>')
    return path + text(tx, (y1 + y2) / 2 + 4, label, 11, INK, anchor, "bold")


# Icons: Tabler outline path data bundled beside this script (references/visual-language.md#icons).
ICONS = Path(__file__).resolve().parent / "icons" / "tabler-outline.json"


ICON_PATH = re.compile(r"^[MmLlHhVvCcSsQqTtAaZz0-9 .,\-]+$")
PALETTE_INKS = {c[k] for c in (GREEN, NAVY, PURPLE, PURPLE_LEAF, PEACH, WHITE) for k in ("fill", "stroke", "ink")}
PALETTE_INKS |= {INK, MUTED, ARROW}


@lru_cache(maxsize=1)
def _icon_set() -> dict:
    icons = json.loads(ICONS.read_text())["icons"]
    for name, data in icons.items():
        for p in data["paths"]:
            if set(p) - {"d", "fill"} or not ICON_PATH.match(p["d"]):
                raise ValueError(f"bundled icon {name!r} has path data outside the vetted charset")
    return icons


def icon_names(query: str = "") -> list[str]:
    """Bundled icon names whose name, category, or tags contain `query` (all of them when empty)."""
    q = query.lower()
    return sorted(n for n, v in _icon_set().items()
                  if not q or q in n or q in v["category"].lower() or any(q in t.lower() for t in v["tags"]))


def icon(name: str, x: float, y: float, size: float = 20, ink: str = ARROW) -> str:
    """A bundled outline icon with its top-left corner at (x, y), drawn in one palette ink.

    It marks a part that already has its course-term label; it never replaces the label.
    """
    data = _icon_set().get(name)
    if data is None:
        raise ValueError(f"no bundled icon {name!r}; search with icon_names()")
    if ink.upper() not in {c.upper() for c in PALETTE_INKS}:
        raise ValueError(f"icon ink {ink!r} is not a palette colour")
    if not 12 <= size <= 32:
        raise ValueError("draw icons 12 to 32 wide on a 470-wide figure")
    body = "".join(f'<path d="{d["d"]}"' + (f' fill="{ink}"' if d.get("fill") else "") + "/>" for d in data["paths"])
    return (f'<g transform="translate({x} {y}) scale({size / 24:.4g})" fill="none" stroke="{ink}" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{body}</g>')

# Analogy-picture parts (references/visual-language.md#analogy-picture-only-when-the-source-shows-layers).
# Every course reuses the same road and wheels so the pictures line up.
ROAD_H = 34


def leader(x1: float, y1: float, x2: float, y2: float) -> str:
    """A thin line from a callout to the part it names; no arrowhead."""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{MUTED}" stroke-width="1"/>'


def callout(x: float, y: float, term: str, rest: str, size: float = 10.5, anchor: str = "start") -> str:
    """`**Course term** = part: what it does`, set beside the part."""
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{INK}" text-anchor="{anchor}">'
            f'<tspan font-weight="bold">{esc(term)}</tspan>{esc(rest)}</text>')


def road(y: float, w: float = 470) -> str:
    """The Internet: a road with a dashed centre line; its top edge is the ground at y."""
    return (box(0, y, w, ROAD_H, NAVY, rx=0)
            + f'<line x1="0" y1="{y + ROAD_H / 2}" x2="{w}" y2="{y + ROAD_H / 2}" stroke="{MUTED}" '
              f'stroke-width="1.4" stroke-dasharray="10 8"/>')


def padlock(x: float, y: float, s: float = 1.0) -> str:
    """Encryption: a padlock whose body's top-left corner is (x, y)."""
    shackle = (f'<path d="M{x + 3.5 * s},{y} v{-4 * s} a{3.5 * s},{3.5 * s} 0 0 1 {7 * s},0 v{4 * s}" '
               f'fill="none" stroke="{ARROW}" stroke-width="{1.6 * s}"/>')
    return shackle + (f'<rect x="{x}" y="{y}" width="{14 * s}" height="{11 * s}" rx="{2 * s}" '
                      f'fill="#FFFFFF" stroke="{ARROW}" stroke-width="{1.4 * s}"/>')


def envelope(x: float, y: float, w: float = 34, h: float = 22) -> str:
    """A message: envelope body with its flap."""
    return (box(x, y, w, h, WHITE, rx=2, sw=1.4)
            + f'<path d="M{x},{y} L{x + w / 2},{y + h * 0.55} L{x + w},{y}" fill="none" stroke="{INK}" stroke-width="1.2"/>')


def truck(x: float, ground: float, cargo_w: float, cargo: dict, s: float = 1.0) -> tuple[str, dict]:
    """A delivery truck facing right with its wheels on `ground`.

    Returns the SVG and anchor points (cargo box, cab, wheels, rear plate) for leaders.
    """
    r = 12 * s
    top, bottom = ground - 90 * s, ground - 2 * r + 8 * s
    cab_x, cab_w, cab_top = x + cargo_w, 62 * s, ground - 68 * s
    body = box(x, top, cargo_w, bottom - top, cargo, rx=4)
    body += box(cab_x, cab_top, cab_w, bottom - cab_top, WHITE, rx=6)
    body += box(cab_x + cab_w - 30 * s, cab_top + 7 * s, 24 * s, 18 * s, NAVY, rx=3)   # windscreen at the front
    body += box(cab_x + cab_w - 4 * s, bottom - 16 * s, 10 * s, 9 * s, WHITE, rx=2)    # headlight
    wheels = [x + cargo_w * 0.25, x + cargo_w * 0.8, cab_x + cab_w * 0.55]
    for cx in wheels:
        body += circle(cx, ground - r, r, dict(fill="#FFFFFF", stroke=INK), sw=2.6 * s)
        body += circle(cx, ground - r, 3.5 * s, NAVY, sw=1.2)
    anchors = dict(cargo=(x, top, cargo_w, bottom - top), cab=(cab_x, cab_top, cab_w, bottom - cab_top),
                   wheels=[(cx, ground - r) for cx in wheels], plate=(x - 14 * s, bottom - 18 * s))
    return body, anchors
