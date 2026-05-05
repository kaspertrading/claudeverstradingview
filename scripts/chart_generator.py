"""
chart_generator.py — NQ Candlestick Chart Generator
Genere un graphique en chandeliers japonais theme clair (style TradingView)
avec les niveaux Fibo de l'indicateur JCO NY Amplitude Levels.
"""

import argparse
import json
from datetime import datetime, timezone

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.ticker import FuncFormatter
import numpy as np

# Couleurs JCO NY Amplitude Levels (source Pine)
FIBO_COLORS = {
    "0%":          {"color": "#FF9800", "style": "solid",  "lw": 1.5},
    "100%":        {"color": "#FF9800", "style": "solid",  "lw": 1.5},
    "38.2%":       {"color": "#F23645", "style": "solid",  "lw": 1.2},
    "50.0%":       {"color": "#1a7a1a", "style": "solid",  "lw": 1.2},
    "61.8%":       {"color": "#2962FF", "style": "solid",  "lw": 1.5},
    "78.6%":       {"color": "#9C27B0", "style": "solid",  "lw": 1.5},
    "127.2%":      {"color": "#787B86", "style": "dashed", "lw": 1.0},
    "161.8%":      {"color": "#787B86", "style": "dashed", "lw": 1.0},
    "200.0%":      {"color": "#787B86", "style": "dotted", "lw": 1.0},
    "Midnight NY": {"color": "#2962FF", "style": "dashed", "lw": 1.0},
}
DEFAULT_FIBO = {"color": "#787B86", "style": "dashed", "lw": 1.0}

# Opacite des lignes Fibo pour matcher l'affichage TV (transparence native)
FIBO_ALPHA = 0.6

COLOR_UP   = "#26A69A"
COLOR_DOWN = "#EF5350"
COLOR_WICK = "#555555"


def parse_bars(bars_json, days=2):
    """Parse le JSON des bougies, filtre weekend, garde les N derniers jours de trading."""
    bars = json.loads(bars_json)

    all_bars = []
    for b in bars:
        ts = datetime.fromtimestamp(b["ts"], tz=timezone.utc)
        if ts.weekday() < 5:  # 0=lun..4=ven
            all_bars.append((ts, b))

    if not all_bars:
        raise ValueError("Aucune bougie valide apres filtrage weekend.")

    # Garder les N derniers jours de trading distincts
    trading_days = sorted(set(ts.date() for ts, _ in all_bars))
    if days > 0 and len(trading_days) > days:
        cutoff = trading_days[-days]
        all_bars = [(ts, b) for ts, b in all_bars if ts.date() >= cutoff]

    timestamps = [ts for ts, _ in all_bars]
    opens  = np.array([b["open"]  for _, b in all_bars])
    highs  = np.array([b["high"]  for _, b in all_bars])
    lows   = np.array([b["low"]   for _, b in all_bars])
    closes = np.array([b["close"] for _, b in all_bars])

    return timestamps, opens, highs, lows, closes


def parse_levels(levels_json):
    if not levels_json:
        return []
    return json.loads(levels_json)


def parse_boxes(boxes_json):
    """Parse le JSON des zones (boxes) - format [{high, low}, ...] de data_get_pine_boxes."""
    if not boxes_json:
        return []
    return json.loads(boxes_json)


def draw_boxes(ax, boxes, x_min, x_max):
    """Dessine les zones supply/demand en gris transparent, etendues sur toute la largeur."""
    box_color = "#787B86"  # gris neutre TV

    for box in boxes:
        top = float(box.get("high", box.get("top", 0)))
        bot = float(box.get("low",  box.get("bottom", 0)))
        if top <= bot:
            continue

        # Rectangle gris semi-transparent etendu sur toute la zone visible
        rect = Rectangle(
            (x_min, bot),
            x_max - x_min,
            top - bot,
            facecolor=box_color,
            edgecolor=box_color,
            linewidth=0.5,
            alpha=0.15,
            zorder=1
        )
        ax.add_patch(rect)

        # Ligne mediane
        mid = (top + bot) / 2
        ax.plot([x_min, x_max], [mid, mid],
                color=box_color, linewidth=0.8, alpha=0.5,
                linestyle="-", zorder=2)


def draw_candlesticks(ax, indices, opens, highs, lows, closes):
    """Dessine les chandeliers en utilisant un index sequentiel (pas de gap weekend)."""
    width = 0.6  # largeur fixe en unites d'index

    for i in range(len(indices)):
        x = indices[i]
        o, h, l, c = opens[i], highs[i], lows[i], closes[i]
        color = COLOR_UP if c >= o else COLOR_DOWN
        body_bottom = min(o, c)
        body_height = abs(c - o) or (h - l) * 0.01 or 0.1

        rect = Rectangle(
            (x - width / 2, body_bottom), width, body_height,
            facecolor=color, edgecolor=color, linewidth=0.5, zorder=3
        )
        ax.add_patch(rect)
        ax.plot([x, x], [max(o, c), h], color=COLOR_WICK, linewidth=0.8, zorder=2)
        ax.plot([x, x], [l, min(o, c)], color=COLOR_WICK, linewidth=0.8, zorder=2)


EXTENSION_KEYS = (
    # Extensions au-delà du 100% (côté Day Low en HAUSSIÈRE / Day High en BAISSIÈRE)
    "127.2%", "161.8%", "200.0%",
    # Extensions au-delà du 0% (côté Day High en HAUSSIÈRE / Day Low en BAISSIÈRE)
    "-27.2%", "-61.8%", "-100%",
)


def draw_fibo_levels(ax, levels, x_max, price_range, hide_extensions=False):
    """Dessine les niveaux Fibo avec labels au-dessus de chaque ligne."""
    offset = price_range * 0.003

    for lvl in levels:
        label = lvl.get("label", "")
        price = float(lvl.get("price", 0))

        # Filtrer les labels "High" et "Low" qui doublonnent avec 0% et 100%
        label_lower = label.lower().strip()
        if label_lower.startswith("high") or label_lower.startswith("low"):
            continue

        # Filtrer les extensions Fibo hors range 0-100%
        if hide_extensions and any(ext in label for ext in EXTENSION_KEYS):
            continue

        # Extraire la cle Fibo en cherchant un match exact dans les tokens du label
        # Les labels TV ressemblent a "0% - 27540.07", "50.0% - 27441.7", "Midnight NY - 27522.82"
        cfg = None
        label_clean = label.strip()

        # Cas special : Midnight NY
        if "midnight" in label_clean.lower():
            cfg = FIBO_COLORS["Midnight NY"]
        else:
            # Tester les cles dans l'ordre du plus specifique au plus general
            # pour eviter que "0%" matche "50.0%" ou "200.0%"
            ordered_keys = ["200.0%", "161.8%", "127.2%", "78.6%", "61.8%", "50.0%", "38.2%", "100%", "0%"]
            for key in ordered_keys:
                # Matching strict : la cle doit etre suivie d'un espace, tiret, ou fin de chaine
                key_lower = key.lower()
                idx = label_clean.lower().find(key_lower)
                if idx >= 0:
                    end = idx + len(key_lower)
                    next_char = label_clean[end:end+1]
                    if next_char in ("", " ", "-", ".", "\t"):
                        cfg = FIBO_COLORS[key]
                        break

        if cfg is None:
            cfg = DEFAULT_FIBO

        linestyle = {"solid": "-", "dashed": "--", "dotted": ":"}.get(cfg["style"], "-")

        ax.axhline(
            y=price, color=cfg["color"], linewidth=cfg["lw"],
            linestyle=linestyle, alpha=FIBO_ALPHA, zorder=4
        )

        ax.text(
            x_max, price + offset,
            f"  {label}  {price:,.2f}",
            color=cfg["color"],
            fontsize=7.5,
            alpha=FIBO_ALPHA + 0.2,  # labels un peu plus opaques que les lignes
            fontweight="bold" if cfg["lw"] >= 1.5 else "normal",
            va="bottom",
            ha="left",
            zorder=5,
            clip_on=False
        )


def make_x_formatter(timestamps):
    """Cree un formatter qui mappe l'index sequentiel vers le timestamp correspondant."""
    def fmt(x, pos):
        i = int(round(x))
        if 0 <= i < len(timestamps):
            return timestamps[i].strftime("%m-%d %H:%M")
        return ""
    return fmt


def generate_chart(bars_json, levels_json, output_path, title="", days=2,
                   boxes_json="", timeframe="M5", hide_extensions=False):
    timestamps, opens, highs, lows, closes = parse_bars(bars_json, days=days)
    levels = parse_levels(levels_json)
    boxes  = parse_boxes(boxes_json)
    n = len(timestamps)

    # Index sequentiel — pas de gap weekend
    indices = np.arange(n)

    fig, ax = plt.subplots(figsize=(16, 9), facecolor="white")
    ax.set_facecolor("white")

    # Plage de prix (incluant levels et boxes pour le scaling)
    price_min = min(lows)
    price_max = max(highs)
    scaling_levels = [
        l for l in levels
        if not (hide_extensions and any(ext in l.get("label", "") for ext in EXTENSION_KEYS))
    ]
    if scaling_levels:
        all_prices = [float(l["price"]) for l in scaling_levels] + [price_min, price_max]
        price_min = min(all_prices)
        price_max = max(all_prices)
    if boxes:
        for b in boxes:
            top = float(b.get("high", b.get("top", price_max)))
            bot = float(b.get("low",  b.get("bottom", price_min)))
            price_min = min(price_min, bot)
            price_max = max(price_max, top)
    price_range = price_max - price_min or 1

    # Limites X (etendre marge droite seulement si on a des labels Fibo)
    x_min = -0.5
    x_max_chart = n - 0.5
    margin_right = n * 0.15 if levels else n * 0.02
    x_max_with_margin = x_max_chart + margin_right

    # Dessiner les boxes EN PREMIER (zorder=1, derriere les bougies)
    if boxes:
        draw_boxes(ax, boxes, x_min, x_max_with_margin)

    # Ensuite les chandeliers
    draw_candlesticks(ax, indices, opens, highs, lows, closes)

    # Puis les niveaux Fibo (par-dessus)
    if levels:
        draw_fibo_levels(ax, levels, x_max_chart, price_range, hide_extensions)

    ax.set_xlim(x_min, x_max_with_margin)
    padding = price_range * 0.05
    ax.set_ylim(price_min - padding, price_max + padding)

    # Formatter X : indices -> dates
    ax.xaxis.set_major_formatter(FuncFormatter(make_x_formatter(timestamps)))

    # Ticks reguliers sur l'axe X (environ 8-12 ticks)
    n_ticks = min(12, max(6, n // 25))
    tick_indices = np.linspace(0, n - 1, n_ticks, dtype=int)
    ax.set_xticks(tick_indices)

    plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha="right", fontsize=8)

    ax.grid(True, color="#E0E0E0", linewidth=0.5, linestyle="-", zorder=1)
    ax.set_axisbelow(True)

    for spine in ax.spines.values():
        spine.set_color("#CCCCCC")
        spine.set_linewidth(0.8)

    ax.tick_params(colors="#333333", labelsize=8)
    ax.yaxis.tick_right()
    ax.set_ylabel("")

    if not title:
        t_start = timestamps[0].strftime("%Y-%m-%d %H:%M")
        t_end   = timestamps[-1].strftime("%Y-%m-%d %H:%M")
        title = f"NQ . {timeframe} . {n} bars . {t_start} -> {t_end} UTC"

    ax.set_title(title, fontsize=11, color="#333333", pad=10, fontweight="bold")

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight",
                facecolor="white", edgecolor="none")
    plt.close()
    print(f"[OK] Chart saved -> {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="NQ Candlestick Chart Generator")
    parser.add_argument("--bars_json",   required=True,  help="JSON array of OHLCV bars")
    parser.add_argument("--levels_json", default="",     help="JSON array of Fibo levels (optional)")
    parser.add_argument("--boxes_json",  default="",     help="JSON array of zones/boxes (optional)")
    parser.add_argument("--output",      required=True,  help="Output PNG path")
    parser.add_argument("--title",       default="",     help="Chart title")
    parser.add_argument("--days",        default=2, type=int, help="Nb jours de trading a garder (0 = tous)")
    parser.add_argument("--timeframe",   default="M5",   help="Label du timeframe (M5, H4, D)")
    parser.add_argument("--hide_extensions", action="store_true",
                        help="Masquer les niveaux Fibo > 100% (127.2%, 161.8%, 200%)")
    args = parser.parse_args()

    generate_chart(args.bars_json, args.levels_json, args.output,
                   args.title, args.days, args.boxes_json, args.timeframe,
                   args.hide_extensions)

