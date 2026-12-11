"""Builds the 6 part scripts of Birbal Files S1 "शाही ख़ज़ाने का भूत" (one JSON per part, same shape as inbox scripts).
Edit the parts here, then: python channels/akbar_birbal/series/s1/build.py"""
import copy
import json
from pathlib import Path

HERE = Path(__file__).parent
BASE = json.loads((HERE.parents[1] / "cast.json").read_text())["cast"]
VOICE = next(c for c in BASE if c["id"] == "akbar")["voice"]


def base(cid):
    c = copy.deepcopy(next(c for c in BASE if c["id"] == cid))
    c.pop("bio", None)
    return c


CAST = {
    "akbar": base("akbar"),
    "birbal": base("birbal") | {"role": "witty minister, the detective"},
    "mulla": {"id": "mulla", "name": "Mulla Do Pyaza", "gender": "male", "role": "courtier, Birbal's jealous rival (secretly the ghost)", "voice": VOICE,
              "look": {"hairStyle": "short", "hair": "#7a7a85", "skin": "#c68b62", "top": "#3a5a40", "outfit": "kurti", "bottom": "#f4f1ea",
                       "accent": "#f4f1ea", "hat": "turban", "beard": True, "mustache": True, "body": "slim", "height": 1.1, "glasses": False}},
    "bhoot": {"id": "bhoot", "name": "Bhoot", "gender": "male", "role": "tall white ghost (a man covered in flour)", "voice": VOICE,
              "look": {"hairStyle": "short", "hair": "#f4f1ea", "skin": "#f6d5bd", "top": "#f4f1ea", "outfit": "kurti", "bottom": "#f4f1ea",
                       "accent": "#f4f1ea", "beard": True, "mustache": True, "body": "slim", "height": 1.1, "glasses": False}},
    "bhola": {"id": "bhola", "name": "Bhola", "gender": "male", "role": "royal cook, short and round, scared of ghosts", "voice": VOICE,
              "look": {"hairStyle": "bald", "hair": "#1f1a24", "skin": "#a66e4a", "top": "#f2d16b", "outfit": "shirt", "bottom": "#3d405b",
                       "accent": "#d62828", "hat": "gamchha", "mustache": True, "beard": False, "body": "round", "height": 0.92, "glasses": False}},
}


def A(cid, x=0.5, pose="stand", expr="neutral", facing="front", hold=None):
    a = {"id": cid, "x": x, "pose": pose, "expression": expr, "facing": facing}
    if hold:
        a["hold"] = hold
    return a


def ov(kind="none", text=None, items=None):
    o = {"kind": kind}
    if text:
        o["text"] = text
    if items:
        o["items"] = items
    return o


def part(n, slug, title, topic, question, caption, cast, place, time, beats):
    """beats: (speaker, text, actors, shot, move, overlay, props, fx, mood, bubble)"""
    lines, shots = [], []
    for i, (spk, text, actors, shot, move, o, props, fx, mood, bubble) in enumerate(beats):
        lines.append({"speaker": spk, "text": text})
        pl, tm = place, time
        if isinstance(o, tuple):  # (overlay, place, time) override
            o, pl, tm = o
        s = {"line": i, "place": pl, "time": tm, "cast": actors, "shot": shot, "move": move, "overlay": o,
             "props": props, "fx": fx, "mood": mood, "cut": "cut"}
        if spk != "narrator":
            s["focus"] = spk
        if bubble:
            s["bubble"] = bubble
        shots.append(s)
    return {
        "slug": f"birbal-files-s1-{n}-{slug}", "tag": "बीरबल फ़ाइल्स", "title": title, "topic": topic, "question": question,
        "caption": caption, "hashtags": ["#akbarbirbal", "#birbal", "#mysterystory", "#hindistory", "#bhoot"],
        "cast": [CAST[c] for c in cast], "lines": lines, "shots": shots, "style": "kahani", "language": "hi", "format": "story",
    }


N = "narrator"
DIYA = [{"id": "diya", "x": 0.86}]
COINS_OPEN = [{"id": "chest", "x": 0.5, "label": "open"}]
HAWAN = [{"id": "pot_fire", "x": 0.82}]
CROWD = [{"id": "crowd", "x": 0.5}]

PARTS = []

# ---------------------------------------------------------------- Part 1: the ghost appears, 100 coins gone, white powder
PARTS.append(part(
    1, "aadhi-raat-ka-bhoot", "शाही ख़ज़ाने में भूत! 👻 भाग 1/6",
    "Birbal Files S1 part 1/6: at midnight hungry Akbar sneaks to the kitchen, hears anklet bells and sees a tall white ghost at the treasury; he runs. Morning: 100 gold coins gone. Birbal jokes ghosts don't need gold and finds white powder on the floor. Viewers guess what the powder is.",
    "ये सफ़ेद चीज़ क्या है? कमेंट में अंदाज़ा लगाओ!",
    "बीरबल फ़ाइल्स, भाग 1/6 👻 आधी रात, छन-छन की आवाज़, और शाही ख़ज़ाने के दरवाज़े पर एक सफ़ेद भूत! सौ मोहरें गायब... और ज़मीन पर एक सुराग़। आपका अंदाज़ा क्या है?",
    ["akbar", "bhoot", "birbal"], "palace", "night", [
        (N, "आधी रात। पूरा महल सो रहा था... सिवाय बादशाह अकबर के।", [A("akbar", 0.5, "walk", "calm", "right")], "wide", "push_in", ov("title", "बीरबल फ़ाइल्स • भाग 1"), DIYA, [], "mystery", None),
        (N, "पेट में चूहे दौड़ रहे थे। चुपके से चले रसोई की तरफ़... लड्डू खाने।", [A("akbar", 0.4, "walk", "happy", "right")], "medium", "drift", ov(), [], [], "upbeat", None),
        (N, "तभी... छन... छन... छन...", [A("akbar", 0.5, "stand", "anxious", "front")], "close", "push_in", ov(), [], ["dust"], "mystery", None),
        (N, "ख़ज़ाने के दरवाज़े पर खड़ा था... एक लंबा, सफ़ेद भूत!", [A("bhoot", 0.5, "stand", "angry", "front")], "wide", "push_in", ov(), DIYA, ["dust"], "tense", None),
        ("bhoot", "हा हा हा! ये ख़ज़ाना अब मेरा है!", [A("bhoot", 0.5, "point", "angry", "front")], "close", "push_in", ov(), [], ["storm_cloud"], "tense", "ख़ज़ाना मेरा है!"),
        ("akbar", "भ... भ... भूत! बचाओ!", [A("akbar", 0.5, "stand", "surprised", "front")], "close", "static", ov(), [], ["speed_lines"], "tense", "भ... भूत!"),
        (N, "हिंदुस्तान के बादशाह, लड्डू छोड़कर ऐसे भागे... जैसे पीछे शेर पड़ा हो!", [A("akbar", 0.3, "walk", "anxious", "left")], "wide", "pan_left", ov(), [], ["speed_lines"], "upbeat", None),
        (N, "सुबह ख़ज़ाने की गिनती हुई... और सौ सोने की मोहरें गायब!", [A("birbal", 0.25, "stand", "surprised", "right")], "wide", "push_in", (ov("stat", "मोहरें गायब", ["100"]), "palace", "day"), COINS_OPEN, [], "tense", None),
        ("akbar", "बीरबल! हमने अपनी आँखों से भूत देखा है!", [A("birbal", 0.3, "stand", "calm", "right"), A("akbar", 0.68, "talk", "anxious", "left")], "medium", "push_in", (ov(), "palace", "day"), [], [], "tense", "हमने भूत देखा!"),
        ("birbal", "जहाँपनाह, भूत को सोने की मोहरें किसलिए? भूतों का बाज़ार लगता है क्या?", [A("birbal", 0.32, "talk", "happy", "right"), A("akbar", 0.7, "stand", "angry", "left")], "medium", "drift", (ov(), "palace", "day"), [], [], "upbeat", "भूतों का बाज़ार?"),
        ("akbar", "मज़ाक नहीं, बीरबल! तीन दिन में भूत पकड़ो!", [A("akbar", 0.5, "point", "angry", "front")], "close", "push_in", (ov("keypoint", "तीन दिन में भूत पकड़ो!"), "palace", "day"), [], [], "tense", None),
        (N, "बीरबल पहुँचे ख़ज़ाने के दरवाज़े पर। ज़मीन पर कुछ सफ़ेद-सफ़ेद बिखरा था।", [A("birbal", 0.5, "walk", "calm", "right")], "wide", "drift", (ov(), "palace", "day"), [], ["dust"], "mystery", None),
        (N, "बीरबल ने उँगली से उठाया... सूँघा...", [A("birbal", 0.5, "stand", "surprised", "front")], "close", "push_in", (ov(), "palace", "day"), [], ["sparkles"], "mystery", None),
        ("birbal", "अहा! ये भूत... कोई भूत नहीं है!", [A("birbal", 0.5, "point", "happy", "front")], "close", "push_in", (ov(), "palace", "day"), [], ["light_rays"], "mystery", "ये भूत नहीं है!"),
        (N, "तो बताओ, ये सफ़ेद चीज़ क्या थी? कमेंट में लिखो... जवाब कल!", [A("akbar", 0.3, "stand", "surprised", "right"), A("birbal", 0.7, "stand", "happy", "left")], "wide", "drift", (ov("list", None, ["राख?", "चूना?", "आटा?"]), "palace", "day"), [], [], "mystery", None),
    ]))

# ---------------------------------------------------------------- Part 2: it's flour -> cook Bhola blamed; ghost returns while Bhola is locked up
PARTS.append(part(
    2, "aate-ka-suraag", "भूत का सुराग़: आटा! 👻 भाग 2/6",
    "Birbal Files S1 part 2/6: the white powder is flour, which leads to the royal kitchen and cook Bhola, covered in flour. Mulla Do Pyaza blames Bhola and pitches a 1000-coin ghost hawan. Birbal notes the ghost was tall and Bhola is short. Bhola is locked up anyway, and that night the ghost comes again.",
    "अगर भोला भूत नहीं, तो भूत कौन है? कमेंट में लिखो!",
    "बीरबल फ़ाइल्स, भाग 2/6 🔍 सुराग़ निकला आटा... और आटा मिलता है शाही रसोई में! पर भोला को बंद करने के बाद भी भूत फिर आया। अब बताओ, असली भूत कौन? (भाग 1 पहले देखो)",
    ["birbal", "mulla", "bhola"], "palace", "day", [
        (N, "पिछली बार: भूत, सौ मोहरें गायब, और ज़मीन पर सफ़ेद पाउडर।", [A("birbal", 0.5, "stand", "calm", "front")], "wide", "push_in", (ov("title", "बीरबल फ़ाइल्स • भाग 2"), "palace", "day"), COINS_OPEN, [], "mystery", None),
        ("birbal", "ये है... आटा!", [A("birbal", 0.5, "point", "happy", "front")], "close", "push_in", (ov("keypoint", "सुराग़ 1: आटा"), "palace", "day"), [], ["sparkles"], "upbeat", "आटा!"),
        (N, "आधी रात को आटा? वो मिलता है... शाही रसोई में!", [A("birbal", 0.4, "walk", "calm", "right")], "wide", "drift", ov(), [], [], "mystery", None),
        (N, "रसोई में मिले भोला रसोइया... सिर से पैर तक आटे में सने हुए।", [A("bhola", 0.5, "work", "happy", "front")], "medium", "push_in", ov(), [], ["dust"], "upbeat", None),
        (N, "तभी टपक पड़े... मुल्ला दो प्याज़ा।", [A("bhola", 0.3, "stand", "surprised", "right"), A("mulla", 0.7, "walk", "angry", "left")], "wide", "drift", ov(), [], [], "tense", None),
        ("mulla", "पकड़ लिया! यही है भूत! आटा भी इसी के पास है!", [A("bhola", 0.3, "stand", "anxious", "right"), A("mulla", 0.7, "point", "angry", "left")], "medium", "push_in", ov(), [], ["speed_lines"], "tense", "यही है भूत!"),
        ("bhola", "मैं? भूत? हुज़ूर, मुझे तो भूत के नाम से ही चक्कर...", [A("bhola", 0.5, "talk", "anxious", "front")], "close", "push_in", ov(), [], [], "tense", "मैं? भूत?"),
        (N, "और भोला... वहीं धड़ाम! बेहोश!", [A("bhola", 0.5, "lie", "tired", "front")], "medium", "static", ov(), [], ["speed_lines"], "upbeat", None),
        ("mulla", "नाटक कर रहा है! बड़ा हवन करवाना पड़ेगा। बस हज़ार मोहरें लगेंगी।", [A("mulla", 0.5, "talk", "happy", "front")], "close", "push_in", ov("keypoint", "हवन = 1000 मोहरें"), [], [], "tense", "बड़ा हवन करवाओ!"),
        (N, "पर बीरबल कुछ और ही सोच रहे थे।", [A("birbal", 0.5, "stand", "calm", "front")], "close", "push_in", ov(), [], ["thought_cloud"], "mystery", None),
        ("birbal", "भूत तो बहुत लंबा था। और हमारा भोला? ठिगना, गोल-मटोल!", [A("birbal", 0.3, "point", "happy", "right"), A("bhola", 0.68, "stand", "surprised", "left")], "medium", "drift", ov(), [], [], "upbeat", "भूत लंबा था!"),
        (N, "फिर भी, मुल्ला की ज़िद पर, भोला को रात भर कमरे में बंद किया गया।", [A("bhola", 0.5, "sit", "sad", "front")], "medium", "pull_out", (ov(), "palace", "night"), DIYA, [], "sad", None),
        (N, "आधी रात... फिर वही आवाज़... छन... छन... छन...", [A("birbal", 0.5, "stand", "anxious", "front")], "close", "push_in", (ov(), "palace", "night"), [], ["dust"], "mystery", None),
        (N, "भूत फिर आया! जबकि भोला ताले में बंद था!", [A("birbal", 0.3, "stand", "surprised", "right"), A("mulla", 0.7, "stand", "neutral", "left")], "wide", "push_in", (ov("keypoint", "भोला बंद... फिर भी भूत!"), "palace", "night"), [], ["storm_cloud"], "tense", None),
        (N, "तो भूत कौन है? अपना शक कमेंट में लिखो!", [A("birbal", 0.5, "stand", "calm", "front")], "wide", "drift", (ov("list", None, ["कोई दरबारी?", "असली भूत?", "कोई और?"]), "palace", "night"), [], [], "mystery", None),
    ]))

# ---------------------------------------------------------------- Part 3: Birbal's night watch; the ghost drops a half-eaten onion
PARTS.append(part(
    3, "pyaaz-wala-bhoot", "भूत प्याज़ खाता है?! 🧅 भाग 3/6",
    "Birbal Files S1 part 3/6: Birbal keeps watch outside the treasury, Akbar hides behind a pillar and his stomach growls. The tall white ghost comes; Birbal politely compliments its anklets; the ghost flees and drops a half-eaten onion. Who in court loves onions most?",
    "दरबार में प्याज़ का सबसे बड़ा शौक़ीन कौन? कमेंट में नाम लिखो!",
    "बीरबल फ़ाइल्स, भाग 3/6 🧅 बीरबल और बादशाह, आधी रात, भूत के सामने! और भूत छोड़ गया एक अजीब सुराग़... आधा खाया प्याज़! शक किस पर है?",
    ["akbar", "birbal", "bhoot"], "palace", "night", [
        (N, "अब बीरबल ने ठान लिया... आज रात भूत से ख़ुद मिलेंगे!", [A("birbal", 0.5, "stand", "calm", "front")], "wide", "push_in", ov("title", "बीरबल फ़ाइल्स • भाग 3"), DIYA, [], "mystery", None),
        (N, "ख़ज़ाने के बाहर बैठे बीरबल... और खंभे के पीछे छुपे बादशाह अकबर।", [A("birbal", 0.3, "sit", "calm", "right"), A("akbar", 0.72, "stand", "anxious", "left")], "wide", "drift", ov(), DIYA, [], "mystery", None),
        ("akbar", "बीरबल... अगर भूत ने हमें खा लिया तो?", [A("akbar", 0.5, "talk", "anxious", "front")], "close", "push_in", ov(), [], [], "tense", "भूत ने खा लिया तो?"),
        ("birbal", "घबराइए मत, जहाँपनाह। ये भूत मोहरें खाता है... बादशाह नहीं।", [A("birbal", 0.5, "talk", "happy", "front")], "close", "drift", ov(), [], [], "upbeat", "ये मोहरें खाता है!"),
        (N, "तभी... गुर्र्र्र... डरावनी आवाज़! पर ये भूत नहीं... बादशाह का पेट था!", [A("akbar", 0.5, "stand", "surprised", "front")], "medium", "push_in", ov(), [], ["speed_lines"], "upbeat", None),
        ("akbar", "माफ़ करना... कल लड्डू खा ही नहीं पाए थे।", [A("akbar", 0.5, "talk", "happy", "front")], "close", "static", ov(), [], [], "upbeat", "लड्डू रह गए थे..."),
        (N, "और फिर... छन... छन... छन...", [A("birbal", 0.3, "stand", "anxious", "right"), A("akbar", 0.72, "stand", "anxious", "left")], "wide", "push_in", ov(), [], ["dust"], "mystery", None),
        (N, "सफ़ेद भूत! लंबा... बहुत लंबा... हाथ में दिया।", [A("bhoot", 0.45, "walk", "angry", "right")], "wide", "push_in", ov(), DIYA, ["dust"], "tense", None),
        ("bhoot", "कौन है वहाँ? भाग जाओ, वरना श्राप दे दूँगा!", [A("bhoot", 0.5, "point", "angry", "front")], "close", "push_in", ov(), [], ["storm_cloud"], "tense", "भाग जाओ!"),
        ("birbal", "नमस्ते भूत जी! आपकी पायल बड़ी सुंदर है। कहाँ से ख़रीदी?", [A("birbal", 0.3, "wave", "happy", "right"), A("bhoot", 0.7, "stand", "surprised", "left")], "medium", "drift", ov(), [], [], "upbeat", "पायल कहाँ से ली?"),
        (N, "भूत एक पल को रुका... फिर सिर पर पैर रखकर भागा!", [A("bhoot", 0.4, "walk", "anxious", "left")], "wide", "pan_left", ov(), [], ["speed_lines"], "upbeat", None),
        (N, "भागते हुए कुछ गिरा। बीरबल ने उठाया... आधा खाया हुआ प्याज़!", [A("birbal", 0.5, "stand", "surprised", "front")], "close", "push_in", ov("keypoint", "सुराग़ 2: आधा खाया प्याज़ 🧅"), [], ["sparkles"], "mystery", None),
        ("akbar", "भूत... प्याज़ खाता है?!", [A("akbar", 0.5, "stand", "surprised", "front")], "close", "push_in", ov(), [], [], "upbeat", "प्याज़?!"),
        ("birbal", "जहाँपनाह, ये भूत नहीं, इंसान है। लंबा है... और इसे प्याज़ बहुत पसंद है!", [A("birbal", 0.32, "point", "happy", "right"), A("akbar", 0.7, "stand", "surprised", "left")], "medium", "push_in", ov(), [], ["light_rays"], "mystery", "ये इंसान है!"),
        (N, "दरबार में प्याज़ का सबसे बड़ा शौक़ीन कौन? कमेंट में नाम लिखो!", [A("birbal", 0.3, "stand", "calm", "right"), A("akbar", 0.7, "stand", "neutral", "left")], "wide", "drift", ov("list", None, ["सुराग़: आटा", "लंबा कद", "आधा प्याज़"]), [], [], "mystery", None),
    ]))

# ---------------------------------------------------------------- Part 4: Mulla's hawan + "ghost's message": Birbal must leave; the pot clinks
PARTS.append(part(
    4, "birbal-mahal-se-bahar", "बीरबल महल से बाहर?! 😱 भाग 4/6",
    "Birbal Files S1 part 4/6: Mulla Do Pyaza arrives with a hawan pot and claims the ghost told him in a dream that the coins return only if Birbal leaves. He forbids anyone to touch the pot; it clinks when he bends. Three days are over: Akbar orders Birbal out of the palace. Birbal asks for one last night.",
    "क्या बीरबल की नौकरी बचेगी? कमेंट में बताओ!",
    "बीरबल फ़ाइल्स, भाग 4/6 😱 भूत का 'संदेश': बीरबल को महल से निकालो! तीन दिन पूरे, भूत अब भी आज़ाद... और मुल्ला के कलश से आई एक अजीब आवाज़। क्या आपने सुराग़ पकड़ा?",
    ["akbar", "birbal", "mulla"], "palace", "day", [
        (N, "तीसरी सुबह। मुल्ला दो प्याज़ा पहुँचे दरबार में... हाथ में हवन का कलश।", [A("mulla", 0.4, "walk", "happy", "right", hold="pot")], "wide", "push_in", ov("title", "बीरबल फ़ाइल्स • भाग 4"), HAWAN, [], "mystery", None),
        ("mulla", "जहाँपनाह! कल रात भूत ने मेरे सपने में आकर संदेश दिया है!", [A("mulla", 0.5, "talk", "surprised", "front", hold="pot")], "close", "push_in", ov(), [], ["thought_cloud"], "mystery", "भूत का संदेश!"),
        ("akbar", "क्या संदेश, मुल्ला जी?", [A("akbar", 0.5, "talk", "anxious", "front")], "close", "static", ov(), [], [], "tense", "क्या संदेश?"),
        ("mulla", "भूत कहता है: जब तक बीरबल महल में है, मोहरें वापस नहीं आएँगी!", [A("birbal", 0.3, "stand", "surprised", "right"), A("mulla", 0.7, "point", "angry", "left", hold="pot")], "medium", "push_in", ov("keypoint", "भूत कहता है: बीरबल को निकालो!"), [], ["storm_cloud"], "tense", None),
        (N, "पूरा दरबार सन्न।", [A("akbar", 0.5, "sit", "surprised", "front")], "wide", "pull_out", ov(), CROWD, [], "tense", None),
        ("birbal", "बड़ा समझदार भूत है। मेरा नाम तक याद है!", [A("birbal", 0.5, "talk", "happy", "front")], "close", "drift", ov(), [], [], "upbeat", "समझदार भूत है!"),
        ("mulla", "हँसो मत! हवन होगा, और ये कलश कोई नहीं छुएगा... भूत नाराज़ हो जाएगा!", [A("mulla", 0.5, "talk", "angry", "front", hold="pot")], "close", "push_in", ov(), HAWAN, [], "tense", "कलश मत छूना!"),
        (N, "बीरबल ने देखा, मुल्ला कलश को ऐसे पकड़े थे... जैसे उसमें जान हो।", [A("birbal", 0.3, "stand", "calm", "right"), A("mulla", 0.7, "stand", "anxious", "left", hold="pot")], "medium", "push_in", ov(), [], ["thought_cloud"], "mystery", None),
        (N, "और जब मुल्ला जी झुके... कलश से आई हल्की सी आवाज़... खन!", [A("mulla", 0.5, "stand", "anxious", "front", hold="pot")], "close", "push_in", ov("keypoint", "खन!"), [], ["sparkles"], "mystery", None),
        ("akbar", "बीरबल, तीन दिन पूरे। भूत नहीं पकड़ा गया। कल से तुम महल नहीं आओगे।", [A("akbar", 0.5, "talk", "sad", "front")], "close", "push_in", ov(), [], [], "sad", "कल से महल मत आना"),
        (N, "बीरबल... महल से बाहर? और मुल्ला दो प्याज़ा, मूँछों में मुस्कुराए।", [A("birbal", 0.3, "stand", "sad", "right"), A("mulla", 0.7, "stand", "happy", "left", hold="pot")], "medium", "drift", ov(), [], [], "sad", None),
        ("birbal", "बस एक आख़िरी रात दीजिए। कल सुबह, पूरे दरबार के सामने... भूत ख़ुद पकड़ा जाएगा!", [A("birbal", 0.5, "point", "hopeful", "front")], "close", "push_in", ov(), [], ["light_rays"], "hopeful", "भूत ख़ुद पकड़ा जाएगा!"),
        (N, "क्या बीरबल की नौकरी बचेगी? कमेंट में बताओ!", [A("birbal", 0.3, "stand", "hopeful", "right"), A("mulla", 0.7, "stand", "happy", "left", hold="pot")], "wide", "drift", ov("list", None, ["बीरबल जीतेंगे?", "या महल छोड़ेंगे?"]), [], [], "mystery", None),
    ]))

# ---------------------------------------------------------------- Part 5: the "magic flour in the beard" trap; Mulla touches his beard; coins not at his house
PARTS.append(part(
    5, "daadhi-mein-aata", "चोर की दाढ़ी में आटा! 🧔 भाग 5/6",
    "Birbal Files S1 part 5/6: in full court Birbal says he threw magic flour on the ghost last night and it is now in the ghost's beard. Mulla Do Pyaza instantly brushes his beard: caught (the classic 'thief's beard' trick). Mulla demands proof: his house is searched and no coins are found. Where are the 100 coins?",
    "सौ मोहरें कहाँ छुपी हैं? याद करो भाग 4... और कमेंट करो!",
    "बीरबल फ़ाइल्स, भाग 5/6 🧔 बीरबल की सबसे पुरानी चाल... और भूत ख़ुद पकड़ा गया! पर मोहरें अब भी गायब। भाग 4 में एक सुराग़ छुपा था। पकड़ा आपने?",
    ["akbar", "birbal", "mulla"], "palace", "day", [
        (N, "आख़िरी सुबह। पूरा दरबार भरा था।", [A("birbal", 0.5, "stand", "calm", "front")], "wide", "push_in", ov("title", "बीरबल फ़ाइल्स • भाग 5"), CROWD, [], "mystery", None),
        ("birbal", "कल रात भूत फिर आया, और मैंने उस पर जादुई आटा फेंका।", [A("birbal", 0.3, "talk", "calm", "right"), A("akbar", 0.68, "sit", "neutral", "left")], "medium", "push_in", ov(), [], ["sparkles"], "mystery", "जादुई आटा!"),
        ("akbar", "जादुई आटा? वो क्या होता है?", [A("akbar", 0.5, "talk", "surprised", "front")], "close", "static", ov(), [], [], "mystery", "जादुई आटा?"),
        ("birbal", "ये आटा धूप में चमकता है। और वो गिरा था... भूत की दाढ़ी में!", [A("birbal", 0.5, "point", "happy", "front")], "close", "push_in", ov("keypoint", "भूत की दाढ़ी में आटा!"), [], ["light_rays"], "tense", None),
        (N, "दरबार में सन्नाटा। और तभी...", [A("akbar", 0.5, "sit", "neutral", "front")], "wide", "pull_out", ov(), CROWD, [], "tense", None),
        (N, "मुल्ला दो प्याज़ा ने झट से अपनी दाढ़ी झाड़ी! और किसी ने नहीं।", [A("mulla", 0.5, "head_in_hands", "anxious", "front")], "close", "push_in", ov(), [], ["speed_lines"], "tense", None),
        ("birbal", "मुल्ला जी, दाढ़ी में कुछ अटका है क्या?", [A("birbal", 0.3, "point", "happy", "right"), A("mulla", 0.7, "stand", "anxious", "left")], "medium", "drift", ov(), [], [], "upbeat", "दाढ़ी में कुछ है?"),
        ("mulla", "म... मैं तो... बस... खुजली हो रही थी!", [A("mulla", 0.5, "talk", "anxious", "front")], "close", "push_in", ov(), [], [], "upbeat", "खुजली थी!"),
        ("birbal", "जादुई आटा कुछ नहीं होता, मुल्ला जी। पर चोर की दाढ़ी में तिनका... हमेशा होता है!", [A("birbal", 0.5, "point", "happy", "front")], "close", "push_in", ov("quote", "चोर की दाढ़ी में तिनका"), [], ["light_rays"], "upbeat", None),
        ("akbar", "मुल्ला! तो वो सफ़ेद भूत... तुम थे?!", [A("akbar", 0.5, "point", "angry", "front")], "close", "push_in", ov(), [], ["storm_cloud"], "tense", "भूत तुम थे?!"),
        (N, "लंबा कद... आधा खाया प्याज़... हवन का लालच... सारे सुराग़ एक ही तरफ़!", [A("mulla", 0.5, "stand", "anxious", "front")], "medium", "push_in", ov("list", None, ["लंबा कद", "आधा प्याज़", "हवन का लालच"]), [], [], "tense", None),
        ("mulla", "सबूत कहाँ है? मोहरें तो मेरे पास नहीं मिलेंगी!", [A("birbal", 0.3, "stand", "calm", "right"), A("mulla", 0.7, "point", "angry", "left")], "medium", "drift", ov(), [], [], "tense", "सबूत कहाँ है?"),
        (N, "मुल्ला के घर की तलाशी हुई... और एक भी मोहर नहीं मिली!", [A("mulla", 0.5, "stand", "happy", "front")], "wide", "push_in", ov("keypoint", "एक भी मोहर नहीं!"), [{"id": "chest", "x": 0.82}], [], "mystery", None),
        (N, "तो सौ मोहरें गईं कहाँ? भाग 4 में सुराग़ था... कमेंट में बताओ!", [A("birbal", 0.3, "stand", "calm", "right"), A("mulla", 0.7, "stand", "happy", "left")], "wide", "drift", ov("list", None, ["रसोई में?", "कलश में?", "कुएँ में?"]), [], [], "mystery", None),
    ]))

# ---------------------------------------------------------------- Part 6: finale, coins + two onions in the hawan pot; Mulla peels onions for a month
PARTS.append(part(
    6, "kalash-ka-raaz", "कलश का राज़! केस बंद 🔍 भाग 6/6",
    "Birbal Files S1 part 6/6 (finale): Birbal says let's do the hawan now; Mulla panics about the pot. Birbal tips it over: 100 gold coins and two onions fall out. Mulla confesses he played ghost to shame Birbal and win the hawan reward. Akbar's sentence: a month peeling onions in Bhola's kitchen. Moral: whoever cheats by spreading fear gets caught.",
    "बीरबल फ़ाइल्स सीज़न 2 में कौन सा केस चाहिए? कमेंट करो!",
    "बीरबल फ़ाइल्स, भाग 6/6 🔍 केस बंद! सौ मोहरें मिलीं... और साथ में दो प्याज़ 😂 अगला केस आप चुनो: कमेंट में बताओ सीज़न 2 में क्या चाहिए!",
    ["akbar", "birbal", "mulla"], "palace", "day", [
        (N, "आख़िरी भाग। सौ मोहरें... आख़िर कहाँ हैं?", [A("birbal", 0.5, "stand", "calm", "front")], "wide", "push_in", ov("title", "बीरबल फ़ाइल्स • भाग 6"), HAWAN, [], "mystery", None),
        ("birbal", "जहाँपनाह, चलिए मुल्ला जी का हवन... अभी शुरू करते हैं!", [A("birbal", 0.3, "talk", "happy", "right"), A("akbar", 0.68, "sit", "neutral", "left")], "medium", "drift", ov(), HAWAN, [], "upbeat", "हवन अभी!"),
        (N, "मुल्ला का चेहरा सफ़ेद पड़ गया... बिना आटे के!", [A("mulla", 0.5, "stand", "anxious", "front", hold="pot")], "close", "push_in", ov(), [], ["speed_lines"], "upbeat", None),
        ("mulla", "न... नहीं! वो कलश मत छूना! भूत नाराज़ हो जाएगा!", [A("mulla", 0.5, "talk", "anxious", "front", hold="pot")], "close", "push_in", ov(), [], [], "tense", "कलश मत छूना!"),
        ("birbal", "भूत तो यहीं खड़ा है, मुल्ला जी!", [A("birbal", 0.3, "point", "happy", "right"), A("mulla", 0.7, "stand", "anxious", "left", hold="pot")], "medium", "push_in", ov(), [], [], "upbeat", "भूत यहीं खड़ा है!"),
        (N, "बीरबल ने कलश उल्टा किया... और... खन! खन! खन!", [A("birbal", 0.5, "stand", "happy", "front", hold="pot")], "close", "push_in", ov(), [], ["sparkles"], "tense", None),
        (N, "निकलीं पूरी सौ सोने की मोहरें! और साथ में... दो प्याज़!", [A("akbar", 0.25, "stand", "surprised", "right")], "wide", "push_in", ov("stat", "मोहरें मिलीं + 2 प्याज़", ["100"]), COINS_OPEN, ["sparkles", "light_rays"], "upbeat", None),
        ("akbar", "मुल्ला दो प्याज़ा... और कलश में भी दो प्याज़! हा हा हा!", [A("akbar", 0.5, "cheer", "happy", "front")], "close", "static", ov(), [], [], "upbeat", "दो प्याज़! हा हा!"),
        ("mulla", "माफ़ कीजिए! बीरबल को नीचा दिखाने के लिए भूत बना। सोचा, हवन के बाद मोहरें 'मिल' जाएँगी... और इनाम मुझे!", [A("mulla", 0.5, "head_in_hands", "sad", "front")], "close", "push_in", ov(), [], [], "sad", "माफ़ कीजिए..."),
        ("akbar", "सज़ा सुनो: एक महीना, भोला की रसोई में... प्याज़ काटोगे!", [A("akbar", 0.32, "point", "angry", "right"), A("mulla", 0.7, "stand", "sad", "left")], "medium", "push_in", ov("keypoint", "सज़ा: एक महीना प्याज़ काटो!"), [], [], "upbeat", None),
        (N, "और मुल्ला दो प्याज़ा पूरे महीने रोते रहे... प्याज़ जो काट रहे थे!", [A("mulla", 0.5, "work", "sad", "front")], "medium", "drift", (ov(), "palace", "day"), [], [], "upbeat", None),
        ("akbar", "बीरबल, तुम महल कभी नहीं छोड़ोगे!", [A("birbal", 0.3, "stand", "happy", "right"), A("akbar", 0.68, "cheer", "happy", "left")], "medium", "push_in", ov(), [], ["sparkles"], "upbeat", "महल कभी मत छोड़ना!"),
        ("birbal", "डर दिखाकर ठगने वाला... आख़िर में ख़ुद पकड़ा जाता है।", [A("birbal", 0.5, "stand", "calm", "front")], "close", "push_in", ov("quote", "डर दिखाकर ठगने वाला, ख़ुद पकड़ा जाता है"), [], ["light_rays"], "hopeful", None),
        (N, "केस बंद! अगला केस आप चुनोगे... कमेंट में बताओ!", [A("akbar", 0.3, "cheer", "happy", "right"), A("birbal", 0.7, "wave", "happy", "left")], "wide", "drift", ov("list", None, ["जादुई आईना?", "गायब तोता?", "नक़ली राजा?"]), [], [], "upbeat", None),
    ]))

if __name__ == "__main__":
    for p in PARTS:
        n = p["slug"].split("-")[3]
        out = HERE / f"{n}-{p['slug'].split('-', 4)[4]}.json"
        out.write_text(json.dumps(p, ensure_ascii=False, indent=1) + "\n")
        words = sum(len(ln["text"].split()) for ln in p["lines"])
        print(f"{out.name}: {len(p['lines'])} lines, {words} words")
