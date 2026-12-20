import base64, json, os, subprocess, sys, tempfile, urllib.request
from xml.sax.saxutils import escape
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, "assets", "fonts", "cabinet-grotesk-500.woff2")
SIZE, PAD, LINE, GAP, W = 18, 16, 24, 8, 560

SKY = {0: "clear skies", 1: "mostly clear skies", 2: "a few clouds", 3: "cloudy skies",
       45: "fog", 48: "fog", 51: "light drizzle", 53: "drizzle", 55: "heavy drizzle",
       61: "light rain", 63: "rain", 65: "heavy rain", 80: "rain showers", 81: "rain showers",
       82: "heavy showers", 95: "thunderstorms", 96: "thunderstorms", 99: "thunderstorms"}


def weather():
    url = ("https://api.open-meteo.com/v1/forecast?latitude=6.5244&longitude=3.3792"
           "&daily=temperature_2m_max,weather_code&timezone=Africa%2FLagos&forecast_days=1")
    try:
        d = json.load(urllib.request.urlopen(url, timeout=20))["daily"]
        c = round(d["temperature_2m_max"][0])
        return f"{c}°C ({round(c * 9 / 5 + 32)}°F) with {SKY.get(d['weather_code'][0], 'mixed skies')}"
    except Exception:
        return "warm and humid, as always"


MESSAGES = [
    ["Hi, I'm David."],
    ["I'm based in Lagos, Nigeria, where it's", f"{weather()} today."],
    ["I'm a software engineer. I build production", "systems end to end, from client apps to", "Go services and connected hardware."],
    ["Most of my work runs where failure is costly:", "payments, healthcare, and energy devices", "that have to keep working offline."],
    ["I also build open source developer tools,", "and I'm drawn to AI systems, developer", "infrastructure and performance work."],
    ["See what I've shipped at mobilebydavid.dev."],
]

font = TTFont(FONT)
cmap, hmtx, upm = font.getBestCmap(), font["hmtx"], font["head"].unitsPerEm


def width(text):
    return sum(hmtx[cmap[ord(c)]][0] if ord(c) in cmap else upm * 0.55 for c in text) / upm * SIZE


def subset(chars):
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "s.woff2")
        subprocess.run([sys.executable, "-m", "fontTools.subset", FONT, f"--text={''.join(sorted(chars))}",
                        "--flavor=woff2", f"--output-file={out}"], check=True)
        return base64.b64encode(open(out, "rb").read()).decode()


def typing(y):
    dots = "".join(
        f'<circle cx="{28 + i * 15}" cy="21" r="5" class="dot"><animate attributeName="opacity" '
        f'values="0.4;1;0.4" dur="1s" begin="{i * 0.2}s" repeatCount="indefinite"/></circle>'
        for i in range(3))
    return (f'<rect x="8" width="70" height="42" rx="21" class="bubble"/>'
            f'<circle cx="13" cy="33" r="7.5" class="bubble"/><circle cx="3.5" cy="42" r="3.5" class="bubble"/>{dots}')


body, css, y, t = [], [], 0, 0.0
for i, lines in enumerate(MESSAGES, 1):
    h = PAD * 2 + LINE * len(lines) - (LINE - SIZE) + 2
    w = max(width(l) for l in lines) + PAD * 2
    text = "".join(f'<text x="{PAD}" y="{PAD + SIZE - 3 + j * LINE}">{escape(l)}</text>' for j, l in enumerate(lines))
    body.append(f'<g transform="translate(10,{y})" class="typing-{i}">{typing(y)}</g>')
    body.append(f'<g transform="translate(10,{y})" class="msg-{i}"><rect width="{w:.0f}" height="{h}" rx="18" class="bubble"/>{text}</g>')
    css.append(f".typing-{i}{{opacity:0;animation:wait {t:.1f}s,blink 1.5s {t:.1f}s}}"
               f".msg-{i}{{opacity:0;animation:wait {t + 1.7:.1f}s,msg-{i} .25s {t + 1.7:.1f}s forwards}}"
               f"@keyframes msg-{i}{{0%{{opacity:0;transform:translate(10px,{y + 6}px)}}"
               f"100%{{opacity:1;transform:translate(10px,{y}px)}}}}")
    y += h + GAP
    t += 2.5

chars = set("".join("".join(m) for m in MESSAGES))
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{y}" viewBox="0 0 {W} {y}" fill="none">
<style>
@font-face{{font-family:CG;font-weight:500;src:url(data:font/woff2;base64,{subset(chars)}) format("woff2")}}
.bubble{{fill:#e9e9eb}}.dot{{fill:#8e8e93}}
text{{fill:#1c1c1e;font-family:CG,-apple-system,"Segoe UI",Helvetica,Arial,sans-serif;font-size:{SIZE}px;font-weight:500}}
@media (prefers-color-scheme:dark){{.bubble{{fill:#26252a}}.dot{{fill:#8e8e93}}text{{fill:#f2f2f7}}}}
@keyframes wait{{0%,100%{{opacity:0}}}}
@keyframes blink{{0%,100%{{opacity:0}}20%,85%{{opacity:1}}}}
{"".join(css)}
@media (prefers-reduced-motion:reduce){{[class^=typing]{{display:none}}[class^=msg]{{animation:none!important;opacity:1}}}}
</style>
{"".join(body)}
</svg>
'''
open(os.path.join(ROOT, "chat.svg"), "w").write(svg)
print("chat.svg", len(svg), "bytes,", y, "px tall")
