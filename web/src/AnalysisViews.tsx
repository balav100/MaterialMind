import {useState, type FormEvent} from 'react';
import {ArrowUpRight, FlaskConical, Search} from 'lucide-react';
import {fields, get, type Benchmark, type Prediction, type Reference} from './api';

const descriptorLabels: Record<string, string> = {
  ...fields, water_binder: 'Water-to-binder ratio', binder_total: 'Total binder',
  aggregate_binder: 'Aggregate-to-binder ratio', supplementary_share: 'Supplementary binder share', log_age: 'Log curing age',
};

export function BenchmarkView({data}: {data: Benchmark}) {
  return <section className="sheet benchmark">
    <h2>Held-out formulation benchmark</h2>
    <p>Compositions belong to only one split. The model uses the training split, and interval widths are estimated on a separate calibration split.</p>
    <dl className="benchmark-grid">
      <div><dt>Model MAE</dt><dd>{data.holdout_mae_mpa.toFixed(2)} <small>MPa</small></dd></div>
      <div><dt>Median baseline MAE</dt><dd>{data.baseline_mae_mpa.toFixed(2)} <small>MPa</small></dd></div>
      <div><dt>Formulation coverage</dt><dd>{(data.formulation_coverage * 100).toFixed(1)}<small>%</small></dd></div>
    </dl>
    <p>{data.holdout_rows} measured test rows across {data.holdout_formulations} independent ingredient groups. Test RMSE {data.holdout_rmse_mpa.toFixed(2)} MPa.</p>
  </section>;
}

export function StrengthView({result}: {result: Prediction}) {
  const points = result.age_curve;
  const scale = Math.max(...points.map(point => point.estimate), 1);
  return <section className="sheet analysis-result">
    <div className="sheet-title"><FlaskConical size={18}/><h2>Strength estimate</h2></div>
    <div className="strength"><strong>{result.estimate_mpa.toFixed(1)}</strong> MPa</div>
    <div className="interval">{result.interval_mpa[0].toFixed(1)}–{result.interval_mpa[1].toFixed(1)} MPa <span>90% formulation-level interval target</span></div>
    {result.outside_training_ranges.length > 0 && <p className="warning">Outside training ranges: {result.outside_training_ranges.map(key => fields[key]).join(', ')}. The interval may understate uncertainty.</p>}
    <div className="results-detail"><span>Water-to-binder</span><strong>{result.water_binder.toFixed(3)}</strong><span>Distance to nearest training mix</span><strong>{result.nearest_formulation_distance.toFixed(3)}</strong></div>
    <h3>Estimated strength at selected ages</h3>
    <div className="curve" aria-label="Estimated strength by curing age">
      {points.map(point => <div key={point.age} className="curve-item">
        <span>{point.estimate.toFixed(0)}</span>
        <div style={{height: `${point.estimate / scale * 92}px`}} title={`${point.age} days: ${point.estimate} MPa`}/>
        <small>{point.age}d</small>
      </div>)}
    </div>
    <details><summary>Measured readings for this exact mix</summary>
      {result.nearest_observations.length ? <ul>{result.nearest_observations.map((point, index) =>
        <li key={index}>{point.age} days · {point.strength.toFixed(2)} MPa</li>)}</ul> : <p>No exact formulation match in the training split.</p>}
    </details>
    <details><summary>Feature contributions</summary>
      <p>Average tree paths start at {result.attribution.root_mpa.toFixed(2)} MPa. Each split adds its change in predicted strength to the descriptor it splits on.</p>
      <table><thead><tr><th>Descriptor</th><th>Contribution (MPa)</th></tr></thead><tbody>{result.attribution.contributions.map(row =>
        <tr key={row.feature}><th scope="row">{descriptorLabels[row.feature]}</th><td>{row.contribution_mpa.toFixed(2)}</td></tr>
      )}</tbody></table>
    </details>
    <details><summary>One-input perturbations</summary>
      <p>Replace one input with its value from the nearest training mix and hold the others fixed. These changes describe model sensitivity.</p>
      <table><thead><tr><th>Input</th><th>Reference</th><th>Δ MPa</th></tr></thead><tbody>{result.perturbations.map(row => <tr key={row.feature}>
        <th scope="row">{fields[row.feature]}</th><td>{row.reference}</td><td>{row.change > 0 ? '+' : ''}{row.change.toFixed(2)}</td>
      </tr>)}</tbody></table>
    </details>
  </section>;
}

export function Literature() {
  const [query, setQuery] = useState('water binder ratio');
  const [results, setResults] = useState<Reference[]>();
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  async function search(event: FormEvent) {
    event.preventDefault();
    setError('');
    setBusy(true);
    try { setResults((await get<{results: Reference[]}>('references?q=' + encodeURIComponent(query))).results); }
    catch (failure) { setError((failure as Error).message); }
    finally { setBusy(false); }
  }
  return <section className="sheet literature"><h2>Materials literature</h2>
    <p>Search a curated index of concrete mixture, strength and curing references.</p>
    <form onSubmit={search}><label htmlFor="query">Search papers and guidance</label><div className="search-row">
      <input id="query" value={query} onChange={event => setQuery(event.target.value)} minLength={2} maxLength={100} required/>
      <button className="primary" disabled={busy}><Search size={16}/>{busy ? 'Searching…' : 'Search'}</button>
    </div></form>
    {error && <p role="alert" className="warning">{error}</p>}
    {results?.length === 0 && <p role="status">No indexed passages matched that query.</p>}
    {results?.map(item => <article key={item.url}>
      <div className="label">{item.source}</div><h3><a href={item.url}>{item.title} <ArrowUpRight size={15}/></a></h3><p>{item.note}</p>
    </article>)}
  </section>;
}
