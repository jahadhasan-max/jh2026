import { DEFAULTS, checkSettings, openSlots } from '../shared/slots.js';
import * as check from '../shared/validate.js';

export type Answers = Record<string, string>;
export type Contact = { name: string; email: string; note: string; consent: boolean };
export type Slot = { start: number; end: number };
export type Settings = Omit<typeof DEFAULTS, 'closed'> & { closed: string[] };
export type Status = 'new' | 'contacted' | 'won' | 'closed';
export type Lead = { id: string; at: number; name: string; email: string; note: string; answers: Answers | null; status: Status };
export type Booking = Slot & { id: string; lead: string; session: string; cancelled: boolean };
export type OwnerData = { settings: Settings; leads: Lead[]; bookings: Booking[] };

export interface Store {
  kind: 'server' | 'hosted' | 'browser';
  availability(): Promise<{ settings: Settings; busy: Slot[] }>;
  addLead(contact: Contact, answers: Answers | null): Promise<void>;
  book(contact: Contact, answers: Answers | null, session: string, start: number): Promise<Slot & { ref: string }>;
  isOwner(): Promise<boolean>;
  login?(password: string): Promise<void>;
  logout?(): Promise<void>;
  watch(next: (d: OwnerData) => void, fail: (e: Error) => void): () => void;
  setStatus(id: string, status: Status): Promise<void>;
  cancel(b: Booking): Promise<void>;
  remove(lead: Lead): Promise<void>;
  saveSettings(patch: Partial<Settings>): Promise<void>;
}

const uid = () => Array.from(crypto.getRandomValues(new Uint8Array(9)), (b) => (b % 36).toString(36)).join('');
const settle = (s?: Partial<Settings>) => ({ ...DEFAULTS, ...s }) as Settings;
function clean(contact: Contact, answers: Answers | null) {
  const c = check.contact(contact), a = check.answers(answers);
  if (c.error || a.error || !c.value) throw new Error(c.error ?? a.error);
  return { ...c.value, answers: a.value as Answers | null };
}
const TAKEN = 'That time was just taken. Please pick another.';

// ---- a real server ---------------------------------------------------------
async function api(path: string, body?: unknown) {
  const r = await fetch('/api/' + path, body === undefined ? { cache: 'no-store' } : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(new Error(j.error ?? 'Something went wrong. Please try again.'), { status: r.status });
  return j;
}
function serverStore(): Store {
  let refresh = () => {};
  const act = async (path: string, body: unknown) => { await api(path, body); refresh(); };
  return {
    kind: 'server',
    availability: () => api('availability'),
    addLead: async (contact, answers) => { await api('leads', { contact, answers }); },
    book: (contact, answers, session, start) => api('bookings', { contact, answers, session, start }),
    isOwner: () => api('me').then((r) => r.owner === true),
    login: async (password) => { await api('login', { password }); },
    logout: async () => { await api('logout', {}); },
    watch(next, fail) {
      let on = true;
      refresh = () => { api('owner').then((d) => on && next(d), (e) => on && fail(e)); };
      refresh();
      const t = setInterval(() => document.visibilityState === 'visible' && refresh(), 20000);
      return () => { on = false; clearInterval(t); };
    },
    setStatus: (id, status) => act('owner/status', { id, status }),
    cancel: (b) => act('owner/cancel', { id: b.id }),
    remove: (l) => act('owner/delete', { id: l.id }),
    saveSettings: (patch) => act('owner/settings', patch),
  };
}

// ---- this browser only -----------------------------------------------------
type Local = { leads: Lead[]; bookings: Booking[]; settings?: Partial<Settings> };
let memory: Local = { leads: [], bookings: [] };
const KEY = 'readiness-v1';
function read(): Local { try { memory = JSON.parse(localStorage.getItem(KEY) ?? 'null') ?? memory; } catch { /* private window: memory only */ } return memory; }
const subs = new Set<() => void>();
function write(d: Local) { memory = d; try { localStorage.setItem(KEY, JSON.stringify(d)); } catch { /* keep in memory */ } subs.forEach((f) => f()); }
function browserStore(): Store {
  const busy = (d: Local) => d.bookings.filter((b) => !b.cancelled && b.end > Date.now()).map(({ start, end }) => ({ start, end }));
  const add = (d: Local, contact: Contact, answers: Answers | null) => { const l: Lead = { id: uid(), at: Date.now(), status: 'new', ...clean(contact, answers) }; d.leads.unshift(l); return l; };
  return {
    kind: 'browser',
    availability: async () => { const d = read(); return { settings: settle(d.settings), busy: busy(d) }; },
    addLead: async (c, a) => { const d = structuredClone(read()); add(d, c, a); write(d); },
    book: async (c, a, session, start) => {
      const d = structuredClone(read()), slot = openSlots(settle(d.settings), session, busy(d)).find((s: Slot) => s.start === start);
      if (!slot) throw new Error(TAKEN);
      const ref = uid(); d.bookings.push({ id: ref, lead: add(d, c, a).id, session, ...slot, cancelled: false }); write(d);
      return { ref, ...slot };
    },
    isOwner: async () => true,
    watch(next) {
      const f = () => { const d = read(); next({ settings: settle(d.settings), leads: d.leads, bookings: [...d.bookings].sort((a, b) => a.start - b.start) }); };
      subs.add(f); f(); return () => { subs.delete(f); };
    },
    setStatus: async (id, status) => { const d = structuredClone(read()); d.leads.forEach((l) => { if (l.id === id) l.status = status; }); write(d); },
    cancel: async (b) => { const d = structuredClone(read()); d.bookings.forEach((x) => { if (x.id === b.id) x.cancelled = true; }); write(d); },
    remove: async (l) => { const d = structuredClone(read()); d.leads = d.leads.filter((x) => x.id !== l.id); d.bookings = d.bookings.filter((x) => x.lead !== l.id); write(d); },
    saveSettings: async (patch) => { const d = structuredClone(read()), next = settle({ ...d.settings, ...patch }), e = checkSettings(next); if (e) throw new Error(e); d.settings = next; write(d); },
  };
}

// ---- a private hosted page with a shared store -------------------------------
// Visitors write only to inbox/<their id>, which other visitors cannot read. `busy` holds times, never names.
type Doc = { id: string; exists: boolean; data(): any };
type Hosted = { doc(p: string): any; collection(p: string): any };
type Item = { lead: Omit<Lead, 'status'>; booking?: Omit<Booking, 'cancelled'> };
async function hostedStore(claude: { use(n: string): Promise<any> }): Promise<Store | null> {
  const [db, user] = (await Promise.all([claude.use('db'), claude.use('user')])) as [Hosted | null, any];
  const me: string | null = (await user?.id?.()) ?? null;
  if (!db || !me) return null;
  const plain = (e: any) => new Error(e?.code === 'quota_exceeded' ? 'Storage is full.' : 'Could not save. Please try again.');
  const guard = <T,>(p: Promise<T>) => p.catch((e) => { throw e?.code ? plain(e) : e; });
  const settings = async () => settle((await db.doc('settings/main').get()).data());
  const busy = async (): Promise<Slot[]> => (await db.collection('busy').where('end', '>', Date.now()).limit(1000).get()).docs.map((d: Doc) => ({ start: d.data().start, end: d.data().end }));
  const file = async (item: Item) => { const ref = db.doc('inbox/' + me), old = (await ref.get()).data()?.items ?? []; await ref.set({ items: [...old, item] }); };
  const lead = (c: Contact, a: Answers | null) => ({ id: uid(), at: Date.now(), ...clean(c, a) });
  return {
    kind: 'hosted',
    availability: () => guard((async () => { const [s, b] = await Promise.all([settings(), busy()]); return { settings: s, busy: b }; })()),
    addLead: (c, a) => guard((async () => { await file({ lead: lead(c, a) }); })()),
    book: (c, a, session, start) => guard((async () => {
      const l = lead(c, a), lock = db.doc('locks/booking');
      let got = false;
      for (let i = 0; i < 6 && !got; i++) { got = (await lock.acquire({ holder: me + l.id, ttlMs: 8000 })).acquired; if (!got) await new Promise((r) => setTimeout(r, 700 + Math.random() * 600)); }
      if (!got) throw new Error('Someone else is booking right now. Please try again in a moment.');
      const slot = openSlots(await settings(), session, await busy()).find((s: Slot) => s.start === start);
      if (!slot) throw new Error(TAKEN);
      const ref = uid();
      await db.doc('busy/' + ref).set({ ...slot });
      await file({ lead: l, booking: { id: ref, lead: l.id, session, ...slot } });
      return { ref, ...slot };
    })()),
    isOwner: async () => (await user.canEdit?.()) ?? false,
    watch(next, fail) {
      const got: { inbox?: any[]; marks?: Record<string, any>; settings?: Settings } = {};
      const push = () => {
        if (!got.inbox || !got.marks || !got.settings) return;
        const m = got.marks, items: Item[] = got.inbox.flatMap((d) => d.items ?? []).filter((x: Item) => !m[x.lead.id]?.deleted);
        next({
          settings: got.settings,
          leads: items.map((x) => ({ ...x.lead, status: m[x.lead.id]?.status ?? 'new' }) as Lead).sort((a, b) => b.at - a.at),
          bookings: items.flatMap((x) => (x.booking ? [{ ...x.booking, cancelled: !!m[x.booking.id]?.cancelled }] : [])).sort((a, b) => a.start - b.start),
        });
      };
      const bad = () => fail(new Error('Lost the connection. Reload to try again.'));
      const offs = [
        db.collection('inbox').onSnapshot((s: any) => { got.inbox = s.docs.map((d: Doc) => d.data()); push(); }, bad),
        db.collection('marks').onSnapshot((s: any) => { got.marks = Object.fromEntries(s.docs.map((d: Doc) => [d.id, d.data()])); push(); }, bad),
        db.doc('settings/main').onSnapshot((s: Doc) => { got.settings = settle(s.data()); push(); }, bad),
      ];
      return () => offs.forEach((f) => f());
    },
    setStatus: (id, status) => guard(db.doc('marks/' + id).set({ status })),
    cancel: (b) => guard((async () => { await db.doc('marks/' + b.id).set({ cancelled: true }); await db.doc('busy/' + b.id).delete(); })()),
    remove: (l) => guard((async () => {
      const all = await db.collection('inbox').get();
      for (const d of all.docs as Doc[]) {
        const items: Item[] = d.data().items ?? [], gone = items.filter((x) => x.lead.id === l.id);
        if (!gone.length) continue;
        await db.doc('inbox/' + d.id).set({ items: items.filter((x) => x.lead.id !== l.id) });
        for (const g of gone) { if (g.booking) { await db.doc('busy/' + g.booking.id).delete(); await db.doc('marks/' + g.booking.id).delete(); } await db.doc('marks/' + l.id).delete(); }
      }
    })()),
    saveSettings: (patch) => guard((async () => { const next = settle({ ...(await settings()), ...patch }), e = checkSettings(next); if (e) throw new Error(e); await db.doc('settings/main').set(next as any); })()),
  };
}

export async function openStore(): Promise<Store> {
  const claude = (window as any).claude;
  if (claude?.use) { const s = await hostedStore(claude).catch(() => null); if (s) return s; return browserStore(); }
  const live = await fetch('/api/health', { cache: 'no-store' }).then((r) => r.ok && r.headers.get('content-type')?.includes('json'), () => false);
  return live ? serverStore() : browserStore();
}
