import time
import os
import atexit
import subprocess
import requests
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta, date
from zoneinfo import ZoneInfo

from telegram_config import TELEGRAM_TOKEN, TELEGRAM_CHAT_ID

SYMBOL           = "GC=F"
CHECK_INTERVAL   = 30   # secondes entre chaque vérification
SWEEP_EXPIRY_H   = 2    # un sweep est valide pendant 2h max
KZ_DAYS          = 3    # nombre de jours de killzones à charger

NY = ZoneInfo("America/New_York")

PID_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "smc_bot.pid")

# ── Instance unique ────────────────────────────────────────────────────────────
def kill_existing_instance():
    if os.path.exists(PID_FILE):
        try:
            with open(PID_FILE, "r") as f:
                old_pid = int(f.read().strip())
            if old_pid != os.getpid():
                subprocess.run(["taskkill", "/F", "/PID", str(old_pid)], capture_output=True)
                print(f"Ancienne instance (PID {old_pid}) arretee.")
                time.sleep(1)
        except (ValueError, FileNotFoundError):
            pass

def write_pid():
    with open(PID_FILE, "w") as f:
        f.write(str(os.getpid()))

def remove_pid():
    try:
        os.remove(PID_FILE)
    except FileNotFoundError:
        pass

kill_existing_instance()
write_pid()
atexit.register(remove_pid)

# ── État global ────────────────────────────────────────────────────────────────
last_sweep = None
alerted    = set()

# ── Telegram ───────────────────────────────────────────────────────────────────
def send_telegram(msg):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    try:
        r = requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": msg, "parse_mode": "HTML"}, timeout=10)
        print(f"  Telegram: {r.status_code}")
        return r.status_code == 200
    except Exception as e:
        print(f"  Telegram error: {e}")
        return False

# ── Données yfinance ───────────────────────────────────────────────────────────
def get_data(interval, period):
    try:
        df = yf.Ticker(SYMBOL).history(period=period, interval=interval)
        return df if not df.empty else None
    except Exception as e:
        print(f"  Data error [{interval}]: {e}")
        return None

# ── Killzones ICT (mêmes sessions que ICT Killzones & Pivots [TFO]) ───────────
# (nom, heure_début_NY, min_début, heure_fin_NY, min_fin, passe_minuit)
ICT_SESSIONS = [
    ("Asia",      20,  0,   0,  0, True ),   # 20:00–00:00 NY
    ("London",     2,  0,   5,  0, False),   # 02:00–05:00 NY
    ("NY_AM",      9, 30,  11,  0, False),   # 09:30–11:00 NY
    ("NY_Lunch",  12,  0,  13,  0, False),   # 12:00–13:00 NY
    ("NY_PM",     13, 30,  16,  0, False),   # 13:30–16:00 NY
]

def get_killzone_levels(df_m5, n_days=KZ_DAYS):
    """
    Calcule le High et Low de chaque killzone ICT pour les n_days derniers jours.
    Retourne une liste de niveaux avec leur session d'origine.
    """
    if df_m5 is None or df_m5.empty:
        return []

    df = df_m5.copy()
    # Assurer que l'index est timezone-aware en UTC puis convertir en NY
    if df.index.tzinfo is None:
        df.index = df.index.tz_localize("UTC")
    df.index = df.index.tz_convert(NY)

    now_ny = datetime.now(NY)
    levels = []

    for sess_name, sh, sm, eh, em, cross_midnight in ICT_SESSIONS:
        for days_ago in range(n_days):
            ref_date = (now_ny - timedelta(days=days_ago)).date()

            start_dt = datetime(ref_date.year, ref_date.month, ref_date.day,
                                sh, sm, tzinfo=NY)
            if cross_midnight:
                next_date = ref_date + timedelta(days=1)
                end_dt = datetime(next_date.year, next_date.month, next_date.day,
                                  eh, em, tzinfo=NY)
            else:
                end_dt = datetime(ref_date.year, ref_date.month, ref_date.day,
                                  eh, em, tzinfo=NY)

            # La session doit être terminée
            if end_dt > now_ny:
                continue

            mask = (df.index >= start_dt) & (df.index < end_dt)
            bars = df[mask]

            if len(bars) < 2:
                continue

            h = round(bars["High"].max(), 2)
            l = round(bars["Low"].min(),  2)

            levels.append({
                "session": sess_name,
                "days_ago": days_ago,
                "high": h,
                "low":  l,
                "label_h": f"{sess_name}.H ({ref_date})",
                "label_l": f"{sess_name}.L ({ref_date})",
            })

    return levels

# ── Détection sweep sur les 6 dernières barres M15 ────────────────────────────
def detect_killzone_sweep(df_m15, kz_levels):
    """
    BSL sweep : High > kz.high ET Close < kz.high  (prise de liquidité au-dessus)
    SSL sweep : Low  < kz.low  ET Close > kz.low   (prise de liquidité en-dessous)
    """
    for _, bar in df_m15.tail(6).iterrows():
        for kz in kz_levels:
            if bar["High"] > kz["high"] and bar["Close"] < kz["high"]:
                return {"direction": "BSL", "level": kz["high"], "session": kz["session"]}
            if bar["Low"] < kz["low"] and bar["Close"] > kz["low"]:
                return {"direction": "SSL", "level": kz["low"],  "session": kz["session"]}
    return None

# ── Scan FVG non-mitigés ───────────────────────────────────────────────────────
def scan_fvgs(df, direction):
    fvgs = []
    if df is None or len(df) < 3:
        return fvgs
    for i in range(len(df) - 2):
        c1, c3 = df.iloc[i], df.iloc[i + 2]
        if direction == "bullish" and c3["Low"] > c1["High"]:
            flo, fhi = c1["High"], c3["Low"]
            if not any(df.iloc[j]["Low"] <= flo for j in range(i + 3, len(df))):
                fvgs.append({"low": round(flo, 2), "high": round(fhi, 2)})
        elif direction == "bearish" and c1["Low"] > c3["High"]:
            flo, fhi = c3["High"], c1["Low"]
            if not any(df.iloc[j]["High"] >= fhi for j in range(i + 3, len(df))):
                fvgs.append({"low": round(flo, 2), "high": round(fhi, 2)})
    return fvgs

# ── Scan IFVG actifs ───────────────────────────────────────────────────────────
def scan_ifvgs(df, direction):
    ifvgs = []
    if df is None or len(df) < 5:
        return ifvgs
    for i in range(len(df) - 4):
        c1, c3 = df.iloc[i], df.iloc[i + 2]
        if direction == "bearish_ifvg" and c3["Low"] > c1["High"]:
            flo, fhi = c1["High"], c3["Low"]
            viol = next((j for j in range(i + 3, len(df)) if df.iloc[j]["Close"] < flo), None)
            if viol and not any(df.iloc[k]["Close"] > fhi for k in range(viol + 1, len(df))):
                ifvgs.append({"low": round(flo, 2), "high": round(fhi, 2)})
        elif direction == "bullish_ifvg" and c1["Low"] > c3["High"]:
            flo, fhi = c3["High"], c1["Low"]
            viol = next((j for j in range(i + 3, len(df)) if df.iloc[j]["Close"] > fhi), None)
            if viol and not any(df.iloc[k]["Close"] < flo for k in range(viol + 1, len(df))):
                ifvgs.append({"low": round(flo, 2), "high": round(fhi, 2)})
    return ifvgs

# ── Vérifie si le prix touche une zone ────────────────────────────────────────
def touches(p_high, p_low, zone_low, zone_high):
    return p_low <= zone_high and p_high >= zone_low

# ── Cycle principal ────────────────────────────────────────────────────────────
def check_all():
    global last_sweep, alerted

    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Verification...")

    df_m1  = get_data("1m",  "1d")
    df_m5  = get_data("5m",  "5d")
    df_m15 = get_data("15m", "5d")
    df_h1  = get_data("60m", "10d")

    if df_m1 is None or df_m15 is None or df_m5 is None:
        print("  Donnees insuffisantes.")
        return

    price  = df_m1["Close"].iloc[-1]
    p_high = df_m1["High"].iloc[-1]
    p_low  = df_m1["Low"].iloc[-1]
    print(f"  Prix : {price:.2f}$  | H={p_high:.2f}  L={p_low:.2f}")

    # ── Killzones ICT → liquidités ────────────────────────────────────────────
    kz_levels = get_killzone_levels(df_m5)
    print(f"  Killzones chargees : {len(kz_levels)} niveaux")

    sweep = detect_killzone_sweep(df_m15, kz_levels)

    if sweep:
        if last_sweep is None or abs(sweep["level"] - last_sweep["level"]) > 1.0:
            last_sweep = {
                "direction": sweep["direction"],
                "time":      datetime.now(),
                "level":     sweep["level"],
                "session":   sweep["session"],
            }
            alerted.clear()
            emoji = "🔴" if sweep["direction"] == "BSL" else "🟢"
            print(f"  Nouveau sweep {sweep['direction']} ({sweep['session']}) @ {sweep['level']:.2f}$")
            send_telegram(
                f"⚡ <b>LIQUIDITE SWEEPEE — XAUUSD</b>\n\n"
                f"{emoji} <b>{sweep['direction']} @ {sweep['level']:.2f}$</b>\n"
                f"📍 Session : <b>{sweep['session']}</b>\n"
                f"💰 Prix : {price:.2f}$\n\n"
                f"👁 Surveillance FVG/IFVG activee..."
            )

    # ── Sweep actif ? ─────────────────────────────────────────────────────────
    if last_sweep is None:
        print("  Aucun sweep actif.")
        return

    elapsed = datetime.now() - last_sweep["time"]
    if elapsed > timedelta(hours=SWEEP_EXPIRY_H):
        print(f"  Sweep expire ({int(elapsed.total_seconds()//60)} min).")
        return

    sd      = last_sweep["direction"]
    lvl     = last_sweep["level"]
    sess    = last_sweep["session"]
    min_ago = int(elapsed.total_seconds() // 60)
    print(f"  Sweep actif : {sd} ({sess}) @ {lvl:.2f}$ (il y a {min_ago} min)")

    if sd == "BSL":
        fvg_dir, ifvg_dir, signal, arrow = "bearish", "bearish_ifvg", "SHORT", "🔴"
    else:
        fvg_dir, ifvg_dir, signal, arrow = "bullish", "bullish_ifvg", "LONG",  "🟢"

    # ── Scanner les zones ─────────────────────────────────────────────────────
    zones = []
    for fvg  in scan_fvgs(df_m15, fvg_dir):    zones.append(("M15", "FVG",  fvg))
    for fvg  in scan_fvgs(df_h1,  fvg_dir):    zones.append(("H1",  "FVG",  fvg))
    for ifvg in scan_ifvgs(df_m1, ifvg_dir):   zones.append(("M1",  "IFVG", ifvg))
    for ifvg in scan_ifvgs(df_m5, ifvg_dir):   zones.append(("M5",  "IFVG", ifvg))

    print(f"  Zones {signal} : {len(zones)}")

    for (tf, zone_type, zone) in zones:
        key = (tf, zone_type, zone["low"], zone["high"])
        if key in alerted:
            continue
        if touches(p_high, p_low, zone["low"], zone["high"]):
            alerted.add(key)
            msg = (
                f"🎯 <b>ENTREE {signal} — XAUUSD</b>\n\n"
                f"{arrow} <b>Liquidite sweepee :</b> {sd} @ {lvl:.2f}$\n"
                f"📍 Session : <b>{sess}</b>\n"
                f"📦 <b>{zone_type} {tf} touche :</b>\n"
                f"   Zone : {zone['low']:.2f}$ → {zone['high']:.2f}$\n"
                f"💰 <b>Prix actuel :</b> {price:.2f}$\n"
                f"⏱ {min_ago} min apres le sweep\n\n"
                f"✅ Setup {signal} : {sess} + {zone_type}"
            )
            send_telegram(msg)
            print(f"  ALERTE : {signal} {zone_type} {tf} [{zone['low']:.2f} → {zone['high']:.2f}]")

# ── Démarrage ──────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("SMC Bot XAUUSD demarre")
    send_telegram(
        "🤖 <b>SMC Bot XAUUSD — Demarre</b>\n\n"
        "📡 Liquidites : <b>ICT Killzones</b>\n"
        "   Asia 20h-00h | London 02h-05h\n"
        "   NY AM 09h30-11h | NY Lunch 12h-13h | NY PM 13h30-16h\n\n"
        "📦 Zones d'entree : FVG M15/H1 + IFVG M1/M5\n"
        f"⏱ Check toutes les {CHECK_INTERVAL}s | Sweep valide {SWEEP_EXPIRY_H}h"
    )
    while True:
        try:
            check_all()
        except Exception as e:
            print(f"Erreur: {e}")
        time.sleep(CHECK_INTERVAL)
