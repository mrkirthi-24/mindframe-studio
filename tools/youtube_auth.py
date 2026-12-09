"""One-time, on YOUR computer: get a YouTube refresh token for the bot.

1. Google Cloud Console -> new project -> enable "YouTube Data API v3" and "YouTube Analytics API".
2. OAuth consent screen: External, add yourself as a test user, then PUBLISH the app ("In production") — refresh tokens
   of apps left in "Testing" expire after 7 days.
3. Credentials -> Create OAuth client ID -> "Desktop app" -> copy the client id + secret.
4. pip install google-auth-oauthlib
   python tools/youtube_auth.py --gh <client_id>
   It asks for the client secret (hidden), a browser opens: sign in with the account that owns the channel, allow.
5. With --gh the three values go straight into the repo's GitHub secrets (YT_CLIENT_ID, YT_CLIENT_SECRET,
   YT_REFRESH_TOKEN) through the gh CLI and are never printed. Without --gh they are printed for you to add by hand.
"""

import getpass
import subprocess
import sys

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly",
          "https://www.googleapis.com/auth/yt-analytics.readonly"]  # read-only stats for studio/analytics.py

args = [a for a in sys.argv[1:] if a != "--gh"]
to_github = "--gh" in sys.argv
if len(args) not in (1, 2):
    sys.exit(__doc__)
cid = args[0]
secret = args[1] if len(args) == 2 else getpass.getpass("Client secret (hidden): ").strip()
flow = InstalledAppFlow.from_client_config(
    {"installed": {"client_id": cid, "client_secret": secret, "auth_uri": "https://accounts.google.com/o/oauth2/auth", "token_uri": "https://oauth2.googleapis.com/token", "redirect_uris": ["http://localhost"]}},
    SCOPES,
)
creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")
values = {"YT_CLIENT_ID": cid, "YT_CLIENT_SECRET": secret, "YT_REFRESH_TOKEN": creds.refresh_token}
if to_github:
    for name, value in values.items():
        subprocess.run(["gh", "secret", "set", name], input=value, text=True, check=True)
    print("Saved YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN as GitHub secrets.")
else:
    print("\nAdd these as GitHub secrets (Settings > Secrets and variables > Actions):")
    for name, value in values.items():
        print(f"{name}={value}")
