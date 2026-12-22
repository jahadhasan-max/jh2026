import { DEFAULTS, openSlots } from '../../shared/slots.js';
import type { Booking, Lead, OwnerData, Settings, Slot } from '../store';

/** Made-up people, shown only when the owner asks for them. Never saved. */
export function sample(settings: Settings = DEFAULTS as Settings): OwnerData {
  const H = 36e5, now = Date.now();
  const rows: [string, string, string, string, string, string, string, string, string, Lead['status'], number, string][] = [
    ['Sam Ortiz', 'business', 'questions', 'daily', 'same', 'written', 'low', 'public', 'tried', 'new', 3, 'Two of us answer the phone all day.'],
    ['Lena Park', 'business', 'followup', 'weekly', 'similar', 'scattered', 'medium', 'contact', 'never', 'new', 9, ''],
    ['Theo Grant', 'life', 'planning', 'weekly', 'similar', 'head', 'low', 'public', 'often', 'contacted', 27, 'Family of five, three calendars.'],
    ['Ruth Adeyemi', 'business', 'paperwork', 'daily', 'same', 'scattered', 'high', 'sensitive', 'tried', 'contacted', 50, ''],
    ['Cal Winters', 'business', 'questions', 'daily', 'similar', 'written', 'medium', 'contact', 'tried', 'won', 98, 'Bakery, one location.'],
    ['Mina Shah', 'life', 'writing', 'rare', 'different', 'head', 'medium', 'public', 'never', 'closed', 150, ''],
    ['Joel Brandt', 'business', 'scheduling', 'daily', 'same', 'head', 'low', 'contact', 'tried', 'new', 20, ''],
  ];
  const leads = rows.map(([name, who, pain, volume, same, know, stakes, data, used, status, ago, note], i): Lead => ({ id: 's' + i, at: now - ago * H, name, email: name.split(' ')[0].toLowerCase() + '@example.com', note, status, answers: { who, pain, volume, same, know, stakes, data, used } }));
  const pick = (session: string, n: number, busy: Slot[]) => (openSlots({ ...settings, noticeHours: 2 }, session, busy) as Slot[])[n];
  const bookings: Booking[] = [];
  for (const [lead, session, n] of [['s0', 'intro', 2], ['s1', 'intro', 9], ['s6', 'audit', 16], ['s4', 'audit', 30]] as const) { const s = pick(session, n, bookings); if (s) bookings.push({ id: 'b' + lead, lead, session, cancelled: false, ...s }); }
  return { settings, leads, bookings: bookings.sort((a, b) => a.start - b.start) };
}
