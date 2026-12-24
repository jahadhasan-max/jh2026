import { StrictMode, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import '@fontsource-variable/inter/wght.css';
import '@astryxdesign/core/reset.css';
import '@astryxdesign/core/astryx.css';
import './app.css';
import { Theme } from '@astryxdesign/core/theme';
import { brand } from './theme';
import { openStore, type Answers, type Store } from './store';
import { Quiz } from './pages/Quiz';
import { Book } from './pages/Book';
import { Dashboard } from './pages/Dashboard';

const PAGES = ['check', 'book', 'dashboard'] as const;
type Page = (typeof PAGES)[number];
const here = (): Page => { const h = location.hash.slice(1) as Page; return PAGES.includes(h) ? h : 'check'; };

function App() {
  const [page, setPage] = useState<Page>(here);
  const [store, setStore] = useState<Store | null>(null);
  const [answers, setAnswers] = useState<Answers | null>(null);
  const [owner, setOwner] = useState(false);
  useEffect(() => { const f = () => { setPage(here()); window.scrollTo(0, 0); }; addEventListener('hashchange', f); return () => removeEventListener('hashchange', f); }, []);
  useEffect(() => { let on = true; openStore().then((s) => { if (!on) return; setStore(s); s.isOwner().then((o) => on && setOwner(o), () => {}); }); return () => { on = false; }; }, []);
  return (
    <Theme theme={brand}>
      <header className="bar">
        <a className="brand" href="#check"><span className="badge" aria-hidden="true">ai</span><span className="brand-name">AI Is The Business</span></a>
        <nav aria-label="Main">
          <a href="#check" aria-current={page === 'check' ? 'page' : undefined}>AI native check</a>
          <a href="#book" aria-current={page === 'book' ? 'page' : undefined}>Book a time</a>
          {owner || page === 'dashboard' ? <a href="#dashboard" aria-current={page === 'dashboard' ? 'page' : undefined}>Dashboard</a> : null}
        </nav>
      </header>
      <main>
        {page === 'check' ? <Quiz onDone={setAnswers} /> : null}
        {page === 'book' ? <Book store={store} answers={answers} /> : null}
        {page === 'dashboard' ? <Dashboard store={store} owner={owner} onOwner={setOwner} /> : null}
      </main>
    </Theme>
  );
}
createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>);
