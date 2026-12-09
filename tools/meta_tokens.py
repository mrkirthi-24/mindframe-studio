"""One-time (and whenever the token expires): get a long-lived Facebook PAGE token + the Page id + the Instagram
professional account id for the bot. Run on YOUR computer:

1. developers.facebook.com -> My Apps -> Create app (type "Business"). Add products: "Instagram" (API setup with
   Facebook login) and "Facebook Login for Business". Note the App ID and App Secret (App settings > Basic).
2. Your Instagram account must be Professional (Creator/Business) and linked to your Facebook Page.
3. Graph API Explorer (developers.facebook.com/tools/explorer): pick your app, "Get User Access Token" with permissions
   pages_show_list, pages_read_engagement, pages_manage_posts, business_management, instagram_basic,
   instagram_content_publish, instagram_manage_insights, read_insights (the last two let studio/analytics.py read
   each video's numbers; nothing else). Copy the token (it is short-lived).
4. python tools/meta_tokens.py --gh <app_id>
   It asks for the app secret and the short-lived token (both hidden).
5. With --gh the values go straight into the repo's GitHub secrets (META_PAGE_TOKEN, FB_PAGE_ID, IG_USER_ID) through
   the gh CLI and are never printed. Without --gh they are printed for you to add by hand.
A Page token made from a long-lived user token does not expire unless you change your password or remove the app.
"""

import getpass
import subprocess
import sys

import requests

G = "https://graph.facebook.com/v26.0"

args = [a for a in sys.argv[1:] if a != "--gh"]
to_github = "--gh" in sys.argv
if len(args) not in (1, 3):
    sys.exit(__doc__)
app_id = args[0]
secret, short = (args[1], args[2]) if len(args) == 3 else (getpass.getpass("App secret (hidden): ").strip(), getpass.getpass("Short-lived user token (hidden): ").strip())
r = requests.get(f"{G}/oauth/access_token", params={"grant_type": "fb_exchange_token", "client_id": app_id, "client_secret": secret, "fb_exchange_token": short}, timeout=30).json()
if "access_token" not in r:
    sys.exit(f"exchange failed: {r}")
long_user = r["access_token"]
pages = requests.get(f"{G}/me/accounts", params={"fields": "id,name,access_token,instagram_business_account", "access_token": long_user}, timeout=30).json()
if not pages.get("data"):
    sys.exit(f"no Pages found for this user (did you grant pages_show_list?): {pages}")
for i, p in enumerate(pages["data"]):
    print(f"[{i}] {p['name']} (page id {p['id']}) instagram: {(p.get('instagram_business_account') or {}).get('id', 'not linked')}")
k = int(input("Which page? number: ") if len(pages["data"]) > 1 else 0)
p = pages["data"][k]
values = {"META_PAGE_TOKEN": p["access_token"], "FB_PAGE_ID": p["id"], "IG_USER_ID": (p.get("instagram_business_account") or {}).get("id", "")}
if not values["IG_USER_ID"]:
    sys.exit("This Page has no linked Instagram professional account yet: link it (Instagram > Settings > Account type and tools), then run again.")
if to_github:
    for name, value in values.items():
        subprocess.run(["gh", "secret", "set", name], input=value, text=True, check=True)
    print("Saved META_PAGE_TOKEN, FB_PAGE_ID, IG_USER_ID as GitHub secrets.")
else:
    print("\nAdd these as GitHub secrets (Settings > Secrets and variables > Actions):")
    for name, value in values.items():
        print(f"{name}={value}")
