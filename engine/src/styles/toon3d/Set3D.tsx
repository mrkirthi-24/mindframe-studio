// Toon 3D sets built from primitives (no downloaded assets): same places and item spots as the 2D styles.
import React from 'react';
import type {Place, TimeOfDay} from '../../core/types';
import {PLACES, SKIES, type Item, type PlaceDef} from '../../core/world';
import {hash, shade} from '../../core/util';
import {Ball, Box, Cyl, SkyDome, Toon} from './parts';

export const SET_W = 9; // world width of the set's 0..1 span
export const WALL_Z = -2.6;

const X = (x: number) => (x - 0.5) * SET_W;

function item(it: Item, i: number, def: PlaceDef, time: TimeOfDay, t: number): React.ReactNode {
  const x = X(it.x);
  const s = it.s ?? 1;
  const night = time === 'night';
  const warm = night || time === 'evening';
  const sky = SKIES[time];
  const zf = WALL_Z + 0.9; // furniture against the wall
  switch (it.thing) {
    case 'window':
      return (
        <group position={[x, 2.05, WALL_Z + 0.03]}>
          <Box p={[0, 0, 0]} s={[1.25, 1.35, 0.06]} color="#ffffff" />
          <mesh position={[0, 0, 0.04]}>
            <planeGeometry args={[1.1, 1.2]} />
            <meshBasicMaterial color={sky.bottom} />
          </mesh>
          <mesh position={[0, 0.25, 0.045]}>
            <planeGeometry args={[1.1, 0.7]} />
            <meshBasicMaterial color={sky.top} />
          </mesh>
          <Box p={[0, 0, 0.06]} s={[0.05, 1.2, 0.03]} color="#ffffff" />
          <Box p={[0, 0, 0.06]} s={[1.1, 0.05, 0.03]} color="#ffffff" />
          <Box p={[-0.75, 0, 0.1]} s={[0.22, 1.6, 0.05]} color={def.accent} />
          <Box p={[0.75, 0, 0.1]} s={[0.22, 1.6, 0.05]} color={def.accent} />
        </group>
      );
    case 'frame':
      return (
        <group position={[x, 2.1, WALL_Z + 0.03]}>
          <Box p={[0, 0, 0]} s={[0.6, 0.45, 0.04]} color="#3b2f2f" />
          <mesh position={[0, 0, 0.025]}>
            <planeGeometry args={[0.5, 0.36]} />
            <meshBasicMaterial color={def.accent} />
          </mesh>
        </group>
      );
    case 'clock':
      return <Cyl p={[x, 2.4, WALL_Z + 0.05]} r={0.2} h={0.05} rot={[Math.PI / 2, 0, 0]} color="#ffffff" />;
    case 'board':
      return <Box p={[x, 2.0, WALL_Z + 0.04]} s={[2.6, 1.1, 0.05]} color="#2f5d4a" />;
    case 'shelf':
      return (
        <group position={[x, 0, WALL_Z + 0.25]}>
          <Box p={[0, 0.85, 0]} s={[0.9, 1.7, 0.4]} color="#a9785b" />
          {[0, 1, 2].map((r) =>
            [0, 1, 2, 3].map((b) => <Box key={`${r}${b}`} p={[-0.3 + b * 0.18, 0.4 + r * 0.5, 0.12]} s={[0.12, 0.34, 0.25]} color={['#e07a5f', '#81b29a', '#f2cc8f', '#3d405b'][(b + r) % 4]} />),
          )}
        </group>
      );
    case 'bed':
      return (
        <group position={[x, 0, zf]}>
          <Box p={[0, 0.2, 0]} s={[2.0, 0.4, 1.3]} color="#8a6a55" />
          <Box p={[0, 0.48, 0]} s={[1.95, 0.18, 1.25]} color="#ffffff" />
          <Box p={[0.3, 0.6, 0]} s={[1.3, 0.1, 1.28]} color={def.accent} />
          <Box p={[-0.75, 0.63, 0]} s={[0.4, 0.14, 0.8]} color="#ffffff" />
          <Box p={[-1.0, 0.6, 0]} s={[0.1, 1.2, 1.3]} color="#8a6a55" />
        </group>
      );
    case 'sofa':
      return (
        <group position={[x, 0, zf]}>
          <Box p={[0, 0.25, 0]} s={[2.2, 0.5, 0.9]} color={def.accent} />
          <Box p={[0, 0.75, -0.35]} s={[2.2, 0.6, 0.25]} color={shade(def.accent, -0.1)} />
          <Box p={[-1.15, 0.45, 0]} s={[0.25, 0.6, 0.9]} color={shade(def.accent, -0.15)} />
          <Box p={[1.15, 0.45, 0]} s={[0.25, 0.6, 0.9]} color={shade(def.accent, -0.15)} />
          <Box p={[-0.6, 0.65, -0.15]} s={[0.4, 0.35, 0.15]} color="#fff4d6" rot={[0, 0, 0.15]} />
        </group>
      );
    case 'armchair':
    case 'chair': {
      const c = it.thing === 'armchair' ? def.accent : '#5c6b8a';
      return (
        <group position={[x, 0, zf + 0.3]}>
          <Box p={[0, 0.25, 0]} s={[0.8, 0.5, 0.75]} color={c} />
          <Box p={[0, 0.75, -0.3]} s={[0.8, 0.6, 0.18]} color={shade(c, -0.1)} />
          {it.thing === 'armchair' && <Box p={[-0.45, 0.45, 0]} s={[0.15, 0.4, 0.75]} color={shade(c, -0.15)} />}
          {it.thing === 'armchair' && <Box p={[0.45, 0.45, 0]} s={[0.15, 0.4, 0.75]} color={shade(c, -0.15)} />}
        </group>
      );
    }
    case 'desk':
      return (
        <group position={[x, 0, zf]} scale={s}>
          <Box p={[0, 0.72, 0]} s={[1.6, 0.06, 0.7]} color="#b98b62" />
          <Box p={[-0.7, 0.36, 0]} s={[0.08, 0.72, 0.6]} color="#8a6a55" />
          <Box p={[0.7, 0.36, 0]} s={[0.08, 0.72, 0.6]} color="#8a6a55" />
          <Box p={[0, 1.05, -0.15]} s={[0.6, 0.38, 0.04]} color="#33415c" />
          <mesh position={[0, 1.05, -0.125]}>
            <planeGeometry args={[0.52, 0.3]} />
            <meshBasicMaterial color={night ? '#8fd3ff' : '#cde8ff'} />
          </mesh>
        </group>
      );
    case 'table':
      return (
        <group position={[x, 0, zf + 0.4]}>
          <Cyl p={[0, 0.72, 0]} r={0.55} h={0.05} color="#c9a27e" seg={24} />
          <Cyl p={[0, 0.36, 0]} r={0.06} h={0.72} color="#6f5444" />
        </group>
      );
    case 'mug':
      return <Cyl p={[x + 0.1, 0.81, zf + 0.4]} r={0.07} h={0.14} color="#ffffff" />;
    case 'counter':
      return (
        <group position={[x, 0, WALL_Z + 0.4]}>
          <Box p={[0, 0.45, 0]} s={[2.8, 0.9, 0.7]} color="#f4efe6" />
          <Box p={[0, 0.93, 0]} s={[2.9, 0.06, 0.75]} color="#c9b8a6" />
          <Ball p={[-0.6, 1.05, 0]} r={0.1} color="#e9a15c" outline={0} />
        </group>
      );
    case 'fridge':
      return <Box p={[x, 1.0, WALL_Z + 0.4]} s={[0.9, 2.0, 0.7]} color="#eaf3f7" />;
    case 'lamp':
      return (
        <group position={[x, 0, zf]}>
          <Cyl p={[0, 0.75, 0]} r={0.025} h={1.5} color="#3d405b" />
          <Cyl p={[0, 1.55, 0]} r={0.28} r2={0.16} h={0.3} color="#f7d58b" emissive="#ffcc66" ei={warm ? 0.9 : 0.1} />
          {warm && <pointLight position={[0, 1.4, 0.3]} intensity={6} distance={5} color="#ffcf8a" />}
        </group>
      );
    case 'plant':
      return (
        <group position={[x, 0, zf + 0.2]} scale={s}>
          <Cyl p={[0, 0.2, 0]} r={0.17} r2={0.22} h={0.4} color="#d9825b" />
          <Ball p={[0, 0.65, 0]} r={0.3} color="#5fb36d" outline={0} />
          <Ball p={[0.18, 0.85, 0.05]} r={0.2} color="#4f9d62" outline={0} />
          <Ball p={[-0.15, 0.82, -0.05]} r={0.22} color="#6cc47a" outline={0} />
        </group>
      );
    case 'rug':
      return (
        <mesh position={[x, 0.005, 0.2]} rotation={[-Math.PI / 2, 0, 0]} scale={[1.8, 0.8, 1]} receiveShadow>
          <circleGeometry args={[1.2, 32]} />
          <Toon color={shade(def.accent, 0.35)} />
        </mesh>
      );
    case 'tree': {
      const leaf = night ? '#2f5a4a' : i % 2 ? '#5fae6a' : '#4f9d62';
      const z = -2.5 - hash(i) * 2;
      return (
        <group position={[x, 0, z]} scale={s}>
          <Cyl p={[0, 0.8, 0]} r={0.12} r2={0.09} h={1.6} color="#7a5040" seg={8} />
          <mesh position={[0, 2.1, 0]} castShadow>
            <icosahedronGeometry args={[0.95, 0]} />
            <meshLambertMaterial color={leaf} flatShading />
          </mesh>
          <mesh position={[0.35, 2.6, 0.2]} castShadow>
            <icosahedronGeometry args={[0.55, 0]} />
            <meshLambertMaterial color={shade(leaf, 0.12)} flatShading />
          </mesh>
        </group>
      );
    }
    case 'building': {
      const h = 4 + s * 3;
      const w = 2 + hash(i) * 0.8;
      const col = shade(def.wall2, (hash(i + 3) - 0.5) * 0.3);
      return (
        <group position={[x, 0, -7 - hash(i + 1) * 3]}>
          <Box p={[0, h / 2, 0]} s={[w, h, 1.8]} color={col} />
          {Array.from({length: Math.floor(h / 0.8)}).map((_, r) =>
            [0, 1, 2].map((c) => {
              const lit = warm && hash(i * 31 + r * 7 + c) > 0.45;
              return (
                <mesh key={`${r}${c}`} position={[-w / 2 + w * (0.22 + c * 0.28), 0.6 + r * 0.8, 0.91]}>
                  <planeGeometry args={[w * 0.16, 0.38]} />
                  <meshBasicMaterial color={lit ? '#ffe08a' : shade(col, 0.3)} />
                </mesh>
              );
            }),
          )}
        </group>
      );
    }
    case 'bench':
      return (
        <group position={[x, 0, -0.9]}>
          <Box p={[0, 0.45, 0]} s={[1.8, 0.07, 0.45]} color="#a8734f" />
          <Box p={[0, 0.75, -0.2]} s={[1.8, 0.3, 0.05]} color="#a8734f" />
          <Box p={[-0.75, 0.22, 0]} s={[0.07, 0.45, 0.4]} color="#444444" />
          <Box p={[0.75, 0.22, 0]} s={[0.07, 0.45, 0.4]} color="#444444" />
        </group>
      );
    case 'streetlight':
      return (
        <group position={[x, 0, -1.6]}>
          <Cyl p={[0, 1.6, 0]} r={0.05} h={3.2} color="#3d405b" seg={8} />
          <Ball p={[0.25, 3.15, 0]} r={0.14} color={warm ? '#fff3b0' : '#dddddd'} outline={0} />
          {warm && <pointLight position={[0.25, 2.9, 0.2]} intensity={8} distance={6} color="#ffe7a1" />}
        </group>
      );
    case 'railing':
      return (
        <group position={[0, 0, -1.6]}>
          <Box p={[0, 1.0, 0]} s={[SET_W * 1.8, 0.06, 0.06]} color="#3d405b" />
          {Array.from({length: 30}).map((_, k) => (
            <Box key={k} p={[-SET_W * 0.9 + k * 0.55, 0.5, 0]} s={[0.04, 1.0, 0.04]} color="#3d405b" />
          ))}
        </group>
      );
    case 'bus_sign':
      return (
        <group position={[x, 0, -1.4]}>
          <Cyl p={[0, 1.3, 0]} r={0.04} h={2.6} color="#3d405b" seg={8} />
          <Box p={[0, 2.6, 0]} s={[0.6, 0.5, 0.05]} color={def.accent} />
        </group>
      );
    case 'sea':
      return (
        <mesh position={[0, 0.02, -9]} rotation={[-Math.PI / 2, 0, 0]}>
          <planeGeometry args={[80, 14, 1, 1]} />
          <meshToonMaterial color={night ? '#1d3b6a' : '#3fa3c9'} gradientMap={undefined} emissive={night ? '#000' : '#0a3d5a'} emissiveIntensity={0.15 + 0.05 * Math.sin(t)} />
        </mesh>
      );
    case 'sun':
      return SKIES[time].sunUp ? (
        <mesh position={[x * 2, 8, -40]}>
          <sphereGeometry args={[2.6, 24, 16]} />
          <meshBasicMaterial color="#ffe27a" />
        </mesh>
      ) : (
        <mesh position={[x * 2, 9, -40]}>
          <sphereGeometry args={[1.6, 24, 16]} />
          <meshBasicMaterial color="#f3efd0" />
        </mesh>
      );
    case 'clouds':
      return (
        <group>
          {Array.from({length: 6}).map((_, k) => (
            <group key={k} position={[-14 + k * 6 + ((t * 0.3) % 6), 7 + hash(k) * 3, -25 - hash(k + 3) * 8]}>
              {[0, 1, 2].map((b) => (
                <mesh key={b} position={[b * 1.2 - 1.2, b === 1 ? 0.5 : 0, 0]}>
                  <sphereGeometry args={[b === 1 ? 1.4 : 1, 12, 10]} />
                  <meshBasicMaterial color={night ? '#4a5590' : '#ffffff'} />
                </mesh>
              ))}
            </group>
          ))}
        </group>
      );
    case 'orbs':
      return (
        <group>
          {Array.from({length: 26}).map((_, k) => (
            <mesh key={k} position={[(hash(k) - 0.5) * 14 + Math.sin(t * 0.4 + k) * 0.4, 0.5 + hash(k + 9) * 5 + Math.cos(t * 0.3 + k) * 0.3, -1.5 - hash(k + 5) * 8]}>
              <sphereGeometry args={[0.08 + hash(k + 2) * 0.25, 12, 10]} />
              <meshBasicMaterial color={k % 3 ? '#ffd1f0' : '#9fe7ff'} transparent opacity={0.55} />
            </mesh>
          ))}
        </group>
      );
    default:
      return null;
  }
}

export const Set3D: React.FC<{place: Place; time: TimeOfDay; t: number}> = ({place, time, t}) => {
  const def = PLACES[place] ?? PLACES.living_room;
  const sky = SKIES[time];
  return (
    <group>
      <SkyDome top={place === 'mind_space' ? def.wall : sky.top} bottom={place === 'mind_space' ? def.wall2 : sky.bottom} />
      {/* floor */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -10]} receiveShadow>
        <planeGeometry args={[80, 40]} />
        <Toon color={def.floor} />
      </mesh>
      {def.indoor && (
        <>
          <mesh position={[0, 3, WALL_Z]} receiveShadow>
            <planeGeometry args={[SET_W * 2.2, 6]} />
            <Toon color={def.wall} />
          </mesh>
          <Box p={[0, 0.08, WALL_Z + 0.03]} s={[SET_W * 2.2, 0.16, 0.06]} color={shade(def.floor, 0.4)} shadow={false} />
          {Array.from({length: 22}).map((_, i) => (
            <mesh key={i} position={[-SET_W * 1.1 + i * SET_W * 0.1 + 0.2, 3, WALL_Z + 0.005]}>
              <planeGeometry args={[0.18, 6]} />
              <meshBasicMaterial color={def.wall2} transparent opacity={0.35} />
            </mesh>
          ))}
        </>
      )}
      {!def.indoor && place !== 'mind_space' && (
        <>
          {[0, 1].map((k) => (
            <mesh key={k} position={[k ? 8 : -10, -1, -18 - k * 4]}>
              <sphereGeometry args={[9 + k * 3, 24, 12]} />
              <meshToonMaterial color={shade(k ? def.wall2 : def.wall, -0.05)} />
            </mesh>
          ))}
          {(place === 'city_street' || place === 'bus_stop') && <Box p={[0, 0.03, -0.6]} s={[40, 0.06, 1.6]} color="#b9bcc2" shadow={false} />}
        </>
      )}
      {def.items.map((it, i) => (
        <group key={i}>{item(it, i, def, time, t)}</group>
      ))}
    </group>
  );
};

/** world x of an actor on the story band */
export const actorX = (x: number, vertical: boolean) => (Math.min(1, Math.max(0, x)) - 0.5) * (vertical ? 2.6 : 5.2);
export const placeX = X;
