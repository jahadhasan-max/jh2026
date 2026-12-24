import { useEffect, useMemo, useState } from 'react';
import { Button } from '@astryxdesign/core/Button';
import { Calendar } from '@astryxdesign/core/Calendar';
import { TextInput } from '@astryxdesign/core/TextInput';
import { TextArea } from '@astryxdesign/core/TextArea';
import { CheckboxInput } from '@astryxdesign/core/CheckboxInput';
import { Banner } from '@astryxdesign/core/Banner';
import { dateIn, ics, openSlots } from '../../shared/slots.js';
import { labelFor, score, STAGES } from '../../shared/quiz.js';
import type { Answers, Settings, Slot, Store } from '../store';

const mine = Intl.DateTimeFormat().resolvedOptions().timeZone;
export const clock = (ms: number, tz = mine) => new Intl.DateTimeFormat(undefined, { hour: 'numeric', minute: '2-digit', timeZone: tz }).format(ms);
export const day = (ms: number, tz = mine) => new Intl.DateTimeFormat(undefined, { weekday: 'long', month: 'long', day: 'numeric', timeZone: tz }).format(ms);

async function save(name: string, text: string) {
  const claude = (window as any).claude;
  if (claude?.use) { const d = await claude.use('downloads'); if (d) return d.save({ filename: name, data: new Blob([text], { type: 'text/plain' }) }).catch(() => {}); return; }
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type: 'text/calendar' })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
export { save };

export function Book({ store, answers }: { store: Store | null; answers: Answers | null }) {
  const [open, setOpen] = useState<{ settings: Settings; busy: Slot[] } | null>(null);
  const [session, setSession] = useState('intro');
  const [date, setDate] = useState<string | null>(null);
  const [slot, setSlot] = useState<Slot | null>(null);
  const [form, setForm] = useState({ name: '', email: '', note: '', consent: false });
  const [error, setError] = useState('');
  const [sending, setSending] = useState(false);
  const [booked, setBooked] = useState<(Slot & { ref: string }) | null>(null);

  const load = () => store?.availability().then(setOpen, (e) => setError(e.message));
  useEffect(() => { load(); }, [store]);
  const byDay = useMemo(() => {
    const m = new Map<string, Slot[]>();
    if (open) for (const s of openSlots(open.settings, session, open.busy) as Slot[]) { const d = dateIn(s.start, mine); m.set(d, [...(m.get(d) ?? []), s]); }
    return m;
  }, [open, session]);
  const days = [...byDay.keys()], shown = date && byDay.has(date) ? date : days[0];
  const type = open?.settings.sessions.find((s) => s.id === session);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!store || !slot || sending) return;
    setSending(true); setError('');
    try { setBooked(await store.book(form, answers, session, slot.start)); window.scrollTo(0, 0); }
    catch (x) { setError((x as Error).message); if (/just taken/.test((x as Error).message)) { setSlot(null); load(); } }
    finally { setSending(false); }
  }

  if (booked && type) return (
    <section className="booked">
      <div className="ticket">
        <p className="stage">Booked</p>
        <h1>{day(booked.start)}</h1>
        <p className="when">{clock(booked.start)} to {clock(booked.end)}</p>
        <p>{type.name}, {type.minutes} minutes. Times are in {mine.replace(/_/g, ' ')}.</p>
        <p>Reference <b>{booked.ref}</b></p>
        <div className="acts"><Button label="Add to my calendar" variant="primary" size="lg" onClick={() => save('booking.ics', ics({ ...booked, title: type.name + ' with AI Is The Business' }))} /><Button label="Done" variant="ghost" size="lg" href="#check" /></div>
        <p className="fine">Keep this page or save the calendar file. This app does not send a confirmation email yet.</p>
      </div>
    </section>
  );

  return (
    <section className="book">
      <div className="book-head">
        <h1>Pick a time to talk</h1>
        {answers ? <p>We will have your check in front of us: <b>{STAGES[score(answers).stage as keyof typeof STAGES].name.toLowerCase()}</b>, starting with “{labelFor(answers, 'job')}”.</p> : <p>Bring one part of your work. We will take it apart together and show you what it looks like built around AI.</p>}
      </div>
      {error ? <Banner status="error" title={error} /> : null}
      {!open ? (error ? null : <p role="status">Loading open times…</p>) : (
        <form onSubmit={submit} className="book-grid">
          <fieldset className="kinds"><legend>What for?</legend>
            {open.settings.sessions.map((s) => (
              <button key={s.id} id={'session-' + s.id} type="button" className="choice" aria-pressed={s.id === session} onClick={() => { setSession(s.id); setSlot(null); }}>
                <span><b>{s.name}, {s.minutes} min</b><small>{s.about}</small></span>
              </button>
            ))}
          </fieldset>
          {days.length === 0 ? <p className="none">No open times in the next {open.settings.horizonDays} days. Please check back soon.</p> : <>
            <fieldset className="cal"><legend>Which day?</legend>
              <Calendar value={shown as any} onChange={((d: string) => { setDate(d); setSlot(null); }) as any} min={days[0] as any} max={days.at(-1) as any} dateConstraints={[(d: Date) => byDay.has([d.getFullYear(), String(d.getMonth() + 1).padStart(2, '0'), String(d.getDate()).padStart(2, '0')].join('-'))]} hasOutsideDays={false} />
            </fieldset>
            <fieldset className="times"><legend>{day(byDay.get(shown!)![0].start)}</legend>
              <div className="slots">{byDay.get(shown!)!.map((s) => <button key={s.start} type="button" className="slot" aria-pressed={slot?.start === s.start} onClick={() => setSlot(s)}>{clock(s.start)}</button>)}</div>
              <p className="fine">Shown in your time zone, {mine.replace(/_/g, ' ')}.</p>
            </fieldset>
          </>}
          {slot ? (
            <fieldset className="who"><legend>{day(slot.start)} at {clock(slot.start)}</legend>
              <TextInput label="Name" value={form.name} onChange={(name) => setForm({ ...form, name })} autoComplete="name" isRequired size="lg" />
              <TextInput label="Email" type="email" value={form.email} onChange={(email) => setForm({ ...form, email })} autoComplete="email" isRequired size="lg" />
              <TextArea label="Anything we should know?" value={form.note} onChange={(note: string) => setForm({ ...form, note })} isOptional description="Please leave out passwords, health or payment details." />
              <CheckboxInput label="You may use these details and my quiz answers to prepare for this call and reply to me." value={form.consent} onChange={(consent: boolean) => setForm({ ...form, consent })} />
              <Button label={`Book ${clock(slot.start)}`} type="submit" variant="primary" size="lg" isLoading={sending} />
            </fieldset>
          ) : null}
        </form>
      )}
    </section>
  );
}
