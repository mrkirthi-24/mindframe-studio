// Shared world description: every style draws the same place with the same things in the same spots,
// so the director's "place" means one thing whatever the style.
import type {Place, TimeOfDay} from './types';

export type Thing =
  | 'bed'
  | 'window'
  | 'lamp'
  | 'plant'
  | 'shelf'
  | 'desk'
  | 'chair'
  | 'sofa'
  | 'rug'
  | 'counter'
  | 'fridge'
  | 'board'
  | 'table'
  | 'frame'
  | 'tree'
  | 'bench'
  | 'building'
  | 'streetlight'
  | 'sea'
  | 'sun'
  | 'moon'
  | 'fence'
  | 'railing'
  | 'bus_sign'
  | 'clouds'
  | 'orbs'
  | 'mug'
  | 'clock'
  | 'armchair'
  // story places (drawn by styles/kahani/storyThings.tsx in every 2D art)
  | 'hut'
  | 'well'
  | 'palm'
  | 'arches'
  | 'pillar'
  | 'throne'
  | 'pavilion'
  | 'launch_tower'
  | 'cliff'
  | 'pass'
  | 'fort'
  | 'stall';

export type Item = {thing: Thing; x: number; s?: number; back?: boolean}; // x = -0.3..1.3 across the set, back = behind people

export type PlaceDef = {
  indoor: boolean;
  wall: string;
  wall2: string;
  floor: string;
  accent: string;
  items: Item[];
};

export const PLACES: Record<Place, PlaceDef> = {
  bedroom: {
    indoor: true,
    wall: '#c9d6ea',
    wall2: '#b4c3dd',
    floor: '#a88b74',
    accent: '#f2a7a0',
    items: [
      {thing: 'window', x: 0.3, back: true},
      {thing: 'frame', x: 0.72, back: true},
      {thing: 'bed', x: 0.62, back: true},
      {thing: 'lamp', x: 0.92, back: true},
      {thing: 'plant', x: 0.06, back: true},
      {thing: 'rug', x: 0.45, back: true},
    ],
  },
  living_room: {
    indoor: true,
    wall: '#f1dfc8',
    wall2: '#e4ceb2',
    floor: '#9c7a5e',
    accent: '#5fa39a',
    items: [
      {thing: 'window', x: 0.18, back: true},
      {thing: 'frame', x: 0.62, back: true},
      {thing: 'sofa', x: 0.55, back: true},
      {thing: 'plant', x: 0.95, back: true},
      {thing: 'lamp', x: 0.05, back: true},
      {thing: 'rug', x: 0.5, back: true},
      {thing: 'shelf', x: 1.18, back: true},
    ],
  },
  kitchen: {
    indoor: true,
    wall: '#e3efe6',
    wall2: '#cfe2d4',
    floor: '#b9a48c',
    accent: '#e9a15c',
    items: [
      {thing: 'window', x: 0.5, back: true},
      {thing: 'counter', x: 0.35, back: true},
      {thing: 'fridge', x: 0.9, back: true},
      {thing: 'clock', x: 0.15, back: true},
      {thing: 'plant', x: 0.66, back: true, s: 0.6},
    ],
  },
  office: {
    indoor: true,
    wall: '#dfe4ec',
    wall2: '#cdd5e1',
    floor: '#7d8797',
    accent: '#4d7cc7',
    items: [
      {thing: 'window', x: 0.75, back: true},
      {thing: 'shelf', x: 0.12, back: true},
      {thing: 'desk', x: 0.5, back: true},
      {thing: 'chair', x: 0.5, back: true},
      {thing: 'plant', x: 0.95, back: true},
      {thing: 'clock', x: 0.35, back: true},
    ],
  },
  classroom: {
    indoor: true,
    wall: '#f3ecd7',
    wall2: '#e6dcbf',
    floor: '#a7835f',
    accent: '#3c7a58',
    items: [
      {thing: 'board', x: 0.5, back: true},
      {thing: 'window', x: 1.05, back: true},
      {thing: 'clock', x: 0.12, back: true},
      {thing: 'desk', x: 0.2, back: true, s: 0.8},
      {thing: 'desk', x: 0.82, back: true, s: 0.8},
    ],
  },
  cafe: {
    indoor: true,
    wall: '#e9d2bb',
    wall2: '#d9bb9d',
    floor: '#6f5444',
    accent: '#c8553d',
    items: [
      {thing: 'window', x: 0.3, back: true},
      {thing: 'shelf', x: 0.8, back: true},
      {thing: 'table', x: 0.5, back: true},
      {thing: 'mug', x: 0.5, back: true},
      {thing: 'plant', x: 0.05, back: true},
      {thing: 'lamp', x: 0.96, back: true},
    ],
  },
  therapy_room: {
    indoor: true,
    wall: '#e6e0f0',
    wall2: '#d6cde6',
    floor: '#a69384',
    accent: '#8fb996',
    items: [
      {thing: 'window', x: 0.5, back: true},
      {thing: 'frame', x: 0.12, back: true},
      {thing: 'armchair', x: 0.22, back: true},
      {thing: 'armchair', x: 0.78, back: true},
      {thing: 'plant', x: 0.97, back: true},
      {thing: 'rug', x: 0.5, back: true},
    ],
  },
  park: {
    indoor: false,
    wall: '#9fd38b',
    wall2: '#7fbf6f',
    floor: '#86c06c',
    accent: '#f4d35e',
    items: [
      {thing: 'clouds', x: 0.5, back: true},
      {thing: 'tree', x: 0.1, back: true},
      {thing: 'tree', x: 0.88, back: true, s: 1.2},
      {thing: 'bench', x: 0.5, back: true},
      {thing: 'streetlight', x: 0.3, back: true, s: 0.9},
      {thing: 'tree', x: 1.25, back: true},
    ],
  },
  city_street: {
    indoor: false,
    wall: '#b7c3d0',
    wall2: '#98a6b5',
    floor: '#8b8f96',
    accent: '#ffb347',
    items: [
      {thing: 'building', x: 0.1, back: true, s: 1.2},
      {thing: 'building', x: 0.45, back: true, s: 1.5},
      {thing: 'building', x: 0.85, back: true, s: 1.1},
      {thing: 'building', x: 1.2, back: true, s: 1.4},
      {thing: 'streetlight', x: 0.7, back: true},
      {thing: 'tree', x: -0.2, back: true},
    ],
  },
  rooftop: {
    indoor: false,
    wall: '#7d8fb3',
    wall2: '#5f7196',
    floor: '#8d8a87',
    accent: '#ffd27a',
    items: [
      {thing: 'building', x: 0.15, back: true, s: 0.8},
      {thing: 'building', x: 0.6, back: true, s: 1},
      {thing: 'building', x: 0.95, back: true, s: 0.7},
      {thing: 'railing', x: 0.5, back: true},
      {thing: 'plant', x: 0.05, back: true, s: 0.8},
    ],
  },
  beach: {
    indoor: false,
    wall: '#8fd3e8',
    wall2: '#5bb7d6',
    floor: '#f0d9a7',
    accent: '#ff8c6b',
    items: [
      {thing: 'sun', x: 0.75, back: true},
      {thing: 'sea', x: 0.5, back: true},
      {thing: 'clouds', x: 0.3, back: true},
    ],
  },
  forest: {
    indoor: false,
    wall: '#5f9e6e',
    wall2: '#3f7a52',
    floor: '#6f9c55',
    accent: '#d9f0a3',
    items: [
      {thing: 'tree', x: -0.05, back: true, s: 1.4},
      {thing: 'tree', x: 0.25, back: true, s: 1.1},
      {thing: 'tree', x: 0.7, back: true, s: 1.3},
      {thing: 'tree', x: 1.0, back: true, s: 1.2},
      {thing: 'tree', x: 1.3, back: true, s: 1.5},
    ],
  },
  bus_stop: {
    indoor: false,
    wall: '#c6ced8',
    wall2: '#a9b4c2',
    floor: '#8b8f96',
    accent: '#3f88c5',
    items: [
      {thing: 'building', x: 0.05, back: true, s: 1.3},
      {thing: 'building', x: 0.95, back: true, s: 1.1},
      {thing: 'bus_sign', x: 0.75, back: true},
      {thing: 'bench', x: 0.45, back: true},
      {thing: 'streetlight', x: 0.2, back: true},
    ],
  },
  mind_space: {
    indoor: false,
    wall: '#3b2f63',
    wall2: '#5a4a8f',
    floor: '#2a2148',
    accent: '#ffd1f0',
    items: [{thing: 'orbs', x: 0.5, back: true}],
  },
  village: {
    indoor: false,
    wall: '#a8c98f',
    wall2: '#86b47a',
    floor: '#d9b88a',
    accent: '#e76f51',
    items: [
      {thing: 'stall', x: -0.3, back: true, s: 1.3},
      {thing: 'hut', x: 0.0, back: true, s: 1.6},
      {thing: 'tree', x: 0.42, back: true, s: 1.6},
      {thing: 'hut', x: 0.78, back: true, s: 1.45},
      {thing: 'well', x: 0.92, back: true, s: 1.1},
      {thing: 'palm', x: 1.25, back: true, s: 1.3},
    ],
  },
  mountain: {
    indoor: false,
    wall: '#b7c4a0',
    wall2: '#93a67e',
    floor: '#c4a57d',
    accent: '#8d6e63',
    items: [
      {thing: 'cliff', x: 0.5, back: true},
      {thing: 'tree', x: -0.22, back: true, s: 0.9},
      {thing: 'tree', x: 1.2, back: true, s: 1.1},
    ],
  },
  palace: {
    indoor: true,
    wall: '#f2d49b',
    wall2: '#e3b66f',
    floor: '#b4492f',
    accent: '#2a9d8f',
    items: [
      {thing: 'arches', x: 0.5, back: true},
      {thing: 'throne', x: 0.5, back: true},
      {thing: 'pillar', x: 0.04, back: true},
      {thing: 'pillar', x: 0.96, back: true},
    ],
  },
  cricket_ground: {
    indoor: false,
    wall: '#a7d39a',
    wall2: '#7fbf6e',
    floor: '#78b856',
    accent: '#f4a261',
    items: [
      {thing: 'building', x: -0.2, back: true, s: 1.2},
      {thing: 'pavilion', x: 0.22, back: true, s: 1.25},
      {thing: 'tree', x: 0.62, back: true, s: 0.9},
      {thing: 'building', x: 0.92, back: true, s: 1.35},
      {thing: 'building', x: 1.2, back: true, s: 1.0},
    ],
  },
  launch_pad: {
    indoor: false,
    wall: '#c8c0a8',
    wall2: '#b0a68a',
    floor: '#cfc6ae',
    accent: '#d64550',
    items: [
      {thing: 'palm', x: -0.05, back: true},
      {thing: 'launch_tower', x: 0.8, back: true},
      {thing: 'building', x: 1.15, back: true, s: 0.7},
      {thing: 'palm', x: 1.3, back: true},
    ],
  },
  lake: {
    indoor: false,
    wall: '#4f6d7a',
    wall2: '#3e5c69',
    floor: '#2f5d7c',
    accent: '#ffd166',
    items: [
      {thing: 'tree', x: -0.15, back: true, s: 1.2},
      {thing: 'fort', x: 0.72, back: true, s: 0.8},
      {thing: 'tree', x: 1.25, back: true, s: 1.1},
    ],
  },
};

export type Sky = {top: string; bottom: string; light: number; tint: string; sunUp: boolean};

export const SKIES: Record<TimeOfDay, Sky> = {
  day: {top: '#7ec8f2', bottom: '#d8f0ff', light: 1, tint: '#ffffff', sunUp: true},
  dawn: {top: '#f6a5a0', bottom: '#ffe3b8', light: 0.9, tint: '#ffe0cc', sunUp: true},
  evening: {top: '#5b4b9b', bottom: '#ffa86b', light: 0.78, tint: '#ffcf9e', sunUp: true},
  night: {top: '#0f1638', bottom: '#2d3a74', light: 0.52, tint: '#8fa3ff', sunUp: false},
};

/** x position of an actor on the story band (keeps everyone inside the safe zone in a vertical frame) */
export const bandX = (x: number, w: number, vertical: boolean) => {
  const lo = vertical ? 0.2 : 0.18;
  const hi = vertical ? 0.8 : 0.82;
  return (lo + (hi - lo) * Math.min(1, Math.max(0, x))) * w;
};
