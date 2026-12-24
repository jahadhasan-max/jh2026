import { useEffect, useRef, useState } from 'react';
import { Button } from '@astryxdesign/core/Button';
import { TextArea } from '@astryxdesign/core/TextArea';
import { asText, questions, score, STAGES } from '../../shared/quiz.js';
import type { Answers } from '../store';
import { save } from './Book';

const SAVE = 'native-check-2';
const load = (): Answers => { try { return JSON.parse(sessionStorage.getItem(SAVE) ?? '{}'); } catch { return {}; } };

/** Loose ends. Each answer connects one of them. */
const PILE = [
  ['Saturday', 'Sold out by 9'], ['Deck, 12 by 16', 'What do I charge?'], ['Client 14', 'Not seen in 9 weeks'], ['New hire', '“How do we close up?”'],
  ['Old file', 'How did we do it last time?'], ['Boiler', 'Who do we call?'], ['Idea', 'Would anyone buy it?'], ['Tuesday', 'Dizzy again, ate less'],
];
function Pile({ done }: { done: number }) {
  return (
    <div className="pile" aria-hidden="true">
      {PILE.map(([who, msg], i) => (
        <div key={who} className={'note' + (i < done ? ' settled' : '')} style={{ '--i': i } as React.CSSProperties}>
          <div className="face front"><b>{who}</b><span>{msg}</span></div>
          <div className="face back"><b>{who}</b><span>Connected</span></div>
        </div>
      ))}
    </div>
  );
}

export function Quiz({ onDone }: { onDone: (a: Answers) => void }) {
  const [answers, setAnswers] = useState<Answers>(load);
  const [step, setStep] = useState(() => { const a = load(), n = questions(a).findIndex((q) => a[q.id] === undefined); return n < 0 ? questions(a).length : n; });
  const title = useRef<HTMLHeadingElement>(null), first = useRef(true);
  const qs = questions(answers), done = step >= qs.length, q = qs[Math.min(step, qs.length - 1)];

  useEffect(() => { try { sessionStorage.setItem(SAVE, JSON.stringify(answers)); } catch { /* fine without it */ } if (done) onDone(answers); }, [answers, done]);
  useEffect(() => { if (first.current) { first.current = false; return; } title.current?.focus({ preventScroll: true }); window.scrollTo(0, 0); }, [step]);

  function pick(value: string) {
    const next: Answers = { ...answers, [q.id]: value };
    if (answers[q.id] !== value && q.id === 'who') { delete next.kind; delete next.job; delete next.words; }
    if (answers[q.id] !== value && q.id === 'kind') { delete next.job; delete next.words; }
    if (answers[q.id] !== value && q.id === 'job') delete next.words;
    setAnswers(next); setStep(step + 1);
  }
  useEffect(() => {
    const f = (e: KeyboardEvent) => {
      if (done || q.text || e.metaKey || e.ctrlKey || e.altKey) return;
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
        {step === 0 ? <p className="lede">You already have the tools. Adding them to the old way of working is not enough. Pick one part of your day, and see what it looks like rebuilt around AI.</p> : null}
        <h1 ref={title} tabIndex={-1}>{q.title}</h1>
        {q.hint ? <p className="hint">{q.hint}</p> : null}
        {q.text ? (
          <form className="say" onSubmit={(e) => { e.preventDefault(); pick((answers[q.id] ?? '').trim()); }}>
            <TextArea label={q.title} isLabelHidden value={answers[q.id] ?? ''} onChange={(v: string) => setAnswers({ ...answers, [q.id]: v.slice(0, 300) })} placeholder={q.text.placeholder} rows={3} />
            <div className="acts"><Button label="Use this one" type="submit" variant="primary" size="lg" isDisabled={!(answers[q.id] ?? '').trim()} /><Button label="Skip" variant="ghost" size="lg" onClick={() => pick('')} /></div>
          </form>
        ) : (
          <div className="choices" role="group" aria-label={q.title}>
            {q.options.map((o, i) => (
              <button key={o.value} id={`${q.id}-${o.value}`} type="button" className="choice" aria-pressed={answers[q.id] === o.value} onClick={() => pick(o.value)}>
                <kbd aria-hidden="true">{i + 1}</kbd><span><b>{o.label}</b>{o.detail ? <small>{o.detail}</small> : null}</span>
              </button>
            ))}
          </div>
        )}
        <div className="under">{step > 0 ? <Button label="Back" variant="ghost" onClick={() => setStep(step - 1)} /> : null}<p>{q.text ? 'It stays on this device unless you book a time.' : 'Press a number key to answer.'}</p></div>
      </div>
      <Pile done={Math.floor((step / qs.length) * PILE.length)} />
    </section>
  );
}

function Result({ answers, title, onBack, onRestart }: { answers: Answers; title: React.RefObject<HTMLHeadingElement | null>; onBack: () => void; onRestart: () => void }) {
  const r = score(answers), s = STAGES[r.stage as keyof typeof STAGES];
  const [copied, setCopied] = useState('');
  const copy = () => { navigator.clipboard?.writeText(r.prompt).then(() => setCopied('Copied'), () => setCopied('Select the text and copy it')); if (!navigator.clipboard) setCopied('Select the text and copy it'); };
  return (
    <div className={'outcome ' + r.stage}>
      <section className="verdict">
        <div><p className="stage">{s.name}</p><h1 ref={title} tabIndex={-1}>{s.line}</h1><p className="why">{r.why}</p></div>
        <ul className="parts" aria-label="What makes work AI native">
          {r.parts.map((p) => <li key={p.id} className={p.name === r.weakest && r.stage !== 'native' ? 'weak' : ''}><b>{p.name}</b><span>{p.ask}</span><span className="pips" role="img" aria-label={`${p.value} of 2`}><i className={p.value > 0 ? 'on' : ''} /><i className={p.value > 1 ? 'on' : ''} /></span></li>)}
        </ul>
      </section>
      <section className="ways">
        <h2>{r.label}, three ways</h2>
        <div className="ways-row">
          <article><h3>Today</h3>{r.today ? <p className="real">{r.today}</p> : null}<p>It lands on you. You carry it, you remember it, you do it again next week.</p></article>
          <article><h3>AI bolted on</h3><p>{r.bolt}</p></article>
          <article className="new"><h3>AI native</h3><p>{r.native}</p></article>
        </div>
      </section>
      <section className="how">
        <div>
          <h2>How to get there</h2>
          <ol>{r.steps.map((x) => <li key={x.id} className={x.done ? 'done' : ''}><b>{x.title}{x.done ? <em>You already do this</em> : null}</b><p>{x.text}</p></li>)}</ol>
          <h2>What stays yours</h2>
          <ul className="keep">{r.keep.map((k: string) => <li key={k}>{k}</li>)}</ul>
        </div>
        <div className="paste">
          <h2>Start with this</h2>
          <p>Paste it into {r.tool}. Put your own material in the middle.</p>
          <pre tabIndex={0}>{r.prompt}</pre>
          <div className="acts"><Button label={copied || 'Copy'} variant="primary" size="lg" onClick={copy} /><Button label="Save the whole plan" size="lg" onClick={() => save('ai-native-plan.txt', asText(answers))} /></div>
          <div className="swap"><p className="note-in">{r.sample.in}</p><p className="note-out">{r.sample.out}</p><p className="fine">A made-up example of what to expect.</p></div>
        </div>
      </section>
      <section className="close">
        <h2>That is yours to keep. You can do all of it without us.</h2>
        <p>We do not sell software. We share what we know, one part of your work at a time.</p>
        <div className="acts"><Button label="Talk it through" variant="primary" size="lg" href="#book" /><Button label="Rebuild something else" variant="ghost" size="lg" onClick={onRestart} /><Button label="Change an answer" variant="ghost" size="lg" onClick={onBack} /></div>
      </section>
    </div>
  );
}
