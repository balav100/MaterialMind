import {useEffect, useRef, useState, type FormEvent} from 'react';
import {createRoot} from 'react-dom/client';
import {ArrowDownToLine, ArrowRight, ArrowUpRight, Beaker, Check, FileUp} from 'lucide-react';
import {BenchmarkView, Literature, StrengthView} from './AnalysisViews';
import {fields, get, mixKeys, parseRow, predict, type Benchmark, type Mix, type Prediction, type Sample} from './api';
import './style.css';

function Workspace({samples, evaluation}: {samples: Sample[]; evaluation: Benchmark}) {
  const [values, setValues] = useState<Record<string, string>>(() => Object.fromEntries(mixKeys.map(key => [key, String(samples[0].mix[key])])));
  const [comparison, setComparison] = useState<Mix>();
  const [chosen, setChosen] = useState(0);
  const [result, setResult] = useState<Prediction[]>();
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const upload = useRef<HTMLInputElement>(null);

  function load(mix: Mix) {
    setValues(Object.fromEntries(mixKeys.map(key => [key, String(mix[key])])));
    setError('');
  }

  async function run(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError('');
    setBusy(true);
    try {
      const mix = Object.fromEntries(mixKeys.map(key => [key, Number(values[key])])) as Mix;
      setResult((await predict(comparison ? [mix, comparison] : [mix])).predictions);
    } catch (failure) { setError((failure as Error).message); }
    finally { setBusy(false); }
  }

  function exportAnalysis() {
    const link = document.createElement('a');
    link.download = 'materialmind-estimates.json';
    link.href = URL.createObjectURL(new Blob([JSON.stringify(result, null, 2)], {type:'application/json'}));
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  }

  return <main className="layout" id="main">
    <header className="hero"><div className="label"><Beaker size={14}/> Concrete materials lab</div>
      <h1>Concrete mix studio<span>.</span></h1>
      <p>Compare mix ingredients, predict compressive strength and inspect how the estimates change with curing age.</p>
    </header>
    <div className="lab-grid">
      <section className="sheet composition">
        <div className="sheet-title"><Beaker size={18}/><h2>Mix composition</h2></div>
        <div className="presets">
          <label htmlFor="preset">Measured sample</label>
          <select id="preset" value={chosen} onChange={event => {
            const index = Number(event.target.value); setChosen(index); load(samples[index].mix);
          }}>{samples.map((sample, index) => <option key={index} value={index}>Sample {index + 1} · {sample.measured_mpa.toFixed(1)} MPa measured</option>)}</select>
        </div>
        <form onSubmit={run}>
          <div className="mix-inputs">{mixKeys.map(key => <label className="mix-field" key={key}>
            <span>{fields[key]}</span><div><input type="number" required min={key === 'age' ? 1 : 0}
              max={key === 'age' ? 365 : 2000} step={key === 'age' ? '1' : 'any'} value={values[key]}
              onChange={event => setValues(previous => ({...previous, [key]: event.target.value}))}/>
            <small>{key === 'age' ? 'days' : 'kg/m³'}</small></div>
          </label>)}</div>
          <div className="actions">
            <button className="primary" disabled={busy}>{busy ? 'Estimating…' : 'Estimate strength'} <ArrowRight size={16}/></button>
            <button type="button" className="outline" onClick={() => upload.current?.click()}><FileUp size={16}/> Import CSV</button>
            <input ref={upload} type="file" accept=".csv,text/csv" aria-label="Import a composition CSV" hidden
              onChange={async event => {
                const file = event.target.files?.[0];
                event.target.value = '';
                if (!file) return;
                try {
                  if (!file.name.toLowerCase().endsWith('.csv') || file.size > 4096) throw new Error('Choose a CSV under 4 KB.');
                  load(parseRow(await file.text()));
                } catch (failure) { setError((failure as Error).message); }
              }}/>
          </div>
        </form>
        {error && <p className="warning" role="alert">{error}</p>}
        <div className="compare"><button type="button" className="outline" onClick={() => setComparison(previous => previous ? undefined : samples[chosen].mix)}>
          {comparison && <Check size={15}/>} {comparison ? 'Clear pinned comparison' : 'Pin selected sample for comparison'}
        </button>{comparison && <p>Next estimate also evaluates the pinned sample.</p>}</div>
        <details><summary>CSV format</summary><p>Use one data row and these headers:</p><code>{mixKeys.join(', ')}</code></details>
      </section>
      <div className="result-stack">
        {result ? <><StrengthView result={result[0]}/>
          {result[1] && <section className="sheet comparison-result"><h2>Pinned sample comparison</h2>
            <p>Current estimate <strong>{result[0].estimate_mpa.toFixed(1)} MPa</strong> · Pinned estimate <strong>{result[1].estimate_mpa.toFixed(1)} MPa</strong></p>
            <p>Difference {(result[0].estimate_mpa - result[1].estimate_mpa).toFixed(2)} MPa</p></section>}
          <button className="outline export" onClick={exportAnalysis}><ArrowDownToLine size={16}/> Export estimates</button>
        </> : <section className="sheet empty"><Beaker size={34}/><h2>Awaiting an estimate</h2><p>Run a measured sample or enter your own mix to see the strength estimate, calibrated interval and age curve.</p></section>}
      </div>
    </div>
    <BenchmarkView data={evaluation}/>
  </main>;
}

function App() {
  const state = () => location.hash === '#sources' ? 'sources' : location.hash === '#about' ? 'about' : 'studio';
  const [tab, setTab] = useState(state);
  const [version, setVersion] = useState(0);
  const [data, setData] = useState<{samples: Sample[]; evaluation: Benchmark}>();
  const [error, setError] = useState('');
  useEffect(() => {
    const sync = () => { setTab(state()); window.scrollTo(0, 0); };
    window.addEventListener('hashchange', sync);
    return () => window.removeEventListener('hashchange', sync);
  }, []);
  useEffect(() => {
    const request = new AbortController();
    setError('');
    Promise.all([get<Sample[]>('sample', {signal: request.signal}), get<Benchmark>('benchmark', {signal: request.signal})])
      .then(([samples, evaluation]) => setData({samples, evaluation}))
      .catch(failure => { if (!request.signal.aborted) setError((failure as Error).message); });
    return () => request.abort();
  }, [version]);

  return <><a className="skip" href="#main">Skip to content</a>
    <nav className="nav"><div className="layout nav-inner">
      <a className="brand" href="#about"><img src="/logo.svg" alt="" width={36} height={36}/>MaterialMind</a>
      <div className="nav-links">{[['studio','Mix studio'], ['sources','Literature'], ['about','Overview']].map(([key, label]) =>
        <a key={key} href={`#${key}`} aria-current={tab === key ? 'page' : undefined}>{label}</a>)}</div>
      <a href="/docs" className="api">API <ArrowUpRight size={15}/></a>
    </div></nav>
    {tab === 'sources' ? <main className="layout single" id="main"><Literature/></main> : tab === 'about' ?
      <main className="layout overview" id="main"><header className="hero"><div className="label"><Beaker size={14}/> Concrete materials lab</div>
        <h1>Explore how mix design shapes strength<span>.</span></h1><p>MaterialMind uses measured concrete mixtures, formulation-grouped evaluation and a separate calibration split to explore blend performance before lab trials.</p>
        <a href="#studio" className="primary">Open mix studio <ArrowRight size={16}/></a>
      </header><div className="overview-graphic"><img src="/workspace.png" alt="MaterialMind mix composition workspace with a predicted concrete strength result"/></div></main> :
      data ? <Workspace samples={data.samples} evaluation={data.evaluation}/> :
        <main className="layout single" id="main">{error ? <div role="alert">{error} <button className="outline" onClick={() => setVersion(version + 1)}>Retry</button></div> :
          <p role="status">Loading measured samples and benchmark…</p>}</main>}
    <footer className="layout footer"><a href="/api/dataset.csv"><ArrowDownToLine size={15}/> UCI concrete dataset</a><span>Estimates are for experimental exploration.</span></footer>
  </>;
}

createRoot(document.getElementById('root')!).render(<App/>);
