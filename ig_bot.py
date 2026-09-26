import os
import sys
import re
import time
import asyncio

# Ensure UTF-8 output on Windows terminals
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

from json import dumps
from dotenv import load_dotenv
from instagrapi import Client
from recognizer import identify_song_from_url, format_response_message

# Load environment variables
load_dotenv()

IG_USERNAME = os.getenv("IG_USERNAME", "")
IG_PASSWORD = os.getenv("IG_PASSWORD", "")
IG_SESSIONID = os.getenv("IG_SESSIONID", "").strip()
CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL_SECONDS", "15"))
SESSION_FILE = "ig_session.json"

# Regex for detecting Instagram Reel or Post links in text
IG_REGEX = r"(https?:\/\/(?:www\.)?instagram\.com\/(?:reel|p)\/[a-zA-Z0-9_-]+)"


def get_authenticated_client() -> Client:
    """Authenticates with Instagram using sessionid, saved session file, or credentials."""
    import urllib.parse

    cl = Client()
    cl.delay_range = [0, 1]

    # 1. First priority: Check for direct IG_SESSIONID cookie
    if IG_SESSIONID:
        try:
            clean_sessionid = urllib.parse.unquote(IG_SESSIONID)
            print("🔑 Attempting authentication via IG_SESSIONID cookie...")
            cl.login_by_sessionid(clean_sessionid)
            cl.dump_settings(SESSION_FILE)
            print(f"✅ Successfully authenticated via sessionid! (User ID: {cl.user_id})")
            return cl
        except Exception as e:
            print(f"⚠️ sessionid authentication failed ({e}). Trying other methods...")

    # 2. Second priority: Attempt to load saved session from file
    if os.path.exists(SESSION_FILE):
        try:
            print("🔑 Attempting to restore session from ig_session.json...")
            cl.load_settings(SESSION_FILE)
            cl.login(IG_USERNAME, IG_PASSWORD)
            print("✅ Successfully logged in via saved session.")
            return cl
        except Exception as e:
            print(f"⚠️ Saved session could not be reused ({e}). Performing fresh login...")

    # 3. Third priority: Fresh login with credentials
    if not IG_USERNAME or not IG_PASSWORD:
        raise ValueError("Please provide IG_USERNAME and IG_PASSWORD or IG_SESSIONID in .env")

    print(f"🔐 Logging in as @{IG_USERNAME}...")
    cl.login(IG_USERNAME, IG_PASSWORD)
    cl.dump_settings(SESSION_FILE)
    print("✅ New session saved to ig_session.json.")
    return cl


def extract_reel_url_from_message(msg) -> str | None:
    """Extracts Reel or Post URL whether sent as text or shared via Instagram DM share button."""
    # 1. Check if sent as a direct link in text
    if getattr(msg, "text", None):
        match = re.search(IG_REGEX, msg.text)
        if match:
            return match.group(0)

    # 2. Check xma_share (New Instagram format for shared Reels / xma_clip)
    xma = getattr(msg, "xma_share", None)
    if xma:
        if isinstance(xma, dict):
            for key in ("video_url", "target_url"):
                val = xma.get(key)
                if val:
                    match = re.search(IG_REGEX, val)
                    if match:
                        return match.group(0)
        else:
            for attr in ("video_url", "target_url"):
                val = getattr(xma, attr, None)
                if val:
                    match = re.search(IG_REGEX, str(val))
                    if match:
                        return match.group(0)

    # 3. Check legacy clip / felix_share
    clip = getattr(msg, "clip", None)
    if clip and hasattr(clip, "code"):
        return f"https://www.instagram.com/reel/{clip.code}/"

    # 4. Check standard media share
    media = getattr(msg, "media", None)
    if media and hasattr(media, "code"):
        return f"https://www.instagram.com/p/{media.code}/"

    # 5. Fallback: Search the entire message dictionary representation
    try:
        raw_data = str(msg.dict() if hasattr(msg, "dict") else msg.__dict__)
        match = re.search(IG_REGEX, raw_data)
        if match:
            return match.group(0)
    except Exception:
        pass

    return None


def send_direct_text(cl: Client, text: str, thread_id: str | int):
    """Sends text via broadcast/text/ so Instagram leaves hyperlinks intact without 403 blocks."""
    token = cl.generate_uuid()
    data = {
        "action": "send_item",
        "thread_ids": dumps([int(thread_id)]),
        "client_context": token,
        "text": text,
        "mutation_token": token,
        "offline_threading_id": token,
    }
    return cl.private_request("direct_v2/threads/broadcast/text/", data=cl.with_default_data(data))


def run_bot():
    """Main polling loop for incoming DMs."""
    cl = get_authenticated_client()
    my_user_id = str(cl.user_id)
    processed_message_ids = set()

    print("\n" + "="*50)
    print("🚀 Instagram Audio Identifier Bot is now ACTIVE!")
    print(f"⏳ Polling inbox every {CHECK_INTERVAL} seconds...")
    print("="*50 + "\n")

    while True:
        try:
            # Auto-approve any pending message requests from new users
            try:
                pending = cl.direct_pending_inbox()
                p_threads = getattr(pending, "threads", []) if not isinstance(pending, dict) else pending.get("inbox", {}).get("threads", [])
                for pt in p_threads:
                    ptid = getattr(pt, "id", None) or (pt.get("thread_id") if isinstance(pt, dict) else None)
                    if ptid:
                        cl.direct_thread_approve(ptid)
            except Exception:
                pass

            # Fetch recent DM threads
            threads = cl.direct_threads(amount=10)

            for thread in threads:
                if not thread.messages:
                    continue

                latest_msg = thread.messages[0]
                msg_id = str(latest_msg.id)

                # Skip if already replied or if the message was sent by the bot itself
                if msg_id in processed_message_ids or str(latest_msg.user_id) == my_user_id:
                    continue

                reel_url = extract_reel_url_from_message(latest_msg)

                if reel_url:
                    print(f"📩 [{thread.thread_title}] Reel detected: {reel_url}")
                    
                    # Send instant status notification to user
                    send_direct_text(cl, "🎧 Analyzing audio, finding the song...", thread.id)

                    # Identify song
                    result = asyncio.run(identify_song_from_url(reel_url))
                    reply_text = format_response_message(result)

                    # Send song info and clickable links back
                    send_direct_text(cl, reply_text, thread.id)
                    print(f"✅ Replied with song details to thread {thread.id}")

                # Mark message as processed
                processed_message_ids.add(msg_id)

        except Exception as err:
            print(f"⚠️ Exception in polling loop: {err}")

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    run_bot()
