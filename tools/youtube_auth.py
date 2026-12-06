"""One-time, on YOUR computer: get a YouTube refresh token for the bot.

1. Google Cloud Console -> new project -> enable "YouTube Data API v3".
2. OAuth consent screen: External, add yourself as a test user, then PUBLISH the app ("In production") — refresh tokens
   of apps left in "Testing" expire after 7 days.
3. Credentials -> Create OAuth client ID -> "Desktop app" -> copy the client id + secret.
4. pip install google-auth-oauthlib
   python tools/youtube_auth.py <client_id> <client_secret>
   A browser opens: sign in with the account that owns the channel, allow upload.
5. Put the three printed values in GitHub secrets: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.
"""

import sys

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly"]

if len(sys.argv) != 3:
    sys.exit(__doc__)
cid, secret = sys.argv[1], sys.argv[2]
flow = InstalledAppFlow.from_client_config(
    {"installed": {"client_id": cid, "client_secret": secret, "auth_uri": "https://accounts.google.com/o/oauth2/auth", "token_uri": "https://oauth2.googleapis.com/token", "redirect_uris": ["http://localhost"]}},
    SCOPES,
)
creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")
print("\nAdd these as GitHub secrets (Settings > Secrets and variables > Actions):")
print(f"YT_CLIENT_ID={cid}")
print(f"YT_CLIENT_SECRET={secret}")
print(f"YT_REFRESH_TOKEN={creds.refresh_token}")
