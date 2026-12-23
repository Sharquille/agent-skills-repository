#!/usr/bin/env python3
"""Measure SVG figures in Chrome and report layout problems before a build.

    check_figures.py [--sheet OUT.png] FIGURE.svg|FOLDER ...

Reports a label outside the figure, under size 10, on top of another label, or
too faint against what is drawn behind it. A folder is searched for *.svg.
--sheet also saves a contact sheet: facts and awkward shapes still need eyes.
Exits 1 when it finds a problem or cannot measure. Nothing leaves this Mac.
"""
import argparse
import html
import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
BATCH = 24  # one very tall page makes Chrome misreport what lies behind a label
VIEWBOX = re.compile(r'viewBox="0 0 ([\d.]+) ([\d.]+)"')
CSS = """<meta charset="utf-8"><style>body{margin:8px;background:#bbb}
.g{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;align-items:start}
.f{background:#fff;padding:10px;font:11px Arial;color:#a00}
svg{width:100%;height:auto;display:block;font-family:-apple-system,"Helvetica Neue",Arial,sans-serif}</style>"""
JS = r"""<script>
const lum = c => { const m = c.match(/[\d.]+/g); if (!m) return 1;
  const f = m.slice(0, 3).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4 });
  return .2126 * f[0] + .7152 * f[1] + .0722 * f[2] };
const contrast = (a, b) => { a = lum(a); b = lum(b); return (Math.max(a, b) + .05) / (Math.min(a, b) + .05) };
const out = [];
document.querySelectorAll('.f').forEach(d => {
  const s = d.querySelector('svg'), b = s.getBoundingClientRect(), W = s.viewBox.baseVal.width, k = W / b.width, H = b.height * k;
  const add = (kind, label) => out.push([d.dataset.id, kind, label]);
  const labels = [...s.querySelectorAll('text')].filter(t => t.textContent.trim()).map(t => {
    const r = t.getBoundingClientRect();
    return { t, s: t.textContent.trim(), x: (r.x - b.x) * k, y: (r.y - b.y) * k, w: r.width * k, h: r.height * k,
             size: parseFloat(getComputedStyle(t).fontSize) } });
  labels.forEach((a, i) => {
    const top = a.y + a.h * .2, bottom = a.y + a.h * .8;
    if (a.x < -.5 || a.x + a.w > W + .5 || top < -1 || bottom > H + 1) add('outside the figure', a.s);
    if (a.size < 10) add('size ' + a.size + ', under 10', a.s);
    labels.slice(i + 1).forEach(c => {
      const ox = Math.min(a.x + a.w, c.x + c.w) - Math.max(a.x, c.x);
      const oy = Math.min(bottom, c.y + c.h * .8) - Math.max(top, c.y + c.h * .2);
      if (ox > 1 && oy > 1) add('on top of another label', a.s + ' | ' + c.s) });
    let faint = 0, n = 0;
    for (let u = 0; u <= 12; u++) for (const v of [.3, .5, .72]) {
      const X = b.x + (a.x + a.w * u / 12) / k, Y = b.y + (a.y + a.h * v) / k;
      const behind = document.elementsFromPoint(X, Y).find(e => s.contains(e) && e !== s && !['text', 'tspan', 'g'].includes(e.tagName)
        && (getComputedStyle(e).fill !== 'none' || getComputedStyle(e).stroke !== 'none'));
      let colour = 'rgb(255,255,255)';
      if (behind) { const c = getComputedStyle(behind); colour = c.fill === 'none' ? c.stroke : c.fill }
      n++; if (contrast(colour, getComputedStyle(a.t).fill) < 3.2) faint++ }
    if (faint / n > .08) add('too faint behind ' + Math.round(100 * faint / n) + '% of it', a.s) }) });
const pre = document.createElement('pre'); pre.id = 'problems'; pre.textContent = JSON.stringify(out); document.body.append(pre);
</script>"""


def page(figures: list[Path], script: str = "") -> str:
    cells = "".join(f'<div class="f" data-id="{html.escape(f.stem)}">{html.escape(f.stem)}{f.read_text()}</div>' for f in figures)
    return f'{CSS}<div class="g">{cells}</div>{script}'


def run_chrome(work: Path, name: str, text: str, *args: str) -> str:
    source = work / f"{name}.html"
    source.write_text(text)
    return subprocess.run([str(CHROME), "--headless=new", "--disable-gpu", "--no-first-run",
                           f"--user-data-dir={work / name}", *args, source.as_uri()],
                          capture_output=True, text=True, timeout=90).stdout


def read_problems(dom: str) -> list[list[str]]:
    found = re.search(r'<pre id="problems">(.*?)</pre>', dom, re.S)
    if not found:
        raise RuntimeError("Chrome did not measure the figures")
    return json.loads(html.unescape(found.group(1)))


def find_figures(paths: list[Path]) -> list[Path]:
    figures = [f for p in paths for f in (sorted(p.rglob("*.svg")) if p.is_dir() else [p])]
    if not figures:
        raise ValueError("no .svg figures found")
    for figure in figures:
        if not VIEWBOX.search(figure.read_text()):
            raise ValueError(f'{figure}: needs a viewBox="0 0 width height"')
    return figures


def measure(figures: list[Path], work: Path) -> list[list[str]]:
    def one(start: int) -> list[list[str]]:
        return read_problems(run_chrome(work, f"measure{start}", page(figures[start:start + BATCH], JS),
                                        "--window-size=1600,9000", "--virtual-time-budget=4000", "--dump-dom"))
    with ThreadPoolExecutor(4) as pool:
        return [p for batch in pool.map(one, range(0, len(figures), BATCH)) for p in batch]


def save_sheet(figures: list[Path], out: Path, work: Path) -> None:
    ratios = [float(m.group(2)) / float(m.group(1)) for m in (VIEWBOX.search(f.read_text()) for f in figures)]
    height = sum(max(ratios[i:i + 3]) * 640 + 45 for i in range(0, len(ratios), 3)) + 30
    run_chrome(work, "sheet", page(figures), f"--window-size=2000,{int(height)}", f"--screenshot={out.resolve()}")
    if not out.exists():
        raise RuntimeError("Chrome did not save the contact sheet")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--sheet", type=Path, help="also save a contact sheet; use about 6 figures a sheet")
    args = parser.parse_args()
    try:
        if not CHROME.exists():
            raise FileNotFoundError(f"Google Chrome not found at {CHROME}")
        figures = find_figures(args.paths)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            problems = measure(figures, Path(tmp))
            if args.sheet:
                save_sheet(figures, args.sheet, Path(tmp))
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    for figure, kind, label in problems:
        print(f"{figure}: {kind}: {label}")
    print(f"{len(figures)} figures, {len(problems)} layout problems")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
