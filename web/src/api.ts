export const fields = {
  cement: 'Cement', slag: 'Blast furnace slag', fly_ash: 'Fly ash', water: 'Water',
  superplasticizer: 'Superplasticizer', coarse: 'Coarse aggregate', fine: 'Fine aggregate', age: 'Curing age',
};
export type Key = keyof typeof fields;
export type Mix = Record<Key, number>;
export type Sample = {mix: Mix; measured_mpa: number};
export type Prediction = {
  attribution: {root_mpa: number; contributions: {feature: string; contribution_mpa: number}[]};
  estimate_mpa: number; interval_mpa: [number, number]; water_binder: number; outside_training_ranges: Key[];
  nearest_formulation_distance: number; nearest_observations: {age: number; strength: number}[];
  age_curve: {age: number; estimate: number}[];
  perturbations: {feature: Key; reference: number; change: number}[];
};
export type Benchmark = {
  holdout_mae_mpa: number; holdout_rmse_mpa: number; baseline_mae_mpa: number; holdout_rows: number;
  row_coverage: number; formulation_coverage: number; holdout_formulations: number;
  calibration_formulations: number; training_rows: number;
};
export type Reference = {title: string; source: string; url: string; note: string};
export const mixKeys = Object.keys(fields) as Key[];

export async function get<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch('/api/' + path, {...options, signal: options.signal ?? AbortSignal.timeout(15_000)});
  const data = await response.json();
  if (!response.ok) {
    const message = typeof data.detail === 'string' ? data.detail : data.detail?.[0]?.msg;
    throw new Error(message ?? `Request failed (HTTP ${response.status}).`);
  }
  return data as T;
}

export function predict(mixes: Mix[], signal?: AbortSignal) {
  return get<{predictions: Prediction[]}>('predict', {
    method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({mixes}), signal,
  });
}

export function parseRow(csv: string): Mix {
  const lines = csv.replace(/^\uFEFF/, '').trim().split(/\r?\n/);
  if (lines.length !== 2) throw new Error('Provide a header and exactly one composition row.');
  const headers = lines[0].split(',').map(header => header.trim());
  const values = lines[1].split(',').map(value => value.trim());
  if (headers.length !== values.length || new Set(headers).size !== headers.length) throw new Error('Each unique CSV column needs one value.');
  return Object.fromEntries(mixKeys.map(key => {
    const raw = values[headers.indexOf(key)];
    if (!raw || !/^[-+]?\d+(\.\d+)?$/.test(raw)) throw new Error(`Supply a numeric ${key} value.`);
    return [key, Number(raw)];
  })) as Mix;
}
