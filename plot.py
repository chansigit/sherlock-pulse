#!/usr/bin/python3
"""Render the last 7 days of data/busy.csv as data/recent.svg for the README.
Usage: plot.py [IN.csv OUT.svg] | plot.py --test"""
import calendar, csv, math, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
DAY, GAP = 86400, 45 * 60  # samples are 15 minutes apart, plus queue delay; longer gaps break the line
W, H, L, R, TOP, BOTTOM = 860, 516, 56, 56, 218, 432
SERIES = [("GPU", "gpu", "#00a9c7"), ("CPU", "cpu", "#e24d8b")]  # validated on the dark card
CARD, INK, DIM, GRID = "#0d1326", "#eef2ff", "#93a0c4", "#232d4d"
os.environ["TZ"] = "America/Los_Angeles"
time.tzset()


def load(path):
    """-> [(epoch, [gpu, cpu] allocation %, [gpu, cpu] queued / total, usable GPUs)]"""
    with open(path) as f:
        head, *lines = f.read().splitlines()
    # parse only the plotted week: ISO times sort as text, so older rows are dropped without parsing them
    newest = max(l[:20] for l in lines if l[19:21] == "Z,")
    since = calendar.timegm(time.strptime(newest, "%Y-%m-%dT%H:%M:%SZ")) - 7 * DAY
    since = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(since))
    out = []
    for r in csv.DictReader([head] + [l for l in lines if l[:20] >= since]):
        ratio = lambda p, k: float(r[p + "_" + k]) / int(r[p + "_total"]) if int(r[p + "_total"]) else None
        try:
            free, queue = [[ratio(p, k) for _, p, _ in SERIES] for k in ("free", "queued")]
            out.append((calendar.timegm(time.strptime(r["time"], "%Y-%m-%dT%H:%M:%SZ")),
                        [None if v is None else 100 * (1 - v) for v in free], queue, int(r["gpu_usable"])))
        except (TypeError, ValueError):
            print("skipping malformed row: %s" % r["time"], file=sys.stderr)
    return sorted(out, key=lambda r: r[0])


def segments(points):
    out, prev = [], None
    for t, v in points:
        if v is None:
            prev = None
            continue
        if prev is None or t - prev > GAP:
            out.append([])
        out[-1].append((t, v))
        prev = t
    return out


def queue_step(peak):
    """Right axis has 4 steps, like the left; headroom keeps queue lines below the allocation lines"""
    raw = max(peak, 1) * 1.6 / 4
    p = 10 ** math.floor(math.log10(raw))
    return next(m * p for m in (1, 2, 2.5, 5, 10) if m * p >= raw)


def times(v):
    """7.5x, but 123x once the decimal stops mattering"""
    return "n/a" if v is None else ("%.1fx" if v < 99.95 else "%.0fx") % v


def text(x, y, s, size=12, fill=DIM, anchor="start", weight=400):
    return ('<text x="%.1f" y="%.1f" font-family="system-ui,Helvetica,Arial,sans-serif" font-size="%d" font-weight="%d" '
            'fill="%s" text-anchor="%s">%s</text>' % (x, y, size, weight, fill, anchor, s))


def line(d, color, dash=False):
    """Glow made of stacked translucent strokes: no filter support needed"""
    base = '<path fill="none" stroke="%s" stroke-linejoin="round" stroke-linecap="round" d="%s" ' % (color, d)
    if dash:
        return base + 'stroke-width="2" stroke-dasharray="2 6"/>'
    return "".join(base + 'stroke-width="%s" stroke-opacity="%s"/>' % s for s in ((12, .07), (7, .13), (2.5, 1)))


def dot(x, y, color, hollow, r=4):
    """Allocation dots are solid, queue dots are hollow"""
    fill, edge, w = (CARD, color, 2) if hollow else (color, CARD, 1.5)
    return '<circle cx="%.1f" cy="%.1f" r="%s" fill="%s" stroke="%s" stroke-width="%s"/>' % (x, y, r, fill, edge, w)


def render(rows):
    t1 = rows[-1][0]
    rows = [r for r in rows if t1 - r[0] <= 7 * DAY]
    t0 = min(rows[0][0], t1 - DAY)  # show at least one day
    _, alloc, queue, usable = rows[-1]
    step = queue_step(max([v for r in rows for v in r[2] if v is not None] or [1]))
    x = lambda t: L + (W - L - R) * float(t - t0) / (t1 - t0)
    y = lambda v, full: BOTTOM - (BOTTOM - TOP) * float(v) / full
    show = lambda v, f: "n/a" if v is None else f % v

    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" '
         'aria-label="Sherlock GPU and CPU allocation and queue, last 7 days">' % (W, H, W, H),
         "<style>@media(prefers-reduced-motion:no-preference){.p{animation:p 2s ease-out infinite}}"
         "@keyframes p{from{r:4px;opacity:.8}to{r:18px;opacity:0}}</style>",
         '<rect x=".5" y=".5" width="%d" height="%d" rx="16" fill="%s" stroke="#2a3560"/>' % (W - 1, H - 1, CARD),
         text(28, 40, "SHERLOCK PULSE", 18, INK, weight=700),
         text(W - 28, 39, "Last 7 days · updated " + time.strftime("%b %d, %H:%M %Z", time.localtime(t1)), anchor="end")]

    # hero: one ring gauge per series + three big numbers
    gy, r = 112, 42
    for i, (name, _, c) in enumerate(SERIES):
        gx, v = 76 + 234 * i, alloc[i]
        o.append('<circle cx="%d" cy="%d" r="%d" fill="none" stroke="%s" stroke-width="9"/>' % (gx, gy, r, GRID))
        if v:
            a = 2 * math.pi * min(v, 99.99) / 100
            o.append('<path fill="none" stroke="%s" stroke-width="9" stroke-linecap="round" d="M%d %dA%d %d 0 %d 1 %.2f %.2f"/>' % (
                c, gx, gy - r, r, r, a > math.pi, gx + r * math.sin(a), gy - r * math.cos(a)))
        o += [text(gx, gy + 11, show(v, "%.0f"), 32, INK, "middle", 700),
              text(gx + 58, gy - 4, name + " Busy Index", 15, INK, weight=600), text(gx + 58, gy + 16, "% allocated")]
    for hx, value, label in ((516, "%d" % usable, "usable GPUs"), (636, times(queue[0]), "GPU queue"),
                             (752, times(queue[1]), "CPU queue")):
        o += [text(hx, gy + 2, value, 32, INK, weight=700), text(hx, gy + 24, label)]

    # legend doubles as axis titles
    ly = TOP - 22
    o.append(text(28, ly, "Allocated, left axis", fill=INK, weight=600))
    o.append(text(W - 28, ly, "Queued / capacity, right axis", fill=INK, anchor="end", weight=600))
    for i, (name, _, c) in enumerate(SERIES):
        for kx, dash in ((160 + 66 * i, False), (520 + 66 * i, True)):
            o += [line("M%d %dh20" % (kx, ly - 4), c, dash), dot(kx + 10, ly - 4, c, dash), text(kx + 28, ly, name)]

    for i in range(5):
        gy = y(i, 4)
        o += ['<path stroke="%s" d="M%d %.1fH%d"/>' % (GRID, L, gy, W - R),
              text(L - 10, gy + 4, "%d%%" % (25 * i), anchor="end"), text(W - R + 10, gy + 4, "%gx" % (step * i))]
    if t1 - t0 > 2 * DAY:  # label local midnights
        d = time.localtime(t0)
        ticks, fmt = [time.mktime((d[0], d[1], d[2] + i, 0, 0, 0, 0, 0, -1)) for i in range(1, 9)], "%b %d"
    else:
        ticks, fmt = [t0 + (t1 - t0) * i / 4 for i in range(5)], "%a %H:%M"
    for t in ticks:
        if t0 <= t <= t1:
            anchor = "start" if x(t) < L + 25 else "end" if x(t) > W - R - 25 else "middle"
            o.append(text(x(t), BOTTOM + 26, time.strftime(fmt, time.localtime(t)), anchor=anchor))

    notes = ["Usable GPUs: free GPUs on nodes that also have a free CPU core and at least 8 GB of free memory."]
    if queue[0] is not None:
        notes.insert(0, "Queue: %s means waiting jobs request %s times all GPUs in service, busy ones included. It is not a wait time." % (times(queue[0]), times(queue[0])[:-1]))
    o += [text(28, H - 34 + 17 * i, n, 11) for i, n in enumerate(notes)]

    areas, lines = [], []  # areas go underneath every line
    for col, full, dash in ((1, 100, False), (2, 4 * step, True)):
        for i, (_, _, c) in enumerate(SERIES):
            for s in segments([(row[0], row[col][i]) for row in rows]):
                pts = "L".join("%.1f %.1f" % (x(t), y(v, full)) for t, v in s)
                if len(s) == 1:
                    lines.append(dot(x(s[0][0]), y(s[0][1], full), c, dash, 3))
                    continue
                if not dash:
                    areas.append('<path fill="%s" fill-opacity=".11" d="M%sL%.1f %dL%.1f %dZ"/>' % (c, pts, x(s[-1][0]), BOTTOM, x(s[0][0]), BOTTOM))
                lines.append(line("M" + pts, c, dash))
            v = rows[-1][col][i]
            if v is not None:
                at = 'cx="%.1f" cy="%.1f"' % (x(t1), y(v, full))
                if not dash:
                    lines.append('<circle class="p" %s r="8" fill="%s" opacity=".25"/>' % (at, c))
                lines.append(dot(x(t1), y(v, full), c, dash))
    return "\n".join(o + areas + lines + ["</svg>"]) + "\n"


def test():
    import xml.dom.minidom
    assert [len(s) for s in segments([(0, 1), (900, 2), (1800, None), (2700, 3), (99999, 4)])] == [2, 1, 1]
    assert [queue_step(v) for v in (0, 7.6, 11.6)] == [.5, 5, 5]
    assert [times(v) for v in (7.54, 99.96, 1234.5, None)] == ["7.5x", "100x", "1234x", "n/a"]
    for n in (1, 2, 400):
        svg = render([(1.8e9 + 900 * i, [80, None if i == 5 else 90], [7.5, 3.7], 150) for i in range(n)])
        xml.dom.minidom.parseString(svg)
        assert "nan" not in svg and svg.count('r="3"') == (4 if n == 1 else 0)
    render([(1.8e9, [None, None], [None, None], 0)])
    print("ok")


if __name__ == "__main__":
    if "--test" in sys.argv:
        test()
    else:
        src, dst = sys.argv[1:3] if len(sys.argv) > 2 else [os.path.join(HERE, "data", f) for f in ("busy.csv", "recent.svg")]
        svg = render(load(src))
        tmp = "%s.%d.tmp" % (dst, os.getpid())  # swap in whole files, so nobody reads a half-written one
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(svg)
        os.replace(tmp, dst)
