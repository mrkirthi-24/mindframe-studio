"""Devanagari Hindi -> Hinglish (Hindi written in Roman letters, the way people type it on Instagram).

Rule-based on purpose: captions for a kids' page must say exactly what the video says, so no model rewrites the
text. Each word is split into syllables, the silent inherent "a" is dropped (end of word, and in the middle where a
vowel comes before and a full syllable after: करना -> karna, लड़की -> ladki), and a short list of very common words
is spelled the usual Hinglish way (है -> hai, नहीं -> nahi, क्यों -> kyun). Latin text, emoji and punctuation pass
through unchanged; । becomes a full stop."""

import re
import unicodedata

CONS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n", "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "n",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n", "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m", "य": "y", "र": "r", "ल": "l", "व": "v", "श": "sh",
    "ष": "sh", "स": "s", "ह": "h", "ळ": "l",
    "क़": "q", "ख़": "kh", "ग़": "gh", "ज़": "z", "ड़": "d", "ढ़": "dh", "फ़": "f", "य़": "y",
}
NUKTA_OF = {"क": "q", "ख": "kh", "ग": "gh", "ज": "z", "ड": "d", "ढ": "dh", "फ": "f", "य": "y"}
VOWELS = {"अ": "a", "आ": "aa", "इ": "i", "ई": "i", "उ": "u", "ऊ": "oo", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au",
          "ऋ": "ri", "ऑ": "o", "ऍ": "e"}
MATRAS = {"ा": "ā", "ि": "i", "ी": "i", "ु": "u", "ू": "oo", "ृ": "ri", "े": "e", "ै": "ai", "ो": "o", "ौ": "au",
          "ॉ": "o", "ॅ": "e"}
HALANT, NUKTA, ANUSVARA, CHANDRA, VISARGA = "्", "़", "ं", "ँ", "ः"
LABIALS = {"p", "ph", "b", "bh", "m"}
DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
WORDS = {
    "है": "hai", "हैं": "hain", "में": "mein", "मैं": "main", "नहीं": "nahi", "नही": "nahi", "यह": "yeh", "वह": "woh",
    "वो": "wo", "ये": "ye", "क्यों": "kyun", "क्यूँ": "kyun", "क्यूं": "kyun", "हूँ": "hoon", "हूं": "hoon", "और": "aur",
    "कि": "ki", "कहाँ": "kahan", "यहाँ": "yahan", "वहाँ": "wahan", "जहाँ": "jahan", "हाँ": "haan", "हां": "haan",
    "कह": "keh", "रह": "reh", "पहले": "pehle", "कहते": "kehte", "कहता": "kehta", "कहती": "kehti", "कहा": "kaha",
    "बहुत": "bahut", "तुम्हें": "tumhe", "मुझे": "mujhe", "हमें": "hume", "उन्हें": "unhe", "इन्हें": "inhe",
    "मैंने": "maine", "राम": "Ram", "कमेंट": "comment", "कमेंट्स": "comments", "फ़ॉलो": "follow", "फॉलो": "follow",
    "लाइक": "like", "शेयर": "share", "सब्सक्राइब": "subscribe", "वीडियो": "video", "स्कूल": "school", "टीचर": "teacher",
    "भारत": "Bharat", "अमेरिका": "America", "नासा": "NASA", "रॉकेट": "rocket", "क्लास": "class", "दिल्ली": "Delhi",
    "मुंबई": "Mumbai", "इंडिया": "India",
    "मैन": "man", "फ़ॉरेस्ट": "forest", "फॉरेस्ट": "forest", "ऑफ़": "of", "पद्म": "Padma", "पद्मश्री": "Padma Shri",
    "असम": "Assam",
    "एक": "ek", "दिन": "din", "रात": "raat", "आज": "aaj", "बात": "baat", "काम": "kaam", "नाम": "naam",
}
LOANS = {  # English words written in Devanagari: keep the English spelling (keys without nukta)
    "स्टेशन": "station",
    "टिकट": "ticket",
    "चेक": "check",
    "वर्ल्ड": "world",
    "कप": "cup",
    "फुटबॉल": "football",
    "टीम": "team",
    "गोलकीपर": "goalkeeper",
    "क्रिकेट": "cricket",
    "विकेटकीपर": "wicketkeeper",
    "विकेट": "wicket",
    "ट्रेन": "train",
    "कलेक्टर": "collector",
    "फाइनल": "final",
    "कोच": "coach",
    "सिंह": "Singh",
    "कैप्टन": "captain",
    "मैच": "match",
    "डॉक्टर": "doctor",
    "पुलिस": "police",
    "कंप्यूटर": "computer",
    "बॉल": "ball",
    "बैट": "bat",
    "फोन": "phone",
    "टीवी": "TV",
    "ओलंपिक": "Olympic",
    "मेडल": "medal",
    "गोल्ड": "gold",
    "साइंस": "science",
    "लैब": "lab",
    "प्लेन": "plane",
    "पायलट": "pilot",
    "पेंसिल": "pencil",
    "होमवर्क": "homework",
    "मैडम": "madam",
    "पार्क": "park",
    "चॉकलेट": "chocolate",
    "केक": "cake",
    "बर्थडे": "birthday",
    "गिफ्ट": "gift",
    "मम्मी": "mummy",
    "टिफिन": "tiffin",
    "बैग": "bag",
    "स्पेस": "space",
    "रिकॉर्ड": "record",
    "कंपनी": "company",
    "बैंक": "bank",
    "बिजनेस": "business",
    "आइडिया": "idea",
    "ऑफिस": "office",
    "सेंचुरी": "century",
    "प्रोफेसर": "professor",
    "इंजीनियर": "engineer",
    "साइकिल": "cycle",
    "बस्ता": "basta",
    "शॉल": "shawl",
    "हॉकी": "hockey",
    "बॉस": "boss",
    "ब्रदर्स": "Brothers",
    "सॉल्व": "solve",
    "पेंटिंग": "painting",
    "स्टेज": "stage",
    "टॉफी": "toffee",
    "स्कूटर": "scooter",
    "ग्रैंडमास्टर": "grandmaster",
    "कॉल": "call",
    "स्क्रीन": "screen",
    "कॉपी": "copy",
    "स्पेलिंग": "spelling",
    "हॉल": "hall",
    "पॉपकॉर्न": "popcorn",
    "कॉलेज": "college",
    "स्टिक": "stick",
    "स्लेट": "slate",
    "बैडमिंटन": "badminton",
    "ब्रश": "brush",
    "असिस्टेंट": "assistant",
    "कॉमनवेल्थ": "Commonwealth",
    "लॉन्च": "launch",
    "शॉट": "shot",
    "स्टार": "star",
    "प्लांट": "plant",
    "फाइल्स": "Files", "फाइल": "file", "ऊँट": "oont", "ऊंट": "oont", "मिस्ट्री": "mystery", "केस": "case",
    "सीजन": "season", "पार्ट": "part", "एपिसोड": "episode",
    "फेवरेट": "favourite", "फेवरिट": "favourite", "सुपरहीरो": "superhero", "हीरो": "hero", "गेम": "game",
    "मोबाइल": "mobile",
    "कार": "car",
    "रेस": "race",
    "प्राइज": "prize",
    "सीट": "seat",
    "बोर्ड": "board",
    "पेपर": "paper",
    "टेस्ट": "test",
    "मार्क्स": "marks",
    "नंबर": "number",
    "प्लीज": "please",
    "सॉरी": "sorry",
    "थैंक्यू": "thank you",
    "ओके": "OK",
    "हैलो": "hello",
}
DEVA = re.compile("[\u0900-\u0963\u0966-\u097f]+")  # not । ॥ (they become full stops)


def _units(word):
    """-> list of [consonant, vowel, tail]: vowel None = inherent a, "" = no vowel (halant); tail = n / m / h"""
    units, i = [], 0
    word = word.replace("ज्ञ", "\0")  # ज्ञ is said "gy" (ज्ञान -> gyaan)
    while i < len(word):
        ch = word[i]
        if ch == "\0" or ch in CONS:
            c = "gy" if ch == "\0" else CONS[ch]
            if i + 1 < len(word) and word[i + 1] == NUKTA:
                c, i = NUKTA_OF.get(ch, c), i + 1
            units.append([c, None, ""])
        elif ch in VOWELS:
            units.append(["", VOWELS[ch], ""])
        elif ch in MATRAS and units:
            units[-1][1] = MATRAS[ch]
        elif ch == HALANT and units:
            units[-1][1] = ""
        elif ch in (ANUSVARA, CHANDRA) and units:
            units[-1][2] = "n"
        elif ch == VISARGA and units:
            units[-1][2] = "h"
        i += 1
    return units


def word(w):
    if w in WORDS:
        return WORDS[w]
    bare = unicodedata.normalize("NFD", w).replace(NUKTA, "")
    if bare in LOANS:
        return LOANS[bare]
    u = _units(w)
    if not u:
        return w
    voiced = [x[1] != "" for x in u]  # has a vowel sound (inherent or written)
    keep_a = [x[1] is None for x in u]
    conjunct_end = len(u) > 1 and u[-2][1] == "" and u[-1][0] in ("r", "y")  # पुत्र -> putra, सूर्य -> surya
    if len(u) > 1 and u[-1][1] is None and u[-1][0] and not u[-1][2] and not conjunct_end:
        keep_a[-1], voiced[-1] = False, False
    for i in range(len(u) - 2, 0, -1):  # medial: V C(a) C V -> drop that a
        if keep_a[i] and u[i][0] and not u[i][2] and voiced[i - 1] and u[i + 1][0] and voiced[i + 1]:
            keep_a[i], voiced[i] = False, False
    out = []
    for i, (c, v, tail) in enumerate(u):
        if c == "v":
            c = "v" if i == 0 and v not in ("a", "ā", "o") else "w"  # वाला -> wala, वो -> wo
        if not c and v == "e" and i > 0 and voiced[i - 1]:
            v = "ye"  # गए -> gaye, लिए -> liye
        if v is None:
            v = "a" if keep_a[i] else ""
        if v == "ā":  # aa only in one closed syllable (बात -> baat, काम -> kaam), else a (कहानी -> kahani)
            v = "aa" if i == 0 and len(u) == 2 and not voiced[1] else "a"
        if v == "oo" and (i == len(u) - 1 or tail):  # करूँगा -> karunga
            v = "u"
        if tail == "n":
            nxt = u[i + 1][0] if i + 1 < len(u) else ""
            tail = "m" if nxt in LABIALS else "n"
        out.append(c + v + tail)
    return "".join(out)


def convert(text, names=()):
    """Hinglish for one string; names (Roman, e.g. the cast's) are capitalised wherever they appear"""
    if not text:
        return text or ""
    t = DEVA.sub(lambda m: word(m.group(0)), str(text).translate(DIGITS))
    t = t.replace("।", ".").replace("॥", ".")
    for n in sorted({n.lower() for n in names if n}, key=len, reverse=True):
        t = re.sub(rf"\b{re.escape(n)}\b", n.capitalize(), t, flags=re.I)
    return re.sub(r"(^|[.!?]\s+|\n)([a-z])", lambda m: m.group(1) + m.group(2).upper(), t)


def transcript(script, names=()):
    """the story as said in the video, one line per script line; characters' lines get their name"""
    who = {c.get("id"): c.get("name") for c in script.get("cast") or [] if c.get("id")}
    rows = []
    for ln in script.get("lines") or []:
        text = convert(ln.get("text", ""), names)
        if not text.strip():
            continue
        sp = ln.get("speaker")
        name = who.get(sp) or ""
        rows.append(f"{name}: {text}" if sp and sp != "narrator" and name else text)
    return "\n".join(rows)
