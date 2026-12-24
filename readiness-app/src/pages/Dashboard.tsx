import { useEffect, useMemo, useState } from 'react';
import { Badge } from '@astryxdesign/core/Badge';
import { Banner } from '@astryxdesign/core/Banner';
import { Button } from '@astryxdesign/core/Button';
import { CheckboxInput } from '@astryxdesign/core/CheckboxInput';
import { Dialog, DialogHeader } from '@astryxdesign/core/Dialog';
import { EmptyState } from '@astryxdesign/core/EmptyState';
import { Selector } from '@astryxdesign/core/Selector';
import { Tab, TabList } from '@astryxdesign/core/TabList';
import { Table } from '@astryxdesign/core/Table';
import { TextInput } from '@astryxdesign/core/TextInput';
import { isComplete, labelFor, questions, score, STAGES } from '../../shared/quiz.js';
import type { Booking, Lead, OwnerData, Settings, Status, Store } from '../store';
import { clock, day, save } from './Book';
import { sample } from './sample';

const STATUS: { value: Status; label: string }[] = [{ value: 'new', label: 'New' }, { value: 'contacted', label: 'Contacted' }, { value: 'won', label: 'Won' }, { value: 'closed', label: 'Closed' }];
type Stage = keyof typeof STAGES;
/** Older checks had other questions. They count as people, not as results. */
const result = (l: Lead) => (isComplete(l.answers) ? score(l.answers!) : null);
const DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
const ago = (ms: number) => { const h = Math.round((Date.now() - ms) / 36e5); return h < 1 ? 'Just now' : h < 24 ? `${h} h ago` : `${Math.round(h / 24)} d ago`; };
const csvCell = (v: unknown) => { let s = String(v ?? ''); if (/^[=+\-@\t\r]/.test(s)) s = "'" + s; return `"${s.replace(/"/g, '""')}"`; };

export function Dashboard({ store, owner, onOwner }: { store: Store | null; owner: boolean; onOwner: (o: boolean) => void }) {
  const [data, setData] = useState<OwnerData | null>(null);
  const [demo, setDemo] = useState<OwnerData | null>(null);
  const [error, setError] = useState('');
  const [tab, setTab] = useState('today');
  const [openId, setOpenId] = useState<string | null>(null);
  useEffect(() => { if (!store || !owner) return; return store.watch((d) => { setData(d); setError(''); }, (e: any) => { if (e.status === 401) onOwner(false); else setError(e.message); }); }, [store, owner]);

  if (!store) return <section className="desk"><p role="status">Opening…</p></section>;
  if (!owner) return store.login ? <SignIn store={store} onIn={() => onOwner(true)} /> : <section className="desk"><EmptyState title="This part is for the owner" description="Ask the person who runs this page for access." /></section>;
  if (!data) return <section className="desk">{error ? <Banner status="error" title={error} /> : <p role="status">Loading…</p>}</section>;

  const d = demo ?? data, tz = d.settings.tz, now = Date.now();
  const upcoming = d.bookings.filter((b) => !b.cancelled && b.end > now), fresh = d.leads.filter((l) => l.status === 'new');
  const lead = (id: string) => d.leads.find((l) => l.id === id);
  const run = (p: Promise<void>) => p.catch((e) => setError(e.message));
  const live: Store = demo ? {
    ...store,
    setStatus: async (id, status) => setDemo({ ...demo, leads: demo.leads.map((l) => (l.id === id ? { ...l, status } : l)) }),
    cancel: async (b) => setDemo({ ...demo, bookings: demo.bookings.map((x) => (x.id === b.id ? { ...x, cancelled: true } : x)) }),
    remove: async (l) => setDemo({ ...demo, leads: demo.leads.filter((x) => x.id !== l.id), bookings: demo.bookings.filter((x) => x.lead !== l.id) }),
    saveSettings: async (p) => setDemo({ ...demo, settings: { ...demo.settings, ...p } }),
  } : store;
  const current = openId ? lead(openId) : undefined, next = upcoming[0];

  return (
    <section className="desk">
      <div className="desk-head">
        <h1>{next ? <>Next up: {lead(next.lead)?.name ?? 'someone'}, {day(next.start, tz)} at {clock(next.start, tz)}</> : d.leads.length ? 'Nothing on the calendar' : 'Ready for your first one'}</h1>
        <div className="acts">
          <Button label={demo ? 'Hide sample data' : 'Show sample data'} onClick={() => { setDemo(demo ? null : sample(data.settings)); setOpenId(null); }} />
          {store.logout ? <Button label="Sign out" variant="ghost" onClick={() => { store.logout!().then(() => { setData(null); onOwner(false); }); }} /> : null}
        </div>
      </div>
      {demo ? <Banner status="info" title="Sample data. These people are made up, and nothing you change here is saved." /> : null}
      {store.kind === 'browser' && !demo ? <Banner status="warning" title="Saved in this browser only. Run the server to collect bookings from other people." /> : null}
      {error ? <Banner status="error" title={error} /> : null}
      <TabList value={tab} onChange={setTab} hasDivider><Tab value="today" label="Overview" /><Tab value="leads" label={`Leads (${d.leads.length})`} /><Tab value="hours" label="Hours" /></TabList>

      {tab === 'today' ? <Overview d={d} upcoming={upcoming} fresh={fresh} lead={lead} onOpen={setOpenId} onCancel={(b) => run(live.cancel(b))} /> : null}
      {tab === 'leads' ? <Leads leads={d.leads} onOpen={setOpenId} onStatus={(id, s) => run(live.setStatus(id, s))} /> : null}
      {tab === 'hours' ? <Hours key={demo ? 'demo' : 'live'} settings={d.settings} onSave={(p) => live.saveSettings(p)} /> : null}

      <Dialog isOpen={!!current} onOpenChange={(o) => { if (!o) setOpenId(null); }} width={620} maxHeight="86dvh">
        {current ? <LeadCard lead={current} booking={d.bookings.find((b) => b.lead === current.id && !b.cancelled)} settings={d.settings} onClose={() => setOpenId(null)} onStatus={(s) => run(live.setStatus(current.id, s))} onDelete={() => { setOpenId(null); run(live.remove(current)); }} /> : null}
      </Dialog>
    </section>
  );
}

function SignIn({ store, onIn }: { store: Store; onIn: () => void }) {
  const [pw, setPw] = useState(''), [error, setError] = useState(''), [busy, setBusy] = useState(false);
  return (
    <section className="desk"><form className="signin" onSubmit={(e) => { e.preventDefault(); setBusy(true); setError(''); store.login!(pw).then(onIn, (x) => setError(x.message)).finally(() => setBusy(false)); }}>
      <h1>Owner sign-in</h1>
      <TextInput label="Password" type="password" value={pw} onChange={setPw} autoComplete="current-password" size="lg" status={error ? { type: 'error', message: error } : undefined} />
      <Button label="Sign in" type="submit" variant="primary" size="lg" isLoading={busy} />
    </form></section>
  );
}

function Overview({ d, upcoming, fresh, lead, onOpen, onCancel }: { d: OwnerData; upcoming: Booking[]; fresh: Lead[]; lead: (id: string) => Lead | undefined; onOpen: (id: string) => void; onCancel: (b: Booking) => void }) {
  const [asking, setAsking] = useState<string | null>(null);
  const tz = d.settings.tz, taken = d.leads.filter((l) => result(l));
  const pains = useMemo(() => { const m = new Map<string, number>(); taken.forEach((l) => { const k = labelFor(l.answers!, 'job'); m.set(k, (m.get(k) ?? 0) + 1); }); return [...m].sort((a, b) => b[1] - a[1]); }, [d]);
  const stages = (Object.keys(STAGES) as Stage[]).map((k) => [STAGES[k].name, taken.filter((l) => result(l)!.stage === k).length] as const);
  if (!d.leads.length) return <EmptyState title="No bookings yet" description="When someone books a time, they show up here with their quiz answers. Take the check yourself to try it." actions={<Button label="Take the check" variant="primary" href="#check" />} />;
  return (
    <div className="overview">
      <div className="figures"><div><b>{upcoming.length}</b><span>coming up</span></div><div><b>{fresh.length}</b><span>new, not answered</span></div><div><b>{d.leads.filter((l) => l.status === 'won').length}</b><span>won</span></div><div><b>{d.leads.length}</b><span>in total</span></div></div>
      <div className="agenda">
        <h2>Coming up</h2>
        {upcoming.length ? <ol>{upcoming.slice(0, 12).map((b) => { const l = lead(b.lead); return (
          <li key={b.id}>
            <time dateTime={new Date(b.start).toISOString()}><b>{clock(b.start, tz)}</b>{day(b.start, tz)}</time>
            <button type="button" className="link" onClick={() => onOpen(b.lead)}><b>{l?.name}</b><span>{d.settings.sessions.find((s) => s.id === b.session)?.name}{l && result(l) ? `, ${labelFor(l.answers!, 'job')}` : ''}</span></button>
            {asking === b.id ? <span className="sure"><Button label="Yes, cancel it" variant="destructive" size="sm" onClick={() => { setAsking(null); onCancel(b); }} /><Button label="Keep" variant="ghost" size="sm" onClick={() => setAsking(null)} /></span> : <Button label="Cancel" variant="ghost" size="sm" onClick={() => setAsking(b.id)} />}
          </li>); })}</ol> : <p>Nothing booked.</p>}
        <p className="fine">Cancelling frees the time. It does not email them, so please tell them yourself.</p>
      </div>
      <div className="insight">
        <h2>What they want to rebuild</h2>
        <ul className="rank">{pains.map(([k, n]) => <li key={k}><span>{k}</span><i style={{ width: `${(n / pains[0][1]) * 100}%` }} /><b>{n}</b></li>)}</ul>
        <h2>How AI native they are</h2>
        <ul className="rank">{stages.map(([k, n]) => <li key={k}><span>{k}</span><i style={{ width: `${(n / Math.max(1, ...stages.map((s) => s[1]))) * 100}%` }} /><b>{n}</b></li>)}</ul>
      </div>
    </div>
  );
}

function Leads({ leads, onOpen, onStatus }: { leads: Lead[]; onOpen: (id: string) => void; onStatus: (id: string, s: Status) => void }) {
  const [find, setFind] = useState(''), [only, setOnly] = useState('all');
  const rows = leads.filter((l) => (only === 'all' || l.status === only) && `${l.name} ${l.email} ${l.note}`.toLowerCase().includes(find.trim().toLowerCase()));
  const csv = () => save('leads.csv', [['When', 'Name', 'Email', 'Status', 'Level', 'Wants to rebuild', 'In their words', 'Note'], ...rows.map((l) => { const r = result(l); return [new Date(l.at).toISOString(), l.name, l.email, l.status, r ? STAGES[r.stage as Stage].name : '', r?.label ?? '', r?.today ?? '', l.note]; })].map((r) => r.map(csvCell).join(',')).join('\r\n'));
  return (
    <div className="leads">
      <div className="tools">
        <TextInput label="Search" isLabelHidden placeholder="Search name, email or note" type="search" value={find} onChange={setFind} hasClear startIcon="search" />
        <Selector label="Status" isLabelHidden options={[{ value: 'all', label: 'Every status' }, ...STATUS]} value={only} onChange={(v: any) => setOnly(v)} />
        <Button label="Export CSV" onClick={csv} isDisabled={!rows.length} />
      </div>
      <Table<Lead & Record<string, unknown>> data={rows as any} idKey="id" hasHover emptyState={<EmptyState title={leads.length ? 'No one matches' : 'No leads yet'} isCompact />} columns={[
        { key: 'name', header: 'Name', renderCell: (l) => <button type="button" className="link" onClick={() => onOpen(l.id)}><b>{l.name}</b><span>{l.email}</span></button> },
        { key: 'job', header: 'Wants to rebuild', renderCell: (l) => result(l)?.label ?? 'Did not take the check' },
        { key: 'result', header: 'Level', renderCell: (l) => { const k = result(l)?.stage as Stage | undefined; return k ? <Badge variant={k === 'native' ? 'green' : k === 'half' ? 'teal' : k === 'bolted' ? 'yellow' : 'neutral'} label={STAGES[k].name} /> : ''; } },
        { key: 'at', header: 'When', renderCell: (l) => ago(l.at) },
        { key: 'status', header: 'Status', renderCell: (l) => <Selector label={`Status for ${l.name}`} isLabelHidden size="sm" options={STATUS} value={l.status} onChange={(v: any) => onStatus(l.id, v)} /> },
      ]} />
    </div>
  );
}

function LeadCard({ lead, booking, settings, onClose, onStatus, onDelete }: { lead: Lead; booking?: Booking; settings: Settings; onClose: () => void; onStatus: (s: Status) => void; onDelete: () => void }) {
  const [sure, setSure] = useState(false), r = result(lead);
  return (
    <>
      <DialogHeader title={lead.name} onOpenChange={() => onClose()} />
      <div className="lead">
        <p><a href={`mailto:${encodeURIComponent(lead.email)}`}>{lead.email}</a></p>
        {booking ? <p><b>{settings.sessions.find((s) => s.id === booking.session)?.name}</b>, {day(booking.start, settings.tz)} at {clock(booking.start, settings.tz)}</p> : null}
        {lead.note ? <blockquote>{lead.note}</blockquote> : null}
        {r ? <>
          <h3>{r.label}</h3>
          {r.today ? <blockquote>{r.today}</blockquote> : null}
          <p><b>{STAGES[r.stage as Stage].name}.</b> Weakest part: {r.weakest.toLowerCase()}.</p>
          <p><b>Show them:</b> {r.native}</p>
          <dl className="qa">{questions(lead.answers).filter((q) => !q.text).map((q) => <div key={q.id}><dt>{q.title}</dt><dd>{labelFor(lead.answers!, q.id)}</dd></div>)}</dl>
        </> : <p>They booked without taking the check.</p>}
        <div className="acts">
          <Selector label="Status" isLabelHidden options={STATUS} value={lead.status} onChange={(v: any) => onStatus(v)} />
          {sure ? <><Button label="Delete for good" variant="destructive" onClick={onDelete} /><Button label="Keep" variant="ghost" onClick={() => setSure(false)} /></> : <Button label="Delete" variant="ghost" onClick={() => setSure(true)} />}
        </div>
        {sure ? <p className="fine">This removes their details, answers and booking.</p> : null}
      </div>
    </>
  );
}

function Hours({ settings, onSave }: { settings: Settings; onSave: (p: Partial<Settings>) => Promise<void> }) {
  const [f, setF] = useState({ tz: settings.tz, days: settings.days, start: settings.start, end: settings.end, notice: String(settings.noticeHours), closed: settings.closed.join(', ') });
  const [said, setSaid] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  const zones = useMemo(() => { const all: string[] = (Intl as any).supportedValuesOf?.('timeZone') ?? []; return [...new Set([settings.tz, ...all])]; }, []);
  const times = Array.from({ length: 48 }, (_, i) => `${String(i >> 1).padStart(2, '0')}:${i % 2 ? '30' : '00'}`).map((value) => ({ value, label: clock(Date.parse(`2027-01-01T${value}:00Z`), 'UTC') }));
  return (
    <form className="hours" onSubmit={(e) => { e.preventDefault(); onSave({ tz: f.tz, days: f.days, start: f.start, end: f.end, noticeHours: f.notice.trim() === '' ? NaN : Number(f.notice), closed: f.closed.split(/[\s,]+/).filter(Boolean) }).then(() => setSaid({ type: 'success', text: 'Saved. New bookings use these hours.' }), (x) => setSaid({ type: 'error', text: x.message })); }}>
      <h2>When can people book you?</h2>
      <fieldset><legend>Open days</legend><div className="days">{DAYS.map((d, i) => <CheckboxInput key={d} label={d} value={f.days.includes(i)} onChange={(on: boolean) => setF({ ...f, days: on ? [...f.days, i].sort() : f.days.filter((x) => x !== i) })} />)}</div></fieldset>
      <div className="pair"><Selector label="From" options={times} value={f.start} onChange={(v: any) => setF({ ...f, start: v })} /><Selector label="Until" options={times} value={f.end} onChange={(v: any) => setF({ ...f, end: v })} /></div>
      <Selector label="Time zone" options={zones.map((z) => ({ value: z, label: z.replace(/_/g, ' ') }))} value={f.tz} onChange={(v: any) => setF({ ...f, tz: v })} hasSearch />
      <TextInput label="Hours of notice you need" inputMode="numeric" value={f.notice} onChange={(notice) => setF({ ...f, notice })} />
      <TextInput label="Days off" description="Dates like 2027-01-15, separated by commas." value={f.closed} onChange={(closed) => setF({ ...f, closed })} />
      {said ? <Banner status={said.type} title={said.text} /> : null}
      <Button label="Save hours" type="submit" variant="primary" size="lg" />
    </form>
  );
}
