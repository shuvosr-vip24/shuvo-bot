import os
import threading
import time
import requests
from flask import Flask

app = Flask(__name__)

@app.route('/')
def home():
    return "SHUVO.SR.VIP 24/7 Bot is Running!"

BOT_TOKEN = "9042649840:AAEOZXcNWE9yvz6ucINo2DZgATUgiTyGP_Q"
REG_LINK = "https://www.hgnice9.com/#/register?invitationCode=23557449437"
WIN_STICKER_ID = "CAACAgIAAxkBAAEL9xFmK3Z1x9v7f_1J9X8_9Z1x9v7f_1J"

# সরাসরি লিংকের পাশাপাশি ফ্রি প্রক্সি যুক্ত করা হয়েছে যাতে Render ব্লক না হয়
RAW_APIS = [
    "https://draw.ar-lottery01.com/WinGo/WinGo_30S/GetHistoryIssuePage.json",
    "https://api.bdg88zf.com/api/webapi/GetNoaverageEmerdList"
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    "Accept": "application/json, text/plain, */*",
}

subscribers = {6977663726}
tg_offset = 0
last_predicted_period = None
active_prediction = None

total_win = 0
total_loss = 0

def send_tg(chat_id, text, reply_markup=None):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    try:
        requests.post(url, json=payload, timeout=10)
    except Exception as e:
        print("TG Send Error:", e)

def fetch_wingo_data():
    ts = int(time.time() * 1000)
    # সরাসরি এবং প্রক্সি—দুভাবেই চেষ্টা করবে
    urls_to_try = [
        f"{RAW_APIS[0]}?ts={ts}",
        f"https://api.allorigins.win/raw?url={RAW_APIS[0]}?ts={ts}",
        f"https://corsproxy.io/?{RAW_APIS[0]}?ts={ts}",
    ]
    for url in urls_to_try:
        try:
            r = requests.get(url, headers=HEADERS, timeout=8)
            if r.status_code == 200 and r.text.strip().startswith("{"):
                data = r.json()
                items = data.get("data", {}).get("list", [])
                if items:
                    return items
        except Exception as e:
            print(f"Fetch attempt failed ({url[:35]}):", e)
    return None

def predict_next(history):
    nums = [int(x["number"]) for x in history[:10]]
    big_count = sum(1 for n in nums if n >= 5)
    small_count = len(nums) - big_count
    if big_count > small_count:
        size = "SMALL"
        color = "🟢 GREEN"
    else:
        size = "BIG"
        color = "🔴 RED"
    conf = min(98, 85 + abs(big_count - small_count) * 2)
    return size, color, conf

def bot_loop():
    global tg_offset, last_predicted_period, active_prediction, total_win, total_loss
    while True:
        # ১. টেলিগ্রাম কমান্ড চেক
        try:
            res = requests.get(
                f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates",
                params={"offset": tg_offset, "timeout": 2},
                timeout=8
            ).json()
            for upd in res.get("result", []):
                tg_offset = upd["update_id"] + 1
                msg = upd.get("message", {})
                chat_id = msg.get("chat", {}).get("id")
                text = msg.get("text", "")
                if chat_id and text.startswith("/start"):
                    subscribers.add(chat_id)
                    kb = {"inline_keyboard": [[{"text": "🔗 JOIN & PLAY GAME", "url": REG_LINK}]]}
                    send_tg(
                        chat_id,
                        "👑 <b>WELCOME TO SHUVO.SR.VIP (24/7 CLOUD)</b> 👑\n\n"
                        "⚡ <b>Game:</b> WinGo 30S AI Matrix\n"
                        "🎯 <b>Status:</b> 24/7 Cloud Signals Activated!\n\n"
                        "<i>পরবর্তী রাউন্ডের সিগন্যাল অটোমেটিক চলে আসবে...</i>",
                        kb
                    )
        except Exception as e:
            print("TG Poll Error:", e)

        # ২. গেমের ডেটা ও সিগন্যাল চেক
        history = fetch_wingo_data()
        if history:
            latest = history[0]
            latest_period = str(latest["issueNumber"])
            latest_num = int(latest["number"])
            latest_size = "BIG" if latest_num >= 5 else "SMALL"
            next_period = str(int(latest_period) + 1)

            # আগের প্রেডিকশনের রেজাল্ট চেক
            if active_prediction and active_prediction["period"] == latest_period:
                won = (active_prediction["size"] == latest_size)
                if won:
                    total_win += 1
                    res_text = f"✅ <b>WIN!</b> Period <code>{latest_period}</code> | Result: <b>{latest_size} ({latest_num})</b>\n📊 Total Win: {total_win} | Loss: {total_loss}"
                else:
                    total_loss += 1
                    res_text = f"❌ <b>LOSS!</b> Period <code>{latest_period}</code> | Result: <b>{latest_size} ({latest_num})</b>\n📊 Total Win: {total_win} | Loss: {total_loss}"
                for uid in list(subscribers):
                    send_tg(uid, res_text)
                active_prediction = None

            # নতুন পিরিয়ডের সিগন্যাল পাঠানো
            if last_predicted_period != next_period:
                size, color, conf = predict_next(history)
                last_predicted_period = next_period
                active_prediction = {"period": next_period, "size": size}
                kb = {"inline_keyboard": [[{"text": "⚡ PLAY & BET NOW (SHUVO.SR.VIP) ⚡", "url": REG_LINK}]]}
                sig_msg = (
                    f"🆔 <b>Period:</b> <code>{next_period}</code>\n"
                    f"🎯 <b>Signal:</b> 🔥 <b>{size}</b>\n"
                    f"🎨 <b>Color:</b> {color}\n"
                    f"💰 <b>Fund Step:</b> 1X  |  <b>AI Conf:</b> {conf}%"
                )
                for uid in list(subscribers):
                    send_tg(uid, sig_msg, kb)
                print(f"Signal sent for {next_period}: {size}")
        else:
            print("Waiting for API data...")

        time.sleep(3)

threading.Thread(target=bot_loop, daemon=True).start()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
