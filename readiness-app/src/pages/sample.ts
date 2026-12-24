import { DEFAULTS, openSlots } from '../../shared/slots.js';
import type { Booking, Lead, OwnerData, Settings, Slot } from '../store';

/** Made-up people, shown only when the owner asks for them. Never saved. */
export function sample(settings: Settings = DEFAULTS as Settings): OwnerData {
  const H = 36e5, now = Date.now();
  const rows: [string, string, string, string, string, string, string, string, string, string, string, Lead['status'], number, string][] = [
    ['Sam Ortiz', 'business', 'shop', 'stock', 'Sold out by 9 on Saturday, threw out 30 on Monday', 'polish', 'again', 'nobody', 'move', 'public', 'chatgpt', 'new', 3, 'Two of us, one oven.'],
    ['Lena Park', 'business', 'trades', 'estimate', 'Deck, 12 by 16, bad access', 'me', 'none', 'nobody', 'move', 'contact', 'none', 'new', 9, ''],
    ['Theo Grant', 'life', 'home', 'brain', 'When is the boiler due?', 'polish', 'again', 'feel', 'tell', 'public', 'gemini', 'contacted', 27, 'Family of five, three calendars.'],
    ['Ruth Adeyemi', 'business', 'office', 'knowhow', 'How did we handle this last time?', 'ai', 'saved', 'feel', 'tell', 'sensitive', 'copilot', 'contacted', 50, ''],
    ['Cal Winters', 'business', 'appts', 'quiet', 'Came every month, not since September', 'polish', 'again', 'feel', 'tell', 'contact', 'claude', 'won', 98, 'One location.'],
    ['Mina Shah', 'life', 'learn', 'study', '', 'ai', 'saved', 'written', 'source', 'public', 'claude', 'closed', 150, ''],
    ['Joel Brandt', 'business', 'online', 'prototype', 'A weekend repair kit', 'me', 'again', 'nobody', 'move', 'public', 'chatgpt', 'new', 20, ''],
  ];
  const leads = rows.map(([name, who, kind, job, words, first, memory, rules, loop, data, tool, status, ago, note], i): Lead => ({ id: 's' + i, at: now - ago * H, name, email: name.split(' ')[0].toLowerCase() + '@example.com', note, status, answers: { who, kind, job, words, first, memory, rules, loop, data, tool } }));
  const pick = (session: string, n: number, busy: Slot[]) => (openSlots({ ...settings, noticeHours: 2 }, session, busy) as Slot[])[n];
  const bookings: Booking[] = [];
  for (const [lead, session, n] of [['s0', 'intro', 2], ['s1', 'intro', 9], ['s6', 'audit', 16], ['s4', 'audit', 30]] as const) { const s = pick(session, n, bookings); if (s) bookings.push({ id: 'b' + lead, lead, session, cancelled: false, ...s }); }
  return { settings, leads, bookings: bookings.sort((a, b) => a.start - b.start) };
}
