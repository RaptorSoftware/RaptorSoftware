"""Generate assets/terminal.svg - the animated Kali-style terminal shown at the top of the profile README.

Pure SVG + SMIL: no external fonts, scripts or services. Every animated element keeps its final state
as the base value, so renderers without SMIL support simply show the finished terminal.

Usage:  python tools/make_terminal_svg.py
"""
import random
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "assets" / "terminal.svg"

W = 860          # canvas width
FS = 14          # font size
CW = 8.4         # monospace cell width (0.6em); enforced with textLength so any fallback font stays on the grid
LH = 20          # line height
PAD = 24         # inner padding
BAR = 34         # title bar height

BW, BH = 10, 14  # banner cell size
BANNER_TOP = BAR + 22

C = {
    "bg": "#0d1117", "bar": "#161b22", "border": "#30363d",
    "text": "#c9d1d9", "dim": "#8b949e", "faint": "#6e7681",
    "green": "#3fb950", "blue": "#58a6ff", "teal": "#39c5cf", "white": "#e6edf3",
}
FONT = ("'JetBrains Mono','Cascadia Mono','Fira Code',Consolas,'SF Mono',Menlo,"
        "'DejaVu Sans Mono','Liberation Mono',monospace")

# ANSI-Shadow-like letter masks ('#' = filled cell); the shadow is drawn as an offset copy.
GLYPHS = {
    "S": ["#######", "##     ", "#######", "     ##", "#######"],
    "H": ["##   ##", "##   ##", "#######", "##   ##", "##   ##"],
    "E": ["#######", "##     ", "#####  ", "##     ", "#######"],
    "L": ["##     ", "##     ", "##     ", "##     ", "#######"],
    "B": ["###### ", "##   ##", "###### ", "##   ##", "###### "],
    "1": [" ##", "###", " ##", " ##", " ##"],
    "T": ["########", "   ##   ", "   ##   ", "   ##   ", "   ##   "],
}
WORD = "SHELLB1T"

# Lines of the terminal session. Each item: (kind, payload)
#   prompt  -> two-line Kali zsh prompt; payload = typed command
#   out     -> list of (col, text, color, bold) segments
#   gap     -> vertical spacer, payload = fraction of a line
NMAP_ROWS = [
    ("22/tcp", "ssh", "Linux server administration · Bash"),
    ("161/udp", "snmp", "network equipment · Cisco Packet Tracer · TCP/IP"),
    ("443/tcp", "https", "pentest · security testing · ethical hacking"),
    ("514/udp", "syslog", "SIEM · firewall · security audit"),
    ("1337/tcp", "dev", "Python · C++ · C# · JavaScript"),
    ("2375/tcp", "docker", "Docker Compose · virtualization"),
    ("3306/tcp", "mysql", "MySQL · personal data protection"),
]


def text(col, y, s, color, bold=False, extra=""):
    weight = ' font-weight="700"' if bold else ""
    return (f'<text x="{PAD + col * CW:.1f}" y="{y:.1f}" fill="{color}"{weight} '
            f'textLength="{len(s) * CW:.1f}" lengthAdjust="spacing"{extra}>{escape(s)}</text>')


def hidden_until(t):
    """SMIL child that hides its parent until time t, then restores the base (visible) value."""
    return f'<set attributeName="opacity" to="0" begin="0s" dur="{t:.2f}s"/>'


def build():
    rnd = random.Random(1337)
    parts = []
    defs = []

    # ---------- banner ----------
    cells = []
    col0 = 0
    for ch in WORD:
        g = GLYPHS[ch]
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == "#":
                    cells.append((col0 + c, r))
        col0 += len(g[0]) + 1
    banner_w = (col0 - 1) * BW
    bx = PAD
    defs.append(
        f'<linearGradient id="bannerGrad" gradientUnits="userSpaceOnUse" x1="{bx}" y1="0" x2="{bx + banner_w}" y2="0">'
        f'<stop offset="0" stop-color="{C["green"]}"/><stop offset="1" stop-color="{C["teal"]}"/></linearGradient>')

    reveal = {}
    for (c, r) in cells:
        reveal[(c, r)] = 0.15 + c * 0.014 + rnd.uniform(0, 0.35)
    banner_end = max(reveal.values())

    shadows, mains = [], []
    for (c, r) in cells:
        x = bx + c * BW
        y = BANNER_TOP + r * BH
        t = reveal[(c, r)]
        shadows.append(f'<rect x="{x + 3.5:.1f}" y="{y + 3.5:.1f}" width="{BW - 1.5}" height="{BH - 1.5}" rx="1.5">'
                       f'{hidden_until(t)}</rect>')
        mains.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{BW - 1.5}" height="{BH - 1.5}" rx="1.5">'
                     f'{hidden_until(t)}</rect>')
    parts.append(f'<g fill="{C["green"]}" opacity="0.22">{"".join(shadows)}</g>')
    parts.append(f'<g fill="url(#bannerGrad)">{"".join(mains)}</g>')

    # scan bar sweeping across the banner while it materializes (decorative, invisible when static)
    sweep_h = 5 * BH + 6
    parts.append(
        f'<rect x="{bx}" y="{BANNER_TOP - 3}" width="2" height="{sweep_h}" fill="{C["teal"]}" opacity="0">'
        f'<animate attributeName="x" from="{bx - 4}" to="{bx + banner_w + 8}" begin="0.1s" dur="{banner_end:.2f}s" fill="freeze"/>'
        f'<animate attributeName="opacity" values="0;0.75;0.75;0" keyTimes="0;0.1;0.85;1" begin="0.1s" '
        f'dur="{banner_end:.2f}s" fill="freeze"/></rect>')

    # ---------- terminal session ----------
    y = BANNER_TOP + 5 * BH + 30   # first text baseline
    t = banner_end + 0.15
    cursor_moves = []                # (time, x, y)

    def line_top(baseline):
        return baseline - FS + 1

    # tagline
    tag = "information security student · pentest · network defense · secure development"
    parts.append(f'<g>{hidden_until(t)}{text(0, y, ">", C["green"], True)}{text(2, y, tag, C["dim"])}</g>')
    y += LH * 1.6
    t += 0.35

    clip_id = 0

    def prompt(command, t, y, type_step=0.06):
        nonlocal clip_id
        frame = [
            (0, "┌──(", C["green"], False), (4, "shellb1t@kali", C["blue"], True),
            (17, ")-[", C["green"], False), (20, "~", C["white"], True), (21, "]", C["green"], False),
        ]
        first = "".join(text(c, y, s, col, b) for c, s, col, b in frame)
        y2 = y + LH
        second = text(0, y2, "└─", C["green"]) + text(2, y2, "$", C["blue"], True)
        parts.append(f'<g>{hidden_until(t)}{first}{second}</g>')
        start_col = 4
        cursor_moves.append((t, PAD + start_col * CW, y2))
        if command:
            clip_id += 1
            cid = f"type{clip_id}"
            n = len(command)
            full = n * CW
            t_type = t + 0.35
            steps = ";".join(f"{k * CW:.1f}" for k in range(n + 1))
            defs.append(
                f'<clipPath id="{cid}"><rect x="{PAD + start_col * CW:.1f}" y="{line_top(y2) - 2:.1f}" '
                f'width="{full:.1f}" height="{LH:.1f}">'
                f'<set attributeName="width" to="0" begin="0s" dur="{t_type:.2f}s"/>'
                f'<animate attributeName="width" values="{steps}" calcMode="discrete" begin="{t_type:.2f}s" '
                f'dur="{(n + 1) * type_step:.2f}s" fill="freeze"/></rect></clipPath>')
            parts.append(f'<g clip-path="url(#{cid})">{text(start_col, y2, command, C["white"])}</g>')
            for k in range(1, n + 1):
                cursor_moves.append((t_type + k * type_step, PAD + (start_col + k) * CW, y2))
            t = t_type + (n + 1) * type_step + 0.25
        return t, y2 + LH

    def out(segments, t, y):
        body = "".join(text(c, y, s, col, b) for c, s, col, b in segments)
        parts.append(f'<g>{hidden_until(t)}{body}</g>')
        return y + LH

    # $ id
    t, y = prompt("id", t, y, type_step=0.09)
    y = out([(0, "uid=1337(shellb1t) gid=1337(infosec) groups=27(sudo),100(red-team),200(blue-team),300(dev)",
              C["text"], False)], t, y)
    t += 0.35
    y += LH * 0.5

    # $ sudo nmap ...
    t, y = prompt("sudo nmap -sV --open skills.local", t, y, type_step=0.045)
    y = out([(0, "Nmap scan report for skills.local (127.0.0.1)", C["dim"], False)], t, y)
    t += 0.55  # "scanning..."
    cols = (0, 10, 17, 27)
    y = out([(cols[0], "PORT", C["dim"], True), (cols[1], "STATE", C["dim"], True),
             (cols[2], "SERVICE", C["dim"], True), (cols[3], "VERSION", C["dim"], True)], t, y)
    for port, svc, ver in NMAP_ROWS:
        t += 0.14
        y = out([(cols[0], port, C["blue"], False), (cols[1], "open", C["green"], True),
                 (cols[2], svc, C["teal"], False), (cols[3], ver, C["text"], False)], t, y)
    t += 0.3
    y = out([(0, "Nmap done: 1 IP address (1 host up) scanned in 0.42 seconds", C["dim"], False)], t, y)
    t += 0.3
    y += LH * 0.5

    # final prompt with blinking cursor
    t, y = prompt("", t, y)
    t_final = t

    # ---------- cursor ----------
    fx, fy = cursor_moves[-1][1], cursor_moves[-1][2]
    first_t = cursor_moves[0][0]
    sets = "".join(
        f'<set attributeName="x" to="{x:.1f}" begin="{tm:.2f}s"/><set attributeName="y" to="{line_top(yy):.1f}" begin="{tm:.2f}s"/>'
        for tm, x, yy in cursor_moves)
    parts.append(
        f'<g>{hidden_until(first_t)}<rect x="{fx:.1f}" y="{line_top(fy):.1f}" width="{CW:.1f}" height="{FS + 3}" '
        f'fill="{C["white"]}" opacity="0.85">{sets}'
        f'<animate attributeName="opacity" values="0.85;0" calcMode="discrete" dur="1.1s" '
        f'begin="{first_t:.2f}s" repeatCount="indefinite"/></rect></g>')

    H = int(y - LH + 26)

    # ---------- window chrome ----------
    chrome = (
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="10" fill="{C["bg"]}" stroke="{C["border"]}"/>'
        f'<path d="M0.5 {BAR} V10.5 a10 10 0 0 1 10 -10 H{W - 10.5} a10 10 0 0 1 10 10 V{BAR} Z" fill="{C["bar"]}"/>'
        f'<line x1="0.5" y1="{BAR}" x2="{W - 0.5}" y2="{BAR}" stroke="{C["border"]}"/>'
        f'<circle cx="20" cy="17" r="5.5" fill="#f85149" opacity="0.85"/>'
        f'<circle cx="38" cy="17" r="5.5" fill="#d29922" opacity="0.85"/>'
        f'<circle cx="56" cy="17" r="5.5" fill="#3fb950" opacity="0.85"/>'
        f'<text x="{W / 2}" y="21.5" fill="{C["dim"]}" font-size="12" text-anchor="middle" font-family="{FONT}">shellb1t@kali: ~</text>'
    )

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'role="img" aria-labelledby="t d" xml:space="preserve">'
        f'<title id="t">ShellB1T terminal</title>'
        f'<desc id="d">Kali Linux style terminal with a SHELLB1T banner, the id command and a mock nmap scan '
        f'whose open ports list skills: Linux server administration, networking, pentest, SIEM, '
        f'programming, Docker and MySQL.</desc>'
        f'<defs>{"".join(defs)}</defs>'
        f'{chrome}'
        f'<g font-family="{FONT}" font-size="{FS}">{"".join(parts)}</g>'
        f'</svg>\n'
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(svg, encoding="utf-8")
    print(f"wrote {OUT} ({len(svg) / 1024:.1f} KB, {W}x{H}, animation ends at {t_final:.2f}s)")


if __name__ == "__main__":
    build()
