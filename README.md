# 🎵 Instagram Audio Identifier Bot

An automated bot that listens for Instagram direct messages (DMs). When a user sends or shares an Instagram Reel or Post, it extracts the audio, identifies the song using Shazam's recognition database, and replies with the song title, artist, and direct streaming links (Spotify, Apple Music, YouTube).

---

## 📁 Project Structure

```
instagram-audio-bot/
├── recognizer.py       # Audio downloader & Shazam song identification engine
├── ig_bot.py           # Instagram DM polling loop and message handler
├── requirements.txt    # Project dependencies
├── .env                # Instagram bot login credentials
└── README.md           # Instructions
```

---

## 🚀 Setup & Installation

### 1. Install Dependencies
Open PowerShell or Command Prompt in this folder and run:
```bash
pip install -r requirements.txt
```

*(Note: FFmpeg is already installed and verified on your system).*

---

### 2. Configure Your Account Credentials
Open `.env` in this directory and enter your bot's Instagram username and password:
```env
IG_USERNAME=your_bot_username
IG_PASSWORD=your_bot_password
CHECK_INTERVAL_SECONDS=15
```

> ⚠️ **Important Security Tip**:
> * Always use a **secondary/dedicated account** for your bot, not your personal Instagram account.
> * If the account has Two-Factor Authentication (2FA) enabled, temporarily turn it off or approve the initial login challenge on your phone.

---

## 🎮 How to Run

### Run the Full Instagram DM Bot:
```bash
python ig_bot.py
```
1. It will log in and create an `ig_session.json` file to cache your login session.
2. Open Instagram from any account and send a DM to your bot containing a Reel or Reel link.
3. The bot will automatically reply with:
   - 🎵 Song Title
   - 👤 Artist Name
   - 🔗 Direct Links (Apple Music, Spotify, YouTube search)

---

### Test Song Identification Standalone (Without Instagram Login):
You can test the audio recognition engine directly by passing any Reel or video link:
```bash
python recognizer.py "https://www.instagram.com/reel/YOUR_REEL_ID/"
```
