// Render helper used by studio/render.py (and by hand). Bundles once, then:
//   node scripts/render.mjs --plan plan.json --stills out_dir --frames 30,120,240 [--scale 0.5]
//   node scripts/render.mjs --plan plan.json --video out.mp4 [--range 0-899] [--concurrency 4]
// Final renders are MUTED: studio/sound.py builds the soundtrack and ffmpeg muxes it.
// CHROME=/path/to/chrome uses that browser (default: Remotion's pinned Chrome Headless Shell).
// GL=swangle|angle|swiftshader picks the WebGL backend (CI: swangle = software, no GPU).
import {bundle} from '@remotion/bundler';
import {renderMedia, renderStill, selectComposition} from '@remotion/renderer';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const args = Object.fromEntries(
  process.argv
    .slice(2)
    .join(' ')
    .split('--')
    .filter(Boolean)
    .map((s) => {
      const [k, ...v] = s.trim().split(' ');
      return [k, v.join(' ') || 'true'];
    }),
);

const plan = JSON.parse(fs.readFileSync(args.plan, 'utf8'));
const inputProps = {plan};
const browserExecutable = process.env.CHROME || null;
const gl = process.env.GL || (process.platform === 'linux' ? 'swangle' : 'angle');
const chromiumOptions = {gl, enableMultiProcessOnLinux: true};
const timeoutInMilliseconds = 240000;

const started = Date.now();
const serveUrl = await bundle({entryPoint: path.join(here, '..', 'src', 'index.ts'), publicDir: path.join(here, '..', 'public')});
const composition = await selectComposition({serveUrl, id: 'Video', inputProps, browserExecutable, chromiumOptions, timeoutInMilliseconds});
console.log(`composition ${composition.width}x${composition.height} @${composition.fps} ${composition.durationInFrames} frames (bundled in ${((Date.now() - started) / 1000).toFixed(1)} s)`);

if (args.stills) {
  fs.mkdirSync(args.stills, {recursive: true});
  const frames = String(args.frames || '0')
    .split(',')
    .map((f) => Math.min(composition.durationInFrames - 1, Math.max(0, parseInt(f, 10))));
  for (const frame of frames) {
    const output = path.join(args.stills, `f${String(frame).padStart(6, '0')}.jpg`);
    const t0 = Date.now();
    await renderStill({
      composition,
      serveUrl,
      output,
      frame,
      inputProps,
      imageFormat: 'jpeg',
      jpegQuality: 88,
      scale: Number(args.scale || 1),
      browserExecutable,
      chromiumOptions,
      timeoutInMilliseconds,
    });
    console.log(`still ${frame} -> ${output} (${((Date.now() - t0) / 1000).toFixed(1)} s)`);
  }
}

if (args.video) {
  const range = args.range ? args.range.split('-').map((n) => parseInt(n, 10)) : null;
  let last = -1;
  await renderMedia({
    composition,
    serveUrl,
    codec: 'h264',
    outputLocation: args.video,
    inputProps,
    muted: true,
    frameRange: range,
    crf: 18,
    pixelFormat: 'yuv420p',
    colorSpace: 'bt709',
    imageFormat: 'jpeg',
    jpegQuality: 92,
    concurrency: args.concurrency ? Number(args.concurrency) : null,
    scale: Number(args.scale || 1),
    browserExecutable,
    chromiumOptions,
    timeoutInMilliseconds,
    onProgress: ({progress}) => {
      const p = Math.floor(progress * 20);
      if (p !== last) {
        last = p;
        console.log(`render ${Math.round(progress * 100)}% (${((Date.now() - started) / 1000).toFixed(0)} s)`);
      }
    },
  });
  console.log(`video -> ${args.video} in ${((Date.now() - started) / 1000).toFixed(0)} s`);
}
