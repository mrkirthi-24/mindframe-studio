"""One-time (and whenever the token expires): get a long-lived Facebook PAGE token + the Page id + the Instagram
professional account id for the bot. Run on YOUR computer:

1. developers.facebook.com -> My Apps -> Create app (type "Business"). Add products: "Instagram" (API setup with
   Facebook login) and "Facebook Login for Business". Note the App ID and App Secret (App settings > Basic).
2. Your Instagram account must be Professional (Creator/Business) and linked to your Facebook Page.
3. Graph API Explorer (developers.facebook.com/tools/explorer): pick your app, "Get User Access Token" with permissions
   pages_show_list, pages_read_engagement, pages_manage_posts, business_management, instagram_basic,
   instagram_content_publish. Copy the token (it is short-lived).
4. python tools/meta_tokens.py <app_id> <app_secret> <short_lived_user_token>
5. Put the printed values in GitHub secrets: META_PAGE_TOKEN, FB_PAGE_ID, IG_USER_ID.
A Page token made from a long-lived user token does not expire unless you change your password or remove the app.
"""

import sys

import requests

G = "https://graph.facebook.com/v26.0"

if len(sys.argv) != 4:
    sys.exit(__doc__)
app_id, secret, short = sys.argv[1:]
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
print("\nAdd these as GitHub secrets (Settings > Secrets and variables > Actions):")
print(f"META_PAGE_TOKEN={p['access_token']}")
print(f"FB_PAGE_ID={p['id']}")
print(f"IG_USER_ID={(p.get('instagram_business_account') or {}).get('id', '<link your Instagram professional account to this Page first>')}")
