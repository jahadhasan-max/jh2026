// Questions, scoring and advice. Plain rules on purpose: anyone can read why they got their result.

export const PAINS = {
  business: [
    ['questions', 'Answering the same questions', 'Hours, prices, “do you do this?”'],
    ['followup', 'Following up', 'Quotes, invoices, people who went quiet'],
    ['scheduling', 'Scheduling', 'Moving things around, reminders, no-shows'],
    ['writing', 'Writing things', 'Posts, emails, proposals, job ads'],
    ['paperwork', 'Paperwork', 'Receipts, forms, notes, spreadsheets'],
    ['finding', 'Finding things', '“Where did we put that?”'],
  ],
  life: [
    ['messages', 'Keeping up with messages', 'Email, texts, group chats'],
    ['planning', 'Planning', 'Meals, trips, the week ahead'],
    ['paperwork', 'Life paperwork', 'Forms, bills, school, renewals'],
    ['learning', 'Learning something', 'A skill, a language, a big decision'],
    ['writing', 'Writing things', 'Hard emails, applications, speeches'],
    ['finding', 'Finding things', 'Notes, photos, that one document'],
  ],
};

/** @typedef {{value:string,label:string,detail:string,points:number}} Option */
/** @typedef {{id:string,title:string,hint:string,options:Option[]}} Question */
const Q = (id, title, hint, options) => ({ id, title, hint, options: options.map(([value, label, detail, points = 0]) => ({ value, label, detail, points })) });

/** @param {string|undefined} who @returns {Question[]} */
export function questions(who) {
  const biz = who !== 'life';
  return [
    Q('who', 'Who are we helping?', 'The advice changes with the answer.', [
      ['business', 'My business', 'A shop, a practice, a team, just me'],
      ['life', 'My own life', 'Home, family, personal projects']]),
    Q('pain', 'What eats the most time?', 'Pick the one you would hand off first.', PAINS[biz ? 'business' : 'life']),
    Q('volume', 'How often does it come up?', '', [
      ['daily', 'Every day', 'Often more than once', 2], ['weekly', 'A few times a week', '', 1], ['rare', 'Now and then', '', 0]]),
    Q('same', 'How alike is it each time?', 'AI does best with work that rhymes.', [
      ['same', 'Nearly the same', 'I could do it half asleep', 2], ['similar', 'Similar, with twists', '', 1], ['different', 'Different every time', '', 0]]),
    Q('know', 'Where does the know-how live?', '', [
      ['written', 'Written down', 'A document, a price list, a policy', 2], ['scattered', 'Scattered around', 'Old emails, notes, chats', 1], ['head', 'In my head', '', 0]]),
    Q('stakes', 'If a draft were wrong, what happens?', 'Assume a person reads it before it goes anywhere.', [
      ['low', 'I fix it and move on', '', 2], ['medium', 'Awkward, but fixable', '', 1], ['high', 'It could really hurt', 'Money, health, legal, safety', 0]]),
    Q('data', 'What kind of information is in it?', '', [
      ['public', 'Nothing private', 'Things already on a website or a flyer', 2], ['contact', 'Names and contact details', '', 1], ['sensitive', 'Sensitive details', 'Health, finances, IDs, children', 0]]),
    Q('used', 'Have you used AI yet?', 'No wrong answer.', [
      ['often', 'Most weeks', '', 2], ['tried', 'I have tried it', '', 1], ['never', 'Not really', '', 0]]),
  ];
}

export const STAGES = {
  go: { name: 'Ready for a pilot', line: 'This is a good first job for AI.' },
  small: { name: 'Start small', line: 'Worth trying, with a little prep first.' },
  wait: { name: 'Not this one yet', line: 'Something else should go first.' },
};

const FIRST = {
  questions: ['A question-answering draft desk', 'AI drafts replies from your own approved answers.', 'You read and send each one.', 'Write down your ten most common questions and the right answers.'],
  followup: ['A follow-up list that writes itself', 'AI spots who is waiting and drafts the nudge.', 'You choose who gets one, and when.', 'List what counts as “waiting” and how long is too long.'],
  scheduling: ['A scheduling helper', 'AI suggests times and drafts the reminder.', 'You confirm every change.', 'Write your rules: hours, buffers, who gets priority.'],
  writing: ['A first-draft partner', 'AI gets you from blank page to rough draft.', 'You make it sound like you, and check the facts.', 'Collect three things you wrote that you still like.'],
  paperwork: ['A sort-and-summarize pass', 'AI groups, labels and pulls out the key details.', 'You check the totals and anything unusual.', 'Put one month of it in one folder.'],
  finding: ['Search that understands you', 'AI finds the passage and shows you where it came from.', 'You open the source before relying on it.', 'Choose one folder to start with, not everything.'],
  messages: ['A daily message digest', 'AI sums up what came in and drafts short replies.', 'You decide what gets an answer.', 'Decide which conversations stay off limits.'],
  planning: ['A weekly plan draft', 'AI turns your constraints into a plan you can edit.', 'You swap out what does not fit.', 'Write down the week’s fixed points and your must-haves.'],
  learning: ['A patient study partner', 'AI explains, quizzes and adjusts to you.', 'You check important claims against a real source.', 'Write one sentence on what “good enough” looks like.'],
};

/** @returns {{stage:'go'|'small'|'wait', bars:{label:string,value:number,note:string}[], first:{title:string,ai:string,you:string,prep:string}, reasons:string[]}} */
export function score(answers) {
  const qs = questions(answers.who);
  const pts = (id) => qs.find((q) => q.id === id)?.options.find((o) => o.value === answers[id])?.points ?? 0;
  const fit = pts('volume') + pts('same'), ready = pts('know') + pts('used'), safe = pts('stakes') + pts('data');
  const stage = safe === 0 || fit === 0 ? 'wait' : fit >= 3 && ready >= 2 && safe >= 2 ? 'go' : 'small';
  const reasons = [];
  if (pts('volume') === 0) reasons.push('It does not come up often enough to pay back the setup.');
  if (pts('same') === 0) reasons.push('It is different every time, so AI has little to lean on.');
  if (pts('know') === 0) reasons.push('The know-how is in your head. Writing it down is step one, and useful on its own.');
  if (pts('stakes') === 0) reasons.push('A mistake could really hurt someone, so a person has to own it start to finish.');
  if (pts('data') === 0) reasons.push('It holds sensitive details. Settle where that data may go before any tool touches it.');
  if (pts('volume') === 2 && pts('same') === 2) reasons.push('It happens often and looks the same each time. That is what AI drafts well.');
  if (pts('stakes') === 2) reasons.push('Mistakes are cheap to fix, so it is a safe place to learn.');
  if (pts('know') === 2) reasons.push('Your answers are already written down, so there is something solid to work from.');
  const [title, ai, you, prep] = FIRST[answers.pain] ?? FIRST.questions;
  const word = (v) => (v >= 3 ? 'Strong' : v >= 2 ? 'Fair' : 'Low');
  return {
    stage, reasons: reasons.slice(0, 3), first: { title, ai, you, prep },
    bars: [['Good fit for AI', fit], ['Ready to start', ready], ['Safe to try', safe]].map(([label, value]) => ({ label, value, note: word(value) })),
  };
}

export const isComplete = (a) => !!a && questions(a.who).every((q) => q.options.some((o) => o.value === a[q.id]));
export const labelFor = (a, id) => questions(a.who).find((q) => q.id === id)?.options.find((o) => o.value === a[id])?.label ?? '';
