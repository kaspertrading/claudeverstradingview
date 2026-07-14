import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime

SYMBOL     = "GC=F"
SWING_LB   = 10    # barres H1 de chaque côté pour valider un swing
ENTRY_WIN  = 12    # fenêtre max (barres H1) pour trouver un FVG + entrée après le sweep
RR         = 2.0   # Risk:Reward — TP = risque * RR
FVG_MIN    = 0.5   # taille min FVG en $
MAX_BARS   = 100   # max barres pour attendre SL/TP

print("=" * 55)
print("  BACKTEST SMC — XAUUSD (H1) — 2 ANS")
print("=" * 55)

# ── Données ────────────────────────────────────────────────
print("\nTelechargement H1 (2 ans)...")
df = yf.Ticker(SYMBOL).history(period="2y", interval="1h")
df = df.dropna().reset_index()
df.columns = [c.lower() for c in df.columns]
n = len(df)
print(f"  {n} bougies | {df['datetime'].iloc[0].date()} au {df['datetime'].iloc[-1].date()}")

# ── Swing detection ────────────────────────────────────────
def is_swing_high(df, i, lb):
    if i < lb or i >= len(df) - lb:
        return False
    return df['high'].iloc[i] == df['high'].iloc[i - lb: i + lb + 1].max()

def is_swing_low(df, i, lb):
    if i < lb or i >= len(df) - lb:
        return False
    return df['low'].iloc[i] == df['low'].iloc[i - lb: i + lb + 1].min()

# Pre-calcul des swings
swing_highs = {}  # idx -> level
swing_lows  = {}
for i in range(SWING_LB, n - SWING_LB):
    if is_swing_high(df, i, SWING_LB):
        swing_highs[i] = df['high'].iloc[i]
    if is_swing_low(df, i, SWING_LB):
        swing_lows[i] = df['low'].iloc[i]

print(f"  {len(swing_highs)} swing highs | {len(swing_lows)} swing lows détectés")

# ── FVG detection dans une plage ───────────────────────────
def find_first_fvg(df, start, end, direction):
    for i in range(start, min(end, n - 2)):
        c1_h, c1_l = df['high'].iloc[i],     df['low'].iloc[i]
        c3_h, c3_l = df['high'].iloc[i + 2], df['low'].iloc[i + 2]
        if direction == 'bearish' and c1_l > c3_h:
            size = c1_l - c3_h
            if size >= FVG_MIN:
                return {'low': round(c3_h, 2), 'high': round(c1_l, 2), 'formed_at': i + 2}
        elif direction == 'bullish' and c3_l > c1_h:
            size = c3_l - c1_h
            if size >= FVG_MIN:
                return {'low': round(c1_h, 2), 'high': round(c3_l, 2), 'formed_at': i + 2}
    return None

# ── Simulation trade ───────────────────────────────────────
def simulate_trade(df, entry_bar, entry_price, sl, tp, direction):
    for k in range(entry_bar + 1, min(entry_bar + MAX_BARS, n)):
        h, l = df['high'].iloc[k], df['low'].iloc[k]
        if direction == 'short':
            if h >= sl:
                return 'LOSS', -(sl - entry_price)
            if l <= tp:
                return 'WIN', (entry_price - tp)
        else:
            if l <= sl:
                return 'LOSS', -(entry_price - sl)
            if h >= tp:
                return 'WIN', (tp - entry_price)
    return 'TIMEOUT', 0.0

# ── Boucle principale ──────────────────────────────────────
trades = []
used_sweeps = set()

for i in range(SWING_LB, n - ENTRY_WIN - MAX_BARS - 2):
    bar_h = df['high'].iloc[i]
    bar_l = df['low'].iloc[i]
    bar_c = df['close'].iloc[i]
    bar_dt = df['datetime'].iloc[i]

    # --- BSL sweep (swing high pris, close en dessous) → SHORT ---
    for sh_idx, sh_lvl in swing_highs.items():
        if sh_idx >= i:
            continue
        if (i - sh_idx) > 50:   # swing pas trop vieux (50h max)
            continue
        key = ('BSL', sh_idx, i)
        if key in used_sweeps:
            continue
        if bar_h > sh_lvl and bar_c < sh_lvl:
            used_sweeps.add(key)
            sl_price = round(sh_lvl + 2.0, 2)  # SL 2$ au-dessus du swing
            fvg = find_first_fvg(df, i + 1, i + ENTRY_WIN, 'bearish')
            if fvg is None:
                continue
            # Chercher entrée : prix touche le bas du FVG
            for j in range(fvg['formed_at'] + 1, min(i + ENTRY_WIN, n)):
                if df['high'].iloc[j] >= fvg['low']:
                    entry_price = fvg['low']
                    risk = sl_price - entry_price
                    if risk <= 0 or risk > 30:  # filtre risque aberrant
                        break
                    tp_price = round(entry_price - risk * RR, 2)
                    result, pnl = simulate_trade(df, j, entry_price, sl_price, tp_price, 'short')
                    trades.append({
                        'date': bar_dt.strftime('%Y-%m-%d'),
                        'direction': 'SHORT',
                        'sweep': f'BSL@{sh_lvl:.1f}',
                        'entry': entry_price,
                        'sl': sl_price,
                        'tp': tp_price,
                        'risk_$': round(risk, 2),
                        'pnl_$': round(pnl, 2),
                        'result': result,
                    })
                    break
            break  # un seul trade par barre de sweep

    # --- SSL sweep (swing low pris, close au-dessus) → LONG ---
    for sl_idx, sl_lvl in swing_lows.items():
        if sl_idx >= i:
            continue
        if (i - sl_idx) > 50:
            continue
        key = ('SSL', sl_idx, i)
        if key in used_sweeps:
            continue
        if bar_l < sl_lvl and bar_c > sl_lvl:
            used_sweeps.add(key)
            sl_price = round(sl_lvl - 2.0, 2)  # SL 2$ sous le swing
            fvg = find_first_fvg(df, i + 1, i + ENTRY_WIN, 'bullish')
            if fvg is None:
                continue
            for j in range(fvg['formed_at'] + 1, min(i + ENTRY_WIN, n)):
                if df['low'].iloc[j] <= fvg['high']:
                    entry_price = fvg['high']
                    risk = entry_price - sl_price
                    if risk <= 0 or risk > 30:
                        break
                    tp_price = round(entry_price + risk * RR, 2)
                    result, pnl = simulate_trade(df, j, entry_price, sl_price, tp_price, 'long')
                    trades.append({
                        'date': bar_dt.strftime('%Y-%m-%d'),
                        'direction': 'LONG',
                        'sweep': f'SSL@{sl_lvl:.1f}',
                        'entry': entry_price,
                        'sl': sl_price,
                        'tp': tp_price,
                        'risk_$': round(risk, 2),
                        'pnl_$': round(pnl, 2),
                        'result': result,
                    })
                    break
            break

# ── Résultats ──────────────────────────────────────────────
print("\n" + "=" * 55)
print("  RESULTATS")
print("=" * 55)

if not trades:
    print("Aucun trade déclenché.")
else:
    tdf = pd.DataFrame(trades)
    wins    = tdf[tdf['result'] == 'WIN']
    losses  = tdf[tdf['result'] == 'LOSS']
    timeout = tdf[tdf['result'] == 'TIMEOUT']

    total     = len(tdf)
    win_count = len(wins)
    loss_count= len(losses)
    win_rate  = win_count / total * 100
    total_pnl = tdf['pnl_$'].sum()
    avg_win   = wins['pnl_$'].mean()   if len(wins)   else 0
    avg_loss  = losses['pnl_$'].mean() if len(losses) else 0

    # Drawdown max
    equity = tdf['pnl_$'].cumsum()
    roll_max = equity.cummax()
    drawdown = equity - roll_max
    max_dd = drawdown.min()

    # Profit factor
    gross_profit = wins['pnl_$'].sum()
    gross_loss   = abs(losses['pnl_$'].sum())
    pf = gross_profit / gross_loss if gross_loss > 0 else float('inf')

    # Trades par direction
    shorts = tdf[tdf['direction'] == 'SHORT']
    longs  = tdf[tdf['direction'] == 'LONG']

    print(f"\nPeriode      : {tdf['date'].iloc[0]}  au  {tdf['date'].iloc[-1]}")
    print(f"Total trades : {total}")
    print(f"  SHORT      : {len(shorts)}  ({len(shorts[shorts['result']=='WIN'])} W / {len(shorts[shorts['result']=='LOSS'])} L)")
    print(f"  LONG       : {len(longs)}   ({len(longs[longs['result']=='WIN'])} W / {len(longs[longs['result']=='LOSS'])} L)")
    print(f"  Timeout    : {len(timeout)}")
    print()
    print(f"Taux de reussite : {win_rate:.1f}%")
    print(f"PnL total        : {total_pnl:+.2f}$")
    print(f"Gain moyen       : +{avg_win:.2f}$")
    print(f"Perte moyenne    : {avg_loss:.2f}$")
    print(f"Profit factor    : {pf:.2f}")
    print(f"Drawdown max     : {max_dd:.2f}$")
    print()

    # Par année
    tdf['year'] = pd.to_datetime(tdf['date']).dt.year
    print("PnL par annee :")
    for yr, grp in tdf.groupby('year'):
        wr = len(grp[grp['result']=='WIN']) / len(grp) * 100
        print(f"  {yr}  :  {grp['pnl_$'].sum():+.2f}$  ({wr:.0f}% win rate, {len(grp)} trades)")

    # 10 derniers trades
    print("\n10 derniers trades :")
    print(tdf[['date','direction','entry','sl','tp','risk_$','pnl_$','result']].tail(10).to_string(index=False))

    # Sauvegarde CSV
    csv_path = r"C:\Users\lukas\claudeverstradingview\backtest_results.csv"
    tdf.to_csv(csv_path, index=False)
    print(f"\nResultats sauvegardes : {csv_path}")

print("\n" + "=" * 55)

