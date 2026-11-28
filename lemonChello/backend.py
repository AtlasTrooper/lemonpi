import os
import threading
import requests
from flask import Flask, jsonify, request, render_template
import spotipy
from spotipy.oauth2 import SpotifyOAuth
import yt_dlp
from mutagen.id3 import ID3, TIT2, TPE1, TALB, USLT, APIC, error

app = Flask(__name__)
app.config['TEMPLATES_AUTO_RELOAD'] = True

# Environment configuration with defaults matching your server setup
BASE_OUTPUT_DIR = os.getenv('MUSIC_DIR', '/mnt/storage/music')
SPOTIFY_CLIENT_ID = os.getenv('SPOTIFY_CLIENT_ID', 'YOUR_CLIENT_ID')
SPOTIFY_CLIENT_SECRET = os.getenv('SPOTIFY_CLIENT_SECRET', 'YOUR_CLIENT_SECRET')
SPOTIFY_REDIRECT_URI = os.getenv('SPOTIFY_REDIRECT_URI', 'http://127.0.0.1:8888/callback')
NAVIDROME_URL = os.getenv('NAVIDROME_URL', 'http://navidrome:4533')

# Global state tracker for progress and live status checks
download_status = {
    "status": "Idle",
    "progress": 0,
    "current_track": "",
    "error_details": None
}

class MyLogger:
    def debug(self, msg): pass
    def warning(self, msg): pass
    def error(self, msg): print(f"[Error] {msg}")

def fetch_lyrics(artist, title):
    """Fetch lyrics from a public API endpoint."""
    try:
        url = f"https://api.lyrics.ovh/v1/{requests.utils.quote(artist)}/{requests.utils.quote(title)}"
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            return response.json().get('lyrics', None)
    except Exception as e:
        print(f"[-] Could not fetch lyrics: {e}")
    return None

def apply_metadata(mp3_path, track_info, cover_path=None, lyrics=None):
    """Embed ID3 tags, cover art, and lyrics into the MP3 file."""
    try:
        try:
            audio = ID3(mp3_path)
        except error:
            audio = ID3()

        audio.add(TIT2(encoding=3, text=track_info.get('title', 'Unknown Title')))
        audio.add(TPE1(encoding=3, text=track_info.get('artist', 'Unknown Artist')))
        audio.add(TALB(encoding=3, text=track_info.get('album', 'Singles')))

        if lyrics:
            audio.add(USLT(encoding=3, lang='eng', desc='Lyrics', text=lyrics))

        if cover_path and os.path.exists(cover_path):
            with open(cover_path, 'rb') as album_art:
                audio.add(APIC(
                    encoding=3,
                    mime='image/jpeg',
                    type=3,
                    desc='Cover',
                    data=album_art.read()
                ))

        audio.save(mp3_path)
    except Exception as e:
        print(f"[-] Error applying metadata: {e}")

def update_master_playlist():
    """Scans BASE_OUTPUT_DIR and regenerates All_Songs.m3u for Navidrome & Substreamer."""
    try:
        m3u_path = os.path.join(BASE_OUTPUT_DIR, "All_Songs.m3u")
        with open(m3u_path, "w") as m3u_file:
            for root, _, files in os.walk(BASE_OUTPUT_DIR):
                for file in sorted(files):
                    if file.endswith(('.mp3', '.flac', '.m4a')) and file != "All_Songs.m3u":
                        rel_path = os.path.relpath(os.path.join(root, file), BASE_OUTPUT_DIR)
                        m3u_file.write(f"./{rel_path}\n")
        print("[+] Regenerated All_Songs.m3u master playlist.")
    except Exception as e:
        print(f"[-] Failed to update All_Songs.m3u playlist: {e}")

def trigger_navidrome_scan():
    """Trigger an automated library scan in Navidrome."""
    try:
        scan_url = f"{NAVIDROME_URL}/rest/startScan?u=admin&t=94e1861f65e9e738d8b529c7aa232ab6&s=lemonchello_salt&v=1.16.1&c=LemonChello&f=json"
        requests.get(scan_url, timeout=5)
        print("[+] Triggered Navidrome library scan.")
    except Exception as e:
        print(f"[-] Failed to trigger Navidrome scan: {e}")

def extract_spotify_id(url):
    """Pull the bare ID out of a web URL (incl. /intl-xx/ and ?si= params) or a spotify: URI."""
    return url.strip().split('?')[0].rstrip('/').split('/')[-1].split(':')[-1]

def get_spotify_client():
    """Build a Spotify client from the cached token. Never prompts (we're in a background thread)."""
    auth_manager = SpotifyOAuth(
        client_id=SPOTIFY_CLIENT_ID,
        client_secret=SPOTIFY_CLIENT_SECRET,
        redirect_uri=SPOTIFY_REDIRECT_URI,
        scope="playlist-read-private playlist-read-collaborative",
        cache_path="/app/.cache",
        open_browser=False
    )
    token_info = auth_manager.get_cached_token()  # refreshes automatically if expired
    if not token_info:
        raise RuntimeError(
            "Spotify isn't authorized yet (no cached token at /app/.cache). "
            f"Open this link once, log in, and save the redirected URL's code: {auth_manager.get_authorize_url()}"
        )
    return spotipy.Spotify(auth_manager=auth_manager)

def fetch_playlist_items(sp, playlist_id):
    """
    Fetch every item in a playlist, handling pagination.
    Spotify renamed GET /playlists/{id}/tracks -> /playlists/{id}/items (and the
    'track' field -> 'item'), so we call /items directly and fall back to /tracks.
    """
    try:
        page = sp._get(f"playlists/{playlist_id}/items", limit=100, additional_types="track")
    except Exception as e:
        print(f"[-] /items endpoint failed ({e}), falling back to /tracks")
        page = sp._get(f"playlists/{playlist_id}/tracks", limit=100)

    items = list(page.get('items', []))
    while page.get('next'):
        page = sp.next(page)
        items.extend(page.get('items', []))
    return items

def run_download_job(url, fallback_cover=None, fallback_album=None):
    global download_status
    try:
        download_status = {
            "status": "Authenticating & Fetching Metadata...",
            "progress": 5,
            "current_track": "Processing request...",
            "error_details": None
        }

        tracks = []
        playlist_name = "Singles"

        # Handle Spotify URLs/URIs vs. Search Query text / plain strings
        if 'open.spotify.com' in url or url.startswith('spotify:'):
            sp = get_spotify_client()

            # Check playlist first so it can never be mistaken for a single track
            if 'playlist' in url:
                playlist_id = extract_spotify_id(url)
                playlist_info = sp.playlist(playlist_id, fields="name")
                playlist_name = "".join([c if c.isalnum() or c in (' ', '-', '_') else '_' for c in playlist_info['name']]).strip() or "Playlist"

                for entry in fetch_playlist_items(sp, playlist_id):
                    if not entry:
                        continue
                    track = entry.get('item') or entry.get('track')
                    if not track or not track.get('name') or not track.get('artists'):
                        continue  # removed/local/unavailable items
                    if track.get('type') and track['type'] != 'track':
                        continue  # skip podcast episodes
                    album_obj = track.get('album') or {}
                    tracks.append({
                        'name': track['name'],
                        'artist': ", ".join([a['name'] for a in track['artists']]),
                        'album': album_obj.get('name') or "Unknown Album",
                        'duration_ms': track.get('duration_ms') or 0,
                        'images': album_obj.get('images') or []
                    })

                if not tracks:
                    raise ValueError("No downloadable tracks found in that playlist (is it empty, private, or not yours?).")
            elif 'album' in url:
                # Albums, EPs and singles are all "album" links on Spotify
                album_obj = sp.album(extract_spotify_id(url))
                album_name = album_obj.get('name') or "Unknown Album"
                album_images = album_obj.get('images') or []
                playlist_name = "Albums"

                page = album_obj['tracks']
                while page:
                    for t in page.get('items', []):
                        if not t or not t.get('name') or not t.get('artists'):
                            continue
                        tracks.append({
                            'name': t['name'],
                            'artist': ", ".join([a['name'] for a in t['artists']]),
                            'album': album_name,
                            'duration_ms': t.get('duration_ms') or 0,
                            'images': album_images
                        })
                    page = sp.next(page) if page.get('next') else None

                if not tracks:
                    raise ValueError("No tracks found in that album/EP.")
            elif 'track' in url:
                track_id = extract_spotify_id(url)
                t = sp.track(track_id)
                album_obj = t.get('album') or {}
                tracks.append({
                    'name': t['name'],
                    'artist': ", ".join([a['name'] for a in t['artists']]),
                    'album': album_obj.get('name') or "Singles",
                    'duration_ms': t.get('duration_ms') or 0,
                    'images': album_obj.get('images') or []
                })
            else:
                raise ValueError("Unsupported Spotify link. Please provide a track or playlist URL.")
        else:
            # Fallback for plain query strings / search card inputs ("Artist - Track Title")
            clean_query = url.replace("https://open.spotify.com/search/", "").replace("%20", " ").strip()
            if " - " in clean_query:
                parts = clean_query.split(" - ", 1)
                artist_name, track_name = parts[0].strip(), parts[1].strip()
            else:
                artist_name, track_name = "Various Artists", clean_query

            # Use cover artwork and album name passed from the search card if available
            images = [{'url': fallback_cover}] if fallback_cover else []
            tracks.append({
                'name': track_name,
                'artist': artist_name,
                'album': fallback_album or 'Singles',
                'duration_ms': 0,
                'images': images
            })

        total_tracks = len(tracks)
        output_dir = os.path.join(BASE_OUTPUT_DIR, playlist_name)
        os.makedirs(output_dir, exist_ok=True)

        for i, track in enumerate(tracks, 1):
            artist = track['artist']
            name = track['name']
            album = track['album']
            q_str = f"{artist} - {name}"

            download_status = {
                "status": f"Downloading ({i}/{total_tracks})",
                "progress": int((i / total_tracks) * 100),
                "current_track": q_str,
                "error_details": None
            }

            safe_artist = "".join(c for c in artist if c.isalnum() or c in (' ', '-', '_')).strip()
            safe_album = "".join(c for c in album if c.isalnum() or c in (' ', '-', '_')).strip()
            track_dir = os.path.join(output_dir, safe_artist or "Unknown_Artist", safe_album or "Singles")
            os.makedirs(track_dir, exist_ok=True)

            cover_path = os.path.join(track_dir, "cover.jpg")
            if track['images'] and not os.path.exists(cover_path):
                try:
                    img_data = requests.get(track['images'][0]['url'], timeout=10).content
                    with open(cover_path, 'wb') as handler:
                        handler.write(img_data)
                except Exception:
                    pass

            spotify_duration_sec = track['duration_ms'] / 1000
            search_query = f"ytsearch5:{q_str} official audio"

            ydl_search_opts = {'format': 'bestaudio/best', 'quiet': True, 'logger': MyLogger()}
            best_entry = None

            try:
                with yt_dlp.YoutubeDL(ydl_search_opts) as ydl:
                    search_results = ydl.extract_info(search_query, download=False)
                    entries = [e for e in (search_results.get('entries') or []) if e]
                    if entries:
                        for entry in entries:
                            duration = entry.get('duration') or 0  # can be None for live streams
                            if spotify_duration_sec > 0 and abs(duration - spotify_duration_sec) <= 5:
                                best_entry = entry
                                break
                        if not best_entry:
                            best_entry = entries[0]
            except Exception as e:
                print(f"Search failed for {q_str}: {e}")
                continue

            if not best_entry:
                continue

            ydl_download_opts = {
                'format': 'bestaudio/best',
                'outtmpl': os.path.join(track_dir, '%(title)s.%(ext)s'),
                'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': '320'}],
                'logger': MyLogger(),
                'quiet': True,
            }

            try:
                with yt_dlp.YoutubeDL(ydl_download_opts) as ydl:
                    ydl.download([best_entry['webpage_url']])
                    filename = ydl.prepare_filename(best_entry)
                    mp3_path = os.path.splitext(filename)[0] + ".mp3"

                lyrics = fetch_lyrics(artist, name)
                track_info = {'artist': artist, 'title': name, 'album': album}
                apply_metadata(mp3_path, track_info, cover_path, lyrics)
            except Exception as e:
                print(f"Failed download {q_str}: {e}")

        # 1. Update status
        download_status = {
            "status": "Complete",
            "progress": 100,
            "current_track": "All tracks downloaded successfully!",
            "error_details": None
        }

        # 2. Re-build the All_Songs.m3u master playlist automatically
        update_master_playlist()

        # 3. Trigger Navidrome index scan
        trigger_navidrome_scan()

    except Exception as e:
        download_status = {
            "status": "Error",
            "progress": 0,
            "current_track": "",
            "error_details": str(e)
        }

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/download', methods=['POST'])
def start_download():
    data = request.json or {}
    url = data.get('url')
    cover_url = data.get('cover_url')
    album = data.get('album')
    if not url:
        return jsonify({"error": "No playlist or song query provided"}), 400

    if download_status["status"].startswith("Downloading") or download_status["status"].startswith("Authenticating"):
        return jsonify({"message": "Download task is already running in background!", "status": download_status}), 400

    thread = threading.Thread(target=run_download_job, args=(url, cover_url, album))
    thread.start()
    return jsonify({"message": "Download task started!", "status": download_status})

@app.route('/api/status', methods=['GET'])
def get_status():
    """Live status endpoint queried by front-end status check button."""
    return jsonify(download_status)

@app.route('/api/search', methods=['GET'])
def search_tracks():
    """Proxy search queries server-side to avoid browser CORS errors."""
    query = request.args.get('term', '')
    if not query:
        return jsonify({"results": []})

    try:
        url = f"https://itunes.apple.com/search?term={requests.utils.quote(query)}&entity=song&limit=6"
        res = requests.get(url, timeout=5)
        if res.status_code == 200:
            return jsonify(res.json())
        return jsonify({"results": []})
    except Exception as e:
        print(f"[-] Search proxy failed: {e}")
        return jsonify({"results": [], "error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)