// The shot plan: ONE format for every style. Python (studio/compiler.py) writes it, every style renders it.
// Every id below is a closed vocabulary: studio/compiler.py maps anything else onto the nearest valid id.

export type Style = '2d' | 'anime' | '3d' | 'toon' | 'kahani';

export type Place =
  | 'bedroom'
  | 'living_room'
  | 'kitchen'
  | 'office'
  | 'classroom'
  | 'cafe'
  | 'therapy_room'
  | 'park'
  | 'city_street'
  | 'rooftop'
  | 'beach'
  | 'forest'
  | 'bus_stop'
  | 'mind_space'
  // story places (kids' stories and any tale set in a small town, a court or the outdoors)
  | 'village'
  | 'mountain'
  | 'palace'
  | 'cricket_ground'
  | 'launch_pad'
  | 'lake';

export type TimeOfDay = 'day' | 'evening' | 'night' | 'dawn';

export type Pose =
  | 'stand'
  | 'sit'
  | 'walk'
  | 'lie'
  | 'hug_self'
  | 'head_in_hands'
  | 'breathe'
  | 'wave'
  | 'point'
  | 'phone'
  | 'talk'
  | 'cheer'
  | 'hug'
  | 'work'; // hammering / pulling / digging: one arm swings up and strikes down

export type Expression =
  | 'neutral'
  | 'happy'
  | 'sad'
  | 'anxious'
  | 'calm'
  | 'surprised'
  | 'tired'
  | 'angry'
  | 'hopeful';

export type Shot = 'wide' | 'medium' | 'close';
export type Move = 'static' | 'push_in' | 'pull_out' | 'pan_left' | 'pan_right' | 'drift';

export type Fx =
  | 'rain'
  | 'snow'
  | 'sparkles'
  | 'petals'
  | 'dust'
  | 'thought_cloud'
  | 'heart_glow'
  | 'storm_cloud'
  | 'speed_lines'
  | 'light_rays';

export type OverlayKind = 'none' | 'title' | 'keypoint' | 'breath' | 'quote' | 'list' | 'stat';

/** story props: objects the story needs on screen (drawn in front of the set, behind or beside the cast) */
export type PropId =
  | 'coin'
  | 'stumps'
  | 'bat'
  | 'ball'
  | 'newspapers'
  | 'birds'
  | 'rocket'
  | 'airplane'
  | 'hammer'
  | 'rocks'
  | 'pot_fire'
  | 'diya'
  | 'chest'
  | 'bucket'
  | 'books'
  | 'trophy'
  | 'crowd'
  | 'plants'
  | 'stars'
  | 'cart'
  | 'chalk_line' // label 'two': a second, longer line is drawn beside it
  | 'camel' // walks slowly to the right
  | 'kite' // flown from the hand of the actor at this x; label 'cut' = string cut, it drifts away; 'many' = more kites in the sky
  | 'bonfire' // a big festival bonfire (Lohri) with rising sparks
  | 'pass'; // not drawn: tells the mountain set to show the path cut clean through

export type Prop = {id: PropId; x: number; s?: number; label?: string};

export type Word = {w: string; s: number; e: number};

export type Look = {
  skin: string;
  hair: string;
  hairStyle: 'short' | 'bob' | 'long' | 'bun' | 'curly' | 'spiky' | 'bald' | 'receding';
  top: string;
  bottom: string;
  accent: string;
  body: 'slim' | 'average' | 'round';
  height: number; // 0.85..1.1 relative
  glasses?: boolean;
  beard?: boolean;
  // toon style only (other styles ignore them)
  head?: 'round' | 'square' | 'oval' | 'wide' | 'tall';
  outfit?: 'tee' | 'shirt' | 'hoodie' | 'kurti' | 'saree';
  mustache?: boolean;
  bindi?: boolean;
  earrings?: boolean;
  // kahani style only
  hat?: 'none' | 'crown' | 'turban' | 'cap' | 'gamchha';
  kid?: boolean; // a child: shorter, bigger head
  pattern?: 'plain' | 'checks' | 'stripes';
};

export type CastMember = {id: string; name: string; look: Look};

export type Actor = {
  id: string;
  x: number; // 0..1 across the set's story band
  pose: Pose;
  expression: Expression;
  facing: 'left' | 'right' | 'front';
  talking: boolean;
  /** absolute seconds this actor's mouth moves (the words they speak in this beat) */
  speech?: Array<[number, number]>;
  /** kahani style: an object in the hand (pose 'work' holds a hammer unless told otherwise) */
  hold?: 'bat' | 'hammer' | 'newspaper' | 'coin' | 'rope' | 'book' | 'pot' | 'javelin' | 'egg';
};

/** stat = a label (text) over one big value (items[0]), e.g. "बाईस साल" / "₹1" */
export type Overlay = {kind: OverlayKind; text?: string; items?: string[]};

export type Beat = {
  start: number;
  end: number;
  text: string;
  place: Place;
  time: TimeOfDay;
  cast: Actor[];
  shot: Shot;
  move: Move;
  focus?: string; // actor id the camera frames (close/medium)
  overlay: Overlay;
  fx: Fx[];
  mood: 'calm' | 'hopeful' | 'tense' | 'sad' | 'upbeat' | 'mystery';
  cut: 'cut' | 'fade' | 'wipe';
  props?: Prop[];
  /** kahani style: show the spoken line in a speech bubble over the speaker (dialogue beats) */
  bubble?: string;
};

export type Plan = {
  id: string;
  style: Style;
  fps: number;
  width: number;
  height: number;
  duration: number;
  title: string;
  palette: string; // palette id (see core/palette.ts)
  cast: CastMember[];
  beats: Beat[];
  words: Word[];
  captions: boolean;
  brand: string;
  endcard: {
    seconds: number;
    question: string;
    follow: string;
    help: string;
  };
  audio?: string; // optional: file in public/ for Studio preview (final renders are muted, audio muxed later)
  labels?: {breathIn: string; breathOut: string}; // on-screen words in the video's language (English when absent)
  tag?: string; // small label top-left, e.g. "सच्ची कहानी"
};
