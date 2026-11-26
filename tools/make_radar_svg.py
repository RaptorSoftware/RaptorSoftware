"""Generate assets/radar.svg - the animated "SOC perimeter monitor" header of the profile README.

Pure SVG + SMIL, no external fonts, scripts or services; everything loops forever.
Renderers without SMIL support show a sensible static frame.

Usage:  python tools/make_radar_svg.py
"""
import math
import random
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "assets" / "radar.svg"

W, H, BAR = 860, 336, 34
FONT = ("'JetBrains Mono','Cascadia Mono','Fira Code',Consolas,'SF Mono',Menlo,"
        "'DejaVu Sans Mono','Liberation Mono',monospace")
C = {
    "bg": "#0d1117", "bar": "#161b22", "card": "#161b22", "border": "#30363d",
    "text": "#c9d1d9", "dim": "#8b949e", "faint": "#6e7681",
    "green": "#3fb950", "teal": "#39c5cf", "blue": "#58a6ff", "amber": "#d29922", "white": "#e6edf3",
    "grid": "#1d3427", "tick": "#2b4a37",
}

# radar
CX, CY, R = 185, 186, 128
PERIOD = 4.0          # seconds per sweep revolution
TRAIL = 75            # degrees of fading trail behind the beam

# blips: (angle in degrees, clockwise from east; radius fraction; label; color)
BLIPS = [
    (28, 0.64, "fw-01", "green"),
    (82, 0.34, "siem", "green"),
    (128, 0.82, "10.0.0.7", "green"),
    (186, 0.52, "ids", "green"),
    (236, 0.86, "honeypot", "green"),
    (292, 0.44, "vpn", "green"),
    (334, 0.80, "visitor", "amber"),
]

# right panel
PX0, PX1 = 360, 836

LOG = [  # (tag, tag color, source, message)
    ("[ok]", "green", "fw-01", "port scan from 203.0.113.7 dropped"),
    ("[ok]", "green", "siem", "47 events correlated · 0 incidents"),
    ("[info]", "blue", "ids", "signatures up to date"),
    ("[ok]", "green", "vpn", "tunnel re-keyed · AES-256-GCM"),
    ("[warn]", "amber", "ssh", "brute force from 198.51.100.23 · banned"),
    ("[ok]", "green", "backup", "encrypted snapshot verified"),
    ("[new]", "teal", "visitor", "github.com connected · welcome!"),
    ("[ok]", "green", "kernel", "security patches applied"),
]
LOG_STEP = 1.4        # seconds per log line
PKTS = ["842", "913", "877", "1024", "968", "901", "935", "1088"]


def pt(angle_deg, r):
    a = math.radians(angle_deg)
    return CX + r * math.cos(a), CY + r * math.sin(a)


def t(x, y, s, color, size=12, weight=None, anchor=None, spacing=None, opacity=None, inner=""):
    attrs = f'x="{x:.1f}" y="{y:.1f}" fill="{C.get(color, color)}" font-size="{size}"'
    if weight:
        attrs += f' font-weight="{weight}"'
    if anchor:
        attrs += f' text-anchor="{anchor}"'
    if spacing:
        attrs += f' letter-spacing="{spacing}"'
    if opacity is not None:
        attrs += f' opacity="{opacity}"'
    return f"<text {attrs}>{escape(s)}{inner}</text>"


def pulse(dur=1.6, lo=0.25):
    return (f'<animate attributeName="opacity" values="1;{lo};1" dur="{dur}s" '
            f'repeatCount="indefinite"/>')


def radar():
    out = []
    # disc + rings + crosshair
    out.append(f'<circle cx="{CX}" cy="{CY}" r="{R}" fill="url(#disc)"/>')
    for k in (1, 2, 3, 4):
        out.append(f'<circle cx="{CX}" cy="{CY}" r="{R * k / 4:.1f}" fill="none" stroke="{C["grid"]}"/>')
    out.append(f'<path d="M{CX - R} {CY}H{CX + R}M{CX} {CY - R}V{CY + R}" stroke="{C["grid"]}"/>')
    for a in (45, 135):
        x1, y1 = pt(a, R)
        x2, y2 = pt(a + 180, R)
        out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{C["grid"]}" '
                   f'stroke-dasharray="2 5"/>')
    ticks = []
    for a in range(0, 360, 5):
        inner = R - (7 if a % 30 == 0 else 3.5)
        x1, y1 = pt(a, inner)
        x2, y2 = pt(a, R)
        ticks.append(f"M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}")
    out.append(f'<path d="{"".join(ticks)}" stroke="{C["tick"]}"/>')
    # bearings (compass style: 000 = north)
    for bearing, (ax, ay, anchor) in {
        "000": (CX, CY - R - 7, "middle"), "090": (CX + R + 7, CY + 4, "start"),
        "180": (CX, CY + R + 15, "middle"), "270": (CX - R - 7, CY + 4, "end"),
    }.items():
        out.append(t(ax, ay, bearing, "faint", size=10, anchor=anchor))

    # sweep: trail sectors + leading edge, rotated forever
    sweep = []
    n = 38
    step = TRAIL / n
    for i in range(n):
        a1 = -TRAIL + i * step
        a2 = a1 + step + 0.4
        x1, y1 = pt(a1, R)
        x2, y2 = pt(a2, R)
        op = 0.30 * ((i + 1) / n) ** 1.8
        sweep.append(f'<path d="M{CX} {CY}L{x1:.2f} {y1:.2f}A{R} {R} 0 0 1 {x2:.2f} {y2:.2f}Z" '
                     f'fill="{C["green"]}" fill-opacity="{op:.3f}"/>')
    ex, ey = pt(0, R)
    sweep.append(f'<line x1="{CX}" y1="{CY}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{C["green"]}" '
                 f'stroke-width="1.6" stroke-opacity="0.9"/>')
    out.append(f'<g>{"".join(sweep)}<animateTransform attributeName="transform" type="rotate" '
               f'from="0 {CX} {CY}" to="360 {CX} {CY}" dur="{PERIOD}s" repeatCount="indefinite"/></g>')

    # blips flash when the beam passes, then fade until the next pass
    for ang, rf, label, col in BLIPS:
        x, y = pt(ang, R * rf)
        color = C[col]
        hit = PERIOD * ang / 360
        begin = f"{hit - PERIOD:.2f}s"   # negative begin = already in phase at t=0
        lx = x + 9 if x < CX + R * 0.55 else x - 9
        anchor = "start" if lx > x else "end"
        out.append(
            f'<g opacity="0.85"><animate attributeName="opacity" values="1;0.85;0.2;0.12;1" '
            f'keyTimes="0;0.12;0.7;0.999;1" dur="{PERIOD}s" begin="{begin}" repeatCount="indefinite"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="{color}"/>'
            f'{t(lx, y + 3.5, label, color if col != "green" else "text", size=10.5, anchor=anchor)}'
            f'</g>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="none" stroke="{color}" opacity="0">'
            f'<animate attributeName="r" values="3;15;15" keyTimes="0;0.35;1" dur="{PERIOD}s" begin="{begin}" '
            f'repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0.8;0;0" keyTimes="0;0.35;1" dur="{PERIOD}s" '
            f'begin="{begin}" repeatCount="indefinite"/></circle>')

    # sensor in the middle
    out.append(f'<circle cx="{CX}" cy="{CY}" r="4" fill="{C["white"]}"/>'
               f'<circle cx="{CX}" cy="{CY}" r="8" fill="none" stroke="{C["white"]}" stroke-opacity="0.35"/>')
    out.append(t(CX + 12, CY - 9, "ShellB1T", "white", size=12, weight="700"))
    return out


def panel():
    out = []
    # header
    out.append(t(PX0, 66, "PERIMETER MONITOR", "dim", size=11, spacing="2"))
    out.append(f'<circle cx="{PX1 - 38}" cy="62" r="4" fill="{C["green"]}">{pulse()}</circle>')
    out.append(t(PX1, 66, "LIVE", "green", size=11, weight="700", anchor="end", spacing="1.5"))

    # stat cards
    cw, gap, cy0, ch = (PX1 - PX0 - 30) / 4, 10, 80, 56
    cards = [("HOSTS ONLINE", None), ("PKTS / SEC", None), ("ALERTS", None), ("STATUS", None)]
    for i, (label, _) in enumerate(cards):
        x = PX0 + i * (cw + gap)
        out.append(f'<rect x="{x:.1f}" y="{cy0}" width="{cw:.1f}" height="{ch}" rx="6" fill="{C["card"]}" '
                   f'stroke="{C["border"]}"/>')
        out.append(t(x + 12, cy0 + 19, label, "faint", size=9.5, spacing="1"))
    vx = [PX0 + i * (cw + gap) + 12 for i in range(4)]
    vy = cy0 + 45
    out.append(t(vx[0], vy, "07", "white", size=21, weight="700"))
    dur = len(PKTS) * 0.9
    for i, v in enumerate(PKTS):
        vals = ";".join("1" if j == i else "0" for j in range(len(PKTS)))
        anim = (f'<animate attributeName="opacity" values="{vals}" calcMode="discrete" '
                f'dur="{dur:.1f}s" repeatCount="indefinite"/>')
        out.append(t(vx[1], vy, v, "teal", size=21, weight="700", opacity=1 if i == 0 else 0, inner=anim))
    out.append(t(vx[2], vy, "00", "green", size=21, weight="700"))
    out.append(f'<circle cx="{vx[3] + 5}" cy="{vy - 7}" r="4.5" fill="{C["green"]}">{pulse(2.2, 0.35)}</circle>')
    out.append(t(vx[3] + 16, vy, "SECURE", "green", size=17, weight="700"))

    # traffic chart scrolling to the left
    gy0, gh = 172, 40
    out.append(t(PX0, 162, "TRAFFIC", "faint", size=9.5, spacing="1"))
    out.append(t(PX1, 162, "in / out", "faint", size=9.5, anchor="end"))
    width = PX1 - PX0
    for k in (0, 0.5, 1):
        yy = gy0 + gh * k
        out.append(f'<line x1="{PX0}" y1="{yy:.1f}" x2="{PX1}" y2="{yy:.1f}" stroke="{C["grid"]}" '
                   f'stroke-dasharray="{"0" if k == 1 else "2 4"}"/>')

    def series(n, base, amp, seed):
        r = random.Random(seed)
        pts, v = [], base
        for _ in range(n):
            v += r.uniform(-amp, amp)
            v = min(max(v, 0.12), 0.95)
            pts.append(v)
        pts[-1] = pts[0]  # seamless loop
        return pts

    def path(vals, close):
        n = len(vals) - 1
        coords = [(PX0 + i * width / n, gy0 + gh * (1 - v)) for i, v in enumerate(vals)]
        coords += [(x + width, y) for x, y in coords[1:]]  # second copy for the seamless scroll
        d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in coords)
        if close:
            d += f"L{coords[-1][0]:.1f} {gy0 + gh}L{PX0} {gy0 + gh}Z"
        return d

    inbound = series(41, 0.55, 0.24, 7)
    outbound = series(41, 0.32, 0.13, 11)
    out.append(
        f'<g clip-path="url(#chartClip)"><g>'
        f'<path d="{path(inbound, True)}" fill="url(#area)"/>'
        f'<path d="{path(inbound, False)}" fill="none" stroke="{C["teal"]}" stroke-width="1.5" stroke-linejoin="round"/>'
        f'<path d="{path(outbound, False)}" fill="none" stroke="{C["green"]}" stroke-opacity="0.7" stroke-width="1.2" '
        f'stroke-linejoin="round"/>'
        f'<animateTransform attributeName="transform" type="translate" from="0 0" to="{-width} 0" dur="14s" '
        f'repeatCount="indefinite"/></g></g>')

    # event log: tail -f style, one new line every LOG_STEP seconds, loops seamlessly
    out.append(t(PX0, 232, "EVENTS", "faint", size=9.5, spacing="1"))
    out.append(t(PX1, 232, "tail -f /var/log/soc.log", "faint", size=9.5, anchor="end"))
    ly0, lh, visible = 252, 18, 4
    rows = LOG + LOG[:visible]
    lines = []
    for i, (tag, tcol, src, msg) in enumerate(rows):
        y = ly0 + i * lh
        ts = f"03:14:{(7 + i * 2) % 60:02d}" if i < len(LOG) else f"03:14:{(7 + (i - len(LOG)) * 2) % 60:02d}"
        lines.append(t(PX0, y, ts, "faint", size=11.5) + t(PX0 + 64, y, tag, tcol, size=11.5, weight="700") +
                     t(PX0 + 116, y, src, "white", size=11.5) + t(PX0 + 180, y, msg, "text", size=11.5))
    steps = ";".join(f"0 {-k * lh}" for k in range(len(LOG)))
    out.append(
        f'<g clip-path="url(#logClip)"><g>{"".join(lines)}'
        f'<animateTransform attributeName="transform" type="translate" values="{steps}" calcMode="discrete" '
        f'dur="{len(LOG) * LOG_STEP:.1f}s" repeatCount="indefinite"/></g></g>')
    # caret blinking after the newest line
    out.append(f'<rect x="{PX0}" y="{ly0 + visible * lh - 10}" width="7" height="12" fill="{C["green"]}">'
               f'<animate attributeName="opacity" values="1;0" calcMode="discrete" dur="1.1s" '
               f'repeatCount="indefinite"/></rect>')
    return out, (ly0 - 14, visible * lh)


def build():
    body_panel, (log_top, log_h) = panel()
    defs = (
        f'<radialGradient id="disc"><stop offset="0" stop-color="#12301f"/>'
        f'<stop offset="1" stop-color="{C["bg"]}"/></radialGradient>'
        f'<linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{C["teal"]}" '
        f'stop-opacity="0.28"/><stop offset="1" stop-color="{C["teal"]}" stop-opacity="0"/></linearGradient>'
        f'<clipPath id="chartClip"><rect x="{PX0}" y="168" width="{PX1 - PX0}" height="48"/></clipPath>'
        f'<clipPath id="logClip"><rect x="{PX0}" y="{log_top}" width="{PX1 - PX0}" height="{log_h}"/></clipPath>'
    )
    chrome = (
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="10" fill="{C["bg"]}" stroke="{C["border"]}"/>'
        f'<path d="M0.5 {BAR} V10.5 a10 10 0 0 1 10 -10 H{W - 10.5} a10 10 0 0 1 10 10 V{BAR} Z" fill="{C["bar"]}"/>'
        f'<line x1="0.5" y1="{BAR}" x2="{W - 0.5}" y2="{BAR}" stroke="{C["border"]}"/>'
        f'<circle cx="20" cy="17" r="5.5" fill="#f85149" opacity="0.85"/>'
        f'<circle cx="38" cy="17" r="5.5" fill="#d29922" opacity="0.85"/>'
        f'<circle cx="56" cy="17" r="5.5" fill="#3fb950" opacity="0.85"/>'
        + t(W / 2, 21.5, "soc://perimeter-monitor — shellb1t", "dim", size=12, anchor="middle")
    )
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'role="img" aria-labelledby="t d">'
        f'<title id="t">ShellB1T SOC perimeter monitor</title>'
        f'<desc id="d">Animated security operations dashboard: a radar sweep lighting up hosts around the '
        f'ShellB1T sensor, live stats, a scrolling traffic chart and a tail of security events.</desc>'
        f'<defs>{defs}</defs>'
        f'<g font-family="{FONT}">{chrome}{"".join(radar())}{"".join(body_panel)}</g>'
        f'</svg>\n'
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(svg, encoding="utf-8")
    print(f"wrote {OUT} ({len(svg) / 1024:.1f} KB, {W}x{H})")


if __name__ == "__main__":
    build()
