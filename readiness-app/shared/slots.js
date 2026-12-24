// Opening hours -> bookable times, correct across time zones and clock changes.

export const DEFAULTS = {
  tz: 'America/New_York', days: [1, 2, 3, 4, 5], start: '09:00', end: '16:00', step: 30, noticeHours: 24, horizonDays: 30, closed: [],
  sessions: [
    { id: 'intro', name: 'Intro call', minutes: 20, about: 'Bring one question. Leave with a straight answer.' },
    { id: 'audit', name: 'Working session', minutes: 60, about: 'We rebuild one part of your work around AI, together, so you can do the next one yourself.' },
  ],
};

const MIN = 60000;
const fmt = new Map();
function parts(ms, tz) {
  if (!fmt.has(tz)) fmt.set(tz, new Intl.DateTimeFormat('en-US', { timeZone: tz, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }));
  return Object.fromEntries(fmt.get(tz).formatToParts(ms).map((p) => [p.type, p.value]));
}
export const dateIn = (ms, tz) => { const p = parts(ms, tz); return `${p.year}-${p.month}-${p.day}`; };
const timeIn = (ms, tz) => { const p = parts(ms, tz); return `${p.hour}:${p.minute}`; };

/** Wall-clock time in a zone -> UTC ms, or null if the clocks skip that time. */
export function toUtc(date, time, tz) {
  const want = Date.parse(`${date}T${time}:00Z`);
  let ms = want;
  for (let i = 0; i < 3; i++) ms += want - Date.parse(`${dateIn(ms, tz)}T${timeIn(ms, tz)}:00Z`);
  return dateIn(ms, tz) === date && timeIn(ms, tz) === time ? ms : null;
}
const addDays = (date, n) => new Date(Date.parse(date + 'T00:00:00Z') + n * 864e5).toISOString().slice(0, 10);
const hm = (t) => Number(t.slice(0, 2)) * 60 + Number(t.slice(3));
const overlaps = (a, b) => a.start < b.end && b.start < a.end;

/** Every open slot. `busy` is [{start,end}] in UTC ms. */
export function openSlots(settings, sessionId, busy, now = Date.now()) {
  const s = { ...DEFAULTS, ...settings }, session = s.sessions.find((x) => x.id === sessionId);
  if (!session) return [];
  const out = [], first = dateIn(now, s.tz);
  for (let d = 0; d <= s.horizonDays; d++) {
    const date = addDays(first, d);
    if (!s.days.includes(new Date(date + 'T00:00:00Z').getUTCDay()) || s.closed.includes(date)) continue;
    for (let m = hm(s.start); m + session.minutes <= hm(s.end); m += s.step) {
      const start = toUtc(date, `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`, s.tz);
      if (start === null || start < now + s.noticeHours * 60 * MIN) continue;
      const slot = { start, end: start + session.minutes * MIN };
      if (!busy.some((b) => overlaps(slot, b))) out.push(slot);
    }
  }
  return out;
}

export function checkSettings(s) {
  const time = /^([01]\d|2[0-3]):[0-5]\d$/;
  try { new Intl.DateTimeFormat('en-US', { timeZone: s.tz }); } catch { return 'Unknown time zone.'; }
  if (!Array.isArray(s.days) || !s.days.length || s.days.some((d) => !Number.isInteger(d) || d < 0 || d > 6)) return 'Pick at least one open day.';
  if (!time.test(s.start) || !time.test(s.end) || s.start >= s.end) return 'Closing time must be after opening time.';
  if (!Number.isFinite(s.noticeHours) || s.noticeHours < 0 || s.noticeHours > 336) return 'Notice must be between 0 and 336 hours.';
  if (!Array.isArray(s.closed) || s.closed.length > 200 || s.closed.some((d) => !/^\d{4}-\d\d-\d\d$/.test(d))) return 'Closed dates must look like 2027-01-15.';
  return null;
}

export function ics({ start, end, title, ref }) {
  const z = (ms) => new Date(ms).toISOString().replace(/[-:]|\.\d{3}/g, '');
  return ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//AI Is The Business//Booking//EN', 'BEGIN:VEVENT', `UID:${ref}@ai-is-the-business`, `DTSTAMP:${z(Date.now())}`, `DTSTART:${z(start)}`, `DTEND:${z(end)}`, `SUMMARY:${title.replace(/[,;\\]/g, '\\$&')}`, 'END:VEVENT', 'END:VCALENDAR', ''].join('\r\n');
}
