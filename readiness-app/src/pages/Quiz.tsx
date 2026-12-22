import { useEffect, useRef, useState } from 'react';
import { Button } from '@astryxdesign/core/Button';
import { questions, score, STAGES, PAINS } from '../../shared/quiz.js';
import type { Answers } from '../store';

const SAVE = 'readiness-answers';
const load = (): Answers => { try { return JSON.parse(sessionStorage.getItem(SAVE) ?? '{}'); } catch { return {}; } };

/** The messages from the ad. Each answer settles one of them. */
const PILE = [
  ['Dana R.', 'Are you open Sunday?'], ['Invoice 1042', '14 days past due'], ['Reschedule', 'Can I move my 9:30?'], ['2 stars', '“Nobody called me back.”'],
  ['Marcus', 'Do you do gluten-free?'], ['Tomorrow', 'Double-booked at 2:00'], ['Priya', 'Can you resend the link?'], ['Receipts', '31 to sort'],
];
function Pile({ done }: { done: number }) {
  return (
    <div className="pile" aria-hidden="true">
      {PILE.map(([who, msg], i) => (
        <div key={who} className={'note' + (i < done ? ' settled' : '')} style={{ '--i': i } as React.CSSProperties}>
          <div className="face front"><b>{who}</b><span>{msg}</span></div>
          <div className="face back"><b>{who}</b><span>Handled</span></div>
        </div>
      ))}
    </div>
  );
}

export function Quiz({ onDone }: { onDone: (a: Answers) => void }) {
  const [answers, setAnswers] = useState<Answers>(load);
  const [step, setStep] = useState(() => { const a = load(); const n = questions(a.who).findIndex((q) => !a[q.id]); return n < 0 ? 8 : n; });
  const title = useRef<HTMLHeadingElement>(null), first = useRef(true);
  const qs = questions(answers.who), done = step >= qs.length, q = qs[Math.min(step, qs.length - 1)];

  useEffect(() => { try { sessionStorage.setItem(SAVE, JSON.stringify(answers)); } catch { /* fine without it */ } if (done) onDone(answers); }, [answers, done]);
  useEffect(() => { if (first.current) { first.current = false; return; } title.current?.focus({ preventScroll: true }); window.scrollTo(0, 0); }, [step]);

  function pick(value: string) {
    const next: Answers = { ...answers, [q.id]: value };
    if (q.id === 'who' && next.pain && !PAINS[value as 'business' | 'life'].some(([p]) => p === next.pain)) delete next.pain;
    setAnswers(next); setStep(step + 1);
  }
  useEffect(() => {
    const f = (e: KeyboardEvent) => {
      if (done || e.metaKey || e.ctrlKey || e.altKey) return;
      const o = q.options[Number(e.key) - 1];
      if (o) { e.preventDefault(); pick(o.value); }
    };
    addEventListener('keydown', f); return () => removeEventListener('keydown', f);
  });

  if (done) return <Result answers={answers} title={title} onBack={() => setStep(qs.length - 1)} onRestart={() => { setAnswers({}); setStep(0); }} />;
  return (
    <section className="ask">
      <div className="ask-main">
        <div className="meter" role="progressbar" aria-label="Progress" aria-valuemin={0} aria-valuemax={qs.length} aria-valuenow={step}>{qs.map((x, i) => <i key={x.id} className={i < step ? 'on' : i === step ? 'now' : ''} />)}</div>
        {step === 0 ? <p className="lede">Eight quick questions. Find out if AI belongs in one part of your day, and where to start. No sign-up.</p> : null}
        <h1 ref={title} tabIndex={-1}>{q.title}</h1>
        {q.hint ? <p className="hint">{q.hint}</p> : null}
        <div className="choices" role="group" aria-label={q.title}>
          {q.options.map((o, i) => (
            <button key={o.value} id={`${q.id}-${o.value}`} type="button" className="choice" aria-pressed={answers[q.id] === o.value} onClick={() => pick(o.value)}>
              <kbd aria-hidden="true">{i + 1}</kbd><span><b>{o.label}</b>{o.detail ? <small>{o.detail}</small> : null}</span>
            </button>
          ))}
        </div>
        <div className="under">{step > 0 ? <Button label="Back" variant="ghost" onClick={() => setStep(step - 1)} /> : null}<p>Press a number key to answer.</p></div>
      </div>
      <Pile done={step} />
    </section>
  );
}

function Result({ answers, title, onBack, onRestart }: { answers: Answers; title: React.RefObject<HTMLHeadingElement | null>; onBack: () => void; onRestart: () => void }) {
  const r = score(answers), s = STAGES[r.stage];
  return (
    <section className={'result ' + r.stage}>
      <div className="verdict">
        <p className="stage">{s.name}</p>
        <h1 ref={title} tabIndex={-1}>{s.line}</h1>
        <ul className="why">{r.reasons.map((x) => <li key={x}>{x}</li>)}</ul>
        <dl className="bars">
          {r.bars.map((b) => <div key={b.label}><dt>{b.label}</dt><dd><span className="track"><i style={{ width: `${8 + b.value * 23}%` }} /></span><em>{b.note}</em></dd></div>)}
        </dl>
      </div>
      <div className="plan">
        <h2>{r.stage === 'wait' ? 'When you are ready, it could look like this' : 'Where we would start'}</h2>
        <h3>{r.first.title}</h3>
        <dl>
          <div><dt>AI does</dt><dd>{r.first.ai}</dd></div>
          <div><dt>You do</dt><dd>{r.first.you}</dd></div>
          <div><dt>Do this first</dt><dd>{r.first.prep}</dd></div>
        </dl>
        <div className="acts"><Button label="Talk it through" variant="primary" size="lg" href="#book" /><Button label="Change an answer" variant="ghost" size="lg" onClick={onBack} /><Button label="Start over" variant="ghost" size="lg" onClick={onRestart} /></div>
        <p className="fine">This is a conversation starter based on eight answers, not a full audit. Your answers stay on this device unless you book a time.</p>
      </div>
    </section>
  );
}
