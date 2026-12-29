#!/usr/bin/env node
// Fight Edits CLI: one entry point, the same on Windows, macOS and Linux (no shell scripts, no Mac-only tools).
//   node fight.mjs install --app <claude|codex|antigravity|gemini|opencode|cursor|agents>   copy this skill into that app's skills folder
//   node fight.mjs setup | doctor | selftest     tools in ~/.fight-edits | what is missing | a made-up test edit, end to end
//   node fight.mjs get    <file | YouTube | Google Drive link> <project> --as training|fight|<name> [--from s --to s]   shots + contact sheets
//   node fight.mjs look   <project> <source@t,t> | <source> --shots 4,9 | <source> --step t0,t1 | --edit t,t   big frames on one sheet
//   node fight.mjs logos  <project> <source> --boxes "x,y,w,h;..." [--from s --to s] [--clear]   paint small logos out (fractions 0-1)
//   node fight.mjs song   <file | ncs.io page> <project> [--drop s] [--win s] [--bed s] [--bpm n]   beats, the drop, MUSIC_CREDIT.txt
//   node fight.mjs voice  <file> <project> [--from s --to s] [--text "the line"] [--model base|small] [--even]   the spoken line, word by word
//   node fight.mjs plan   <project> [--cinema | --no-cinema] [--vertical] [--force]   picks.json -> plan.json on the beat
//   node fight.mjs frames <project>              clean start frames for the AI shots (ai/start_*.png)
//   node fight.mjs prompts <project>             a ready-to-paste prompt per AI shot (ai/PROMPTS.md)
//   node fight.mjs clip   <project> <freeze|reaction|shout|ending> <video>   drop a finished AI clip in
//   node fight.mjs render <project> [--preview] [--workers 2] [--frames b0,b4.5,12.4]   the picture (--frames: single frames on a sheet)
//   node fight.mjs mix    <project>              song + voice + effects, -14 LUFS, out/final.mp4
//   node fight.mjs check  <project> [--no-ocr]   out/CHECK.md, out/sheet.jpg, out/moments.jpg
//   node fight.mjs build  <project> [--preview]  render + mix + check
//   node fight.mjs clean  <project>              delete the frame cache (hundreds of MB) when you are done
// Override: FIGHT_EDITS_HOME, FIGHT_EDITS_PY, FIGHT_EDITS_FFMPEG_DIR.
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, rmSync, readdirSync, statSync, writeFileSync, cpSync, renameSync, realpathSync } from 'node:fs';
import { join, resolve, dirname, basename, delimiter } from 'node:path';
import { homedir, platform } from 'node:os';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const SKILL = dirname(HERE);
const WIN = platform() === 'win32';
const MAC = platform() === 'darwin';
const HOME = homedir();
const ROOT = !WIN && typeof process.getuid === 'function' && process.getuid() === 0;
const DATA = process.env.FIGHT_EDITS_HOME || join(HOME, '.fight-edits');
const VENV = join(DATA, 'venv');
const PY_PACKAGES = ['numpy', 'opencv-python-headless', 'pillow', 'onnxruntime', 'soundfile', 'scipy', 'yt-dlp'];
// nice to have: if one of these has no build for this computer, the skill still works (words spread evenly / you check text by eye)
const EXTRA_PACKAGES = [['word timings (faster-whisper)', 'faster_whisper', [['faster-whisper']]],
  ['text check (rapidocr)', 'rapidocr_onnxruntime', [['--no-deps', '--ignore-requires-python', 'rapidocr-onnxruntime'], ['pyclipper', 'shapely', 'six', 'PyYAML', 'tqdm']]]];
const MODELS = {
  'rvm_mobilenetv3_fp32.onnx': ['https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3_fp32.onnx', 14975696],
};
const exe = (n) => n + (WIN ? '.exe' : '');

// ------------------------------------------------------------------ finding tools
function which(name) {
  for (const d of (process.env.PATH || '').split(delimiter)) {
    if (!d) continue;
    for (const n of WIN ? [name + '.exe', name + '.cmd', name] : [name]) {
      const p = join(d.replace(/^"|"$/g, ''), n);
      try { if (statSync(p).isFile()) return p; } catch { /* not here */ }
    }
  }
  return null;
}
function subdirs(dir) { try { return readdirSync(dir).map((n) => join(dir, n)).filter((p) => statSync(p).isDirectory()); } catch { return []; } }
function ffDirs() {
  const d = [];
  if (process.env.FIGHT_EDITS_FFMPEG_DIR) d.push(process.env.FIGHT_EDITS_FFMPEG_DIR);
  d.push(join(DATA, 'bin'));
  if (WIN) {
    const la = process.env.LOCALAPPDATA || join(HOME, 'AppData', 'Local');
    d.push(join(la, 'Microsoft', 'WinGet', 'Links'));
    // winget's Gyan.FFmpeg unpacks to Packages\Gyan.FFmpeg_...\ffmpeg-<ver>-full_build\bin (PATH only updates in a NEW terminal)
    for (const pkg of subdirs(join(la, 'Microsoft', 'WinGet', 'Packages')).filter((p) => /ffmpeg/i.test(basename(p))))
      for (const b of subdirs(pkg)) d.push(join(b, 'bin'));
    d.push('C:\\ffmpeg\\bin', join(process.env.ProgramFiles || 'C:\\Program Files', 'ffmpeg', 'bin'),
      join(process.env.ProgramData || 'C:\\ProgramData', 'chocolatey', 'bin'), join(HOME, 'scoop', 'shims'));
  } else {
    d.push('/opt/homebrew/bin', '/usr/local/bin', '/usr/bin', '/snap/bin', join(HOME, '.local', 'bin'));
  }
  return d;
}
function ffbin(name, quiet = false) {
  const onPath = which(name);
  if (onPath) return onPath;
  for (const d of ffDirs()) { const p = join(d, exe(name)); if (existsSync(p)) return p; }
  if (quiet) return null;
  console.error(`${name} not found. Install it: ${installHint('ffmpeg')}  (then open a NEW terminal, or set FIGHT_EDITS_FFMPEG_DIR)`);
  process.exit(1);
}
function installHint(what) {
  const h = {
    ffmpeg: WIN ? 'winget install Gyan.FFmpeg' : MAC ? 'brew install ffmpeg' : `${ROOT ? '' : 'sudo '}apt-get install -y ffmpeg`,
    python: WIN ? 'winget install Python.Python.3.12' : MAC ? 'brew install python@3.12  (or the installer from python.org)' : `${ROOT ? '' : 'sudo '}apt-get install -y python3 python3-venv`,
    node: WIN ? 'winget install OpenJS.NodeJS.LTS' : MAC ? 'brew install node' : `${ROOT ? '' : 'sudo '}apt-get install -y nodejs`,
  };
  return h[what];
}
const venvPython = () => join(VENV, WIN ? 'Scripts' : 'bin', exe('python'));
function python(quiet = false) {
  if (process.env.FIGHT_EDITS_PY && existsSync(process.env.FIGHT_EDITS_PY)) return process.env.FIGHT_EDITS_PY;
  if (existsSync(venvPython())) return venvPython();
  if (quiet) return null;
  console.error('No Fight Edits Python yet: run  node fight.mjs setup'); process.exit(1);
}
// a Python 3.9-3.14 to make the venv from; the Windows Store "python" stub is skipped
function basePython() {
  const cands = WIN
    ? [['py', '-3.12'], ['py', '-3.11'], ['py', '-3.13'], ['py', '-3.10'], ['py', '-3.14'], ['py', '-3.9'], ['py', '-3'], ['python'], ['python3']]
    : [['python3.12'], ['python3.11'], ['python3.13'], ['python3.10'], ['python3.14'], ['python3.9'], ['python3'], ['/usr/bin/python3'], ['python']];
  if (WIN) { const la = process.env.LOCALAPPDATA || join(HOME, 'AppData', 'Local'); for (const v of ['312', '311', '313', '310', '314', '39']) for (const b of [join(la, 'Programs', 'Python'), process.env.ProgramFiles || 'C:\\Program Files']) cands.push([join(b, `Python${v}`, 'python.exe')]); }
  else for (const b of ['/opt/homebrew/bin', '/usr/local/bin', join(HOME, '.local', 'bin')]) for (const v of ['3.12', '3.11', '3.13', '3.10', '3.14', '3.9']) cands.push([`${b}/python${v}`]);
  for (const c of cands) {
    const r = spawnSync(c[0], [...c.slice(1), '-c', 'import sys, venv; print(sys.version_info[0], sys.version_info[1])'], { encoding: 'utf8' });
    if (r.error || r.status !== 0) continue;
    const [maj, min] = (r.stdout || '').trim().split(' ').map(Number);
    if (maj === 3 && min >= 9 && min <= 14) return c;
  }
  return null;
}

// ------------------------------------------------------------------ running things
function toolEnv() {
  const env = { ...process.env, PYTHONUTF8: '1', PYTHONIOENCODING: 'utf-8', FIGHT_SKILL: SKILL, FIGHT_HOME: DATA, FIGHT_NODE: process.execPath };
  const ffm = ffbin('ffmpeg', true);
  if (ffm) env.FIGHT_FFMPEG = ffm;
  // Windows spells it "Path": keep ONE key with the original spelling, or the child may get the old value
  const dirs = [ffm].filter(Boolean).map((p) => dirname(p)).filter((d, i, a) => a.indexOf(d) === i);
  const keys = Object.keys(env).filter((k) => k.toUpperCase() === 'PATH');
  const key = keys[0] || 'PATH'; const old = keys.length ? env[key] : '';
  for (const k of keys) delete env[k];
  env[key] = [...dirs, old].filter(Boolean).join(delimiter);
  return env;
}
function killTree(pid) {
  if (!pid) return;
  if (WIN) spawnSync('taskkill', ['/PID', String(pid), '/T', '/F'], { stdio: 'ignore' });
  else { try { process.kill(pid, 'SIGKILL'); } catch { /* gone */ } }
}
function run(cmd, args, opts = {}) {
  const r = spawnSync(cmd, args, { stdio: opts.capture ? ['ignore', 'pipe', 'pipe'] : 'inherit', shell: false, encoding: 'utf8', maxBuffer: 1 << 28, ...opts });
  if (r.error && r.error.code === 'ETIMEDOUT') { killTree(r.pid); console.error(`${basename(cmd)} took too long and was stopped`); if (!opts.allowFail) process.exit(1); return r; }
  if (r.error) { console.error(`could not start ${cmd}: ${r.error.message}`); process.exit(1); }
  if (r.status !== 0 && !opts.allowFail) {
    console.error(`${basename(cmd)} failed (exit ${r.status})`); if (opts.capture) console.error(r.stderr || r.stdout);
    process.exit(r.status || 1);
  }
  return r;
}
function py(script, args, opts = {}) { return run(python(), ['-X', 'utf8', '-I', join(HERE, script), ...args], { env: toolEnv(), ...opts }); }
function opt(name, def) { const i = process.argv.indexOf(`--${name}`); return i > 0 && process.argv[i + 1] !== undefined ? process.argv[i + 1] : def; }
const flag = (name) => process.argv.includes(`--${name}`);
// every argument after the command that is not an option or an option's value
function positional() {
  const a = process.argv.slice(3), out = [];
  const valued = new Set(['--app', '--as', '--from', '--to', '--shots', '--step', '--edit', '--boxes', '--at', '--drop', '--win', '--bed', '--bpm', '--text', '--model', '--workers', '--frames']);
  for (let i = 0; i < a.length; i++) { if (valued.has(a[i])) { i++; continue; } if (a[i].startsWith('--')) continue; out.push(a[i]); }
  return out;
}
function needProject(p, what) { if (!p) { console.error(`${what} needs a project folder: node fight.mjs ${what} ... <project>`); process.exit(1); } return resolve(p); }
function passOpts(names) { const out = []; for (const n of names) { const v = opt(n); if (v !== undefined) out.push(`--${n}`, v); } return out; }
function passFlags(names) { return names.filter((n) => flag(n)).map((n) => `--${n}`); }

// ------------------------------------------------------------------ setup / doctor
function check() {
  const rows = []; const nodeMajor = parseInt(process.versions.node.split('.')[0], 10);
  rows.push(['node 18+', nodeMajor >= 18, `node ${process.version}`, installHint('node')]);
  const fm = ffbin('ffmpeg', true);
  rows.push(['ffmpeg', !!fm, fm ? fm + (fm.startsWith(join(DATA, 'bin')) ? '  (private copy from imageio-ffmpeg)' : '') : '', `${installHint('ffmpeg')}  (or run setup: it falls back to a private ffmpeg)`]);
  const p = python(true); let ok = false, msg = 'not made yet (setup makes it)';
  if (p) { const r = spawnSync(p, ['-X', 'utf8', '-c', 'import numpy, cv2, PIL, onnxruntime, soundfile, scipy, yt_dlp; print("ok")'], { encoding: 'utf8' }); ok = (r.stdout || '').trim().endsWith('ok'); msg = ok ? p : `${p}: packages missing (run setup)`; }
  rows.push(['python + packages', ok, msg, 'node fight.mjs setup']);
  for (const [n, [, size]] of Object.entries(MODELS)) { const f = join(DATA, 'models', n); const good = existsSync(f) && statSync(f).size === size; rows.push([`cut-out model ${n}`, good, good ? f : '', 'node fight.mjs setup']); }
  for (const n of ['Anton-Regular.ttf', 'Allura-Regular.ttf']) { const f = join(SKILL, 'assets', 'fonts', n); rows.push([`font ${n}`, existsSync(f), '', 'the skill folder is incomplete: copy it again']); }
  if (ok) for (const [n, mod] of EXTRA_PACKAGES) { const r = spawnSync(p, ['-X', 'utf8', '-c', `import ${mod}`], { encoding: 'utf8' }); rows.push([n, true, r.status === 0 ? 'ready' : 'not on this computer (optional, the skill works without it)', '']); }
  return rows;
}
function printRows(rows) { for (const [n, ok, info, fix] of rows) console.log(`  ${ok ? 'OK     ' : 'MISSING'} ${n}${info ? '  ' + info : ''}${ok ? '' : `\n          fix: ${fix}`}`); return rows.every((r) => r[1]); }
function download(models) {
  for (const [n, [url, size]] of Object.entries(models)) {
    const f = join(DATA, 'models', n); if (existsSync(f) && statSync(f).size === size) continue;
    console.log(`  downloading ${n} (${Math.round(size / 1e6)} MB, once)`); mkdirSync(join(DATA, 'models'), { recursive: true });
    run(python(), ['-X', 'utf8', '-c', 'import sys,os,urllib.request; urllib.request.urlretrieve(sys.argv[1], sys.argv[2]+".part"); os.replace(sys.argv[2]+".part", sys.argv[2])', url, f], { env: toolEnv(), timeout: 1800e3 });
    if (statSync(f).size !== size) { console.error(`  ${n} is ${statSync(f).size} bytes, expected ${size}: delete it and run setup again`); process.exit(1); }
  }
}
function setup() {
  const t0 = Date.now();
  console.log(`Fight Edits setup (${platform()}, tools in ${DATA})`); mkdirSync(join(DATA, 'models'), { recursive: true });
  const rows = check();
  const sysff = !!ffbin('ffmpeg', true);
  if (!sysff) console.log(`  no ffmpeg on this computer (best: ${installHint('ffmpeg')}); setup will use a private copy from the imageio-ffmpeg package instead`);
  if (!rows.find((r) => r[0] === 'python + packages')[1]) {
    if (!existsSync(venvPython())) {
      const base = basePython();
      if (!base) { printRows(rows); console.log(`  MISSING python 3.9-3.14\n          fix: ${installHint('python')}`); process.exit(1); }
      console.log(`  making a private Python in ${VENV} (from ${base.join(' ')})`); run(base[0], [...base.slice(1), '-m', 'venv', VENV]);
    }
    console.log(`  installing ${PY_PACKAGES.join(', ')} (a few minutes the first time)`);
    run(venvPython(), ['-m', 'pip', 'install', '--disable-pip-version-check', '-q', '--upgrade', 'pip'], { timeout: 1800e3 });
    run(venvPython(), ['-m', 'pip', 'install', '--disable-pip-version-check', '-q', ...PY_PACKAGES], { timeout: 1800e3 });
  }
  for (const [n, mod, sets] of EXTRA_PACKAGES) {
    if (spawnSync(python(), ['-X', 'utf8', '-c', `import ${mod}`], { stdio: 'ignore' }).status === 0) continue;
    console.log(`  installing ${n}`);
    for (const s of sets) { const r = run(python(), ['-m', 'pip', 'install', '--disable-pip-version-check', '-q', '--prefer-binary', ...s], { capture: true, allowFail: true, timeout: 1800e3 }); if (r.status !== 0) { console.log(`  ${n} could not be installed here; the skill works without it`); break; } }
  }
  if (!ffbin('ffmpeg', true)) {
    console.log('  installing a private ffmpeg (imageio-ffmpeg, about 30 MB)');
    run(venvPython(), ['-m', 'pip', 'install', '--disable-pip-version-check', '-q', 'imageio-ffmpeg'], { timeout: 1800e3 });
    const r = run(venvPython(), ['-X', 'utf8', '-c', 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())'], { capture: true });
    const src = r.stdout.trim().split('\n').pop(); mkdirSync(join(DATA, 'bin'), { recursive: true });
    const dst = join(DATA, 'bin', exe('ffmpeg')); cpSync(src, dst);
    if (!WIN) spawnSync('chmod', ['+x', dst]);
  }
  download(MODELS);
  const ok = printRows(check());
  console.log(ok ? `All set  (${Math.round((Date.now() - t0) / 1000)} s)` : 'Fix the MISSING lines, then run setup again.'); process.exit(ok ? 0 : 1);
}

// ------------------------------------------------------------------ the steps
function readJSON(f) { return JSON.parse(readFileSync(f, 'utf8')); }
const render = (P, extra = []) => py('render.py', [P, ...passFlags(['preview']), ...passOpts(['workers', 'frames']), ...extra]);

function selftest() {
  const t0 = Date.now(); const P = join(DATA, 'selftest'), M = join(P, 'in'); rmSync(P, { recursive: true, force: true }); mkdirSync(M, { recursive: true });
  console.log(`selftest in ${P} (2-6 minutes)`);
  py('fakemedia.py', [M]);
  py('get.py', [join(M, 'training.mp4'), P, '--as', 'training']); py('get.py', [join(M, 'fight.mp4'), P, '--as', 'fight']);
  py('logos.py', [P, 'fight', '--boxes', '0.84,0.03,0.13,0.07']);
  py('song.py', [join(M, 'song.wav'), P]);
  py('voice.py', [join(M, 'voice.wav'), P, '--even', '--text', 'and every day you work for the one big final round']);
  const picks = { word: 'PRECISION', opening: ['training@2.2', 'training@6.2', 'training@10.2'], jolt: 'fight@8.1', title: 'training@14.2',
    training: Array.from({ length: 12 }, (_, k) => `training@${(16.1 + 2 * k).toFixed(1)}`), exchanges: ['fight@4.1', 'fight@12.1'],
    punch: { at: 'fight@16.48', z: 1.02 }, reaction: 'fight@20.5', win: { at: 'fight@18.52', z: 1.2, c: [0.4, 0.4] }, people: { fighter: 'the athlete with the red gloves' } };
  writeFileSync(join(P, 'picks.json'), JSON.stringify(picks, null, 1), 'utf8');
  py('plan.py', [P, '--cinema']); py('frames.py', [P]); py('prompts.py', [P]);
  py('fakemedia.py', [M, '--ai', join(P, 'ai', 'start_freeze.png')]); py('clip.py', [P, 'freeze', join(M, 'ai_freeze.mp4')]);   // one AI shot returned, the others fall back to frozen frames
  py('render.py', [P, '--preview', ...passOpts(['workers'])]); py('mix.py', [P]); py('check.py', [P]);
  const out = join(P, 'out', 'final.mp4'), chk = readJSON(join(P, 'out', 'check.json')), bad = chk.tests.filter((t) => t[1] === 'FAIL').map((t) => `${t[0]}: ${t[2]}`);
  const song = readJSON(join(P, 'work', 'song.json'));
  if (Math.abs(song.drop - 12) > 0.06) bad.push(`the drop was found at ${song.drop} s, it is at 12.0`);
  if (Math.abs(song.bpm - 120) > 0.2) bad.push(`the tempo was read as ${song.bpm}, it is 120`);
  if (Object.keys(chk.text).some((w) => w.includes('TVLOGO'))) bad.push('the test logo is still in the picture');
  if (!existsSync(join(P, 'out', 'sheet.jpg'))) bad.push('no contact sheet');
  rmSync(join(P, 'work', 'c720'), { recursive: true, force: true });
  if (bad.length) { console.error('SELFTEST FAILED: ' + bad.join('; ') + `\n  look at ${join(P, 'out', 'CHECK.md')}`); process.exit(1); }
  console.log(`SELFTEST OK  (${out}, ${chk.duration.toFixed(1)} s, ${Math.round((Date.now() - t0) / 1000)} s)`);
}

// ------------------------------------------------------------------ install into an agent's personal skills folder
const APPS = {
  claude: ['.claude', 'skills'], codex: ['.agents', 'skills'], antigravity: ['.agents', 'skills'], agents: ['.agents', 'skills'],
  gemini: ['.gemini', 'skills'], opencode: ['.config', 'opencode', 'skills'], cursor: ['.cursor', 'skills'],
};
function install() {
  const app = (opt('app') || '').toLowerCase();
  if (!APPS[app]) {
    console.log('usage: node fight.mjs install --app <app>   (copies this skill folder into that app\'s personal skills folder)');
    const seen = new Set(); for (const [k, v] of Object.entries(APPS)) console.log(`  ${k.padEnd(12)} ${join(HOME, ...v, 'fight-edits')}`);
    console.log('  (codex, antigravity and agents share ~/.agents/skills, which Codex, Antigravity, Gemini CLI, OpenCode and Cursor all read)');
    process.exit(1);
  }
  const target = join(HOME, ...APPS[app], 'fight-edits');
  const real = (p) => { try { return realpathSync(p); } catch { return resolve(p); } };
  if (existsSync(target) && real(target) === real(SKILL)) { console.log(`${target}\nInstalled (already running from there)`); return; }
  // an old copy goes OUT of every skills folder (a copy left inside one loads as a second skill)
  const d = new Date(), z = (n) => String(n).padStart(2, '0');
  const stamp = `${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())}-${z(d.getHours())}${z(d.getMinutes())}`;
  if (existsSync(target)) {
    const bdir = join(HOME, 'skill-backups'); mkdirSync(bdir, { recursive: true });
    let b = join(bdir, `fight-edits-${stamp}`); for (let k = 2; existsSync(b); k++) b = join(bdir, `fight-edits-${stamp}-${k}`);
    try { renameSync(target, b); } catch { cpSync(target, b, { recursive: true }); rmSync(target, { recursive: true, force: true }); }
    console.log(`old copy moved to ${b}`);
  }
  mkdirSync(dirname(target), { recursive: true });
  cpSync(SKILL, target, { recursive: true, filter: (s) => !/(__pycache__|\.DS_Store|\.pyc$)/.test(s) });
  if (!existsSync(join(target, 'SKILL.md'))) { console.error('copy failed: no SKILL.md in ' + target); process.exit(1); }
  console.log(`${target}\nInstalled. Next: node "${join(target, 'scripts', 'fight.mjs')}" setup   then   selftest. Start a new ${app} session so the skill loads.`);
}

// ------------------------------------------------------------------ main
const cmd = process.argv[2];
const pos = positional();
const isURL = (s) => /^https?:\/\//i.test(s);
function fileArg(s) { if (isURL(s)) return s; const p = resolve(s); if (!existsSync(p)) { console.error(`not found: ${p}`); process.exit(1); } return p; }
const inOut = { get: ['as', 'from', 'to'], song: ['drop', 'win', 'bed', 'bpm'], voice: ['from', 'to', 'text', 'model'] };
if (cmd === 'install') install();
else if (cmd === 'setup') setup();
else if (cmd === 'doctor') { const ok = printRows(check()); console.log(ok ? 'All set' : 'Run  node fight.mjs setup'); }
else if (cmd === 'selftest') selftest();
else if (inOut[cmd]) {
  if (pos.length < 2) { console.error(`usage: node fight.mjs ${cmd} <file or link> <project>`); process.exit(1); }
  py(`${cmd}.py`, [fileArg(pos[0]), needProject(pos[1], cmd), ...passOpts(inOut[cmd]), ...passFlags(cmd === 'voice' ? ['even'] : [])]);
} else if (['look', 'logos', 'plan', 'frames', 'prompts', 'clip', 'render', 'mix', 'check', 'build', 'clean'].includes(cmd)) {
  const P = needProject(pos[0], cmd);
  if (!existsSync(P)) { console.error(`no project at ${P}: run  get  first`); process.exit(1); }
  if (cmd === 'look') py('look.py', [P, ...pos.slice(1, 2), ...passOpts(['shots', 'step', 'edit']), ...passFlags(['raw'])]);
  else if (cmd === 'logos') py('logos.py', [P, pos[1] || 'fight', ...passOpts(['boxes', 'from', 'to', 'at']), ...passFlags(['clear'])]);
  else if (cmd === 'plan') py('plan.py', [P, ...passFlags(['cinema', 'no-cinema', 'vertical', 'force'])]);
  else if (cmd === 'clip') { if (pos.length < 3) { console.error('usage: node fight.mjs clip <project> <freeze|reaction|shout|ending> <video>'); process.exit(1); } py('clip.py', [P, pos[1], fileArg(pos[2])]); }
  else if (cmd === 'render') render(P);
  else if (cmd === 'build') { render(P); py('mix.py', [P]); py('check.py', [P]); }
  else if (cmd === 'clean') { for (const d of ['c720', 'c1080', 'frames']) rmSync(join(P, 'work', d), { recursive: true, force: true }); console.log('frame cache deleted (picks, plan, sheets and the finished video stay)'); }
  else py(`${cmd}.py`, [P, ...passFlags(cmd === 'check' ? ['no-ocr'] : [])]);
} else console.log(readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\n').slice(1, 21).map((l) => l.replace(/^\/\/ ?/, '')).join('\n'));
