import requests
import time
import os
from datetime import datetime
from dotenv import load_dotenv

# ------------------- STEP 1: Load Environment Variables -------------------
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")
CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", 600))  # default 10 mins
API_URL = os.getenv("Ticket_Url")

# ------------------- STEP 2: In-Memory Store -------------------
# Store event_code -> last known button text
known_events = {}

# ------------------- STEP 3: Telegram Notification -------------------
def send_telegram_message(match, change_type="NEW", old_status=None):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    message = (
        f"🏏 *Ticket Alert ({change_type})*\n\n"
        f"⚔ *{match['team_1']} vs {match['team_2']}*\n"
        f"🏟 Venue: {match['venue_Name']}, {match['city_Name']}\n"
        f"🗓 Match Date: {match['event_Display_Date']}\n"
        f"💰 Price Range: {match.get('event_Price_Range', 'N/A')}\n\n"
        f"🎟 Current Status: *{match['event_Button_Text']}*\n"
    )

    # Add old status if it's a change
    if old_status:
        message += f"🔁 Previous Status: *{old_status}*\n"

    message += (
        f"🆔 Event Code: `{match['event_Code']}`\n"
        f"⏰ Alert Time: {timestamp}"
    )

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    params = {
        "chat_id": CHAT_ID,
        "text": message,
        "parse_mode": "Markdown"
    }

    try:
        requests.get(url, params=params, timeout=10)
    except Exception as e:
        print(f"❌ Telegram Error: {e}")

# ------------------- STEP 4: Headers -------------------
headers = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Mobile Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Origin": "https://shop.royalchallengers.com",
    "Referer": "https://shop.royalchallengers.com/",
}

# ------------------- STEP 5: Polling Loop -------------------
print("🔄 Starting API polling...")

while True:
    try:
        response = requests.get(API_URL, headers=headers, timeout=15)
        response.raise_for_status()

        data = response.json()
        print(data)
        matches = data.get("result", [])

        new_matches = []
        updated_matches = []

        for match in matches:
            code = match.get("event_Code")
            current_status = match.get("event_Button_Text", "").strip()

            if not code:
                continue

            # 🆕 New Match
            if code not in known_events:
                known_events[code] = current_status
                new_matches.append(match)

            # 🔄 Status Changed (IMPORTANT)
            elif known_events[code] != current_status:
                old_status = known_events[code]
                known_events[code] = current_status

                match["old_status"] = old_status
                updated_matches.append(match)

        # ------------------- SEND ALERTS -------------------

        # New Matches
        for match in new_matches:
            send_telegram_message(match, "NEW MATCH")
            print(f"✅ New match: {match['event_Name']}")

        # Status Changes
        for match in updated_matches:
            send_telegram_message(
                match,
                "STATUS CHANGED",
                old_status=match["old_status"]
            )
            print(
                f"🔥 Status changed: {match['event_Name']} "
                f"({match['old_status']} → {match['event_Button_Text']})"
            )

        # ------------------- LOGGING -------------------
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if not new_matches and not updated_matches:
            print(f"[{timestamp}] No updates.")
        else:
            print(
                f"[{timestamp}] {len(new_matches)} new, "
                f"{len(updated_matches)} updated."
            )

    except Exception as e:
        print(f"❌ Error: {e}")

    time.sleep(CHECK_INTERVAL)
