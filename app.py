# app.py
import os
import logging
from flask import Flask, request, jsonify
import requests

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("trading-webhook-bot")

app = Flask(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "8962621029:AAFfU508Sz7p000ByM60fMivSVwVnUHdjPk")
CHAT_ID = os.environ.get("CHAT_ID", "8527406704")
TELEGRAM_API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"


def send_telegram_message(text: str) -> bool:
    try:
        payload = {
            "chat_id": CHAT_ID,
            "text": text,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True,
        }
        response = requests.post(TELEGRAM_API_URL, json=payload, timeout=10)
        response.raise_for_status()
        return True
    except requests.exceptions.RequestException as e:
        logger.error(f"Telegram send failed: {e}")
        return False


def format_json_alert(data: dict) -> str:
    lines = ["🚨 *New Trading Alert* 🚨", ""]
    emoji_map = {
        "symbol": "📊", "ticker": "📊",
        "action": "⚡", "side": "⚡",
        "price": "💰",
        "quantity": "📦", "qty": "📦",
        "time": "⏰", "timestamp": "⏰",
        "strategy": "🧠",
        "message": "📝",
    }
    for key, value in data.items():
        emoji = emoji_map.get(key.lower(), "🔹")
        lines.append(f"{emoji} *{key.capitalize()}*: `{value}`")
    return "\n".join(lines)


def format_text_alert(text: str) -> str:
    return f"🚨 *New Trading Alert* 🚨\n\n📝 *Message*:\n`{text}`"


@app.route("/", methods=["GET"])
def home():
    return "Bot is running", 200


@app.route("/webhook", methods=["POST"])
def webhook():
    try:
        raw_data = request.get_data(as_text=True)

        if not raw_data or not raw_data.strip():
            logger.warning("Empty payload received")
            return jsonify({"status": "error", "message": "Empty payload"}), 400

        json_data = None
        try:
            json_data = request.get_json(force=True, silent=True)
        except Exception:
            json_data = None

        if isinstance(json_data, dict) and json_data:
            formatted_message = format_json_alert(json_data)
        else:
            formatted_message = format_text_alert(raw_data.strip())

        sent = send_telegram_message(formatted_message)

        if sent:
            return jsonify({"status": "success", "message": "Alert forwarded"}), 200
        else:
            return jsonify({"status": "error", "message": "Failed to send to Telegram"}), 502

    except Exception as e:
        logger.exception("Unhandled error in webhook")
        return jsonify({"status": "error", "message": str(e)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
