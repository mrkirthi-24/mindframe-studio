{niche}

---
TASK: you are the director of an animated video in the "{style}" style. Plan ONE shot per script line.

Cast (ids): {cast}
Script lines (index: speaker: text):
{lines}

Vocabulary — use ONLY these ids:
- place: bedroom, living_room, kitchen, office, classroom, cafe, therapy_room, park, city_street, rooftop, beach, forest, bus_stop, mind_space,
  village, mountain, palace, cricket_ground, launch_pad, lake
- time: day, evening, night, dawn
- pose: stand, sit, walk, lie, hug_self, head_in_hands, breathe, wave, point, phone, talk, cheer, hug, work (hammering / pulling / digging)
- expression: neutral, happy, sad, anxious, calm, surprised, tired, angry, hopeful
- shot: wide, medium, close        move: static, push_in, pull_out, pan_left, pan_right, drift
- fx (0-2): rain, snow, sparkles, petals, dust, thought_cloud, heart_glow, storm_cloud, speed_lines, light_rays
- overlay: none | title (big text, the hook or a section title) | keypoint (one key idea, <= 8 words) |
  list (2-4 short steps) | quote (a kind sentence) | breath (animated breathing guide, for breathing exercises) |
  stat (a small label in "text" over ONE big value in items[0], e.g. text "कुल मेहनत", items ["बाईस साल"])
- props (0-4, optional): coin, stumps, bat, ball, newspapers, birds, rocket (label "launch" = it lifts off), airplane,
  hammer, rocks, pot_fire, diya, chest (label "open" = full of stones), bucket, books, trophy, crowd, plants (label "wet"
  = watered and blooming), stars, cart, chalk_line (on the floor; label "two" draws a longer one beside it), camel (walks by), kite (flown by the actor at that x; label "cut" = string cut, drifts away; "many" = a sky full of kites),
  bonfire (a big festival bonfire), pass (mountain only: the path cut through). {"id": "...", "x": 0..1, "label": "..."}
- bubble (optional, "kahani" style): a short speech bubble (<= 6 words) over the speaker on a dialogue line
- mood: calm, hopeful, tense, sad, upbeat, mystery        cut: cut, fade, wipe (fade/wipe only when the place changes)

Directing rules:
- The shot happens WHERE the line says. Keep the same place for a few lines; change place only when the story moves.
- Who is on screen: the speaker (if a character) must be in the shot and "talking": true. Narrator lines show the
  character the line is about. 1-3 actors per shot. x = 0..1 across the frame; never two actors closer than 0.25.
- Vary shots: open wide, then mix medium/close. Close-ups for emotion. Never the same shot+move three times in a row.
- Show the feeling with pose + expression + fx. The tool lines get a list/keypoint/breath overlay.
- First line: overlay title with a short version of the hook. Overlays at most every other line.

Reply with ONE JSON object:
{"shots": [{"line": 0, "place": "...", "time": "...", "cast": [{"id": "...", "x": 0.5, "pose": "...", "expression": "...",
 "facing": "front | left | right", "talking": false}], "shot": "...", "move": "...", "focus": "<actor id>", "fx": [],
 "overlay": {"kind": "...", "text": "...", "items": []}, "props": [], "mood": "...", "cut": "..."}]}
