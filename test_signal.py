import yfinance as yf
import requests
from datetime import datetime

from telegram_config import TELEGRAM_TOKEN, TELEGRAM_CHAT_ID


MAJOR_LIQUIDITY = {
    "BSL": [
        {"level": 4145.0, "label": "BSL MAJEUR — NYAM High"},
        {"level": 4097.0, "label": "BSL CLE — London Open High"},
        {"level": 4055.0, "label": "BSL — Swing High M15"},
    ],
    "SSL": [
        {"level": 4006.0, "label": "SSL CLE — London Open Low"},
        {"level": 3982.0, "label": "SSL — Asian Session Low"},
        {"level": 3959.0, "label": "SSL MAJEUR — Equal Lows"},
    ],
}

def send_telegram(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    r = requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "HTML"}, timeout=10)
    print(f"  Telegram status: {r.status_code}")
    return r.status_code == 200

print("Fetching data...")
df15 = yf.Ticker("GC=F").history(period="5d", interval="15m")
df1  = yf.Ticker("GC=F").history(period="1d",  interval="1m")
df3  = yf.Ticker("GC=F").history(period="2d",  interval="3m")

price = df1["Close"].iloc[-1]
print(f"Prix actuel : {price:.2f}$")

last  = df15.iloc[-1]
prev  = df15.iloc[-2]
print(f"M15 last  H={last['High']:.2f} L={last['Low']:.2f} C={last['Close']:.2f}")
print(f"M15 prev  H={prev['High']:.2f} L={prev['Low']:.2f} C={prev['Close']:.2f}")

sweep_found = False

# Check recent bars (last 3) for a sweep
for i in range(1, 4):
    bar  = df15.iloc[-i]
    pbar = df15.iloc[-i-1]

    for liq in MAJOR_LIQUIDITY["BSL"]:
        lv, lb = liq["level"], liq["label"]
        if bar["High"] > lv and bar["Close"] < lv and pbar["High"] < lv:
            print(f"BSL sweep detected: {lb} @ {lv} (bar -{i})")
            msg = (
                f"⚡️ <b>LIQUIDITE SWEEPEE — XAUUSD</b>\n\n"
                f"🔴 <b>BSL pris :</b> {lb}\n"
                f"📍 Niveau : <b>{lv:.2f}$</b>\n"
                f"💰 Prix actuel : {price:.2f}$\n\n"
                f"👁 Surveiller :\n"
                f"• CHOCH baissier en M1/M3\n"
                f"• IFVG ou FVG baissier M1/M3\n"
                f"• Setup SHORT en cours de formation"
            )
            send_telegram(msg)
            sweep_found = True

    for liq in MAJOR_LIQUIDITY["SSL"]:
        lv, lb = liq["level"], liq["label"]
        if bar["Low"] < lv and bar["Close"] > lv and pbar["Low"] > lv:
            print(f"SSL sweep detected: {lb} @ {lv} (bar -{i})")
            msg = (
                f"⚡️ <b>LIQUIDITE SWEEPEE — XAUUSD</b>\n\n"
                f"🟢 <b>SSL pris :</b> {lb}\n"
                f"📍 Niveau : <b>{lv:.2f}$</b>\n"
                f"💰 Prix actuel : {price:.2f}$\n\n"
                f"👁 Surveiller :\n"
                f"• CHOCH haussier en M1/M3\n"
                f"• IFVG ou FVG haussier M1/M3\n"
                f"• Setup LONG en cours de formation"
            )
            send_telegram(msg)
            sweep_found = True

if not sweep_found:
    print("Aucun sweep detecte sur les niveaux majeurs.")
    print("Envoi message de statut...")
    # Show recent highs/lows vs levels for debug
    for i in range(1, 4):
        bar = df15.iloc[-i]
        print(f"  M15[-{i}]: H={bar['High']:.2f} L={bar['Low']:.2f} C={bar['Close']:.2f}")
    send_telegram(
        f"📊 <b>Statut XAUUSD — {datetime.now().strftime('%H:%M')}</b>\n\n"
        f"💰 Prix : {price:.2f}$\n\n"
        f"Aucun sweep de liquidite majeure detecte pour l'instant.\n\n"
        f"🔴 BSL surveilles : 4055$ | 4097$ | 4145$\n"
        f"🟢 SSL surveilles : 4006$ | 3982$ | 3959$"
    )
