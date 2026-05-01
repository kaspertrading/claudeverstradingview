import json
from datetime import datetime, timezone
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D

DATA_PATH = Path(__file__).with_name("nq_m5_bars.json")
OUT_PATH = Path(r"C:\Users\jcornier\Desktop\nq_m5.png")

bars = json.loads(DATA_PATH.read_text())["bars"]

fig, (ax, axv) = plt.subplots(
    2, 1, figsize=(16, 9), sharex=True,
    gridspec_kw={"height_ratios": [4, 1], "hspace": 0.05},
)
fig.patch.set_facecolor("#0e1116")
for a in (ax, axv):
    a.set_facecolor("#0e1116")
    a.tick_params(colors="#cfd3dc")
    for s in a.spines.values():
        s.set_color("#3a4150")
    a.grid(True, color="#22272f", linewidth=0.6, zorder=0)

up = "#26a69a"
down = "#ef5350"

width = 0.7
for i, b in enumerate(bars):
    o, h, l, c = b["open"], b["high"], b["low"], b["close"]
    color = up if c >= o else down
    ax.add_line(Line2D([i, i], [l, h], color=color, linewidth=1.0, zorder=2))
    body_low = min(o, c)
    body_h = max(abs(c - o), 0.5)
    ax.add_patch(Rectangle(
        (i - width / 2, body_low), width, body_h,
        facecolor=color, edgecolor=color, linewidth=0.5, zorder=3,
    ))
    axv.bar(i, b["volume"], width=width, color=color, alpha=0.7, zorder=2)

ax.set_xlim(-1, len(bars))
lows = [b["low"] for b in bars]
highs = [b["high"] for b in bars]
pad = (max(highs) - min(lows)) * 0.05
ax.set_ylim(min(lows) - pad, max(highs) + pad)
ax.set_ylabel("Price", color="#cfd3dc")
axv.set_ylabel("Volume", color="#cfd3dc")

n = len(bars)
tick_idx = list(range(0, n, max(1, n // 8))) + [n - 1]
tick_idx = sorted(set(tick_idx))
labels = [datetime.fromtimestamp(bars[i]["time"], tz=timezone.utc).strftime("%m-%d %H:%M") for i in tick_idx]
axv.set_xticks(tick_idx)
axv.set_xticklabels(labels, rotation=0, color="#cfd3dc", fontsize=9)

first_bar_dt = datetime.fromtimestamp(bars[0]["time"], tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
last_bar_dt = datetime.fromtimestamp(bars[-1]["time"], tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
ax.set_title(
    f"BLACKBULL:USTEC.F  ·  M5  ·  {len(bars)} bars  ·  {first_bar_dt} → {last_bar_dt}",
    color="#e6e9ef", fontsize=12, pad=10,
)

OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT_PATH, dpi=130, facecolor=fig.get_facecolor(), bbox_inches="tight")
print(f"Saved {OUT_PATH}")
