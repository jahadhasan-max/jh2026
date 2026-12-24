import { isComplete } from './quiz.js';
const clip = (v, n) => (typeof v === 'string' ? v.trim().slice(0, n) : '');
export function contact(c) {
  const out = { name: clip(c?.name, 80), email: clip(c?.email, 160).toLowerCase(), note: clip(c?.note, 1000) };
  if (!out.name) return { error: 'Please add your name.' };
  if (!/^[^\s@<>"]+@[^\s@<>"]+\.[^\s@<>"]{2,}$/.test(out.email)) return { error: 'That email address does not look right.' };
  if (c?.consent !== true) return { error: 'Please tick the box so we can reply to you.' };
  return { value: out };
}
export function answers(a) {
  if (a == null) return { value: null };
  const v = Object.fromEntries(['who', 'kind', 'job', 'first', 'memory', 'rules', 'loop', 'data', 'tool'].map((k) => [k, clip(a[k], 20)]));
  v.words = clip(a.words, 300);
  return isComplete(v) ? { value: v } : { error: 'Some quiz answers are missing.' };
}
