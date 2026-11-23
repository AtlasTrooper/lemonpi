import os
from spotipy.oauth2 import SpotifyOAuth

auth = SpotifyOAuth(
    client_id=os.environ["SPOTIFY_CLIENT_ID"],
    client_secret=os.environ["SPOTIFY_CLIENT_SECRET"],
    redirect_uri=os.getenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8888/callback"),
    scope="playlist-read-private playlist-read-collaborative",
    cache_path="/app/.cache",
    open_browser=False,
)
print("\n1. Open this URL in any browser and approve:\n")
print(auth.get_authorize_url())
print("\n2. The next page will FAIL to load. That's expected.")
print("   Copy the full address from the address bar and paste it below.\n")
code = auth.parse_response_code(input("Pasted URL: ").strip())
auth.get_access_token(code, as_dict=False, check_cache=False)
print("Token saved.")
