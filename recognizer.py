import os
import sys
import uuid
import asyncio

# Ensure UTF-8 output on Windows terminals
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

from yt_dlp import YoutubeDL
from shazamio import Shazam

async def identify_song_from_url(url: str) -> dict:
    """
    Downloads audio from an Instagram Reel/Post URL and identifies the song using Shazam.
    Returns a dictionary with title, artist, links, and cover art.
    """
    # Unique temp filename to prevent collision
    temp_id = str(uuid.uuid4())[:8]
    temp_prefix = f"temp_audio_{temp_id}"
    output_audio = f"{temp_prefix}.mp3"

    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': f"{temp_prefix}.%(ext)s",
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'quiet': True,
        'no_warnings': True,
    }

    try:
        # 1. Download audio via yt-dlp
        with YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        if not os.path.exists(output_audio):
            return {"success": False, "error": "Could not download or convert audio from link."}

        # 2. Query Shazam
        shazam = Shazam()
        out = await shazam.recognize(output_audio)
        track = out.get("track")

        if not track:
            return {"success": False, "error": "No song could be recognized in this audio."}

        title = track.get("title", "Unknown Title")
        artist = track.get("subtitle", "Unknown Artist")
        cover_art = track.get("images", {}).get("coverart")

        links = {}
        # Direct Apple Music / Shazam URL
        if "url" in track:
            links["Apple Music"] = track["url"]

        # Direct Spotify Link
        hub = track.get("hub", {})
        spotify_found = False
        for provider in hub.get("providers", []):
            if provider.get("type") == "SPOTIFY":
                actions = provider.get("actions", [])
                if actions and "uri" in actions[0]:
                    uri = actions[0]["uri"]
                    if uri.startswith("spotify:track:"):
                        track_id = uri.split(":")[-1]
                        links["Spotify"] = f"https://open.spotify.com/track/{track_id}"
                        spotify_found = True
                    elif "http" in uri:
                        links["Spotify"] = uri
                        spotify_found = True

        if not spotify_found:
            search_query = f"{title} {artist}".replace(" ", "%20")
            links["Spotify"] = f"https://open.spotify.com/search/{search_query}"

        # Direct YouTube Search Link
        yt_search_query = f"{title} {artist}".replace(" ", "+")
        links["YouTube"] = f"https://www.youtube.com/results?search_query={yt_search_query}"

        return {
            "success": True,
            "title": title,
            "artist": artist,
            "cover_art": cover_art,
            "links": links
        }

    except Exception as e:
        return {"success": False, "error": f"Error during analysis: {str(e)}"}

    finally:
        # Clean up temporary audio files
        if os.path.exists(output_audio):
            try:
                os.remove(output_audio)
            except OSError:
                pass


def format_response_message(result: dict) -> str:
    """Formats the recognition result into an elegant, professional Instagram DM card."""
    if not result.get("success"):
        return f"❌ {result.get('error', 'Song not recognized.')}"

    title = result.get('title', 'Unknown Title')
    artist = result.get('artist', 'Unknown Artist')
    links = result.get('links', {})

    msg = (
        f"🎵 TRACK IDENTIFIED\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"🏷️  Song:   {title}\n"
        f"👤  Artist: {artist}\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"🎧  Tap below to listen directly:\n\n"
    )

    if "Spotify" in links:
        msg += f"▶️  Spotify:\n{links['Spotify']}\n\n"

    if "YouTube" in links:
        msg += f"▶️  YouTube:\n{links['YouTube']}\n\n"

    if "Apple Music" in links:
        msg += f"▶️  Apple Music:\n{links['Apple Music']}\n\n"

    msg += "━━━━━━━━━━━━━━━━━━━\n✨ Send another Reel anytime!"
    return msg


if __name__ == "__main__":
    # Test script with a sample URL if run directly
    import sys
    test_url = sys.argv[1] if len(sys.argv) > 1 else "https://www.instagram.com/reel/C-xyz123/"
    print(f"Testing with URL: {test_url}")
    res = asyncio.run(identify_song_from_url(test_url))
    print(format_response_message(res))
