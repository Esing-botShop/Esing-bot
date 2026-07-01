from flask import Flask, request
import requests
import os

app = Flask(__name__)
TOKEN = os.environ.get("TOKEN")

@app.route('/webhook', methods=['POST'])
def webhook():
    data = request.get_json()
    if data and 'message' in data:
        chat_id = data['message']['chat']['id']
        text = data['message'].get('text', '')
        if text == '/start':
            requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage",
                          json={"chat_id": chat_id, "text": "✅ Бот працює на Render!"})
    return "OK"

@app.route('/')
def home():
    webhook_url = "https://esing-bot.onrender.com/webhook"
    requests.post(f"https://api.telegram.org/bot{TOKEN}/setWebhook", json={"url": webhook_url})
    return "✅ Webhook встановлено!"

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)