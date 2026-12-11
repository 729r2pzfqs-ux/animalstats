"""Build-time SVG charts (no JavaScript). Range bars: a light track from the axis start to the low end
of the typical range and a solid bar across the range itself, so ranges are never shown as one number."""
import math
from markupsafe import Markup, escape

INK, INK2, GRID = "#0f172a", "#475569", "#e2e8f0"
SERIES = ("#047857", "#257de0")      # validated pair (dataviz validator, light surface): emerald, blue
TRACK = ("#d1fae5", "#dbeafe")


def _num(v):
    if v >= 100:
        return f"{v:,.0f}"
    if v >= 10:
        return f"{v:.0f}"
    if v >= 1:
        return f"{v:.1f}".rstrip("0").rstrip(".")
    return f"{v:.2g}"


def fmt_unit(metric, v):
    """Tick label for a value in the normalised unit of each metric (km/h, kg, m, years, days)."""
    if metric == "speed":
        return f"{_num(v)} km/h"
    if metric == "weight":
        if v >= 1000:
            return f"{_num(v / 1000)} t"
        if v >= 1:
            return f"{_num(v)} kg"
        if v >= 0.001:
            return f"{_num(v * 1000)} g"
        return f"{_num(v * 1e6)} mg"
    if metric == "height":
        if v >= 1:
            return f"{_num(v)} m"
        if v >= 0.01:
            return f"{_num(v * 100)} cm"
        return f"{_num(v * 1000)} mm"
    if metric in ("lifespan", "longevity"):
        if v >= 1:
            return f"{_num(v)} yr"
        if v * 365 >= 1:
            return f"{_num(v * 365)} days"
        return f"{_num(v * 8760)} h"
    if metric == "gestation":
        return f"{_num(v)} days"
    return _num(v)


def unit_scale(metric, hi):
    """Pick one display unit for a linear axis so every tick reads in the same unit."""
    if metric == "weight":
        return next((f, u) for lim, f, u in ((1000, 1e-3, "t"), (1, 1, "kg"), (1e-3, 1e3, "g"), (0, 1e6, "mg")) if hi >= lim)
    if metric == "height":
        return next((f, u) for lim, f, u in ((1, 1, "m"), (0.01, 100, "cm"), (0, 1000, "mm")) if hi >= lim)
    if metric in ("lifespan", "longevity"):
        return (1, "yr") if hi >= 1 else (365.25, "days")
    return 1, {"speed": "km/h", "gestation": "days"}.get(metric, "")


def _nice_ticks(hi, n=4):
    raw = hi / n
    mag = 10 ** math.floor(math.log10(raw))
    step = next(s * mag for s in (1, 2, 2.5, 5, 10) if s * mag >= raw)
    top = math.ceil(hi / step - 1e-9) * step
    return [i * step for i in range(int(round(top / step)) + 1)], top


def range_bars(rows, metric, title, colors=None, stacked=False, log=None):
    """rows: dicts with label, href, lo, hi, text. Returns (inline SVG Markup, used_log).
    Wide layout: label | bar | value. Stacked (phones): label and value on one line, full-width bar below."""
    width = 360 if stacked else 640
    label_w, value_w = (0, 8) if stacked else (170, 150)
    row_h = 48 if stacked else 34
    his = [r["hi"] for r in rows]
    los = [max(r["lo"], 1e-12) for r in rows]
    if log is None:
        log = max(his) / min(los) > 40
    plot_w = width - label_w - value_w
    if log:
        lo_exp, hi_exp = math.floor(math.log10(min(los))), math.ceil(math.log10(max(his)))
        if hi_exp == lo_exp:
            hi_exp += 1
        ticks = [10 ** e for e in range(lo_exp, hi_exp + 1)]
        if len(ticks) > (4 if stacked else 7):
            step = math.ceil((len(ticks) - 1) / (3 if stacked else 6))
            ticks = ticks[::step]
        tick_label = {t: fmt_unit(metric, t) for t in ticks}
        x = lambda v: label_w + plot_w * (math.log10(max(v, 10 ** lo_exp)) - lo_exp) / (hi_exp - lo_exp)
    else:
        f, unit = unit_scale(metric, max(his))
        dticks, dtop = _nice_ticks(max(his) * f, 3 if stacked else 4)
        ticks, top = [t / f for t in dticks], dtop / f
        tick_label = {t: (f"{_num(d)} {unit}" if d else "0") for t, d in zip(ticks, dticks)}
        x = lambda v: label_w + plot_w * v / top
    top_pad, axis_h = 6, 26
    h = top_pad + row_h * len(rows) + axis_h
    out = [f'<svg viewBox="0 0 {width} {h}" class="w-full h-auto" role="img" aria-label="{escape(title)}" '
           f'font-family="inherit" font-size="13">', f"<title>{escape(title)}</title>"]
    for t in ticks:
        tx = x(t)
        anchor = "start" if stacked and t == ticks[0] else ("end" if stacked and tx > width - 30 else "middle")
        out.append(f'<line x1="{tx:.1f}" y1="{top_pad}" x2="{tx:.1f}" y2="{h - axis_h + 4}" stroke="{GRID}" stroke-width="1"/>')
        out.append(f'<text x="{tx:.1f}" y="{h - 8}" text-anchor="{anchor}" fill="{INK2}" font-size="11">{escape(tick_label[t])}</text>')
    x0 = x(ticks[0])
    for i, r in enumerate(rows):
        c = (colors or [0] * len(rows))[i]
        y = top_pad + i * row_h
        bar_h = 12
        cy = y + (32 if stacked else row_h / 2)
        ty = y + 17 if stacked else cy + 4.5
        bx1, bx2 = x(max(r["lo"], 1e-12)), x(r["hi"])
        if bx2 - bx1 < 4:
            bx1, bx2 = bx2 - 4, bx2
        out.append(f'<g class="viz-row"><title>{escape(r["label"] + ": " + r["text"])}</title>')
        out.append(f'<rect x="0" y="{y}" width="{width}" height="{row_h}" fill="transparent"/>')
        maxlen = 26 if stacked else 22
        label = escape(r["label"] if len(r["label"]) <= maxlen else r["label"][:maxlen - 1] + "…")
        lx, anchor = (0, "start") if stacked else (label_w - 12, "end")
        txt = f'<text x="{lx}" y="{ty:.1f}" text-anchor="{anchor}" fill="{INK}" font-weight="600" class="viz-label">{label}</text>'
        out.append(f'<a href="{escape(r["href"])}">{txt}</a>' if r.get("href") else txt)
        if bx1 - x0 > 1:
            out.append(f'<rect x="{x0:.1f}" y="{cy - bar_h / 2:.1f}" width="{bx1 - x0:.1f}" height="{bar_h}" rx="2" fill="{TRACK[c]}"/>')
        out.append(f'<rect x="{bx1:.1f}" y="{cy - bar_h / 2:.1f}" width="{bx2 - bx1:.1f}" height="{bar_h}" rx="4" fill="{SERIES[c]}"/>')
        if stacked:
            out.append(f'<text x="{width}" y="{ty:.1f}" text-anchor="end" fill="{INK2}" font-size="12">{escape(r["text"])}</text></g>')
        else:
            out.append(f'<text x="{bx2 + 8:.1f}" y="{cy + 4.5:.1f}" fill="{INK}" font-size="12">{escape(r["text"])}</text></g>')
    out.append("</svg>")
    return Markup("".join(out)), log
