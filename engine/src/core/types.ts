// The shot plan: ONE format for every style. Python (studio/compiler.py) writes it, every style renders it.
// Every id below is a closed vocabulary: studio/compiler.py maps anything else onto the nearest valid id.

export type Style = '2d' | 'anime' | '3d' | 'toon';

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
  | 'mind_space';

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
  | 'hug';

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

export type OverlayKind = 'none' | 'title' | 'keypoint' | 'breath' | 'quote' | 'list';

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
};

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
};
