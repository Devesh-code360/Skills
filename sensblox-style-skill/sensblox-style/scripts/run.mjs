#!/usr/bin/env node
// One entry point for every step, macOS and Windows.   node run.mjs <command> <project dir> [options]
//   setup                          check / install everything (Blender, ffmpeg, a private Python, the voice, Whisper)
//   selftest                       the whole chain on the worked example, small and fast; ends with SELFTEST PASSED
//   new <dir>                      a new video folder from the worked example (code, cast, script)
//   voice <dir>                    script.json -> data/narration.wav + data/narration.sentences.json (Kokoro, local)
//   words <dir>                    -> data/words.json (every word's time, local Whisper)
//   music <dir>                    shots.json "sound" -> build/music.wav + build/mix.wav (score made in code, voice on top)
//   build <dir> [--draft]          scene/build.py in Blender -> <dir>/scene.blend
//   stills <dir> 120,480,700       test frames (30 % size) -> review/stills/ + review/stills_sheet.jpg
//   render <dir> [opts]            every frame, resume-safe -> renders/frames/ (stop any time, run again to continue)
//                                  opts: --pct 100 --samples N --start F --end F --out renders/x
//   progress <dir>                 frames done, seconds a frame, time left
//   final <dir> [--name x]         frames + captions + mix -> out/<name>.mp4 and out/<name>_share.mp4
//                                  part of the film: final <dir> --name x_preview --from 0 --to 12.5
//   sheet <dir> [subdir] [frames]  contact sheet of rendered frames -> review/<subdir>_sheet.jpg
//   face-canvas <dir> <glb> [--name hero] [--box x0 x1 z0 z1]   the flat front of the head -> assets/faces/<name>/neutral.png
//   face-align <faces dir> shock fear ...                         line Higgsfield expression edits up -> <name>.png
//   face-draw <faces dir> shock fear doubt ...                    Roblox expressions drawn in code ($0) -> <name>.png
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SCRIPTS = path.dirname(fileURLToPath(import.meta.url));
const SK = path.dirname(SCRIPTS);
const SLUG = ((fs.readFileSync(path.join(SK, 'SKILL.md'), 'utf8').match(/^name:\s*([\w-]+)/m) || [])[1]) || path.basename(SK);
const HOME = os.homedir();
const WIN = process.platform === 'win32';
const MAC = process.platform === 'darwin';
const exe = n => n + (WIN ? '.exe' : '');
const KH = process.env.KIT_HOME || path.join(HOME, '.cache', 'shorts3d-kit');   // shared by Zelva Style, SensBlox Style and Zack D. Films Style
const VENV = path.join(KH, 'venv');
const VPY = path.join(VENV, WIN ? 'Scripts' : 'bin', exe('python'));
const UV = path.join(KH, 'bin', exe('uv'));
const WORK = path.join(HOME, SLUG);

function which(n) {
  for (const d of (process.env.PATH || '').split(path.delimiter)) for (const e of WIN ? ['.exe', '.cmd', ''] : ['']) {
    const p = path.join(d, n + e);
    try { if (fs.statSync(p).isFile()) return p; } catch { /* not here */ }
  }
  return null;
}
function findFfmpeg() {
  const c = [process.env.KIT_FFMPEG, which('ffmpeg'), '/opt/homebrew/bin/ffmpeg', '/usr/local/bin/ffmpeg', 'C:\\ffmpeg\\bin\\ffmpeg.exe',
    path.join(process.env.LOCALAPPDATA || HOME, 'Microsoft', 'WinGet', 'Links', 'ffmpeg.exe')];
  return c.find(p => p && fs.existsSync(p)) || null;
}
function findBlender() {
  const c = [process.env.KIT_BLENDER, '/Applications/Blender.app/Contents/MacOS/Blender',
    path.join(HOME, 'Applications', 'Blender.app', 'Contents', 'MacOS', 'Blender'), which('blender'), '/snap/bin/blender'];
  if (WIN) for (const pf of [process.env.ProgramFiles, process.env['ProgramFiles(x86)'], 'C:\\Program Files']) {
    const root = pf && path.join(pf, 'Blender Foundation');
    if (root && fs.existsSync(root)) for (const d of fs.readdirSync(root).sort().reverse()) c.push(path.join(root, d, 'blender.exe'));
  }
  return c.find(p => p && fs.existsSync(p)) || null;
}

const FF = findFfmpeg();
const BL = findBlender();
const env = { ...process.env, PYTHONUTF8: '1', KIT_SKILL: SK, KIT_HOME: KH,
  UV_PYTHON_INSTALL_DIR: path.join(KH, 'python'), UV_CACHE_DIR: path.join(KH, 'uv-cache') };
if (FF) env.PATH = path.dirname(FF) + path.delimiter + (env.PATH || '');

function run(cmd, args, opts = {}) {
  const r = spawnSync(cmd, args, { stdio: 'inherit', env, ...opts });
  if (r.status !== 0) { console.error(`\nfailed: ${path.basename(cmd)} ${args.join(' ')}`); process.exit(r.status || 1); }
}
function capture(cmd, args) { return spawnSync(cmd, args, { encoding: 'utf8', env, maxBuffer: 64 << 20 }); }
function pyOk() { return fs.existsSync(VPY) && capture(VPY, ['-c', 'import numpy, scipy, PIL, soundfile, faster_whisper, kokoro_onnx']).status === 0; }
function py(script, args) {
  if (!pyOk()) { console.error(`The ${SLUG} Python is not ready: run  node ${path.join(SCRIPTS, 'run.mjs')} setup`); process.exit(1); }
  run(VPY, ['-X', 'utf8', script, ...args]);
}
function blender(args, opts) {
  if (!BL) { console.error(`Blender not found: run  node ${path.join(SCRIPTS, 'run.mjs')} setup`); process.exit(1); }
  run(BL, ['-b', '--factory-startup', '--python-exit-code', '1', ...args], opts);   // a Python error in Blender = a failed command
}
function need(dir) { if (!dir) { console.error('give the project folder'); process.exit(1); } return dir; }
function buildScript(dir) {
  for (const p of [path.join(dir, 'scene', 'build.py'), path.join(dir, 'build.py')]) if (fs.existsSync(p)) return p;
  console.error('no scene/build.py in', dir); process.exit(1);
}
async function download(url, out) {
  const r = await fetch(url, { redirect: 'follow' });
  if (!r.ok) throw new Error(`${r.status} ${url}`);
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out, Buffer.from(await r.arrayBuffer()));
}
function findFile(root, name) {
  for (const e of fs.readdirSync(root, { withFileTypes: true })) {
    const p = path.join(root, e.name);
    if (e.isDirectory()) { const f = findFile(p, name); if (f) return f; } else if (e.name === name) return p;
  }
  return null;
}
function copyTree(from, to, overwrite = false) {
  fs.mkdirSync(to, { recursive: true });
  for (const e of fs.readdirSync(from, { withFileTypes: true })) {
    if (e.name === '.DS_Store' || e.name === '__pycache__') continue;
    const a = path.join(from, e.name), b = path.join(to, e.name);
    if (e.isDirectory()) copyTree(a, b, overwrite);
    else if (overwrite || !fs.existsSync(b)) fs.copyFileSync(a, b);
  }
}

async function ensureUv() {
  if (fs.existsSync(UV)) return UV;
  const arch = process.arch === 'arm64' ? 'aarch64' : 'x86_64';
  const target = WIN ? `${arch}-pc-windows-msvc` : MAC ? `${arch}-apple-darwin` : `${arch}-unknown-linux-gnu`;
  const ext = WIN ? 'zip' : 'tar.gz';
  const tmp = path.join(KH, 'downloads', `uv.${ext}`);
  console.log('  downloading uv (gets a private Python 3.12, no admin rights needed)');
  await download(`https://github.com/astral-sh/uv/releases/latest/download/uv-${target}.${ext}`, tmp);
  const xd = path.join(KH, 'downloads', 'uv-x');
  fs.rmSync(xd, { recursive: true, force: true }); fs.mkdirSync(xd, { recursive: true });
  run(WIN ? 'tar.exe' : 'tar', ['-xf', tmp, '-C', xd]);
  const f = findFile(xd, exe('uv'));
  fs.mkdirSync(path.dirname(UV), { recursive: true });
  fs.copyFileSync(f, UV); if (!WIN) fs.chmodSync(UV, 0o755);
  return UV;
}

async function setup() {
  const say = (k, v, hint) => { console.log(`  ${v ? 'ok     ' : 'MISSING'} ${k}${typeof v === 'string' ? '  ' + v : ''}`); if (!v && hint) console.log('    ' + hint); };
  fs.mkdirSync(KH, { recursive: true });
  let ok = true;
  say('ffmpeg', FF || false, WIN ? 'winget install Gyan.FFmpeg' : MAC ? 'brew install ffmpeg' : 'sudo apt install ffmpeg');
  ok = ok && !!FF;
  let bv = null;
  if (BL) { const r = capture(BL, ['-b', '--factory-startup', '--version']); bv = (r.stdout.match(/Blender (\d+)\.(\d+)/) || []).slice(1).map(Number); }
  const bOk = BL && bv && bv.length && bv[0] >= 5;
  say('Blender 5.x', bOk ? `${BL} (${bv.join('.')})` : false,
    WIN ? 'winget install BlenderFoundation.Blender   (or blender.org/download, 5.2 LTS)'
      : 'download Blender 5.2 LTS from https://www.blender.org/download/lts/ and drag it into Applications');
  ok = ok && !!bOk;
  if (!pyOk()) {
    try {
      const uv = await ensureUv();
      console.log('  making a private Python in', VENV);
      if (!fs.existsSync(VPY)) run(uv, ['venv', '--python', '3.12', VENV]);
      run(uv, ['pip', 'install', '--python', VPY, '-q', 'numpy', 'scipy', 'soundfile', 'pillow', 'faster-whisper', 'av>=11,<17', 'kokoro-onnx']);   // av 17+ breaks faster-whisper 1.2's audio reader
      spawnSync(uv, ['cache', 'clean'], { stdio: 'ignore', env });
    } catch (e) { console.log('    ' + e.message); }
  }
  say('python 3.12 + packages', pyOk() ? VPY : false);
  ok = ok && pyOk();
  if (pyOk()) {
    const v = spawnSync(VPY, ['-X', 'utf8', path.join(SCRIPTS, 'voice.py'), '--download'], { stdio: 'inherit', env });
    say('voice (Kokoro)', v.status === 0);
    const w = spawnSync(VPY, ['-X', 'utf8', '-c', "from faster_whisper import WhisperModel; WhisperModel('small.en', device='cpu', compute_type='int8'); print('whisper ready')"], { stdio: 'inherit', env });
    say('word timings (Whisper small.en)', w.status === 0);
    ok = ok && v.status === 0 && w.status === 0;
  }
  console.log(ok ? 'All set' : 'Fix the MISSING lines (the command under each), then run setup again.');
  process.exit(ok ? 0 : 1);
}

function frameFiles(d) {
  return fs.existsSync(d) ? fs.readdirSync(d).filter(f => /^\d{4}\.(png|jpg)$/.test(f) && fs.statSync(path.join(d, f)).size > 0).sort() : [];
}
function progress(dir) {
  const done = frameFiles(path.join(dir, 'renders', 'frames')).length;
  let total = null;
  try { total = JSON.parse(fs.readFileSync(path.join(dir, 'data', 'frames.json'), 'utf8')).count; } catch { /* not rendered yet */ }
  const logs = fs.existsSync(path.join(dir, 'logs')) ? fs.readdirSync(path.join(dir, 'logs')).filter(f => f.startsWith('render')).map(f => path.join(dir, 'logs', f)) : [];
  const times = [];
  for (const l of logs) for (const m of fs.readFileSync(l, 'utf8').matchAll(/frame \d+ done in ([\d.]+) s/g)) times.push(+m[1]);
  const recent = times.slice(-30);
  const spf = recent.length ? recent.reduce((a, b) => a + b, 0) / recent.length : null;
  console.log(`frames ${done}${total ? ' / ' + total : ''}` + (spf ? `, ${spf.toFixed(1)} s a frame` : '') +
    (spf && total ? `, about ${Math.max(0, (total - done) * spf / 60).toFixed(0)} min left` : ''));
}

function sheet(dir, sub, frames) {
  if (!FF) { console.error('no ffmpeg: run setup'); process.exit(1); }
  const src = path.join(dir, sub);
  let files = frameFiles(src);
  if (frames) { const want = frames.split(',').map(s => s.padStart(4, '0')); files = files.filter(f => want.includes(f.slice(0, 4))); }
  else if (files.length > 10) { const step = files.length / 10; files = Array.from({ length: 10 }, (_, i) => files[Math.floor(i * step)]); }
  if (!files.length) { console.error('no frames in', src); process.exit(1); }
  const out = path.join(dir, 'review', sub.replace(/[\\/]/g, '_') + '_sheet.jpg');
  fs.mkdirSync(path.dirname(out), { recursive: true });
  const args = ['-y', '-loglevel', 'error'];
  files.forEach(f => args.push('-i', path.join(src, f)));
  const fc = files.map((_, i) => `[${i}]scale=270:480[v${i}]`).join(';') + ';' + files.map((_, i) => `[v${i}]`).join('') + `hstack=${files.length}`;
  run(FF, [...args, '-filter_complex', files.length > 1 ? fc : '[0]scale=270:480', '-frames:v', '1', out]);
  console.log(out, '(' + files.map(f => f.slice(0, 4)).join(', ') + ')');
  return out;
}

function stills(dir, frames, extra = []) {
  blender([path.join(dir, 'scene.blend'), '--python', path.join(SK, 'blender', 'stills.py'), '--', '--frames', frames, ...extra]);
  return sheet(dir, path.join('review', 'stills'), frames);
}

function render(dir, rest) {
  if (!BL) { console.error('Blender not found: run setup'); process.exit(1); }
  fs.mkdirSync(path.join(dir, 'logs'), { recursive: true });
  const oi = rest.indexOf('--out');
  const fr = oi >= 0 ? path.resolve(dir, rest[oi + 1]) : path.join(dir, 'renders', 'frames');
  if (fs.existsSync(fr)) for (const f of fs.readdirSync(fr)) if (fs.statSync(path.join(fr, f)).size === 0) fs.rmSync(path.join(fr, f));   // a stopped render leaves empty placeholders
  const log = fs.openSync(path.join(dir, 'logs', `render_${Date.now()}.log`), 'w');
  const r = spawnSync(BL, ['-b', '--factory-startup', '--python-exit-code', '1', path.join(dir, 'scene.blend'), '--python', path.join(SK, 'blender', 'render_anim.py'), '--', ...rest],
    { stdio: ['ignore', log, log], env });
  progress(dir);
  if (r.status) { console.error('render failed: see', path.join(dir, 'logs')); process.exit(r.status); }
}

function selftest() {
  const T = path.join(WORK, '_selftest');
  const t0 = Date.now();
  fs.rmSync(T, { recursive: true, force: true }); fs.mkdirSync(T, { recursive: true });
  const step = (name) => console.log(`\n== ${name}  (${((Date.now() - t0) / 1000).toFixed(0)} s)`);
  // 1 · voice + words on a two-line script
  step('voice + word timings');
  const V = path.join(T, 'voice-check'); fs.mkdirSync(V, { recursive: true });
  fs.writeFileSync(path.join(V, 'script.json'), JSON.stringify({ narrator: { voice: 'am_michael', speed: 1.0 },
    lines: [{ text: 'The lights went out at nine.', gap: 0.3 }, { text: 'Nobody came up the stairs.', gap: 0.5 }] }));
  py(path.join(SCRIPTS, 'voice.py'), [V]);
  py(path.join(SCRIPTS, 'words.py'), [V]);
  const w = JSON.parse(fs.readFileSync(path.join(V, 'data', 'words.json'), 'utf8'));
  if (w.length !== 11) { console.error('word timings: expected 11 words, got', w.length); process.exit(1); }
  // 2 · the worked example: music, scene, stills, a short clip with sound and captions
  const P = path.join(T, 'example');
  copyTree(path.join(SK, 'template'), P);
  const cfg = JSON.parse(fs.readFileSync(path.join(P, 'selftest.json'), 'utf8'));
  step('music made in code');
  py(path.join(SCRIPTS, 'score.py'), [P]);
  step('Blender builds the scene (draft)');
  blender(['--python', buildScript(P), '--', '--draft']);
  step('test frames');
  const sh = stills(P, cfg.stills.join(','), ['--pct', '30', '--samples', '8']);
  step(`a ${(cfg.clip[1] - cfg.clip[0]).toFixed(1)} s clip at 30 % size`);
  const f0 = Math.round(cfg.clip[0] * 24) + 1, f1 = Math.round(cfg.clip[1] * 24);
  render(P, ['--out', 'renders/test', '--pct', '30', '--samples', '6', '--start', String(f0), '--end', String(f1)]);
  step('captions + sound -> mp4');
  py(path.join(SCRIPTS, 'finish.py'), [P, '--frames', 'renders/test', '--name', 'selftest', '--from', String(cfg.clip[0]), '--to', String(cfg.clip[1])]);
  const mp4 = path.join(P, 'out', 'selftest.mp4');
  if (!fs.existsSync(mp4) || fs.statSync(mp4).size < 20000) { console.error('no test video'); process.exit(1); }
  console.log(`\ncontact sheet: ${sh}\ntest video:    ${mp4}\nSELFTEST PASSED in ${((Date.now() - t0) / 60000).toFixed(1)} min`);
}

const [cmd, dirArg, ...rest] = process.argv.slice(2);
const dir = dirArg && !dirArg.startsWith('--') ? path.resolve(dirArg) : null;
switch (cmd) {
  case 'setup': await setup(); break;
  case 'selftest': selftest(); break;
  case 'new': {
    need(dir);
    if (fs.existsSync(path.join(dir, 'script.json'))) { console.error(dir, 'already has a script.json: pick a new folder'); process.exit(1); }
    copyTree(path.join(SK, 'template'), dir);
    // the example's narration, word times and caption phrases belong to the example story, not the new one
    fs.rmSync(path.join(dir, 'data'), { recursive: true, force: true }); fs.rmSync(path.join(dir, 'selftest.json'), { force: true });
    for (const s of ['data', 'build', 'renders', 'review', 'out', 'logs']) fs.mkdirSync(path.join(dir, s), { recursive: true });
    console.log(dir); break;
  }
  case 'voice': py(path.join(SCRIPTS, 'voice.py'), dirArg ? [dir || dirArg, ...rest] : rest); break;
  case 'words': py(path.join(SCRIPTS, 'words.py'), [need(dir), ...rest]); break;
  case 'music': py(path.join(SCRIPTS, 'score.py'), [need(dir), ...rest]); break;
  case 'build': blender(['--python', buildScript(need(dir)), ...(rest.length ? ['--', ...rest] : [])]); break;
  case 'stills': {
    need(dir);
    const frames = rest.find(a => /^\d[\d,]*$/.test(a)) || '1';
    stills(dir, frames, rest.filter(a => a !== frames));
    break;
  }
  case 'render': render(need(dir), rest); break;
  case 'progress': progress(need(dir)); break;
  case 'final': py(path.join(SCRIPTS, 'finish.py'), [need(dir), ...rest]); break;
  case 'sheet': sheet(need(dir), rest[0] || path.join('renders', 'frames'), rest[1]); break;
  case 'face-canvas': blender(['--python', path.join(SK, 'blender', 'face_canvas.py'), '--', need(dir), path.resolve(rest[0] || ''), ...rest.slice(1)]); break;
  case 'face-align': py(path.join(SCRIPTS, 'face_align.py'), [need(dir), ...rest]); break;
  case 'face-draw': py(path.join(SCRIPTS, 'roblox_face.py'), [need(dir), ...rest]); break;
  default:
    console.log(fs.readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\n').slice(1, 21).map(l => l.replace(/^\/\/ ?/, '')).join('\n'));
}
