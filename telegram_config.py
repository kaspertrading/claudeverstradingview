import json
import os

# Charge les identifiants Telegram depuis les variables d'environnement,
# sinon depuis telegram_config.json (non versionné — voir .gitignore).
_CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "telegram_config.json")


def _load():
    token = os.environ.get("TELEGRAM_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if token and chat_id:
        return token, chat_id
    if os.path.exists(_CONFIG_FILE):
        with open(_CONFIG_FILE, encoding="utf-8") as f:
            cfg = json.load(f)
        return cfg["telegram_token"], cfg["telegram_chat_id"]
    raise RuntimeError(
        "Identifiants Telegram introuvables : définissez TELEGRAM_TOKEN et "
        "TELEGRAM_CHAT_ID, ou créez telegram_config.json "
        '({"telegram_token": "...", "telegram_chat_id": "..."})'
    )


TELEGRAM_TOKEN, TELEGRAM_CHAT_ID = _load()
