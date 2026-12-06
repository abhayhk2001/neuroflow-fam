"""Render the NeuroFlow-FAM demo slides as 3840x2160 PNGs.

Usage:  python3 presentations/slides/build.py
Edit the CONFIG block (team names, measured voice trials) and re-run.
"""
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "src"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# ---------------------------------------------------------------- CONFIG ---
TEAM = ""  # e.g. "Ada Lovelace · Alan Turing · Grace Hopper"; empty hides it
# Measured ElevenLabs trials. None -> slide shows the target instead.
COMPLIANCE_B = 3     # passes (results/presentation-replies.jsonl)
COMPLIANCE_C = 3
TRIALS = 3           # replies logged per mode so far
LATENCY_MS = 298     # median Next -> first audio, n=8, range 266-450 ms
# ----------------------------------------------------------------------------

stew = json.loads((SRC / "assets" / "stew.json").read_text())

CSS = """
@import url(fonts.css);
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1920px;height:1080px;overflow:hidden;background:#fff}
body{font-family:'Urbanist',sans-serif;color:#111;position:relative}
.num{position:absolute;left:29px;top:26px;width:44px;height:44px;font:800 20px/44px 'Outfit';text-align:center}
.mark{position:absolute;left:821px;top:28px;width:373px;text-align:center;font:800 20px/40px 'Outfit';letter-spacing:.32em}
.kick{position:absolute;left:96px;font:700 22px/1 'Urbanist';letter-spacing:.24em;text-transform:uppercase}
h1{position:absolute;left:96px;font:800 84px/0.98 'Outfit';text-transform:uppercase;letter-spacing:-.01em}
.card{position:absolute;border-radius:28px;background:#CCDDFF}
.card.black{background:#111;color:#fff}
.card.white{background:#fff;border:2px solid #111}
.badge{position:absolute;width:56px;height:56px;border-radius:50%;background:#1F6BFF;color:#fff;font:800 22px/56px 'Outfit';text-align:center}
.ct{position:absolute;font:800 32px/1.1 'Outfit';text-transform:uppercase;letter-spacing:.01em}
.cb{position:absolute;font:400 30px/1.35 'Urbanist'}
.cb b{font-weight:800}
.pill{position:absolute;background:#111;color:#fff;border-radius:999px;font:700 22px/54px 'Urbanist';letter-spacing:.2em;text-align:center;height:54px}
.abs{position:absolute}
.blue{color:#1F6BFF}.orange{color:#FF7A1A}
"""


def page(n, body, extra_css=""):
    num = f'<div class="num">{n:02d}</div><div class="mark">NEUROFLOW</div>' if n > 1 else ""
    return f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}{extra_css}</style></head><body>{num}{body}</body></html>"


slides = {}

# 01 ----------------------------------------------------------------- TITLE
team = f'<div class="abs" style="left:152px;top:850px;width:1000px;font:600 24px/1.3 Urbanist;color:#111">{TEAM}</div>' if TEAM else ""
slides[1] = page(1, f"""
<div class="abs" style="inset:0;background:url(assets/head.jpg) center/cover"></div>
<div class="abs" style="left:96px;top:196px;width:1130px;height:700px;background:#F4F4F4;border-radius:32px"></div>
<div class="kick" style="left:150px;top:256px">NeuroHack Fall 2026 · Live demo</div>
<div class="abs" style="left:146px;top:312px;font:900 150px/1 Outfit;letter-spacing:-.02em">NEUROFLOW<br><span class="blue">-FAM</span></div>
<div class="abs" style="left:152px;top:636px;width:1000px;font:400 36px/1.3 Urbanist">A voice tutor that changes how it explains when your brain signals say you're struggling.</div>
<div class="pill" style="left:152px;top:788px;width:560px">ADAPTIVE VOICE · EEG · FAM</div>
{team}
""")

# 02 ---------------------------------------------------------------- PROBLEM
slides[2] = page(2, """
<div class="kick" style="top:98px">The problem</div>
<h1 style="top:142px;width:1500px">Spoken AI can't see you struggle</h1>
<div class="card" style="left:96px;top:421px;width:544px;height:433px"></div>
<div class="badge" style="left:132px;top:457px">01</div>
<div class="ct" style="left:132px;top:540px">The gap</div>
<div class="cb" style="left:132px;top:600px;width:472px">Speech can't be skimmed or reread. A tutor keeps one pace until you admit you're lost. Prior EEG-adaptive tutors (NeuroChat) adapt on-screen text.</div>
<div class="card" style="left:688px;top:421px;width:544px;height:433px"></div>
<div class="badge" style="left:724px;top:457px">02</div>
<div class="ct" style="left:724px;top:540px">The signal</div>
<div class="cb" style="left:724px;top:600px;width:472px">Frontal theta against temporal alpha tracks mental load, normalized to <b>your own baseline</b> so no button or survey is needed.</div>
<div class="card black" style="left:1280px;top:421px;width:544px;height:433px;overflow:hidden">
  <img src="assets/ring.png" style="position:absolute;left:230px;top:200px;width:420px;transform:rotate(-14deg)">
</div>
<div class="badge" style="left:1316px;top:457px">03</div>
<div class="ct" style="left:1316px;top:540px;color:#fff">Our answer</div>
<div class="cb" style="left:1316px;top:600px;width:300px;color:#fff">The <b>next</b> reply gets shorter, plainer and ends with a check, before you ask.</div>
<div class="abs" style="left:96px;top:930px;font:600 22px/1.3 Urbanist;color:#444">We do not claim better learning outcomes. That is untested. This is a prototype of the loop.</div>
""")

# 03 ----------------------------------------------------------- CLOSED LOOP
def node(x, n, title, lines, black=False):
    cls = "card black" if black else "card"
    col = "#fff" if black else "#111"
    return f"""
<div class="{cls}" style="left:{x}px;top:380px;width:384px;height:380px"></div>
<div class="badge" style="left:{x+30}px;top:412px">{n:02d}</div>
<div class="ct" style="left:{x+30}px;top:494px;color:{col};font-size:30px">{title}</div>
<div class="cb" style="left:{x+30}px;top:548px;width:326px;font-size:26px;color:{col}">{lines}</div>"""

arrow = lambda x: f'<svg class="abs" style="left:{x}px;top:566px" width="48" height="48" viewBox="0 0 48 48"><path d="M6 24h32M28 12l12 12-12 12" fill="none" stroke="#1F6BFF" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg>'
slides[3] = page(3, f"""
<div class="kick" style="top:98px">How it works</div>
<h1 style="top:142px;width:1700px">Sense. Decide. Adapt. Repeat.</h1>
{node(96, 1, "Signal", "Scripted load, or a STEW EEG recording replayed. Live headset is the stretch goal.")}
{arrow(484)}
{node(536, 2, "Load score", "θ/α power, z-scored to a baseline, smoothed. Only counted while the tutor is speaking.")}
{arrow(924)}
{node(976, 3, "Mode", "FastAPI picks A, B or C once per turn, with hysteresis. FAM can lower the thresholds.", True)}
{arrow(1364)}
{node(1416, 4, "Voice", "One <b>contextual update</b> sets the mode and next lesson segment. ElevenLabs speaks.")}
<svg class="abs" style="left:96px;top:790px" width="1728" height="110" viewBox="0 0 1728 110"><path d="M1608 0v70q0 20-20 20H140q-20 0-20-20V10" fill="none" stroke="#111" stroke-width="3" stroke-dasharray="3 10" stroke-linecap="round"/><path d="M104 28l16-18 16 18" fill="none" stroke="#111" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>
<div class="abs" style="left:560px;top:840px;width:800px;text-align:center;background:#fff;font:700 22px/1.2 Urbanist;letter-spacing:.2em;text-transform:uppercase">next reply is shaped by this one</div>
<div class="abs" style="left:96px;top:960px;font:600 22px/1.3 Urbanist;color:#444">Python · FastAPI · NumPy/SciPy  |  Next.js dashboard  |  ElevenLabs agent (eleven_flash_v2_5)</div>
""")

# 04 -------------------------------------------------------- LOAD ESTIMATOR
def lead(y, k, v):
    return f'<div class="abs" style="left:96px;top:{y}px;width:1130px;font:400 29px/1.35 Urbanist"><b style="font-weight:800">{k}</b> {v}</div>'

slides[4] = page(4, f"""
<div class="kick" style="top:180px">Load estimator</div>
<h1 style="top:224px;width:1180px">From raw EEG to one number</h1>
{lead(430, "Gate:", "only 2 s windows wholly inside confirmed tutor playback count.")}
{lead(520, "Clean:", "1–40 Hz band-pass, 60 Hz notch, reject any window beyond ±100 µV.")}
{lead(610, "Measure:", "Welch power. Theta from frontal AF3/AF4, alpha from temporal T7/T8.")}
{lead(700, "Normalize:", "z-score against the student's own 60 s rest baseline, then smooth.")}
<div class="card black" style="left:96px;top:830px;width:1130px;height:150px"></div>
<div class="abs" style="left:96px;top:830px;width:1130px;height:150px;display:flex;align-items:center;justify-content:center;font:800 46px Outfit;color:#fff;gap:34px">
  <span>L = ln( θ / α )</span><span style="color:#8DB4FF">→</span><span>z</span><span style="color:#8DB4FF">→</span><span>s = 0.4z + 0.6 s<sub style="font-size:.5em">prev</sub></span>
</div>
<img src="assets/ring.png" class="abs" style="left:1358px;top:0;width:562px;height:1080px;object-fit:cover">
""")

# 05 ------------------------------------------------------------------ MODES
slides[5] = page(5, """
<div class="kick" style="top:98px">Delivery modes</div>
<h1 style="top:142px;width:1700px">Three ways to say the same thing</h1>
<div class="card" style="left:96px;top:330px;width:544px;height:330px"></div>
<div class="badge" style="left:132px;top:362px">A</div>
<div class="ct" style="left:132px;top:440px">Standard</div>
<div class="cb" style="left:132px;top:490px;width:472px;font-size:28px">Full explanation in 3–4 sentences.</div>
<div class="card" style="left:688px;top:330px;width:544px;height:330px"></div>
<div class="badge" style="left:724px;top:362px;background:#FF7A1A">B</div>
<div class="ct" style="left:724px;top:440px">Scaffolded</div>
<div class="cb" style="left:724px;top:490px;width:472px;font-size:28px">At most two short sentences, plain words, pauses as punctuation.</div>
<div class="card black" style="left:1280px;top:330px;width:544px;height:330px"></div>
<div class="badge" style="left:1316px;top:362px;background:#fff;color:#111">C</div>
<div class="ct" style="left:1316px;top:440px;color:#fff">Recovery</div>
<div class="cb" style="left:1316px;top:490px;width:472px;font-size:28px;color:#fff">One explanatory sentence, then a short comprehension question.</div>
<div class="abs" style="left:96px;top:716px;font:700 22px/1 Urbanist;letter-spacing:.24em;text-transform:uppercase">Mode is set once per tutor turn, from the smoothed load</div>
<svg class="abs" style="left:96px;top:760px" width="1728" height="260" viewBox="0 0 1728 260">
  <rect x="0" y="40" width="1728" height="64" rx="32" fill="#EEF3FF"/>
  <rect x="0" y="40" width="738" height="64" rx="32" fill="#CCDDFF"/>
  <rect x="738" y="40" width="480" height="64" fill="#FFD3AE"/>
  <rect x="1218" y="40" width="510" height="64" rx="32" fill="#111"/>
  <rect x="1190" y="40" width="60" height="64" fill="#111"/>
  <text x="40" y="82" font-family="Outfit" font-weight="800" font-size="28" fill="#111">A · STANDARD</text>
  <text x="780" y="82" font-family="Outfit" font-weight="800" font-size="28" fill="#111">B · SCAFFOLDED</text>
  <text x="1262" y="82" font-family="Outfit" font-weight="800" font-size="28" fill="#fff">C · RECOVERY</text>
  <g font-family="Urbanist" font-weight="700" font-size="24" fill="#111" text-anchor="middle">
    <path d="M738 112v22M1218 112v22" stroke="#111" stroke-width="3"/>
    <text x="738" y="168">enter B ≥ 0.8</text><text x="738" y="200" font-weight="400">exit → A &lt; 0.6</text>
    <text x="1218" y="168">enter C ≥ 1.5</text><text x="1218" y="200" font-weight="400">exit → B &lt; 1.2</text>
  </g>
  <text x="0" y="24" font-family="Urbanist" font-weight="600" font-size="22" fill="#444">LOWER LOAD</text>
  <text x="1728" y="24" font-family="Urbanist" font-weight="600" font-size="22" fill="#444" text-anchor="end">HIGHER LOAD</text>
  <text x="0" y="248" font-family="Urbanist" font-weight="600" font-size="22" fill="#444">Hysteresis stops the tutor flickering between modes. Demo arc on scripted load: A → B → C → A.</text>
</svg>
""")

# 06 --------------------------------------------------------------------- FAM
features = ["High rate", "Long turn", "Dense jargon", "Low pause", "New concept"]
W = [[0, 0, 0], [0, 0, 0], [0, 0, 0.274], [0, 0, 0], [0, 0, 0]]
rows = ""
for r, f in enumerate(features):
    cells = ""
    for c in range(3):
        v = W[r][c]
        bg = f"rgba(31,107,255,{0.15 + v * 2.6:.2f})" if v else "#EEF3FF"
        col = "#fff" if v else "#56668A"
        cells += f'<div style="width:150px;height:62px;border-radius:14px;background:{bg};color:{col};font:800 26px/62px Outfit;text-align:center">{v:.2f}</div>'
    hl = "color:#1F6BFF;" if r == 2 else ""
    rows += f'<div style="display:flex;gap:12px;align-items:center;margin-bottom:12px"><div style="width:230px;font:700 26px Urbanist;{hl}">{f}</div>{cells}</div>'
head = "".join(f'<div style="width:150px;text-align:center;font:700 20px Urbanist;letter-spacing:.14em;text-transform:uppercase;color:#444">{t}</div>' for t in ["Stable", "Mild", "Overload"])
slides[6] = page(6, f"""
<div class="kick" style="top:98px">The FAM layer · optional toggle</div>
<h1 style="top:142px;width:1750px">A matrix that learns what overloads you</h1>
<div class="card white" style="left:96px;top:380px;width:760px;height:560px"></div>
<div class="abs" style="left:136px;top:410px;width:700px">
  <div style="display:flex;gap:12px;margin:0 0 14px 242px">{head}</div>
  {rows}
  <div style="font:400 24px/1.35 Urbanist;margin-top:26px;color:#111">After each turn: <b style="font-weight:800">W[:, state] += 0.15 · x · δ</b>. Weights decay 2% per turn. The overload column lowers next-turn thresholds by up to 0.5.</div>
</div>
<div class="card" style="left:904px;top:380px;width:430px;height:270px"></div>
<div class="ct" style="left:940px;top:410px;font-size:26px">FAM off</div>
<div class="abs" style="left:940px;top:458px;font:900 90px/1 Outfit">A</div>
<div class="cb" style="left:940px;top:572px;width:360px;font-size:25px">Load 0.60 is under the 0.80 threshold.</div>
<div class="card black" style="left:1394px;top:380px;width:430px;height:270px"></div>
<div class="ct" style="left:1430px;top:410px;font-size:26px;color:#fff">FAM on</div>
<div class="abs" style="left:1430px;top:458px;font:900 90px/1 Outfit;color:#FF9A4D">B</div>
<div class="cb" style="left:1430px;top:572px;width:360px;font-size:25px;color:#fff">Same 0.60 now beats <b>0.53</b>. It acts early.</div>
<div class="cb" style="left:904px;top:690px;width:920px;font-size:27px"><b>Scripted scenario:</b> three rising turns on dense-jargon segments taught W[jargon, overload] ≈ 0.29 (0.27 after two calm turns decay it). A planned jargon segment then lowers the B threshold from 0.80 to 0.53.</div>
<div class="abs" style="left:904px;top:840px;width:920px;font:600 22px/1.4 Urbanist;color:#444">Inspired by Gribkova et al. (UIUC) on associative matrices. Local, online, no backpropagation. Weights from replay or scripted data are illustrative.</div>
""")

# 07 ---------------------------------------------------------------- DEMO
def pin(x, y, n):
    return f'<div class="badge" style="left:{x}px;top:{y}px;width:48px;height:48px;font-size:20px;line-height:48px;border:3px solid #fff;box-shadow:0 4px 14px rgba(0,0,0,.35)">{n}</div>'

slides[7] = page(7, f"""
<div class="kick" style="top:98px">Live demo</div>
<h1 style="top:142px;width:1700px">Watch the tutor adapt</h1>
<div class="abs" style="left:96px;top:300px;width:1100px;height:740px;border-radius:28px;overflow:hidden;background:#10191E;box-shadow:0 18px 50px rgba(17,17,17,.25)">
  <img src="assets/dashboard.png" style="width:1100px;display:block">
</div>
{pin(79, 386, 1)}{pin(749, 386, 2)}{pin(79, 716, 3)}{pin(749, 716, 4)}
<div class="abs" style="left:1260px;top:300px;width:564px;font:400 28px/1.35 Urbanist">
  <div style="font:800 22px Urbanist;letter-spacing:.2em;text-transform:uppercase;margin-bottom:20px">On screen</div>
  <div style="margin-bottom:12px"><b class="blue" style="font-weight:800">1 Load trace</b> with live B and C thresholds</div>
  <div style="margin-bottom:12px"><b class="blue" style="font-weight:800">2 Delivery mode</b> and lesson segment</div>
  <div style="margin-bottom:12px"><b class="blue" style="font-weight:800">3 Tutor replies</b> with sentence counts</div>
  <div style="margin-bottom:34px"><b class="blue" style="font-weight:800">4 FAM heatmap</b> and on/off toggle</div>
  <div style="font:800 22px Urbanist;letter-spacing:.2em;text-transform:uppercase;margin-bottom:20px">Demo script</div>
  <div style="margin-bottom:10px">Connect voice, press <b style="font-weight:800">Next</b>.</div>
  <div style="margin-bottom:10px">Load rises: A → B → C → A.</div>
  <div style="margin-bottom:10px">Run the FAM scenario: A vs B.</div>
  <div>Stop the signal: back to A in 10 s.</div>
</div>
<div class="abs" style="left:96px;top:1048px;font:600 18px Urbanist;color:#666">Scripted load. Reply text replayed from logged tutor replies, not a live call.</div>
""")

# 08 -------------------------------------------------------------- EVIDENCE
pairs = [p for p in stew["pairs"] if p["rest"] is not None and p["task"] is not None]
lo = min(min(p["rest"], p["task"]) for p in pairs)
hi = max(max(p["rest"], p["task"]) for p in pairs)
cw, ch = 440, 150
sy = lambda v: 160 - (v - lo) / (hi - lo) * 150
lines = "".join(
    f'<line x1="30" y1="{sy(p["rest"]):.1f}" x2="{cw-30}" y2="{sy(p["task"]):.1f}" stroke="{"#1F6BFF" if p["task"] > p["rest"] else "#9FB4DA"}" stroke-width="2.4" stroke-opacity=".75"/>'
    for p in pairs
)
chart = f'<svg class="abs" style="left:122px;top:700px" width="{cw}" height="190" viewBox="0 0 {cw} 190">{lines}<text x="30" y="186" font-family="Urbanist" font-weight="700" font-size="20" fill="#111" text-anchor="middle">REST</text><text x="{cw-30}" y="186" font-family="Urbanist" font-weight="700" font-size="20" fill="#111" text-anchor="middle">TASK</text></svg>'

if COMPLIANCE_B is None or COMPLIANCE_C is None:
    comp = ('<div class="abs" style="left:1316px;top:560px;font:900 64px/1 Outfit;color:#fff">≥ 8 / 10</div>'
            '<div class="cb" style="left:1316px;top:640px;width:470px;font-size:25px;color:#fff">target per mode. Sentence-limit pass rate for B and C replies.</div>')
else:
    comp = (f'<div class="abs" style="left:1316px;top:545px;font:900 60px/1 Outfit;color:#fff">B {COMPLIANCE_B}/{TRIALS} · C {COMPLIANCE_C}/{TRIALS}</div>'
            '<div class="cb" style="left:1316px;top:625px;width:470px;font-size:25px;color:#fff">replies met the sentence limit. A first small run; target is 8 of 10 per mode.</div>')
lat = ("target &lt; 500 ms from Next to first audio" if LATENCY_MS is None else f"median {LATENCY_MS} ms Next to first audio (n=8, range 266–450 ms)")
slides[8] = page(8, f"""
<div class="kick" style="top:98px">Evidence</div>
<h1 style="top:142px;width:1700px">What we actually measured</h1>
<div class="card" style="left:96px;top:380px;width:544px;height:560px"></div>
<div class="ct" style="left:132px;top:414px;font-size:26px">Does the signal move?</div>
<div class="abs" style="left:132px;top:458px;font:900 100px/1 Outfit">30<span style="font-size:54px">/48</span></div>
<div class="cb" style="left:132px;top:572px;width:472px;font-size:24px;line-height:1.3">subjects show higher θ/α under task than at rest. 46 pairs had clean data.</div>
{chart}
<div class="card" style="left:688px;top:380px;width:544px;height:560px"></div>
<div class="ct" style="left:724px;top:414px;font-size:26px">Does the logic hold?</div>
<div class="abs" style="left:724px;top:458px;font:900 100px/1 Outfit">16<span style="font-size:54px">/16</span></div>
<div class="cb" style="left:724px;top:572px;width:472px;font-size:24px;line-height:1.3">automated tests pass.</div>
<div class="cb" style="left:724px;top:640px;width:472px;font-size:26px;line-height:1.5">Playback-interval gate<br>Hysteresis A→B→C→A<br>FAM weight 0.29, threshold 0.53<br>Short-turn pooling and reset<br>Replay playback gate, WebSocket</div>
<div class="card black" style="left:1280px;top:380px;width:544px;height:560px"></div>
<div class="ct" style="left:1316px;top:414px;font-size:26px;color:#fff">Does the voice obey?</div>
<div class="cb" style="left:1316px;top:470px;width:470px;font-size:24px;line-height:1.3;color:#fff">ElevenLabs agent, logged replies</div>
{comp}
<div class="abs" style="left:1316px;top:770px;width:470px;font:800 26px/1.3 Outfit;color:#FF9A4D">{lat}</div>
<div class="abs" style="left:96px;top:976px;width:1728px;font:600 20px/1.35 Urbanist;color:#444">STEW is a paired rest/task dataset, 14-channel EPOC at 128 Hz. A 30/48 split is modest, so the load score is a rough estimate, not a diagnostic.</div>
""")

# 09 ------------------------------------------------------------ ROBUSTNESS
slides[9] = page(9, """
<div class="kick" style="top:98px">Robustness &amp; honesty</div>
<h1 style="top:142px;width:1750px">Built to keep talking, honest about limits</h1>
<div class="card" style="left:96px;top:421px;width:880px;height:430px"></div>
<div class="badge" style="left:132px;top:457px">✓</div>
<div class="ct" style="left:210px;top:471px">What it handles</div>
<div class="cb" style="left:132px;top:555px;width:810px;font-size:28px;line-height:1.5">
  <b>Signal loss:</b> 10 s of silence returns to Mode A. The call continues.<br>
  <b>Dropped socket:</b> reconnects and resends segment and mode.<br>
  <b>Short turns:</b> too few clean windows pool into the next turn.<br>
  <b>Secrets:</b> the ElevenLabs key stays on the backend.</div>
<div class="card black" style="left:1024px;top:421px;width:800px;height:430px;overflow:hidden"></div>
<div class="badge" style="left:1060px;top:457px;background:#fff;color:#111">!</div>
<div class="ct" style="left:1138px;top:471px;color:#fff">What we don't claim</div>
<div class="cb" style="left:1060px;top:555px;width:730px;font-size:28px;line-height:1.5;color:#fff">
  Better learning outcomes. Untested.<br>
  Closed loop in replay. Recordings can't react to the tutor.<br>
  A precise load meter. It is a rough estimate.<br>
  Medical or accessibility use.</div>
""")

# 10 ------------------------------------------------------------ APPLICATIONS
slides[10] = page(10, """
<div class="kick" style="top:98px">Where it could go</div>
<h1 style="top:142px;width:1750px">Possible clinical uses</h1>
<div class="card" style="left:96px;top:400px;width:544px;height:430px"></div>
<div class="badge" style="left:132px;top:436px">01</div>
<div class="ct" style="left:132px;top:520px">Students with ADHD</div>
<div class="cb" style="left:132px;top:580px;width:472px;font-size:27px">Long spoken lessons are hard to hold. Shorter chunks and a check-in, triggered when estimated load rises.</div>
<div class="card" style="left:688px;top:400px;width:544px;height:430px"></div>
<div class="badge" style="left:724px;top:436px">02</div>
<div class="ct" style="left:724px;top:520px">Non-speaking users</div>
<div class="cb" style="left:724px;top:580px;width:472px;font-size:27px">The loop needs no speech from the learner. EEG and a <b>Next</b> button drive it, so people who cannot or prefer not to talk can still steer a voice tutor.</div>
<div class="card black" style="left:1280px;top:400px;width:544px;height:430px"></div>
<div class="badge" style="left:1316px;top:436px">03</div>
<div class="ct" style="left:1316px;top:520px;color:#fff">Rehab &amp; language</div>
<div class="cb" style="left:1316px;top:580px;width:472px;font-size:27px;color:#fff">Aphasia or brain-injury therapy and second-language listening, where pacing and plainer wording matter.</div>
<div class="abs" style="left:96px;top:890px;width:1728px;font:700 24px/1.4 Urbanist"><span class="blue">Not validated.</span> We have tested none of these groups. The load score is a rough estimate validated only on a public lab EEG dataset, and this is not a medical or diagnostic tool. Each use needs clinical study first.</div>
""")

# 11 ---------------------------------------------------------------- NEXT
slides[11] = page(11, f"""
<div class="kick" style="top:180px">What's next</div>
<h1 style="top:224px;width:1180px">From replay to a real brain in the loop</h1>
{lead(470, "Live EEG:", "Muse 2 or OpenBCI streamed through BrainFlow.")}
{lead(560, "Closed loop:", "test whether adaptation improves recall.")}
{lead(650, "Pacing:", "speed changes mid-call and an episodic memory of past high-load topics.")}
{lead(740, "Calibration:", "per-user baselines tuned on real sessions.")}
<div class="pill" style="left:96px;top:880px;width:420px">THANK YOU</div>
<div class="abs" style="left:550px;top:880px;font:600 24px/54px Urbanist">{TEAM or "NeuroFlow-FAM · NeuroHack Fall 2026"}</div>
<img src="assets/ring.png" class="abs" style="left:1358px;top:0;width:562px;height:1080px;object-fit:cover;transform:scaleX(-1)">
""")

# 11 -------------------------------------------------------------- REFERENCES
def ref(y, k, v):
    return f'<div style="margin-bottom:26px"><b style="font-weight:800">{k}</b> {v}</div>'

slides[12] = page(12, f"""
<div class="kick" style="top:98px">Appendix</div>
<h1 style="top:142px;width:1700px">References</h1>
<div class="abs" style="left:96px;top:320px;width:1728px;font:400 25px/1.35 Urbanist">{ref(330, "NeuroChat (2025).", "Neuroadaptive AI chatbot driven by an EEG engagement index on a Muse headband. arxiv.org/html/2503.07599v2")}
{ref(420, "Gribkova, Chowdhary &amp; Gillette (2024).", "Cognitive mapping and episodic memory emerge from simple associative learning rules. <i>Neurocomputing.</i> Inspiration for the FAM layer only.")}
{ref(510, "STEW dataset.", "Simultaneous Task EEG Workload data set: 48 subjects, 14-channel Emotiv EPOC, 128 Hz, rest and task. ieee-dataport.org/open-access/stew-simultaneous-task-eeg-workload-dataset")}
{ref(600, "EEG workload transfer study.", "Reports a 34.8-point gap between within- and cross-dataset accuracy. pmc.ncbi.nlm.nih.gov/articles/PMC13123318")}
{ref(690, "AI vs human newscasters (2023).", "Voice type and brain response, <i>Frontiers in Psychology.</i> frontiersin.org/articles/10.3389/fpsyg.2023.1243078")}
{ref(780, "ElevenLabs Agents.", "<i>contextual_update</i> client event and session overrides. elevenlabs.io/docs/agents-platform")}
{ref(870, "Tools.", "BrainFlow Muse 2 support (planned live source), SciPy signal processing, FastAPI, Next.js, Recharts.")}</div>
<div class="abs" style="left:96px;top:980px;font:600 20px/1.3 Urbanist;color:#444">FAM is inspired by, not a reimplementation of, the cited work. A provisional application number is not a granted patent.</div>
""")

# 12 ---------------------------------------------------------- AI DISCLOSURE
slides[13] = page(13, """
<div class="kick" style="top:98px">Appendix</div>
<h1 style="top:142px;width:1700px">AI disclosure</h1>
<div class="card" style="left:96px;top:380px;width:544px;height:520px"></div>
<div class="badge" style="left:132px;top:416px">01</div>
<div class="ct" style="left:132px;top:500px">In the product</div>
<div class="cb" style="left:132px;top:560px;width:472px;font-size:27px">The tutor's voice and wording come from an <b>ElevenLabs conversational agent</b>. Our code only tells it which delivery mode and lesson segment to use. The load score is plain signal processing, not a model.</div>
<div class="card" style="left:688px;top:380px;width:544px;height:520px"></div>
<div class="badge" style="left:724px;top:416px">02</div>
<div class="ct" style="left:724px;top:500px">In how we built it</div>
<div class="cb" style="left:724px;top:560px;width:472px;font-size:27px"><b>Claude Code</b> (Anthropic) helped write and refactor the backend, dashboard, tests and docs, and generated these slide images from our proposal template. The head and ring illustrations come from that template.</div>
<div class="card black" style="left:1280px;top:380px;width:544px;height:520px"></div>
<div class="badge" style="left:1316px;top:416px">03</div>
<div class="ct" style="left:1316px;top:500px;color:#fff">What stays human</div>
<div class="cb" style="left:1316px;top:560px;width:472px;font-size:27px;color:#fff">The team chose the idea and the sources, ran the tests and voice trials, and checked the numbers shown. Every claim here traces to code, logged results or a cited source.</div>
<div class="abs" style="left:96px;top:950px;font:600 22px/1.3 Urbanist;color:#444">AI-assisted output can contain errors. Please ask us about anything that looks off.</div>
""")

if __name__ == "__main__":
    for n, html in slides.items():
        f = SRC / f"slide-{n:02d}.html"
        f.write_text(html)
        out = HERE / f"slide-{n:02d}.png"
        subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", "--force-device-scale-factor=2",
                        "--window-size=1920,1080", "--virtual-time-budget=4000",
                        f"--screenshot={out}", f"file://{f}"], check=True, capture_output=True)
        print("wrote", out.name)
