from flask import Flask, request
import requests
import json
import sqlite3
import random
import string
import os
import xml.etree.ElementTree as ET
from datetime import datetime

app = Flask(__name__)

# ===== КОНФІГ (твої дані) =====
TOKEN = "8681688848:AAGbA2jUtEQJ_ZnI5OsK_LQurngQ20UopyI"
ADMINS = [7145104988, 5871082804]

# ===== РЕКВІЗИТИ БАНКІВ =====
PRIVATBANK_CARD = "4149 4993 XXXX XXXX"
PRIVATBANK_NAME = "Іван Іваненко"

SBERBANK_CARD = "5469 XXXX XXXX XXXX"
SBERBANK_NAME = "Иван Иванов"

# ===== КУРСИ ВАЛЮТ =====
def get_uah_to_rub():
    try:
        url = "https://www.cbr.ru/scripts/XML_daily.asp"
        response = requests.get(url, timeout=5)
        response.encoding = "windows-1251"
        root = ET.fromstring(response.text)
        for valute in root.findall("Valute"):
            char_code = valute.find("CharCode")
            if char_code is not None and char_code.text == "UAH":
                value = valute.find("Value")
                if value is not None:
                    rub_per_10_uah = float(value.text.replace(",", "."))
                    return round(rub_per_10_uah / 10, 4)
        return 1.75
    except:
        return 1.75

def get_uah_to_usd():
    try:
        url = "https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?json"
        response = requests.get(url, timeout=5)
        data = response.json()
        for item in data:
            if item.get("cc") == "USD":
                return round(float(item.get("rate")), 4)
        return 44.79
    except:
        return 44.79

def get_price_in_rub(uah_price):
    rate = get_uah_to_rub()
    return round(uah_price * rate, 2)

def get_price_in_usd(uah_price):
    rate = get_uah_to_usd()
    return round(uah_price / rate, 2)

# ===== БАЗА ДАНИХ =====
def init_db():
    conn = sqlite3.connect('shop.db')
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS certs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE,
        price INTEGER,
        type TEXT DEFAULT 'paid',
        status TEXT DEFAULT 'available'
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        username TEXT,
        cert_code TEXT,
        price INTEGER,
        currency TEXT DEFAULT 'uah',
        status TEXT DEFAULT 'waiting',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        first_name TEXT,
        referrer_id INTEGER,
        trial_used INTEGER DEFAULT 0,
        language TEXT DEFAULT 'ru',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS referrer_codes (
        user_id INTEGER PRIMARY KEY,
        code TEXT UNIQUE
    )''')
    
    conn.commit()
    conn.close()

init_db()

# ===== ДОДАЄМО БЕЗКОШТОВНІ СЕРТИФІКАТИ =====
def add_trial_certificates():
    conn = sqlite3.connect('shop.db')
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM certs WHERE type='free'")
    count = c.fetchone()[0]
    if count == 0:
        for _ in range(20):
            code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=16))
            try:
                c.execute("INSERT INTO certs (code, price, type, status) VALUES (?, 0, 'free', 'available')", (code,))
            except:
                pass
    conn.commit()
    conn.close()

add_trial_certificates()

# ===== МОВНІ ТЕКСТИ =====
TEXTS = {
    'ru': {
        'welcome': "🎮 *Добро пожаловать в магазин Esing!*\n\n🔗 Ваша реферальная ссылка:\n`https://t.me/ваш_бот?start={ref}`\n\n🛒 Нажмите «Купить сертификат»",
        'buy': "💰 *Выберите количество:*",
        'free': "🎁 *Ваш бесплатный сертификат:* `{code}`",
        'no_certs': "📭 *Нет сертификатов.*",
        'my_certs': "📜 *Ваши сертификаты:*\n\n",
        'referral': "👥 *Реферальная система*\n\n🔗 Ссылка: `https://t.me/ваш_бот?start={ref}`\n📊 Приглашено: {count}\n\n🎁 Ты и друг получаете по бесплатному сертификату!",
        'support': "📞 *Служба поддержки:*\n\nПо всем вопросам: @ваш_ник",
        'about': "ℹ️ *О магазине*\n\n📌 Продажа сертификатов Esing\n⏱ Работаем 24/7\n🇺🇦 ПриватБанк (UAH)\n🇷🇺 СберБанк (RUB)\n🇺🇸 USD\n🎁 Бесплатный сертификат за регистрацию",
        'lang_changed': "🌐 *Язык изменен на Русский*",
        'select_lang': "🌐 *Выберите язык / Оберіть мову:*",
        'main_menu': "🎮 *Главное меню*",
        'paid_confirm': "✅ *Оплата подтверждена!*\n\n🎫 Код: `{code}`",
        'already_used': "❌ *Вы уже использовали бесплатный сертификат.*",
        'no_free': "😞 *Бесплатные сертификаты закончились.*",
        'no_paid': "😞 *Нет сертификатов.*",
        'sold_out': "❌ *Сертификат уже продан!*",
        'choose_currency': "💳 *Выберите валюту для {price} грн:*"
    },
    'ua': {
        'welcome': "🎮 *Ласкаво просимо до магазину Esing!*\n\n🔗 Ваше реферальне посилання:\n`https://t.me/ваш_бот?start={ref}`\n\n🛒 Натисніть «Купити сертифікат»",
        'buy': "💰 *Виберіть кількість:*",
        'free': "🎁 *Ваш безкоштовний сертифікат:* `{code}`",
        'no_certs': "📭 *Немає сертифікатів.*",
        'my_certs': "📜 *Ваші сертифікати:*\n\n",
        'referral': "👥 *Реферальна система*\n\n🔗 Посилання: `https://t.me/ваш_бот?start={ref}`\n📊 Запрошено: {count}\n\n🎁 Ти та друг отримуєте по безкоштовному сертифікату!",
        'support': "📞 *Служба підтримки:*\n\nЗ усіх питань: @ваш_нік",
        'about': "ℹ️ *Про магазин*\n\n📌 Продаж сертифікатів Esing\n⏱ Працюємо 24/7\n🇺🇦 ПриватБанк (UAH)\n🇷🇺 СберБанк (RUB)\n🇺🇸 USD\n🎁 Безкоштовний сертифікат за реєстрацію",
        'lang_changed': "🌐 *Мову змінено на Українську*",
        'select_lang': "🌐 *Оберіть мову / Выберите язык:*",
        'main_menu': "🎮 *Головне меню*",
        'paid_confirm': "✅ *Оплата підтверджена!*\n\n🎫 Код: `{code}`",
        'already_used': "❌ *Ви вже використовували безкоштовний сертифікат.*",
        'no_free': "😞 *Безкоштовні сертифікати закінчилися.*",
        'no_paid': "😞 *Немає сертифікатів.*",
        'sold_out': "❌ *Сертифікат вже продано!*",
        'choose_currency': "💳 *Виберіть валюту для {price} грн:*"
    }
}

def get_lang(user_id):
    conn = sqlite3.connect('shop.db')
    c = conn.cursor()
    c.execute("SELECT language FROM users WHERE user_id=?", (user_id,))
    result = c.fetchone()
    conn.close()
    return result[0] if result else 'ru'

def set_lang(user_id, lang):
    conn = sqlite3.connect('shop.db')
    c = conn.cursor()
    c.execute("UPDATE users SET language=? WHERE user_id=?", (lang, user_id))
    conn.commit()
    conn.close()

def t(user_id, key, **kwargs):
    lang = get_lang(user_id)
    text = TEXTS.get(lang, TEXTS['ru']).get(key, TEXTS['ru'][key])
    return text.format(**kwargs) if kwargs else text

# ===== ФУНКЦІЇ БОТА =====
def send_message(chat_id, text, keyboard=None, parse_mode="Markdown"):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = {"chat_id": chat_id, "text": text, "parse_mode": parse_mode}
    if keyboard:
        data["reply_markup"] = json.dumps(keyboard)
    try:
        return requests.post(url, data=data).json()
    except:
        return None

def edit_message(chat_id, message_id, text, keyboard=None):
    url = f"https://api.telegram.org/bot{TOKEN}/editMessageText"
    data = {"chat_id": chat_id, "message_id": message_id, "text": text, "parse_mode": "Markdown"}
    if keyboard:
        data["reply_markup"] = json.dumps(keyboard)
    try:
        return requests.post(url, data=data).json()
    except:
        return None

def send_to_admins(text):
    for admin_id in ADMINS:
        send_message(admin_id, text)

def get_available_cert(price=0, cert_type='paid'):
    conn = sqlite3.connect('shop.db')
    c = conn.cursor()
    if cert_type == 'free':
        c.execute("SELECT code FROM certs WHERE status='available' AND type='free' LIMIT 1")
    else:
        c.execute("SELECT code FROM certs WHERE status='available' AND type='paid' AND price=? LIMIT 1", (price,))
    result = c.fetchone()
    conn.close()
    return result[0] if result else None

def mark_cert_sold(code, user_id, username, price, currency="uah"):
    conn = sqlite3.connect('shop.db')
    c = conn.cursor()
    c.execute("UPDATE certs SET status='sold' WHERE code=?", (code,))
    c.execute("INSERT INTO orders (user_id, username, cert_code, price, currency, status) VALUES (?, ?, ?, ?, ?, 'paid')",
              (user_id, username, code, price, currency))
    conn.commit()
    conn.close()

def get_stats():
    conn = sqlite3.connect('shop.db')
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM certs WHERE status='available' AND type='paid'")
    available = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM certs WHERE status='available' AND type='free'")
    free_available = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM orders WHERE status='paid'")
    sold = c.fetchone()[0]
    c.execute("SELECT SUM(price) FROM orders WHERE status='paid'")
    total = c.fetchone()[0] or 0
    conn.close()
    return available, free_available, sold, total

def is_admin(user_id):
    return user_id in ADMINS

def get_or_create_referral_code(user_id):
    conn = sqlite3.connect('shop.db')
    c = conn.cursor()
    c.execute("SELECT code FROM referrer_codes WHERE user_id=?", (user_id,))
    result = c.fetchone()
    if result:
        conn.close()
        return result[0]
    
    code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
    c.execute("INSERT INTO referrer_codes (user_id, code) VALUES (?, ?)", (user_id, code))
    conn.commit()
    conn.close()
    return code

def get_user_by_referral_code(code):
    conn = sqlite3.connect('shop.db')
    c = conn.cursor()
    c.execute("SELECT user_id FROM referrer_codes WHERE code=?", (code,))
    result = c.fetchone()
    conn.close()
    return result[0] if result else None

def can_use_trial(user_id):
    conn = sqlite3.connect('shop.db')
    c = conn.cursor()
    c.execute("SELECT trial_used FROM users WHERE user_id=?", (user_id,))
    result = c.fetchone()
    conn.close()
    return result is None or result[0] == 0

def use_trial(user_id):
    conn = sqlite3.connect('shop.db')
    c = conn.cursor()
    c.execute("UPDATE users SET trial_used=1 WHERE user_id=?", (user_id,))
    conn.commit()
    conn.close()

# ===== КЛАВІАТУРИ =====
def main_menu(user_id):
    lang = get_lang(user_id)
    return {
        "inline_keyboard": [
            [{"text": "🛒 Купить сертификат" if lang == 'ru' else "🛒 Купити сертифікат", "callback_data": "buy"}],
            [{"text": "🎁 Получить бесплатный" if lang == 'ru' else "🎁 Отримати безкоштовний", "callback_data": "free_trial"}],
            [{"text": "📜 Мои сертификаты" if lang == 'ru' else "📜 Мої сертифікати", "callback_data": "my"}],
            [{"text": "👥 Реферальная система" if lang == 'ru' else "👥 Реферальна система", "callback_data": "referral"}],
            [{"text": "📞 Поддержка" if lang == 'ru' else "📞 Підтримка", "callback_data": "support"}],
            [{"text": "ℹ️ О магазине" if lang == 'ru' else "ℹ️ Про магазин", "callback_data": "about"}],
            [{"text": "🌐 Язык / Мова", "callback_data": "lang"}]
        ]
    }

def price_menu(user_id):
    lang = get_lang(user_id)
    return {
        "inline_keyboard": [
            [{"text": "1 шт - 100 грн", "callback_data": "buy_100"}],
            [{"text": "3 шт - 250 грн", "callback_data": "buy_250"}],
            [{"text": "5 шт - 400 грн", "callback_data": "buy_400"}],
            [{"text": "10 шт - 700 грн", "callback_data": "buy_700"}],
            [{"text": "◀️ Назад" if lang == 'ru' else "◀️ Назад", "callback_data": "back"}]
        ]
    }

def currency_menu(price, user_id):
    lang = get_lang(user_id)
    rub_price = get_price_in_rub(price)
    usd_price = get_price_in_usd(price)
    return {
        "inline_keyboard": [
            [{"text": f"🇺🇦 {price} грн (ПриватБанк)", "callback_data": f"pay_uah_{price}"}],
            [{"text": f"🇷🇺 {rub_price} руб (СберБанк)", "callback_data": f"pay_rub_{price}"}],
            [{"text": f"🇺🇸 {usd_price} USD", "callback_data": f"pay_usd_{price}"}],
            [{"text": "◀️ Назад" if lang == 'ru' else "◀️ Назад", "callback_data": "back"}]
        ]
    }

def lang_menu():
    return {
        "inline_keyboard": [
            [{"text": "🇷🇺 Русский", "callback_data": "lang_ru"}],
            [{"text": "🇺🇦 Українська", "callback_data": "lang_ua"}],
            [{"text": "◀️ Назад", "callback_data": "back"}]
        ]
    }

def admin_menu(user_id):
    lang = get_lang(user_id)
    return {
        "inline_keyboard": [
            [{"text": "📊 Статистика" if lang == 'ru' else "📊 Статистика", "callback_data": "admin_stats"}],
            [{"text": "➕ Добавить сертификаты" if lang == 'ru' else "➕ Додати сертифікати", "callback_data": "admin_add"}],
            [{"text": "📋 Заказы" if lang == 'ru' else "📋 Замовлення", "callback_data": "admin_orders"}],
            [{"text": "👥 Админы" if lang == 'ru' else "👥 Адміни", "callback_data": "admin_admins"}],
            [{"text": "◀️ Назад" if lang == 'ru' else "◀️ Назад", "callback_data": "back"}]
        ]
    }

# ===== ОБРОБНИК ПОВІДОМЛЕНЬ =====
@app.route('/webhook', methods=['POST'])
def webhook():
    data = request.get_json()
    if not data:
        return "OK", 200
    
    if "message" in data:
        msg = data["message"]
        chat_id = msg["chat"]["id"]
        user_id = msg["from"]["id"]
        username = msg["from"].get("username", "Unknown")
        first_name = msg["from"].get("first_name", "")
        text = msg.get("text", "")
        
        # Перевіряємо реферальний код
        referrer_id = None
        if text and len(text) > 4:
            ref_user_id = get_user_by_referral_code(text)
            if ref_user_id and ref_user_id != user_id:
                referrer_id = ref_user_id
        
        # Зберігаємо користувача
        conn = sqlite3.connect('shop.db')
        c = conn.cursor()
        c.execute("SELECT user_id FROM users WHERE user_id=?", (user_id,))
        exists = c.fetchone()
        
        if not exists:
            c.execute("INSERT INTO users (user_id, username, first_name, referrer_id, trial_used, language) VALUES (?, ?, ?, ?, 0, 'ru')",
                      (user_id, username, first_name, referrer_id))
            if referrer_id:
                free_cert = get_available_cert(cert_type='free')
                if free_cert:
                    mark_cert_sold(free_cert, user_id, username, 0, "free")
                    send_message(user_id, t(user_id, 'free', code=free_cert))
                
                bonus_cert = get_available_cert(cert_type='free')
                if bonus_cert:
                    mark_cert_sold(bonus_cert, referrer_id, "", 0, "free")
                    send_message(referrer_id, t(referrer_id, 'free', code=bonus_cert))
        
        conn.commit()
        conn.close()
        
        if text == "/start":
            ref_code = get_or_create_referral_code(user_id)
            send_message(chat_id, t(user_id, 'welcome', ref=ref_code), main_menu(user_id))
        
        elif text == "/admin" and is_admin(user_id):
            send_message(chat_id, "👑 *Админ-панель*", admin_menu(user_id))
        
        elif text == "/stats" and is_admin(user_id):
            available, free_available, sold, total = get_stats()
            send_message(chat_id, 
                f"📊 *Статистика*\n\n"
                f"✅ Платных: {available}\n"
                f"🎁 Бесплатных: {free_available}\n"
                f"💰 Продано: {sold}\n"
                f"💵 На сумму: {total} грн"
            )
        
        elif text.startswith("/add_certs") and is_admin(user_id):
            try:
                _, price, count = text.split()
                price = int(price)
                count = int(count)
                conn = sqlite3.connect('shop.db')
                c = conn.cursor()
                for _ in range(count):
                    code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=16))
                    try:
                        c.execute("INSERT INTO certs (code, price, type, status) VALUES (?, ?, 'paid', 'available')", (code, price))
                    except:
                        pass
                conn.commit()
                conn.close()
                send_message(chat_id, f"✅ Добавлено {count} сертификатов по {price} грн")
                send_to_admins(f"🔔 Админ добавил {count} сертификатов по {price} грн")
            except:
                send_message(chat_id, "❌ Используй: /add_certs <цена> <количество>")
    
    elif "callback_query" in data:
        callback = data["callback_query"]
        chat_id = callback["message"]["chat"]["id"]
        message_id = callback["message"]["message_id"]
        user_id = callback["from"]["id"]
        username = callback["from"].get("username", "Unknown")
        data_callback = callback["data"]
        
        # ===== ВИБІР МОВИ =====
        if data_callback == "lang":
            edit_message(chat_id, message_id, t(user_id, 'select_lang'), lang_menu())
        
        elif data_callback == "lang_ru":
            set_lang(user_id, 'ru')
            ref_code = get_or_create_referral_code(user_id)
            edit_message(chat_id, message_id, t(user_id, 'lang_changed') + "\n\n" + t(user_id, 'welcome', ref=ref_code), main_menu(user_id))
        
        elif data_callback == "lang_ua":
            set_lang(user_id, 'ua')
            ref_code = get_or_create_referral_code(user_id)
            edit_message(chat_id, message_id, t(user_id, 'lang_changed') + "\n\n" + t(user_id, 'welcome', ref=ref_code), main_menu(user_id))
        
        elif data_callback == "back":
            ref_code = get_or_create_referral_code(user_id)
            edit_message(chat_id, message_id, t(user_id, 'main_menu') + "\n\n🔗 " + ("Ссылка:" if get_lang(user_id) == 'ru' else "Посилання:") + f" `https://t.me/ваш_бот?start={ref_code}`", main_menu(user_id))
        
        elif data_callback == "buy":
            edit_message(chat_id, message_id, t(user_id, 'buy'), price_menu(user_id))
        
        elif data_callback == "free_trial":
            if not can_use_trial(user_id):
                edit_message(chat_id, message_id, t(user_id, 'already_used'), main_menu(user_id))
                return
            free_cert = get_available_cert(cert_type='free')
            if not free_cert:
                edit_message(chat_id, message_id, t(user_id, 'no_free'), main_menu(user_id))
                return
            mark_cert_sold(free_cert, user_id, username, 0, "free")
            use_trial(user_id)
            edit_message(chat_id, message_id, t(user_id, 'free', code=free_cert), main_menu(user_id))
        
        elif data_callback == "my":
            conn = sqlite3.connect('shop.db')
            c = conn.cursor()
            c.execute("SELECT cert_code, price, status FROM orders WHERE user_id=? ORDER BY id DESC", (user_id,))
            orders = c.fetchall()
            conn.close()
            if not orders:
                edit_message(chat_id, message_id, t(user_id, 'no_certs'), main_menu(user_id))
                return
            text = t(user_id, 'my_certs')
            for code, price, status in orders:
                if price == 0:
                    text += f"🎁 `{code}` - " + ("Бесплатный" if get_lang(user_id) == 'ru' else "Безкоштовний") + "\n"
                else:
                    text += f"✅ `{code}` - {price} грн\n"
            edit_message(chat_id, message_id, text, main_menu(user_id))
        
        elif data_callback == "referral":
            ref_code = get_or_create_referral_code(user_id)
            conn = sqlite3.connect('shop.db')
            c = conn.cursor()
            c.execute("SELECT COUNT(*) FROM users WHERE referrer_id=?", (user_id,))
            referrals = c.fetchone()[0]
            conn.close()
            edit_message(chat_id, message_id, t(user_id, 'referral', ref=ref_code, count=referrals), main_menu(user_id))
        
        elif data_callback == "support":
            edit_message(chat_id, message_id, t(user_id, 'support'), main_menu(user_id))
        
        elif data_callback == "about":
            edit_message(chat_id, message_id, t(user_id, 'about'), main_menu(user_id))
        
        elif data_callback.startswith("buy_"):
            price = int(data_callback.split("_")[1])
            if not get_available_cert(price):
                edit_message(chat_id, message_id, t(user_id, 'no_paid'), main_menu(user_id))
                return
            edit_message(chat_id, message_id, t(user_id, 'choose_currency', price=price), currency_menu(price, user_id))
        
        elif data_callback.startswith("pay_"):
            parts = data_callback.split("_")
            currency = parts[1]
            price = int(parts[2])
            cert_code = get_available_cert(price)
            if not cert_code:
                edit_message(chat_id, message_id, t(user_id, 'sold_out'), main_menu(user_id))
                return
            
            keyboard = {
                "inline_keyboard": [
                    [{"text": "✅ Я оплатил!" if get_lang(user_id) == 'ru' else "✅ Я оплатив!", "callback_data": f"confirm_{price}_{cert_code}_{currency}"}],
                    [{"text": "❌ Отмена" if get_lang(user_id) == 'ru' else "❌ Скасувати", "callback_data": "back"}]
                ]
            }
            
            if currency == "uah":
                text = f"💳 *Оплата {price} грн (ПриватБанк)*\n\nКарта: `{PRIVATBANK_CARD}`\nПолучатель: *{PRIVATBANK_NAME}*"
            elif currency == "rub":
                rub_price = get_price_in_rub(price)
                text = f"💳 *Оплата {rub_price} руб (СберБанк)*\n\nКарта: `{SBERBANK_CARD}`\nПолучатель: *{SBERBANK_NAME}*"
            else:
                usd_price = get_price_in_usd(price)
                text = f"💳 *Оплата {usd_price} USD*\n\nКарта: `4111 1111 1111 1111`\nПолучатель: *Ivan*"
            
            edit_message(chat_id, message_id, text, keyboard)
        
        elif data_callback.startswith("confirm_"):
            parts = data_callback.split("_")
            price = int(parts[1])
            cert_code = parts[2]
            currency = parts[3]
            
            conn = sqlite3.connect('shop.db')
            c = conn.cursor()
            c.execute("SELECT status FROM certs WHERE code=?", (cert_code,))
            status = c.fetchone()
            conn.close()
            
            if not status or status[0] != "available":
                edit_message(chat_id, message_id, t(user_id, 'sold_out'), main_menu(user_id))
                return
            
            mark_cert_sold(cert_code, user_id, username, price, currency)
            send_to_admins(f"🔔 *Новый заказ!*\n@{username} - {price} {currency}\nКод: `{cert_code}`")
            edit_message(chat_id, message_id, t(user_id, 'paid_confirm', code=cert_code), main_menu(user_id))
        
        # АДМІН-КНОПКИ
        elif data_callback == "admin_stats" and is_admin(user_id):
            available, free_available, sold, total = get_stats()
            edit_message(chat_id, message_id,
                f"📊 *Статистика*\n\n✅ Платных: {available}\n🎁 Бесплатных: {free_available}\n💰 Продано: {sold}\n💵 На сумму: {total} грн",
                admin_menu(user_id)
            )
        
        elif data_callback == "admin_orders" and is_admin(user_id):
            conn = sqlite3.connect('shop.db')
            c = conn.cursor()
            c.execute("SELECT username, cert_code, price, currency, status FROM orders ORDER BY id DESC LIMIT 10")
            orders = c.fetchall()
            conn.close()
            if not orders:
                edit_message(chat_id, message_id, "📋 *Заказов пока нет*", admin_menu(user_id))
                return
            text = "📋 *Последние заказы:*\n\n"
            for username, code, price, currency, status in orders:
                icon = "✅" if status == "paid" else "⏳"
                if price == 0:
                    text += f"🎁 @{username} - БЕСПЛАТНО - `{code}`\n"
                else:
                    text += f"{icon} @{username} - {price} {currency} - `{code}`\n"
            edit_message(chat_id, message_id, text, admin_menu(user_id))
        
        elif data_callback == "admin_add" and is_admin(user_id):
            edit_message(chat_id, message_id,
                "📝 *Добавление*\n\n`/add_certs <цена> <количество>`\nНапример: `/add_certs 100 10`",
                admin_menu(user_id)
            )
        
        elif data_callback == "admin_admins" and is_admin(user_id):
            text = "👥 *Админы:*\n\n"
            for idx, admin_id in enumerate(ADMINS, 1):
                text += f"{idx}. `{admin_id}`\n"
            edit_message(chat_id, message_id, text, admin_menu(user_id))
    
    return "OK", 200

# ===== ВСТАНОВЛЕННЯ WEBHOOK =====
@app.route('/')
def home():
    webhook_url = "https://esing-bot.onrender.com/webhook"
    url = f"https://api.telegram.org/bot{TOKEN}/setWebhook"
    try:
        response = requests.post(url, json={"url": webhook_url})
        return f"✅ Бот запущен! Webhook: {response.json()}"
    except Exception as e:
        return f"❌ Ошибка: {e}"

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)
