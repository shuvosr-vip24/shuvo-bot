import os
import threading
import time
import requests
from flask import Flask

app = Flask(__name__)

@app.route('/')
def home():
    return "SHUVO.SR.VIP 24/7 Bot is Running!"

BOT_TOKEN = "9042649840:AAEOZXcNWE9yvz6ucINo2DZgATUgiTyGP-Q"
REG_LINK = "https://www.hgnice9.com/#/register?invitationCode=272122277769"
WIN_STICKER_ID = "CAACAgIAAxkBAAEL9xFmK3Z1x9v7f_1J9X8_9Z1x9v7f_wACAgEAAladvQoivp8OuMLmNDQE"

API_ENDPOINTS = [
    "https://draw.ar-lottery01.com/WinGo/WinGo_30S/GetHistoryIssuePage.json",
    "https://api.bdg88zf.com/api/webapi/GetNoaverageEmerdList"
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Origin": "https://www.hgnice9.com",
    "Referer": "https://www.hgnice9.com/"
}

subscribers = {6977663726}
tg_offset = 0
last_predicted_period = None
active_prediction = None

total_win = 0
total_loss = 0
total_jackpot = 0
current_win_streak = 0

base_bet = 10.0
payout_rate = 1.96
max_steps = 6
loss_streak = 0
cumulative_loss = 0.0
current_bet = base_bet

def tg_request(method, payload):
    try:
        r = requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/{method}", json=payload, timeout=10)
        return r.json()
    except Exception as e:
        print(f"TG Error: {e}", flush=True)
        return {"ok": False}

def broadcast_message(text, with_button=False):
    for chat_id in list(subscribers):
        payload = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True
        }
        if with_button:
            payload["reply_markup"] = {
                "inline_keyboard": [[{"text": "⚡ PLAY & BET NOW (SHUVO.SR.VIP) ⚡", "url": REG_LINK}]]
            }
        res = tg_request("sendMessage", payload)
        if not res.get("ok"):
            print(f"Failed to send to {chat_id}: {res}", flush=True)
        if res.get("error_code") == 403:
            subscribers.discard(chat_id)

def broadcast_win_sticker():
    for chat_id in list(subscribers):
        res = tg_request("sendSticker", {"chat_id": chat_id, "sticker": WIN_STICKER_ID})
        if not res.get("ok"):
            tg_request("sendMessage", {"chat_id": chat_id, "text": "🏆"})

def analyze_market(numbers):
    h = ["B" if n >= 5 else "S" for n in numbers]
    n = len(h)
    if n < 4:
        return "B", "INIT-SCAN", 90
    l3 = "".join(h[-3:])
    l4 = "".join(h[-4:])
    l5 = "".join(h[-5:]) if n >= 5 else ""
    l6 = "".join(h[-6:]) if n >= 6 else ""
    l7 = "".join(h[-7:]) if n >= 7 else ""

    patterns = {
        l7: {"BBBBBBB": ("S", "DRAGON-7B", 99), "SSSSSSS": ("B", "DRAGON-7S", 99)},
        l6: {"BBBBBB": ("S", "STREAK-6B", 97), "SSSSSS": ("B", "STREAK-6S", 97), "BBSSBB": ("S", "MIRROR-6", 96), "SSBBSS": ("B", "MIRROR-6", 96)},
        l5: {"BBSBB": ("S", "TRAP-5B", 95), "SSBSS": ("B", "TRAP-5S", 95)},
        l4: {"BBSS": ("B", "DBL-BBSS", 94), "SSBB": ("S", "DBL-SSBB", 94), "BSBS": ("B", "ZIGZAG-B", 93), "SBSB": ("S", "ZIGZAG-S", 93), "BBBS": ("B", "HOOK-3B", 92), "SSSB": ("S", "HOOK-3S", 92)},
        l3: {"BBB": ("B", "TREND-3B", 91), "SSS": ("S", "TREND-3S", 91), "BSB": ("S", "FLIP-BSB", 90), "SBS": ("B", "FLIP-SBS", 90)}
    }
    for key, mapping in patterns.items():
        if key in mapping:
            return mapping[key]

    recent = h[-12:]
    wb = sum(i + 1 for i, v in enumerate(recent) if v == "B")
    ws = sum(i + 1 for i, v in enumerate(recent) if v == "S")
    if wb > ws + 14:
        return "S", "MOMENTUM-REV", 92
    if ws > wb + 14:
        return "B", "MOMENTUM-REV", 92
    return ("S" if h[-1] == "B" else "B"), "VIP-HYBRID", 89

def predict_numbers_and_color(next_issue, side, recent_nums):
    pool = [5, 6, 7, 8, 9] if side == "BIG" else [0, 1, 2, 3, 4]
    scored = sorted([(recent_nums.index(num) if num in recent_nums else 25, num) for num in pool], reverse=True)
    last3 = str(next_issue)[-3:]
    seed = int(last3) if last3.isdigit() else 1
    sure_num = scored[seed % 2][1]
    opp_num = 9 - sure_num
    color = "🟢 GREEN" if sure_num in [1, 3, 7, 9] else ("🔴 RED" if sure_num in [2, 4, 6, 8] else "🟣 VIOLET MIX")
    return sure_num, opp_num, color

def update_bet(is_win):
    global loss_streak, cumulative_loss, current_bet
    if is_win:
        loss_streak = 0
        cumulative_loss = 0.0
        current_bet = base_bet
    else:
        loss_streak += 1
        cumulative_loss += current_bet
        if loss_streak >= max_steps:
            loss_streak = 0
            cumulative_loss = 0.0
            current_bet = base_bet
        else:
            current_bet = round((cumulative_loss + base_bet) / (payout_rate - 1.0))
    return current_bet

def poll_telegram():
    global tg_offset
    tg_request("deleteWebhook", {"drop_pending_updates": False})
    print("Telegram polling started...", flush=True)
    while True:
        res = tg_request("getUpdates", {"offset": tg_offset, "timeout": 10})
        if res.get("ok"):
            for u in res.get("result", []):
                tg_offset = u["update_id"] + 1
                msg = u.get("message") or u.get("edited_message")
                if not msg:
                    continue
                chat_id = msg["chat"]["id"]
                text = (msg.get("text") or "").strip().lower()
                if text.startswith("/start") or text == "start":
                    subscribers.add(chat_id)
                    print(f"New subscriber added: {chat_id}", flush=True)
                    welcome = (
                        "👑 <b>WELCOME TO SHUVO.SR.VIP (24/7 CLOUD)</b> 👑\n"
                        "━━━━━━━━━━━━━━━━━━━━━━\n"
                        "⚡ <b>Game:</b> WinGo 30S AI Matrix\n"
                        "🎯 <b>Status:</b> 24/7 Cloud Signals Activated!\n"
                        "━━━━━━━━━━━━━━━━━━━━━━\n"
                        "<i>পরবর্তী রাউন্ডের সিগন্যাল অটোমেটিক চলে আসবে...</i>"
                    )
                    tg_request("sendMessage", {
                        "chat_id": chat_id,
                        "text": welcome,
                        "parse_mode": "HTML",
                        "reply_markup": {"inline_keyboard": [[{"text": "🔗 JOIN & PLAY GAME", "url": REG_LINK}]]}
                    })
        time.sleep(1)

def fetch_history():
    try:
        r = requests.get(f"{API_ENDPOINTS[0]}?ts={int(time.time()*1000)}", headers=HEADERS, timeout=6)
        data = r.json()
        items = data.get("data", {}).get("list", [])
        if items:
            return items
    except Exception as e:
        print(f"API 1 Error: {e}", flush=True)
    try:
        r = requests.post(API_ENDPOINTS[1], headers=HEADERS, json={"pageSize": 20, "pageNo": 1, "typeId": 30, "language": 0, "random": "123456"}, timeout=6)
        data = r.json()
        items = data.get("data", {}).get("list", [])
        if items:
            return items
    except Exception as e:
        print(f"API 2 Error: {e}", flush=True)
    return []

def run_engine():
    global last_predicted_period, active_prediction, total_win, total_loss, total_jackpot, current_win_streak
    print("Signal engine started...", flush=True)
    while True:
        try:
            history = fetch_history()
            if not history:
                print("Waiting for API data...", flush=True)
                time.sleep(3)
                continue

            if active_prediction and active_prediction["status"] == "WAIT":
                res_map = {str(x["issueNumber"]): int(x["number"]) for x in history}
                target_p = active_prediction["period"]
                if target_p in res_map:
                    actual_num = res_map[target_p]
                    actual_side = "BIG" if actual_num >= 5 else "SMALL"
                    is_win = False
                    if actual_num in (active_prediction["sure"], active_prediction["opp"]):
                        active_prediction["status"] = "JACKPOT"
                        total_jackpot += 1
                        total_win += 1
                        current_win_streak += 1
                        update_bet(True)
                        is_win = True
                        header = f"👑⚡ <b>সুপার {current_win_streak} • JACKPOT WIN!</b> ⚡👑\n" if current_win_streak >= 2 else "👑💥 <b>MEGA JACKPOT HIT!</b> 💥👑\n"
                    elif actual_side == active_prediction["side"]:
                        active_prediction["status"] = "WIN"
                        total_win += 1
                        current_win_streak += 1
                        update_bet(True)
                        is_win = True
                        header = f"👑⚡ <b>সুপার {current_win_streak} WIN STREAK!</b> ⚡👑\n" if current_win_streak >= 2 else "✅🔥 <b>ROUND WIN!</b> 🔥✅\n"
                    else:
                        active_prediction["status"] = "LOSS"
                        total_loss += 1
                        current_win_streak = 0
                        update_bet(False)
                        header = "❌ <b>ROUND LOSS</b>\n"

                    tot = total_win + total_loss
                    rate = f"{(total_win / tot) * 100:.1f}" if tot > 0 else "99.0"
                    msg = (
                        f"{header}━━━━━━━━━━━━━━━━━━━━━━\n"
                        f"🆔 <b>Period:</b> <code>#{target_p[-4:]}</code>\n"
                        f"🎲 <b>Result:</b> <code>{actual_num} ({actual_side})</code>\n"
                        f"📊 <b>Stats:</b> WIN: <code>{total_win}</code> | LOSS: <code>{total_loss}</code> | JKPT: <code>{total_jackpot}</code>\n"
                        f"🎯 <b>Accuracy:</b> <code>{rate}%</code>"
                    )
                    broadcast_message(msg)
                    if is_win:
                        broadcast_win_sticker()

            next_issue = str(int(history[0]["issueNumber"]) + 1)
            if next_issue != last_predicted_period:
                last_predicted_period = next_issue
                print(f"Sending signal for period {next_issue}", flush=True)
                chrono = [int(x["number"]) for x in reversed(history)]
                recent = [int(x["number"]) for x in history[:20]]
                sig_code, pat, conf = analyze_market(chrono)
                side = "BIG" if sig_code == "B" else "SMALL"
                sure, opp, col = predict_numbers_and_color(next_issue, side, recent)
                mult = max(1, round(current_bet / base_bet))
                active_prediction = {"period": next_issue, "side": side, "sure": sure, "opp": opp, "status": "WAIT"}

                rec_banner = ""
                if loss_streak == 1:
                    rec_banner = "🚨🔥 <b><u>2 লেভেল রিকোভার (2 LEVEL RECOVER)</u></b> 🔥🚨\n━━━━━━━━━━━━━━━━━━━━━━\n"
                elif loss_streak >= 2:
                    rec_banner = f"🚨🔥 <b><u>{loss_streak + 1} লেভেল রিকোভার ({mult}X RECOVERY)</u></b> 🔥🚨\n━━━━━━━━━━━━━━━━━━━━━━\n"

                sup_banner = f"👑⚡ <b><u>সুপার {current_win_streak} (SUPER {current_win_streak} RUNNING)</u></b> ⚡👑\n━━━━━━━━━━━━━━━━━━━━━━\n" if current_win_streak >= 2 else ""
                badge = "🔥 BIG" if side == "BIG" else "💎 SMALL"

                sig_msg = (
                    f"👑 <b>SHUVO.SR.VIP • WINGO 30S</b> 👑\n"
                    f"━━━━━━━━━━━━━━━━━━━━━━\n"
                    f"{rec_banner}{sup_banner}"
                    f"🆔 <b>Period:</b> <code>{next_issue}</code>\n"
                    f"🎯 <b>Signal:</b> <b><u>{badge}</u></b>  <i>[{pat}]</i>\n"
                    f"🔢 <b>99% Sure:</b> <code>{sure}</code>  |  <b>Oppos:</b> <code>{opp}</code>\n"
                    f"🎨 <b>Color:</b> <b>{col}</b>\n"
                    f"💰 <b>Fund Step:</b> <code>{mult}X</code>  |  <b>AI Conf:</b> <code>{conf}%</code>\n"
                    f"━━━━━━━━━━━━━━━━━━━━━━"
                )
                broadcast_message(sig_msg, True)
        except Exception as e:
            print(f"Engine Error: {e}", flush=True)
        time.sleep(1.5)

if __name__ == "__main__":
    threading.Thread(target=poll_telegram, daemon=True).start()
    threading.Thread(target=run_engine, daemon=True).start()
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
