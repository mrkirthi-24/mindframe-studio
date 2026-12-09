# Setup: going from test videos to automatic posting

Every secret goes in GitHub → your repo → **Settings → Secrets and variables → Actions → New repository secret**.
A platform whose secrets are missing is skipped. Nothing breaks.

## 0. Repo settings (once)

- The workflows ask GitHub for the permissions they need (commit `data/`, create Releases), so the default "Workflow permissions" setting is fine. If your account or org forbids write tokens, set **Settings → Actions → General → Workflow permissions → Read and write**.
- Keep the repo **public**. Actions minutes are then free and unlimited, and the render farm needs them. Your secrets stay hidden either way.

## 1. Free models: `FREELLMAPI_KEYS`

This is one line of JSON listing your free provider keys. Add as many as you have. The bot fails over between them.

```json
[{"platform":"google","key":"AIza..."},{"platform":"groq","key":"gsk_..."},{"platform":"openrouter","key":"sk-or-v1-..."},{"platform":"nvidia","key":"nvapi-..."}]
```

- **Google AI Studio**: aistudio.google.com → Get API key. Use a project **without billing**, so it stays free. Gemini is also the vision judge.
- **Groq**: console.groq.com → API keys.
- **OpenRouter**: openrouter.ai → Keys. Only `:free` models are used.
- **NVIDIA**: build.nvidia.com → Get API key.

Without this secret, videos still get made, but they use the offline script bank and the automatic director. To check your keys, open Actions → Make video with "test" unticked and read the "Start free models" step.

## 1b. Native Hindi voices: `HF_TOKEN`

The voices come from **Indic Parler-TTS** (ai4bharat, free and open, runs on the GitHub runner's CPU). Its model is
free but gated on Hugging Face, so the bot needs a token from an account that accepted its terms:

1. Make a free account at huggingface.co and open huggingface.co/ai4bharat/indic-parler-tts. Click **Agree and access
   repository**. The page should then say you have been granted access.
2. huggingface.co/settings/tokens → **Create new token** → type **Read** → copy it. (A "fine-grained" token works only
   if you tick "Read access to contents of all public gated repos you can access".)
3. Add it as the secret `HF_TOKEN`.

The first run downloads the model (~3.8 GB, about a minute on GitHub) and caches it. Without this secret, or if the
download fails, videos still get made with the edge-tts voices; the "Install" step of Make video then shows a warning.
Parler takes roughly 5-10 minutes of CPU per minute of speech on a GitHub runner (estimate: 2.2 s per second of
speech was measured on an M4 Pro Mac; the runner's 4 vCPUs are slower).

## 2. YouTube: `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`

Follow the steps at the top of [tools/youtube_auth.py](tools/youtube_auth.py). In short:

1. Create a Google Cloud project.
2. Enable YouTube Data API v3.
3. Set up the OAuth consent screen and set it to **In production**.
4. Create a Desktop OAuth client.
5. Run `python tools/youtube_auth.py <id> <secret>`.

The free API quota allows about 6 uploads a day. `platforms.youtube.max_uploads_per_day` keeps the bot under it.

## 3. Instagram + Facebook: `META_PAGE_TOKEN`, `IG_USER_ID`, `FB_PAGE_ID`

You need:
- a Facebook **Page**
- an Instagram **Professional** account (Creator or Business) linked to that Page
- a Meta developer app

Then follow [tools/meta_tokens.py](tools/meta_tokens.py). It turns a short-lived Graph Explorer token into a Page token that doesn't expire, and prints all three values.

- Instagram Reels must be 180 s or shorter. Longer videos skip Instagram (`platforms.instagram.max_seconds`).
- Facebook gets a Reel for videos of 90 s or less, and a normal Page video for longer ones.
- Your app needs `instagram_content_publish` and `pages_manage_posts`. While the app is in Development mode, it can only post to accounts with a role on the app (yours). That's enough for your own channel.

## 3b. Which page this repo runs: repo variable `CHANNEL`

Settings → Secrets and variables → Actions → **Variables** → New repository variable `CHANNEL` = `kids_stories`.
Make, Post and Analytics then load `channels/kids_stories/channel.yaml` on top of `config.yaml` (its schedule, captions,
voices, prompts and posting calendar). Leave it unset to run the mental-health page from `config.yaml` alone.

## 3c. Numbers: the Analytics workflow

Runs daily at 07:30 IST, read-only: `studio/analytics.py` writes `data/performance.json` and `data/learnings.md`; the
next Make feeds the learnings into its idea and script prompts. It uses the same secrets as Post, but the tokens need
read scopes: run `tools/youtube_auth.py` (adds `yt-analytics.readonly`) and `tools/meta_tokens.py` (adds
`instagram_manage_insights`, `read_insights`) as their docstrings say. A missing permission is noted, not fatal.

**YouTube API audit.** Google keeps every video uploaded through the API by an unaudited project **private**. Submit the
free "YouTube API Services Audit and Quota Extension" form for your Cloud project. Until it clears, switch each upload
to Public in YouTube Studio (the 8 AM brief lists them).

## 4. Schedule and look (`config.yaml`)

- `schedule.times` and `schedule.timezone`: when posts go out. Optional: `times_weekend` (Sat, Sun and `holidays`, ISO dates) and `start` (no slots before that date). A channel file can set its own `schedule`. Keep at least 3 hours between slots, because long 3D videos take a while to render.
- `styles.rotate`: the order of styles, for example `["toon", "2d", "anime", "3d"]` or just `["toon"]`.
- `lengths`: length bands and how often each is used. Videos up to 180 s are vertical 9:16 (Shorts and Reels). Longer ones are horizontal 16:9 (normal YouTube videos), unless you set `frame: vertical`.
- `channel.*`: name, brand tag, follow line and **help_line**. The help line shows on every end card, so put your audience's crisis lines there.
- `voice.*`: `engine` (parler or edge), then per voice a Parler description (its first word is one of the model's fixed speakers, e.g. Rohit, Divya, Aman, Rani for Hindi), an edge-tts fallback voice (`edge-tts --list-voices`) and a Kokoro one. Recurring characters keep theirs in `channels/mental_health/cast.json`.

## 5. First live run

1. Actions → **Make video** → untick "test" → Run. About 20-60 minutes later, a Release named `video-…` appears. That is the queue.
2. Actions → **Post video** → tick "now" → Run. The run log prints each platform's link.
3. After that, the hourly Make and the 30-minute Post handle everything.

## Troubleshooting

- Every WARN and ERROR shows as an annotation on the run page.
- The `preview` artifact of each Make run has the judge's contact sheet and the script.
- `data/history.json` shows each video's status, slot and per-platform result or error.
- If Instagram or Facebook says the token expired, run `tools/meta_tokens.py` again and update `META_PAGE_TOKEN`.
- If YouTube says `invalid_grant`, run `tools/youtube_auth.py` again. The consent screen must be "In production".
