// Ten questions -> one piece of work, rebuilt. Plain rules on purpose: anyone can read why they got their result.
import { PLAYBOOKS, TOOLS } from './playbooks.js';

/** @typedef {{value:string,label:string,detail:string}} Option */
/** @typedef {{id:string,title:string,hint:string,options:Option[],text?:{placeholder:string}}} Question */

const KINDS = {
  business: [
    ['shop', 'Shop, café or food', '', 'shop'], ['trades', 'Trades and home services', '', 'trades business'], ['appts', 'Appointments', 'Salon, clinic, studio, tutoring', 'appointment business'],
    ['office', 'Office or professional', 'Accounting, legal, real estate', 'office'], ['online', 'Online or creative', '', 'online business'], ['community', 'Nonprofit or community', '', 'nonprofit']],
  life: [
    ['home', 'Running a household', '', 'household'], ['care', 'Caring for someone', '', 'family'], ['work', 'Finding or changing work', '', 'job search'], ['learn', 'Learning something', '', 'studies'], ['order', 'Getting organised', '', 'own life']],
};
/** kind -> [playbook, label, a typical line in their words] */
const JOBS = {
  shop: [['stock', 'Guessing how much to make or order', 'Sold out by 9 on Saturday, threw out 30 on Monday'], ['answers', 'The same questions, all day', 'Do you take walk-ins on Sunday?'], ['handover', 'Showing every new person the ropes', 'How we close up at night'], ['reviews', 'Finding out what customers really think', 'Great coffee, slow line'], ['posts', 'Getting noticed', 'We sold out by 9 on Saturday']],
  trades: [['estimate', 'Pricing a job right', 'Deck, 12 by 16, bad access'], ['quotes', 'Quotes that went quiet', 'Fence quote, sent last Tuesday'], ['notes', 'The paperwork after the job', 'tap leaking, need 15mm valve, back tues'], ['schedule', '“When are you coming?”', 'Can you come earlier than Friday?'], ['remind', 'Getting paid', 'Invoice from October, still open']],
  appts: [['quiet', 'People who quietly stop coming', 'Came every month, not since September'], ['schedule', 'Moving and rebooking people', 'Can I move my 9:30?'], ['answers', 'The same questions before every visit', 'What should I bring?'], ['notes', 'Writing up each visit', 'shoulder better, still stiff mornings'], ['reviews', 'Finding out what clients really think', 'Lovely, but ran 20 minutes late']],
  office: [['knowhow', 'The answer is in an old file somewhere', 'How did we handle this last time?'], ['docs', 'Proposals and letters from scratch', 'New client, three people, needs help by April'], ['notes', 'Meetings, and what happens after', 'agreed budget, sam to send draft fri'], ['answers', 'The same client questions', 'What documents do you need from me?'], ['handover', 'Bringing new people up to speed', 'How we set up a new client']],
  online: [['prototype', 'Choosing what to make next', 'A candle for people who hate scented candles'], ['answers', 'Customer questions', 'Where is my order?'], ['posts', 'Always needing something to post', 'Finished the blue one today'], ['docs', 'Proposals and descriptions', 'Logo and website for a dog groomer'], ['receipts', 'Knowing where the money goes', 'Software $29, postage $14.20']],
  community: [['handover', 'Explaining it to every volunteer', 'How the food table works'], ['docs', 'Grant and thank-you letters', 'Thank the Rotary for the van'], ['notes', 'Meetings, and what happens after', 'hall booked, need 20 chairs, ask Lee'], ['quiet', 'Supporters who drift away', 'Gave every spring, not this year'], ['posts', 'Getting the word out', 'Coat drive, 41 coats so far']],
  home: [['brain', 'Everything lives in my head', 'When is the boiler due?'], ['week', 'Fitting the week together', 'Soccer Tuesday, taxes due, late shift Friday'], ['meals', '“What is for dinner?”', 'Chicken, rice, half a cabbage'], ['forms', 'Letters nobody understands', 'A notice about my escrow'], ['receipts', 'Knowing where the money goes', 'Pharmacy $18, hardware store $84.20']],
  care: [['carelog', 'Keeping track between appointments', 'dizzy tuesday, ate less than usual'], ['brain', 'Being the only one who knows', 'How she likes her tea, who to call at night'], ['forms', 'Insurance and care paperwork', 'A letter that says “claim denied”'], ['week', 'Everyone’s calendar at once', 'Appointment Tuesday, my shift Wednesday'], ['hardmsg', 'Asking family for help', 'I need someone else to do Sundays']],
  work: [['resume', 'Showing what I can really do', 'They want “inventory management”'], ['interview', 'Interviews', 'Tell me about yourself'], ['decide', 'Choosing between options', 'More money or a shorter commute'], ['prototype', 'Trying an idea of my own', 'A weekend repair stall'], ['hardmsg', 'The email I keep rewriting', 'Following up after no reply']],
  learn: [['study', 'It does not stick', 'How compound interest works'], ['week', 'Never enough time for it', 'Work 9 to 5, kids until 8'], ['decide', 'Choosing what or where to study', 'Community college or online'], ['knowhow', 'Notes I never find again', 'What was that rule about fractions?']],
  order: [['brain', 'Everything lives in my head', 'When does the car need its test?'], ['week', 'Too much to do, no plan', 'Taxes, dentist, garage'], ['decide', 'A decision I keep avoiding', 'Fix the car or replace it'], ['receipts', 'Knowing where the money goes', 'Pharmacy $18, hardware store $84.20'], ['forms', 'Official letters', 'Something from the city']],
};

const Q = (id, title, hint, options) => ({ id, title, hint, options: options.map(([value, label, detail = '']) => ({ value, label, detail })) });

/** @param {Record<string,string>|undefined|null} a answers so far @returns {Question[]} */
export function questions(a) {
  const life = a?.who === 'life', kinds = KINDS[life ? 'life' : 'business'], jobs = JOBS[a?.kind] ?? JOBS[kinds[0][0]], job = jobs.find((j) => j[0] === a?.job);
  return [
    Q('who', 'What are we rebuilding?', '', [['business', 'My work', 'A business, a team, or just me'], ['life', 'My own life', 'Home, family, personal things']]),
    Q('kind', life ? 'What is taking over right now?' : 'What kind of work?', '', kinds),
    Q('job', 'Pick one part of it', 'We will take this one apart and put it back together.', jobs.map(([v, l]) => [v, l])),
    { ...Q('words', 'Show us a real one', 'Type one the way it really shows up. Leave out names.', []), text: { placeholder: job?.[2] ?? '' } },
    Q('first', 'When this lands, who goes first?', '', [['me', 'I do. All of it', ''], ['polish', 'I do it, then AI tidies it', ''], ['ai', 'AI takes the first pass, then I decide', '']]),
    Q('memory', 'What does AI know about how you do things?', '', [['none', 'Nothing. We have not met', ''], ['again', 'I explain it again every time', ''], ['saved', 'It reads from one place I keep up to date', '']]),
    Q('rules', 'Who decides what AI may do alone?', '', [['nobody', 'Nobody has', ''], ['feel', 'I go by feel', ''], ['written', 'It is written down', '']]),
    Q('loop', 'It gets something wrong. Then what?', '', [['move', 'I fix it myself and move on', ''], ['tell', 'I tell it, and tell it again next week', ''], ['source', 'I fix the source, so it stays fixed', '']]),
    Q('data', 'What is in it?', '', [['public', 'Nothing private'], ['contact', 'Names and contact details'], ['sensitive', 'Health, money, legal or kids']]),
    Q('tool', 'What do you already have?', 'You have the tools. This is about how you use them.', [['chatgpt', 'ChatGPT'], ['claude', 'Claude'], ['gemini', 'Gemini', 'Comes with many Google accounts'], ['copilot', 'Copilot', 'Comes with many Microsoft accounts'], ['none', 'None, or not sure']]),
  ];
}

export const STAGES = {
  start: { name: 'Before the start', line: 'AI is not part of how you work yet.' },
  bolted: { name: 'Bolted on', line: 'You added AI to the old way of working.' },
  half: { name: 'Halfway there', line: 'Parts of this are already built around AI.' },
  native: { name: 'AI native', line: 'You built the work around it.' },
};
const WHY = {
  start: 'That is a good place to be. You can skip the step where most people get stuck, which is using AI to do the old thing a bit faster.',
  bolted: 'This is where most people stop, and why it feels underwhelming. The tool is fine. The work around it has not changed.',
  half: 'The gap is not more AI. It is the one weak spot below. Fix that and the rest starts to add up.',
  native: 'Now the job is keeping it honest: read what it does, prune what it knows, and teach someone else.',
};

/** The four things that make work AI native, weakest first in the plan. */
const PARTS = {
  memory: { q: 'memory', name: 'Memory', ask: 'It knows how you do things', by: { none: 0, again: 1, saved: 2 } },
  first: { q: 'first', name: 'Order', ask: 'AI goes first, you decide', by: { me: 0, polish: 1, ai: 2 } },
  rules: { q: 'rules', name: 'Rules', ask: 'You both know what is off limits', by: { nobody: 0, feel: 1, written: 2 } },
  loop: { q: 'loop', name: 'Learning', ask: 'A mistake only happens once', by: { move: 0, tell: 1, source: 2 } },
};

const lower = (s) => s.charAt(0).toLowerCase() + s.slice(1);
export function score(a) {
  const book = PLAYBOOKS[a.job], [tool, saveIt] = TOOLS[a.tool], careful = a.data === 'sensitive', words = (a.words ?? '').trim();
  const parts = Object.entries(PARTS).map(([id, p]) => ({ id, name: p.name, ask: p.ask, value: p.by[a[p.q]] }));
  const total = parts.reduce((n, p) => n + p.value, 0), stage = total <= 1 ? 'start' : total <= 4 ? 'bolted' : total <= 7 ? 'half' : 'native';
  const noun = [...KINDS.business, ...KINDS.life].find((k) => k[0] === a.kind)[3], label = labelFor(a, 'job');
  const moves = {
    memory: ['Give it a memory', `${book.gather} Then give it to ${tool}. ${saveIt}`],
    first: ['Change who goes first', 'For two weeks, start with the instructions below instead of a blank page. You read, correct and decide. You do not start from zero.'],
    rules: ['Write down what stays yours', `Two lines to begin with: ${book.keep.map((k) => lower(k.split('. ')[0])).join('; ')}. Add one each time something makes you uneasy.`],
    loop: ['Fix the source, not the answer', `When it gets something wrong, change what it reads. Ten minutes every Friday. You will know it works when: ${lower(book.sign)}`],
  };
  const order = [...parts].sort((x, y) => x.value - y.value);
  const steps = order.map((p) => ({ id: p.id, title: moves[p.id][0], text: moves[p.id][1], done: p.value === 2 }));
  if (careful) steps.unshift({ id: 'care', title: 'Keep the private parts out', text: `This one holds sensitive details. Work with ${book.blank}. Check what ${tool === 'any AI assistant' ? 'the assistant you choose' : tool} does with what you type.`, done: false });
  const prompt = [
    `You help me with one part of my ${noun}: ${lower(label.replace(/[“”?]/g, ''))}.`, '',
    `What you need to know (${careful ? 'nothing private goes in here' : book.paste}):`, '[PASTE IT HERE]', '',
    book.ask + (careful ? ' Leave a blank in [BRACKETS] for anything private. I will fill those in myself.' : ''),
    'If something is missing, say what you need. Do not guess.',
    'At the end, tell me one thing I could add above so you need less help next time.', '', 'Here is the first one:', words || '[PASTE ONE HERE]',
  ].join('\n');
  return { stage, why: WHY[stage], parts, weakest: order[0].name, label, title: book.title, today: words, bolt: book.bolt, native: book.native, sample: { in: book.sample[0], out: book.sample[1] }, steps, prompt, keep: book.keep, tool };
}

/** The whole plan as plain text, to keep. */
export function asText(a) {
  const r = score(a);
  return [r.label.toUpperCase(), `${STAGES[r.stage].name}. ${STAGES[r.stage].line} ${r.why}`, '', 'BOLTED ON', r.bolt, '', 'AI NATIVE', r.native, '', 'HOW TO GET THERE', ...r.steps.map((s, i) => `${i + 1}. ${s.title}${s.done ? ' (you already do this)' : ''}. ${s.text}`), '', 'INSTRUCTIONS TO PASTE', r.prompt, '', 'KEEP FOR YOURSELF', ...r.keep.map((k) => '- ' + k), '', 'AI Is The Business. You have the tools. We share the know-how.', ''].join('\n');
}

export const isComplete = (a) => !!a && questions(a).every((q) => q.text || q.options.some((o) => o.value === a[q.id])) && !!PLAYBOOKS[a.job];
export const labelFor = (a, id) => questions(a).find((q) => q.id === id)?.options.find((o) => o.value === a[id])?.label ?? '';
