// The exercise page: steps, editor, feedback and the picture of the cluster.
const LIMIT = 10_000;                            // stop a run after 10 seconds
const $ = s => document.querySelector(s);
const name = document.body.dataset.exercise;
const store = {
  get(k, d) { try { return JSON.parse(localStorage.getItem('is459-' + k)) ?? d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem('is459-' + k, JSON.stringify(v)); } catch { /* private window: progress lasts until the tab closes */ } },
};

/* ---- small helpers: every string goes in as text, never as HTML ---- */
function el(tag, props = {}, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) k === 'class' ? n.className = v : k in n ? n[k] = v : n.setAttribute(k, v);
  n.append(...kids.flat().filter(k => k !== null && k !== undefined && k !== false));
  return n;
}
const rich = s => s.split('`').map((t, i) => i % 2 ? el('code', {}, t) : t);     // `code` in the text
const ICONS = {   // from the design system's icons.json
  check: ['<circle cx="24" cy="24" r="19"/>', '<circle cx="24" cy="24" r="19"/><path d="M14 25l7 7 13-15"/>'],
  warning: ['<path d="M24 6 45 41H3z"/>', '<path d="M24 6 45 41H3z"/><path d="M24 19v11M24 35.5h.1"/>'],
  lightbulb: ['<path d="M24 4a15 15 0 0 1 9 27v5H15v-5A15 15 0 0 1 24 4z"/>', '<path d="M24 4a15 15 0 0 1 9 27v5H15v-5A15 15 0 0 1 24 4zM17 43h14"/>'],
};
function icon(k, ink) {
  const t = document.createElement('template');
  t.innerHTML = `<svg viewBox="0 0 48 48" aria-hidden="true"><g fill="var(--paper)">${ICONS[k][0]}</g><g fill="none" stroke="${ink}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">${ICONS[k][1]}</g></svg>`;
  return t.content.firstChild;
}
const note = (kind, k, ...body) => el('div', { class: 'note' + (kind === 'bad' ? ' bad' : '') }, icon(k, kind === 'bad' ? 'var(--fault)' : 'var(--link)'), el('div', {}, ...body));

/* ---- Python, in a worker ---- */
let worker, calls = new Map(), nextId = 0, ready = null;
function ask(message, limit) {
  return new Promise((done, fail) => {
    const id = ++nextId, timer = limit && setTimeout(() => { calls.delete(id); fail(new Error('too long')); }, limit);
    calls.set(id, m => { clearTimeout(timer); m.failed ? fail(new Error(m.failed)) : done(m.result); });
    worker.postMessage({ id, ...message });
  });
}
function startPython() {
  worker?.terminate();
  calls = new Map();
  worker = new Worker(new URL('worker.js', import.meta.url), { type: 'module' });
  worker.onmessage = ({ data }) => { calls.get(data.id)?.(data); calls.delete(data.id); };
  worker.onerror = () => { for (const c of calls.values()) c({ failed: 'the Python worker did not start' }); calls.clear(); };
  ready = ask({ do: 'start', exercise: name, files: exercise.files });
  return ready;
}

/* ---- the page ---- */
const exercise = await (await fetch(new URL(`exercises/${name}.json`, import.meta.url))).json();
const saved = { done: [], code: {}, ...store.get('play-' + name, {}) };
const save = () => store.set('play-' + name, saved);
let at = 0, tries = 0, busy = true, before = null;

$('#title').textContent = exercise.title;
$('#intro').textContent = exercise.intro;
$('#size').textContent = exercise.size;
$('#count').textContent = `${exercise.steps.length} short steps`;

function drawSteps() {
  $('#steps').replaceChildren(...exercise.steps.map((s, i) => {
    const done = saved.done.includes(s.id);
    const a = el('a', { href: '#' + s.id, class: done ? 'done' : '' }, done && icon('check', 'var(--blue)'), s.title, done && el('span', { class: 'pg-sr' }, ', finished'));
    if (i === at) a.setAttribute('aria-current', 'step');
    return a;
  }));
  $('#end').hidden = saved.done.length < exercise.steps.length;
}

const editor = $('#code');
function numbers(bad) {
  const n = editor.value.split('\n').length;
  editor.rows = n;
  $('#nums').replaceChildren(...Array.from({ length: n }, (_, i) => el('b', { class: i + 1 === bad ? 'bad' : '' }, String(i + 1))));
}
function setBusy(v, why = '') {
  busy = v;
  $('#run').disabled = v;
  $('#status').textContent = why;
}

async function open(i) {
  at = i; tries = 0;
  const s = exercise.steps[i];
  $('#step-title').textContent = s.title;
  $('#step-text').replaceChildren(...s.text.map(t => el('p', {}, ...rich(t))));
  $('#given').hidden = !s.given.length;
  $('#given ul').replaceChildren(...s.given.map(g => el('li', {}, ...rich(g))));
  editor.value = saved.code[s.id] ?? s.starter.join('\n');
  numbers();
  $('#say').replaceChildren();
  $('#hint-box').replaceChildren();
  $('#solution').hidden = true;
  $('#out').hidden = true;
  $('#run').classList.add('main');
  drawSteps();
  $('#steps [aria-current]').scrollIntoView({ block: 'nearest', inline: 'nearest' });
  try {
    await ready;
    const look = await ask({ do: 'look', exercise: name, step: s.id });
    if (at === i) { before = null; draw(look); before = look; }
  } catch { /* the loading message already says what went wrong */ }
}

async function run() {
  if (busy) return;
  const i = at, s = exercise.steps[i];
  setBusy(true, 'Running');
  let r, restarted = false;
  try {
    r = await ask({ do: 'run', exercise: name, step: s.id, code: editor.value, errors: s.errors }, LIMIT);
  } catch (e) {
    r = { status: 'error', output: '', cluster: null, message: e.message === 'too long'
      ? 'Your code was still running after 10 seconds, so it was stopped. Look for a loop that never ends.'
      : `Python stopped unexpectedly (${e.message}).` };
    restarted = true;
    load();                                      // a fresh Python, ready for the next run
  }
  if (r.status === 'pass' && !saved.done.includes(s.id)) { saved.done.push(s.id); save(); }
  if (at !== i) { drawSteps(); if (!restarted) setBusy(false); return; }
  if (r.cluster) draw(r.cluster);
  show(r, s);
  if (!restarted) setBusy(false);
}

function show(r, s) {
  const pass = r.status === 'pass';
  numbers(r.line);
  const heading = pass ? 'That works.' : r.status === 'error' ? 'The code stopped.' : 'Not yet.';
  $('#say').replaceChildren(note(pass ? 'good' : 'bad', pass ? 'check' : 'warning', el('b', {}, heading + ' '), ...rich(r.message)));
  if (pass) {
    drawSteps();
    const next = exercise.steps.findIndex(x => !saved.done.includes(x.id));
    if (next >= 0) $('#say').append(el('button', { class: 'btn main', onclick: () => { location.hash = exercise.steps[next].id; $('#step-title').focus(); } }, 'Next step'));
    $('#run').classList.toggle('main', next < 0);
  } else if (++tries >= 2) $('#solution').hidden = false;
  $('#out').hidden = !r.output;
  $('#out pre').textContent = r.output;
}

/* ---- the picture ---- */
const s_ = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
function draw(c) {
  const box = $('#picture');
  const broken = c.kind === 'kafka' ? c.topics.some(t => t.partitions.some(p => p.leader === null)) : c.status !== 'HEALTHY';
  box.className = 'pg-pic ' + (broken ? 'heat' : 'field');
  box.replaceChildren(...(c.kind === 'kafka' ? drawKafka(c) : drawHdfs(c)));
}

function drawKafka(c) {
  const out = [el('h3', {}, 'Your Kafka cluster'),
    el('ul', { class: 'pg-machines' }, c.brokers.map(b => el('li', { class: b.up ? '' : 'off' }, `Broker ${b.id}`, el('small', {}, b.up ? 'Running' : 'Stopped'))))];
  if (!c.topics.length) out.push(el('p', { class: 'small' }, 'No topics yet. They appear here after a run.'));
  let follow = false, place = false;
  for (const t of c.topics) {
    const old = before?.topics?.find(x => x.name === t.name);
    const groups = c.groups.filter(g => g.topic === t.name);
    out.push(el('div', { class: 'pg-topic' }, el('h3', {}, `Topic ${t.name}`), t.partitions.map(p => {
      const had = old?.partitions[p.id]?.count ?? 0;
      const owners = groups.flatMap(g => g.members.filter(m => m.partitions.includes(p.id)).map(m => m.name));
      const marks = new Set(groups.map(g => g.committed[p.id]).filter(Boolean));
      const about = p.leader === null ? 'offline: no copy left' : `leader is broker ${p.leader}, ${p.isr.length === 1 ? 'the only copy' : `copies on ${[...p.isr].sort().join(', ')}`}`;
      const cells = p.records.map((o, i) => {
        const mine = o === 'O02' && t.name === 'orders';
        follow ||= mine; place ||= marks.has(i + 1);
        const cell = el('i', { class: [mine && 'follow', i >= had && 'new', marks.has(i + 1) && 'at'].filter(Boolean).join(' '), title: `offset ${i}, order ${o}` }, o.replace('O', ''));
        cell.style.animationDelay = `${Math.min(i, 20) * 15}ms`;
        return cell;
      });
      return el('div', { class: 'pg-part' + (p.leader === null ? ' off' : '') },
        el('p', {}, `Partition ${p.id}`, el('span', {}, about), owners.length ? el('span', {}, `read by ${owners.join(' and ')}`) : null),
        el('div', { class: 'pg-track', role: 'img', 'aria-label': `Partition ${p.id} holds ${s_(p.count, 'event')}` }, cells.length ? cells : el('em', {}, 'Empty')));
    })));
  }
  const key = [];
  if (c.topics.some(t => t.partitions.some(p => p.count))) key.push('Each square is one event, with its order number.');
  if (follow) key.push('White squares are order 02.');
  if (place) key.push('A white line marks the last committed event.');
  if (key.length) out.push(el('p', { class: 'small' }, key.join(' ')));
  return out;
}

function drawHdfs(c) {
  const f = c.files[0];
  let added = false;
  const out = [el('h3', {}, 'Your HDFS cluster'),
    el('ul', { class: 'pg-nodes' }, c.nodes.map((n, k) => {
      const had = new Set(before?.nodes?.[k].blocks.map(b => b.n));
      return el('li', { class: n.up ? '' : 'off' }, n.name, n.blocks.map(b => {
        const isNew = before && !had.has(b.n);
        added ||= isNew;
        const cell = el('span', { class: 'blk' + (isNew ? ' new' : ''), title: `Block ${b.n}, ${b.mb} MB` }, String(b.n));
        cell.style.minHeight = `${22 + 14 * b.mb}px`;
        return cell;
      }), el('span', { class: 'small' }, n.up ? `${n.mb} MB` : 'Stopped'));
    })),
    el('p', { class: 'small' }, f
      ? `${f.path}: ${f.mb} MB in ${s_(f.blocks, 'block')}, ${s_(f.replication, 'copy').replace('copys', 'copies')} of each. The number on a square is its block.${added ? ' White squares were added by your last run.' : ''}`
      : 'No files yet. Blocks appear here after a run.')];
  if (f) out.push(el('p', { class: 'small' }, el('b', {}, 'fsck says '), c.status));
  return out;
}

/* ---- wiring ---- */
function load() {
  setBusy(true, 'Getting Python ready. The first visit downloads about 6 MB.');
  startPython().then(() => setBusy(false, 'Ready. Ctrl+Enter also runs the code.'), e => {
    setBusy(true, 'Python did not load.');
    $('#say').replaceChildren(note('bad', 'warning', el('b', {}, 'Python did not load. '),
      `Check your connection and try again. A school or office network may block cdn.jsdelivr.net. You can also run the full lab on your laptop. (${e.message})`),
      el('button', { class: 'btn', onclick: () => { $('#say').replaceChildren(); load(); open(at); } }, 'Try again'));
  });
}
$('#run').onclick = run;
$('#reset').onclick = () => { delete saved.code[exercise.steps[at].id]; save(); editor.value = exercise.steps[at].starter.join('\n'); numbers(); };
$('#hint').onclick = () => $('#hint-box').replaceChildren(note('good', 'lightbulb', ...rich(exercise.steps[at].hint)));
$('#solution').onclick = () => { editor.value = exercise.steps[at].solution.join('\n'); editor.oninput(); $('#solution').hidden = true; editor.focus(); };
editor.oninput = () => { numbers(); saved.code[exercise.steps[at].id] = editor.value; save(); };
editor.onkeydown = e => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); run(); } };
const fromHash = () => exercise.steps.findIndex(s => '#' + s.id === location.hash);
onhashchange = () => { if (fromHash() >= 0) open(fromHash()); };

load();
const first = exercise.steps.findIndex(s => !saved.done.includes(s.id));
open(fromHash() >= 0 ? fromHash() : Math.max(first, 0));
