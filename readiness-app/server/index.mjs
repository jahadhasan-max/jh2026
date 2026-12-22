// Small, dependency-free server: serves the built app and a JSON API on SQLite.
//   OWNER_PASSWORD=... node server/index.mjs        (see README for every setting)
import { createServer } from 'node:http';
import { createHmac, randomBytes, timingSafeEqual, createHash } from 'node:crypto';
import { DatabaseSync } from 'node:sqlite';
import { readFile } from 'node:fs/promises';
import { extname, join, normalize, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { DEFAULTS, checkSettings, openSlots } from '../shared/slots.js';
import * as check from '../shared/validate.js';

const DIST = fileURLToPath(new URL('../dist', import.meta.url));
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.json': 'application/json' };
const STATUSES = ['new', 'contacted', 'won', 'closed'];

export function makeApp({ dbPath = ':memory:', password, secret = randomBytes(32), secure = true, trustProxy = false, now = Date.now } = {}) {
  if (!password || password.length < 12) throw new Error('Set OWNER_PASSWORD to at least 12 characters.');
  const db = new DatabaseSync(dbPath);
  db.exec(`PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS leads(id TEXT PRIMARY KEY, at INTEGER NOT NULL, name TEXT, email TEXT, note TEXT, answers TEXT, status TEXT NOT NULL DEFAULT 'new');
    CREATE TABLE IF NOT EXISTS bookings(id TEXT PRIMARY KEY, lead TEXT NOT NULL REFERENCES leads(id) ON DELETE CASCADE, session TEXT NOT NULL, start INTEGER NOT NULL, end INTEGER NOT NULL, cancelled INTEGER NOT NULL DEFAULT 0);
    CREATE TABLE IF NOT EXISTS settings(id INTEGER PRIMARY KEY CHECK(id=1), json TEXT NOT NULL);
    PRAGMA foreign_keys=ON;`);
  const settings = () => { const r = db.prepare('SELECT json FROM settings WHERE id=1').get(); return r ? { ...DEFAULTS, ...JSON.parse(r.json) } : DEFAULTS; };
  const busy = () => db.prepare('SELECT start, end FROM bookings WHERE cancelled=0 AND end>?').all(now()).map((r) => ({ start: r.start, end: r.end }));
  const id = () => randomBytes(9).toString('base64url');

  // sessions are a signed expiry, so there is nothing to store
  const sign = (exp) => `${exp}.${createHmac('sha256', secret).update(String(exp)).digest('base64url')}`;
  const same = (a, b) => { const h = (x) => createHash('sha256').update(x).digest(); return timingSafeEqual(h(a), h(b)); };
  const isOwner = (req) => { const t = /(?:^|;\s*)owner=([^;]+)/.exec(req.headers.cookie ?? '')?.[1]; return !!t && Number(t.split('.')[0]) > now() && same(t, sign(t.split('.')[0])); };
  const cookie = (v, age) => `owner=${v}; HttpOnly; SameSite=Strict; Path=/; Max-Age=${age}${secure ? '; Secure' : ''}`;

  const hits = new Map();
  function limited(key, max, windowMs) {
    const t = now(), list = (hits.get(key) ?? []).filter((x) => x > t - windowMs);
    if (list.length >= max) return true;
    list.push(t); hits.set(key, list);
    if (hits.size > 5000) for (const [k, v] of hits) if (v.at(-1) < t - 36e5) hits.delete(k);
    return false;
  }
  const addLead = (c, a) => { const x = id(); db.prepare('INSERT INTO leads(id,at,name,email,note,answers) VALUES(?,?,?,?,?,?)').run(x, now(), c.name, c.email, c.note, a ? JSON.stringify(a) : null); return x; };

  const routes = {
    'GET /api/health': () => [200, { ok: true }],
    'GET /api/me': (b, req) => [200, { owner: isOwner(req) }],
    'GET /api/availability': () => [200, { settings: settings(), busy: busy() }],
    'POST /api/leads': (b) => {
      const c = check.contact(b.contact), a = check.answers(b.answers);
      if (c.error || a.error) return [400, { error: c.error ?? a.error }];
      return [201, { id: addLead(c.value, a.value) }];
    },
    'POST /api/bookings': (b) => {
      const c = check.contact(b.contact), a = check.answers(b.answers), s = settings();
      if (c.error || a.error) return [400, { error: c.error ?? a.error }];
      // Runs start to finish without yielding, so two people cannot take one slot.
      const slot = openSlots(s, b.session, busy(), now()).find((x) => x.start === b.start);
      if (!slot) return [409, { error: 'That time was just taken. Please pick another.' }];
      const ref = id();
      db.exec('BEGIN IMMEDIATE');
      try { db.prepare('INSERT INTO bookings(id,lead,session,start,end) VALUES(?,?,?,?,?)').run(ref, addLead(c.value, a.value), b.session, slot.start, slot.end); db.exec('COMMIT'); } catch (e) { db.exec('ROLLBACK'); throw e; }
      return [201, { ref, ...slot }];
    },
    'POST /api/login': (b, req, ip) => {
      if (limited('login:' + ip, 8, 9e5)) return [429, { error: 'Too many tries. Wait 15 minutes.' }];
      if (typeof b.password !== 'string' || !same(b.password, password)) return [401, { error: 'Wrong password.' }];
      return [200, { ok: true }, { 'set-cookie': cookie(sign(now() + 12 * 36e5), 43200) }];
    },
    'POST /api/logout': () => [200, { ok: true }, { 'set-cookie': cookie('', 0) }],
    'GET /api/owner': () => [200, {
      settings: settings(),
      leads: db.prepare('SELECT * FROM leads ORDER BY at DESC LIMIT 2000').all().map((r) => ({ ...r, answers: r.answers ? JSON.parse(r.answers) : null })),
      bookings: db.prepare('SELECT * FROM bookings ORDER BY start').all().map((r) => ({ ...r, cancelled: !!r.cancelled })),
    }],
    'POST /api/owner/status': (b) => (STATUSES.includes(b.status) && db.prepare('UPDATE leads SET status=? WHERE id=?').run(b.status, String(b.id)).changes ? [200, { ok: true }] : [400, { error: 'Unknown lead or status.' }]),
    'POST /api/owner/cancel': (b) => (db.prepare('UPDATE bookings SET cancelled=1 WHERE id=?').run(String(b.id)).changes ? [200, { ok: true }] : [404, { error: 'No such booking.' }]),
    'POST /api/owner/delete': (b) => (db.prepare('DELETE FROM leads WHERE id=?').run(String(b.id)).changes ? [200, { ok: true }] : [404, { error: 'No such lead.' }]),
    'POST /api/owner/settings': (b) => {
      const next = { ...settings(), ...Object.fromEntries(['tz', 'days', 'start', 'end', 'noticeHours', 'closed'].filter((k) => k in b).map((k) => [k, b[k]])) };
      const error = checkSettings(next);
      if (error) return [400, { error }];
      db.prepare('INSERT INTO settings VALUES(1,?) ON CONFLICT(id) DO UPDATE SET json=excluded.json').run(JSON.stringify(next));
      return [200, { settings: next }];
    },
  };

  async function body(req) {
    let size = 0; const chunks = [];
    for await (const c of req) { size += c.length; if (size > 20000) throw Object.assign(new Error('too big'), { code: 413 }); chunks.push(c); }
    const v = JSON.parse(Buffer.concat(chunks).toString() || '{}');
    if (!v || typeof v !== 'object' || Array.isArray(v)) throw new SyntaxError('object expected');
    return v;
  }

  const server = createServer(async (req, res) => {
    const head = { 'x-content-type-options': 'nosniff', 'referrer-policy': 'same-origin', 'x-frame-options': 'DENY', 'content-security-policy': "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'" };
    const send = (code, obj, extra = {}) => { res.writeHead(code, { ...head, 'content-type': 'application/json', 'cache-control': 'no-store', ...extra }); res.end(JSON.stringify(obj)); };
    try {
      const path = new URL(req.url, 'http://x').pathname;
      if (path.startsWith('/api/')) {
        const run = routes[`${req.method} ${path}`];
        if (!run) return send(404, { error: 'Not found.' });
        const ip = (trustProxy && req.headers['x-forwarded-for']?.split(',').at(-1).trim()) || req.socket.remoteAddress;
        if (path.startsWith('/api/owner') && !isOwner(req)) return send(401, { error: 'Please sign in.' });
        if (req.method === 'POST') {
          // JSON only: a form on another site cannot send this type without asking first
          if (!/^application\/json\b/.test(req.headers['content-type'] ?? '')) return send(415, { error: 'JSON only.' });
          if (/leads|bookings/.test(path) && limited('send:' + ip, 12, 36e5)) return send(429, { error: 'Too many requests. Try again in an hour.' });
        }
        return send(...run(req.method === 'POST' ? await body(req) : {}, req, ip));
      }
      if (req.method !== 'GET' && req.method !== 'HEAD') return send(405, { error: 'Method not allowed.' });
      let file = normalize(join(DIST, decodeURIComponent(path)));
      if (file !== DIST && !file.startsWith(DIST + sep)) return send(404, { error: 'Not found.' });
      if (!extname(file)) file = join(DIST, 'index.html');
      const data = await readFile(file);
      res.writeHead(200, { ...head, 'content-type': TYPES[extname(file)] ?? 'application/octet-stream', 'cache-control': file.includes(`${sep}assets${sep}`) ? 'public, max-age=31536000, immutable' : 'no-cache' });
      res.end(req.method === 'HEAD' ? undefined : data);
    } catch (e) {
      if (e.code === 413) return send(413, { error: 'That is too long.' });
      if (e instanceof SyntaxError || e instanceof URIError) return send(400, { error: 'Bad request.' });
      if (e.code === 'ENOENT' || e.code === 'EISDIR') return send(404, { error: 'Not found.' });
      console.error(e); send(500, { error: 'Something went wrong on our side.' });
    }
  });
  server.on('close', () => db.close());
  return server;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const e = process.env, port = Number(e.PORT ?? 8787);
  makeApp({ dbPath: e.DB_PATH ?? 'readiness.db', password: e.OWNER_PASSWORD, secret: e.SESSION_SECRET || undefined, secure: e.INSECURE_COOKIE !== '1', trustProxy: e.TRUST_PROXY === '1' })
    .listen(port, e.HOST ?? '127.0.0.1', () => console.log(`Readiness app on http://${e.HOST ?? '127.0.0.1'}:${port}`));
}
