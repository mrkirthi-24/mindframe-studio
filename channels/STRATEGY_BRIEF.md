# Brief for a growth strategist: our two pages, our videos, what the studio can make

Written 2026-12-09 for a new chat that will plan how to launch and grow these pages on Instagram and YouTube. It sums
up what is built and decided so far. The detailed rules live in the files linked below; those files win if anything
here disagrees.

## 1. The two pages

| | Kids page | Mental-health page |
|---|---|---|
| Name | **कहानी पिटारा** (Kahaani Pitara, "a treasure box of stories"), handle **@kahaani.pitara**. Owner's pick 2026-12-09 (replaced Claude's earlier कहानी की पोटली) | **MindFrame** is a working name only, not final |
| Audience | Indian children about 6-12, watched with a parent or older sibling, plus adults who loved these stories as kids. On Instagram the account holders are parents (13+ rule) | Young Indians 18-35 who feel anxious, stressed, lonely, burnt out or stuck, and scroll at night |
| Promise | In under a minute a child hears a story worth retelling at dinner and keeps ONE simple idea (practice, don't give up, think smart, be kind) | In about a minute they feel understood and leave with ONE small thing to try today |
| Tone | Warm, playful, clear, like a favourite didi telling a bedtime story. Never preachy | Warm, calm, honest, a bit playful, like a kind elder sibling who studied psychology. Never a doctor or guru |
| Language | Simple spoken Hindi in Devanagari, short sentences, "तुम" | Hindi the way young Indians talk (Hinglish words spelled in Devanagari), flowing story sentences, "तुम" |
| Look | `kahani` style: Indian storybook cartoon, deep 2.5D sets (palace, village, school, city), pill-shaped characters, speech bubbles, big number cards. Based on a reel the owner sent (instagram.com/reel/DgPPnCtBOhg) | `toon` style: 90s TV-cartoon look (owner's reference was Dexter's Laboratory, original characters only). Switching this page to `kahani` too is undecided |
| Length | 30-40 s of speech, whole video 45 s or less (short-form v2, 2026-12-12; was 40-55 s) | Mostly 45-70 s reels; the studio can also make 2-5 min videos |
| Rules file | [kids_stories/NICHE.md](kids_stories/NICHE.md) | [mental_health/NICHE.md](mental_health/NICHE.md), research: [mental_health/RESEARCH.md](mental_health/RESEARCH.md) |

### Genres

**Kids page:** three content pillars.
1. **True stories of great Indians**: a childhood moment, a struggle, a turn, the result. Every fact must be true and
   well documented; no invented quotes. Examples so far: Sachin, Kalam, Dashrath Manjhi, Kalpana Chawla, Ramanujan,
   Lal Bahadur Shastri, Dhoni, C. V. Raman, Neeraj Chopra.
2. **Clever and funny folk tales**: Akbar-Birbal (the owner's favourite so far: 8 of 20 videos, including a run of
   five), Tenali Raman, Sheikh Chilli, classic fables (the honest woodcutter). Classic versions only.
3. **Original small stories** with a clear moral, set in an Indian school, village or home (none made yet).

**Mental-health page:** story-first, never a lecture. Formats: a story (a recurring character lives a moment, then a
small turn and a tool), an explainer ("why your brain does X"), myth vs fact, a guided moment (breathing,
grounding). Topics come from RESEARCH.md: family expectations and guilt, going quiet after college, work stress and
Sunday dread, feeling behind ("sab settle ho gaye"), 2 AM overthinking, people-pleasing, comparison, hiding feelings,
marriage pressure. The recurring cast is the Sharma family from Indore (Aarav 26, software engineer in Bengaluru;
Meera 23, his sister, job hunting; Papa; Mummy; cousin Riya; friend Kabir in Pune; teammate Neha). Their lives move
forward from video to video. [cast.json](mental_health/cast.json)

## 2. What every video is built on (the house formula)

- **Hook in the first line**, 2 seconds, a concrete picture with a number or an exact sentence:
  "एक आदमी, एक हथौड़ा, और बाईस साल।" / "बानवे नंबर। और घर में पहला सवाल: बाकी के आठ कहाँ गए?" Never a greeting or "आज हम
  बात करेंगे".
- **One hero, one problem, a turn at about two-thirds, an ending that calls back to the hook** (built for rewatches).
- **One idea a viewer can repeat**, shown on a card at the end.
- **End card**: a comment question ("तुम होते तो क्या करते? कमेंट में बताओ!") and the follow line "ऐसी और कहानियों के
  लिए follow करो". The mental-health page also always shows a help line (Tele-MANAS 14416).
- **Share line** on the mental-health page ("ये उस दोस्त को भेजो जो चुप हो गया है").
- On screen: a title card, word-by-word Hindi captions, speech bubbles for characters, number cards ("बाईस साल",
  "6 महीने"), key-point cards, thought clouds, small effects (sparkles, petals, light rays).
- 1080x1920 vertical, 30 fps, about -14 LUFS, original synth music under the voice.

## 3. Voices

Owner's pick, 2026-12-09, after a Hindi A/B: **Gemini TTS voice Puck** (free AI Studio tier) reads every male line,
narrator and characters alike; **edge-tts Madhur** takes over only if Gemini fails. Women and girls use edge Swara.
The owner judges every new voice by ear first. (Earlier renders used Indic Parler-TTS: Varun / Aman narrators.)
- Mental-health videos have not been re-voiced yet; they still use Parler.

## 4. What exists right now

Nothing has been posted anywhere yet, and neither page has been created.

**Kids page: 20 finished videos**, each under 60 s. Current versions, all voiced by Gemini Puck: `test-videos/kids-puck/`.
The Narrator column below is the older Parler render in `test-videos/kids/`.

| # | Title | Kind | Narrator |
|---|---|---|---|
| 01 | सचिन के तेरह सिक्के 🏏 | true story | Divya (female; owner disliked this voice) |
| 02 | अख़बार वाला लड़का, जो राष्ट्रपति बना 🚀 (Kalam) | true story | Divya |
| 03 | एक आदमी, एक हथौड़ा, बाईस साल ⛰️ (Manjhi) | true story | Divya |
| 04 | बीरबल की खिचड़ी 🍲 | Akbar-Birbal | Divya |
| 05 | तेनाली राम और कुएँ वाले चोर 🪣 | Tenali | Divya |
| 06 | तारों वाली लड़की 🚀 (Kalpana Chawla) | true story | Varun |
| 07 | कौवों की गिनती 🐦 | Akbar-Birbal | Varun |
| 08 | गिनती का जादूगर 🔢 (Ramanujan) | true story | Varun |
| 09 | शेख़चिल्ली के सपने 🏺 | folk tale | Varun |
| 10 | नदी पार वाला स्कूल 🏫 (Shastri) | true story | Varun |
| 11 | टिकट कलेक्टर से कप्तान 🏏 (Dhoni) | true story | Aman bold |
| 12 | हथेली पर बाल क्यों नहीं? ✋ | Akbar-Birbal | Aman bold |
| 13 | समुद्र नीला क्यों है? 🌊 (C. V. Raman) | true story | Aman bold |
| 14 | ईमानदार लकड़हारा 🪓 | fable | Aman bold |
| 15 | गोल-मटोल लड़का, गोल्ड मेडल 🥇 (Neeraj Chopra) | true story | Aman bold |
| 16 | लकीर छोटी करो 📏 | Akbar-Birbal | Varun |
| 17 | मुर्ग़ा कौन? 🥚 | Akbar-Birbal | Varun |
| 18 | सच और झूठ में फ़र्क 👂👁️ | Akbar-Birbal | Varun |
| 19 | पेड़ की गवाही 🌳 | Akbar-Birbal | Varun |
| 20 | ऊँट की गर्दन टेढ़ी क्यों? 🐪 | Akbar-Birbal | Varun |

Post the `kids-puck` versions (01-05's disliked narrator is gone there). Scripts (hook, lines, title, comment
question) are in `channels/kids_stories/launch/*.json`.

**Mental-health page: 5 launch videos** in `test-videos/launch/` with captions, YouTube titles and pinned-comment
ideas in [test-videos/launch/POSTING.md](../test-videos/launch/POSTING.md). They were rendered in the 3D style, which
the owner later rejected. Only 01 has been re-rendered in `toon` (`test-videos/toon-test/`), so the other four need a
re-render before posting.
1. बाकी के आठ नंबर कहाँ गए? (92 marks, family pressure; the recommended first post)
2. कॉलेज ग्रुप में आख़िरी मैसेज कब किया था? (going quiet, loneliness)
3. रात के 2:07 बजे दिमाग़ क्यों नहीं सोता? (2 AM overthinking)
4. 'और बेटा, जॉब लगी?' वाली शादी (comparison at a wedding)
5. सत्रह बार 'हाँ', ख़ुद को एक बार भी नहीं (people-pleasing)

## 5. What the studio can do (use this when planning)

- **Make videos on demand from a topic list.** Each video is a JSON script (title, narrator lines, characters'
  lines, comment question, optional hand-directed shots). A strategist can hand over series ideas, hooks and
  comment questions, and a production chat turns them into videos. One ~50 s video takes about 5 minutes to render
  on the Mac; a batch of five takes about 25 minutes.
- **Post on a schedule automatically** from GitHub Actions (free): YouTube Shorts, Instagram Reels, Facebook Reels.
  The default is 3 a day at 09:00, 14:00 and 19:30 IST, set in `config.yaml` under `schedule`. Hashtags, titles,
  captions and the YouTube category are set per channel. Posting needs the account tokens in [SETUP.md](../SETUP.md);
  none are set up for these pages yet.
- **Formats it can draw**: stories with 1-3 characters, true-story retellings, number reveals, myth vs fact cards,
  breathing guides, longer 2-5 min videos (horizontal above 3 minutes), series with recurring characters, the same
  story in several styles.
- **Places it can draw** (20): palace court, village, classroom, bedroom, living room, kitchen, office, cafe,
  therapy room, park, city street, rooftop, beach, forest, bus stop, mountain, cricket ground, launch pad, lake, and
  "mind space" (the inner world). Day, evening, night or dawn. Props include a crowd, coins, a cricket bat and stumps,
  newspapers, birds, a rocket, an airplane, books, a trophy, a diya, a treasure chest, a cart, a camel. Adding a new
  place or prop is code work in the engine, so ask production before planning a series around one.

## 6. Limits a strategy must respect

- **Free tools only.** No paid APIs, no paid ads budget assumed, no AI video or AI images: all animation is drawn by
  code. Voices are free open models.
- **No trending audio.** Videos carry our own voice-over and original music. Posting through the API cannot attach
  Instagram's licensed trending sounds.
- **YouTube "made for kids"** is switched on for the kids page (a legal requirement for children's content). On YouTube
  that turns off comments, the notification bell, end screens and personalised ads, so the "comment below" end card
  works on Instagram but not on YouTube. A strategy should plan for that (for example, a different YouTube end line).
- **Kids page**: no violence, fear, ghosts, insults, body shaming, brands or adult themes. True stories must be
  accurate. Every video under 60 s.
- **Mental-health page**: a safety gate blocks self-harm details, diagnoses, medication advice and cure promises; the
  help line is on every end card. No invented statistics (RESEARCH.md has the sourced ones). Never mock parents.
- **Recurring characters, voices and look stay consistent**: a new voice needs the owner's listen first.

## 7. Open decisions for the owner

1. The @handles for both pages (kids page: @kahaani.pitara, decided 2026-12-09).
2. A final name for the mental-health page (MindFrame is a placeholder).
3. Whether the mental-health page switches to the `kahani` look.
4. Re-voicing kids videos 01-05 before they are posted.
5. Posting rhythm per page (the 3-a-day default is untested for these audiences).
6. How to handle YouTube's comment-off rule for the kids page.

## 8. Where things are

```
channels/kids_stories/     NICHE.md (rules), channel.yaml (name, voices, hashtags, made_for_kids), launch/ (scripts 01-20), topics.json
channels/mental_health/    NICHE.md, RESEARCH.md (audience research + what works on Instagram), cast.json, launch/ (scripts 01-05)
config.yaml                schedule, platforms, lengths, styles, default voices
test-videos/kids/          the 20 kids videos
test-videos/launch/        the 5 mental-health launch videos + POSTING.md (captions, titles, order)
SETUP.md                   accounts and tokens needed to post automatically
```
