import test from 'node:test';
import assert from 'node:assert/strict';
import { questions, score, isComplete, asText } from '../shared/quiz.js';
import { PLAYBOOKS } from '../shared/playbooks.js';
import { answers as checkAnswers } from '../shared/validate.js';
import { DEFAULTS, openSlots, toUtc, dateIn, checkSettings, ics } from '../shared/slots.js';
import { makeApp } from '../server/index.mjs';

const best = { who: 'business', kind: 'shop', job: 'answers', words: 'Do you do gluten-free?', first: 'polish', memory: 'again', rules: 'nobody', loop: 'move', data: 'public', tool: 'chatgpt' };
const person = { name: 'Test Person', email: 'test@example.com', note: '', consent: true };
const NOW = Date.parse('2027-01-04T15:00:00Z');                              // Monday, 10:00 in New York

test('every path through the check ends in a complete plan', () => {
  const seen = new Set(), levels = new Set(); let n = 0;
  const walk = (i, a) => {
    const q = questions(a)[i];
    if (!q) {
      const r = score(a);
      if (!isComplete(a) || !(r.stage && r.label && r.bolt && r.native && r.keep.length >= 2 && r.parts.every((p) => p.value >= 0) && r.steps.length >= 4)) assert.fail(JSON.stringify(a));
      if (n % 7 === 0) { const t = asText(a); assert.ok(!/undefined|null|NaN|\[object/.test(t), t); assert.ok(r.prompt.includes('Do not guess.')); }
      seen.add(a.job); levels.add(r.stage); n++; return;
    }
    if (q.text) return walk(i + 1, { ...a, words: '' });
    for (const o of q.options) walk(i + 1, { ...a, [q.id]: o.value });
  };
  walk(0, {});
  assert.deepEqual([...seen].sort(), Object.keys(PLAYBOOKS).sort(), 'every playbook can be reached'); assert.equal(levels.size, 4); assert.ok(n > 10000);
});
test('levels are earned, and the plan starts with the weakest part', () => {
  assert.equal(score(best).stage, 'bolted');
  assert.equal(score({ ...best, first: 'me', memory: 'none' }).stage, 'start');
  assert.equal(score({ ...best, first: 'ai', memory: 'saved', rules: 'written', loop: 'source' }).stage, 'native');
  const r = score({ ...best, first: 'ai', memory: 'saved', rules: 'written', loop: 'move' });
  assert.equal(r.stage, 'half'); assert.equal(r.steps[0].id, 'loop'); assert.ok(r.steps.slice(1).every((s) => s.done));
});
test('sensitive work always starts with keeping details out', () => {
  const r = score({ ...best, data: 'sensitive' }); assert.equal(r.steps[0].id, 'care'); assert.match(r.prompt, /BRACKETS/);
});
test('their own words and tool reach the plan', () => {
  const r = score({ ...best, words: 'Is the patio dog friendly?', tool: 'gemini' });
  assert.match(r.prompt, /patio dog friendly/); assert.match(r.steps.find((s) => s.id === 'memory').text, /Gemini.*Gem/);
  assert.equal(checkAnswers({ ...best, words: 'x'.repeat(900) }).value.words.length, 300);
  assert.equal(isComplete({ ...best, job: 'quotes' }), false); assert.equal(isComplete({ who: 'business', pain: 'questions' }), false);
});

test('slots respect hours, notice, closed days and overlaps', () => {
  const all = openSlots(DEFAULTS, 'intro', [], NOW);
  assert.equal(new Date(all[0].start).toISOString(), '2027-01-05T15:00:00.000Z');      // 24 h notice
  for (const s of all) { const day = new Date(dateIn(s.start, DEFAULTS.tz) + 'T00:00Z').getUTCDay(); assert.ok(day >= 1 && day <= 5); }
  const [a] = all;
  assert.ok(!openSlots(DEFAULTS, 'intro', [a], NOW).some((s) => s.start === a.start));
  assert.ok(!openSlots(DEFAULTS, 'audit', [{ start: a.start + 18e5, end: a.end + 18e5 }], NOW).some((s) => s.start === a.start));
  assert.ok(!openSlots({ ...DEFAULTS, closed: ['2027-01-05'] }, 'intro', [], NOW).some((s) => dateIn(s.start, DEFAULTS.tz) === '2027-01-05'));
  assert.deepEqual(openSlots(DEFAULTS, 'nope', [], NOW), []);
});
test('clock changes', () => {
  assert.equal(new Date(toUtc('2027-03-12', '09:00', 'America/New_York')).toISOString(), '2027-03-12T14:00:00.000Z');
  assert.equal(new Date(toUtc('2027-03-15', '09:00', 'America/New_York')).toISOString(), '2027-03-15T13:00:00.000Z');
  assert.equal(toUtc('2027-03-14', '02:30', 'America/New_York'), null);
  assert.equal(new Date(toUtc('2027-01-05', '09:00', 'Asia/Kolkata')).toISOString(), '2027-01-05T03:30:00.000Z');
});
test('settings and calendar file', () => {
  assert.equal(checkSettings(DEFAULTS), null);
  assert.ok(checkSettings({ ...DEFAULTS, tz: 'Mars/Base' })); assert.ok(checkSettings({ ...DEFAULTS, start: '17:00' })); assert.ok(checkSettings({ ...DEFAULTS, days: [] }));
  assert.match(ics({ start: NOW, end: NOW + 12e5, title: 'Intro call', ref: 'x' }), /DTSTART:20270104T150000Z\r\n/);
});

async function withApp(fn, opts = {}) {
  const app = makeApp({ password: 'correct horse battery', secure: false, now: () => NOW, ...opts });
  await new Promise((r) => app.listen(0, '127.0.0.1', r));
  const base = `http://127.0.0.1:${app.address().port}`;
  const call = async (method, path, body, headers = {}) => { const r = await fetch(base + path, { method, headers: { 'content-type': 'application/json', ...headers }, body: body && JSON.stringify(body) }); return { status: r.status, json: await r.json().catch(() => null), headers: r.headers }; };
  try { await fn(call, base); } finally { app.closeAllConnections(); await new Promise((r) => app.close(r)); }
}
const login = async (call) => ({ cookie: (await call('POST', '/api/login', { password: 'correct horse battery' })).headers.get('set-cookie').split(';')[0] });

test('ten people race for one slot; one wins', () => withApp(async (call) => {
  const start = openSlots(DEFAULTS, 'intro', [], NOW)[0].start;
  const rs = await Promise.all(Array.from({ length: 10 }, () => call('POST', '/api/bookings', { contact: person, answers: best, session: 'intro', start })));
  assert.deepEqual(rs.map((r) => r.status).sort(), [201, ...Array(9).fill(409)]);
  const owner = await call('GET', '/api/owner', null, await login(call));
  assert.equal(owner.json.bookings.length, 1); assert.equal(owner.json.leads.length, 1);
}));
test('the public never sees names, and owner routes need the password', () => withApp(async (call) => {
  const start = openSlots(DEFAULTS, 'audit', [], NOW)[0].start;
  await call('POST', '/api/bookings', { contact: person, answers: null, session: 'audit', start });
  const pub = await call('GET', '/api/availability');
  assert.ok(!JSON.stringify(pub.json).includes('Test')); assert.deepEqual(Object.keys(pub.json.busy[0]).sort(), ['end', 'start']);
  for (const [m, p] of [['GET', '/api/owner'], ['POST', '/api/owner/status'], ['POST', '/api/owner/cancel'], ['POST', '/api/owner/delete'], ['POST', '/api/owner/settings']]) {
    assert.equal((await call(m, p, m === 'POST' ? {} : null)).status, 401, p);
    assert.equal((await call(m, p, m === 'POST' ? {} : null, { cookie: `owner=${NOW + 9e9}.forged` })).status, 401, p);
  }
  assert.equal((await call('POST', '/api/login', { password: 'nope' })).status, 401);
}));
test('owner can cancel, reopen the slot, change status and delete', () => withApp(async (call) => {
  const start = openSlots(DEFAULTS, 'intro', [], NOW)[0].start, me = await login(call);
  await call('POST', '/api/bookings', { contact: person, answers: best, session: 'intro', start });
  const { json } = await call('GET', '/api/owner', null, me), lead = json.leads[0].id;
  assert.equal((await call('POST', '/api/owner/status', { id: lead, status: 'contacted' }, me)).status, 200);
  assert.equal((await call('POST', '/api/owner/status', { id: lead, status: 'hacked' }, me)).status, 400);
  assert.equal((await call('POST', '/api/owner/cancel', { id: json.bookings[0].id }, me)).status, 200);
  assert.equal((await call('GET', '/api/availability')).json.busy.length, 0);
  assert.equal((await call('POST', '/api/owner/delete', { id: lead }, me)).status, 200);
  const after = (await call('GET', '/api/owner', null, me)).json;
  assert.equal(after.leads.length + after.bookings.length, 0);
}));
test('bad input is refused', () => withApp(async (call, base) => {
  assert.equal((await call('POST', '/api/leads', { contact: { ...person, email: 'nope' }, answers: best })).status, 400);
  assert.equal((await call('POST', '/api/leads', { contact: { ...person, consent: false }, answers: best })).status, 400);
  assert.equal((await call('POST', '/api/leads', { contact: person, answers: { who: 'business' } })).status, 400);
  assert.equal((await call('POST', '/api/bookings', { contact: person, session: 'intro', start: NOW + 60000 })).status, 409);
  assert.equal((await fetch(base + '/api/leads', { method: 'POST', body: '{}', headers: { 'content-type': 'text/plain' } })).status, 415);
  assert.equal((await fetch(base + '/api/leads', { method: 'POST', body: '{oops', headers: { 'content-type': 'application/json' } })).status, 400);
  assert.equal((await fetch(base + '/api/leads', { method: 'POST', body: JSON.stringify({ x: 'a'.repeat(30000) }), headers: { 'content-type': 'application/json' } })).status, 413);
  assert.equal((await fetch(base + '/..%2f..%2fpackage.json')).status, 404);
}));
test('guessing the password gets slow', () => withApp(async (call) => {
  for (let i = 0; i < 8; i++) await call('POST', '/api/login', { password: 'x' });
  assert.equal((await call('POST', '/api/login', { password: 'correct horse battery' })).status, 429);
}));
test('a short password is refused', () => assert.throws(() => makeApp({ password: 'short' })));
