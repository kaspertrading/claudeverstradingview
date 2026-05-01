import json
from datetime import datetime, timezone
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D

ROOT = Path(__file__).parent
BARS = json.loads((ROOT / "nq_m5_bars.json").read_text())["bars"]
LEVELS = json.loads((ROOT / "nq_m5_fibo_levels.json").read_text())["levels"]
OUT = Path(r"C:\Users\jcornier\Desktop\nq_m5_fibo.png")

STYLE = {
    "anchor":   {"color": "#f5d76e", "ls": "-",  "lw": 1.4, "alpha": 0.95},
    "retr":     {"color": "#5dade2", "ls": "--", "lw": 1.0, "alpha": 0.85},
    "ext":      {"color": "#e056fd", "ls": "--", "lw": 1.0, "alpha": 0.85},
    "midnight": {"color": "#bdc3c7", "ls": ":",  "lw": 1.0, "alpha": 0.75},
}

fig, (ax, axv) = plt.subplots(
    2, 1, figsize=(18, 10), sharex=True,
    gridspec_kw={"height_ratios": [4, 1], "hspace": 0.05},
)
fig.patch.set_facecolor("#0e1116")
for a in (ax, axv):
    a.set_facecolor("#0e1116")
    a.tick_params(colors="#cfd3dc")
    for s in a.spines.values():
        s.set_color("#3a4150")
    a.grid(True, color="#22272f", linewidth=0.6, zorder=0)

up, down = "#26a69a", "#ef5350"
width = 0.7
n = len(BARS)
for i, b in enumerate(BARS):
    o, h, l, c = b["open"], b["high"], b["low"], b["close"]
    color = up if c >= o else down
    ax.add_line(Line2D([i, i], [l, h], color=color, linewidth=1.0, zorder=2))
    body_h = max(abs(c - o), 0.5)
    ax.add_patch(Rectangle(
        (i - width / 2, min(o, c)), width, body_h,
        facecolor=color, edgecolor=color, linewidth=0.5, zorder=3,
    ))
    axv.bar(i, b["volume"], width=width, color=color, alpha=0.7, zorder=2)

x_right = n - 1 + 6
ax.set_xlim(-1, x_right)
axv.set_xlim(-1, x_right)

prices_in_view = [b["high"] for b in BARS] + [b["low"] for b in BARS] + [lv["price"] for lv in LEVELS]
ymin, ymax = min(prices_in_view), max(prices_in_view)
pad = (ymax - ymin) * 0.04
ax.set_ylim(ymin - pad, ymax + pad)

for lv in LEVELS:
    s = STYLE[lv["kind"]]
    ax.axhline(lv["price"], color=s["color"], linestyle=s["ls"],
               linewidth=s["lw"], alpha=s["alpha"], zorder=4)
    ax.text(
        x_right - 0.5, lv["price"], f' {lv["text"]} · {lv["price"]:.2f}',
        color=s["color"], fontsize=9, va="center", ha="right",
        bbox=dict(facecolor="#0e1116", edgecolor=s["color"], linewidth=0.6,
                  boxstyle="round,pad=0.25", alpha=0.85),
        zorder=5,
    )

ax.set_ylabel("Price", color="#cfd3dc")
axv.set_ylabel("Volume", color="#cfd3dc")

tick_idx = sorted(set(list(range(0, n, max(1, n // 8))) + [n - 1]))
labels = [datetime.fromtimestamp(BARS[i]["time"], tz=timezone.utc).strftime("%m-%d %H:%M") for i in tick_idx]
axv.set_xticks(tick_idx)
axv.set_xticklabels(labels, color="#cfd3dc", fontsize=9)

first = datetime.fromtimestamp(BARS[0]["time"], tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
last = datetime.fromtimestamp(BARS[-1]["time"], tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
ax.set_title(
    f"BLACKBULL:USTEC.F  ·  M5  ·  {n} bars  ·  JCO NY Amplitude Fibo  ·  {first} → {last}",
    color="#e6e9ef", fontsize=12, pad=10,
)

legend_handles = [
    Line2D([0], [0], color=STYLE["anchor"]["color"],   ls="-",  lw=1.4, label="Anchor (0% / 100%)"),
    Line2D([0], [0], color=STYLE["retr"]["color"],     ls="--", lw=1.0, label="Retracement"),
    Line2D([0], [0], color=STYLE["ext"]["color"],      ls="--", lw=1.0, label="Extension"),
    Line2D([0], [0], color=STYLE["midnight"]["color"], ls=":",  lw=1.0, label="Midnight NY"),
]
leg = ax.legend(handles=legend_handles, loc="upper left", facecolor="#0e1116",
                edgecolor="#3a4150", labelcolor="#cfd3dc", framealpha=0.9, fontsize=9)

OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT, dpi=130, facecolor=fig.get_facecolor(), bbox_inches="tight")
print(f"Saved {OUT}")
