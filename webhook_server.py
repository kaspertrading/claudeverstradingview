from flask import Flask, request, jsonify
import requests

app = Flask(__name__)

from telegram_config import TELEGRAM_TOKEN, TELEGRAM_CHAT_ID


def send_telegram(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "HTML"
    }
    response = requests.post(url, json=payload)
    return response.json()

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json(silent=True) or {}

    symbol = data.get("symbol", "XAUUSD")
    action = data.get("action", "")
    price = data.get("price", "")
    message = data.get("message", "")

    if message:
        text = f"📊 <b>Signal Trading</b>\n{message}"
    else:
        emoji = "🟢" if action.upper() == "BUY" else "🔴" if action.upper() == "SELL" else "⚪"
        text = (
            f"{emoji} <b>Signal {action.upper()} — {symbol}</b>\n"
            f"💰 Prix : {price}\n"
            f"📋 Setup SMC confirmé :\n"
            f"• Liquidité sweepée\n"
            f"• CHOCH confirmé\n"
            f"• Entrée sur IFVG/FVG/Englobante"
        )

    send_telegram(text)
    return jsonify({"status": "ok"}), 200

@app.route("/test", methods=["GET"])
def test():
    result = send_telegram("✅ Bot connecté ! Le serveur webhook fonctionne correctement.")
    return jsonify(result), 200

if __name__ == "__main__":
    print("🚀 Serveur webhook démarré sur le port 5000")
    print("📡 URL webhook : http://localhost:5000/webhook")
    app.run(host="0.0.0.0", port=5000)
