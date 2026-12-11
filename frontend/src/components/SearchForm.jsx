import { useState } from 'react';
import PlaceInput from './PlaceInput.jsx';
import { DEMO_TRIPS } from '../lib/risk.js';

const toLocalInput = (d) => {
  const pad = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
};

const defaultDeparture = () => {
  const d = new Date(Date.now() + 2 * 3600 * 1000);
  d.setMinutes(0, 0, 0);
  return toLocalInput(d);
};

const LOAD_PRESETS = [
  { label: 'Empty', lbs: 15000 },
  { label: 'Light', lbs: 28000 },
  { label: 'Medium', lbs: 38000 },
  { label: 'Heavy', lbs: 45000 },
  { label: 'Max', lbs: 80000 },
];

export default function SearchForm({ onSubmit, loading }) {
  const [origin, setOrigin] = useState(null);
  const [destination, setDestination] = useState(null);
  const [departure, setDeparture] = useState(defaultDeparture);
  const [load, setLoad] = useState(42000);
  const [interval, setInterval] = useState(25);
  const [formError, setFormError] = useState('');

  const submit = (e) => {
    e.preventDefault();
    if (!origin || !destination) return setFormError('Pick both places from the suggestion list.');
    if (!departure) return setFormError('Choose a departure date and time.');
    if (!(load >= 0)) return setFormError('Enter the load weight in pounds.');
    setFormError('');
    onSubmit({
      origin,
      destination,
      departure: new Date(departure).toISOString(),
      load_lbs: Number(load),
      interval_miles: interval,
    });
  };

  const useDemo = (trip) => {
    setOrigin(trip.origin);
    setDestination(trip.destination);
    setFormError('');
  };

  const swap = () => {
    setOrigin(destination);
    setDestination(origin);
  };

  return (
    <form className="search" onSubmit={submit} noValidate>
      <div className="places">
        <PlaceInput label="Origin" marker="A" value={origin} onChange={setOrigin} />
        <button type="button" className="swap" onClick={swap} aria-label="Swap origin and destination" title="Swap">
          ⇅
        </button>
        <PlaceInput label="Destination" marker="B" value={destination} onChange={setDestination} />
      </div>

      <div className="row">
        <div className="field">
          <label htmlFor="dep">Departure</label>
          <input id="dep" type="datetime-local" value={departure} onChange={(e) => setDeparture(e.target.value)} />
        </div>
        <div className="field">
          <label htmlFor="load">Load weight (lb)</label>
          <input
            id="load"
            type="number"
            min="0"
            max="140000"
            step="500"
            inputMode="numeric"
            value={load}
            onChange={(e) => setLoad(e.target.value)}
          />
        </div>
      </div>

      <div className="chips" role="group" aria-label="Load presets">
        {LOAD_PRESETS.map((p) => (
          <button
            type="button"
            key={p.label}
            className={`chip ${Number(load) === p.lbs ? 'on' : ''}`}
            onClick={() => setLoad(p.lbs)}
          >
            {p.label} <small>{(p.lbs / 1000).toFixed(0)}k</small>
          </button>
        ))}
      </div>

      <div className="field">
        <span className="label" id="int-label">Weather checkpoint every</span>
        <div className="segmented" role="radiogroup" aria-labelledby="int-label">
          {[10, 25, 50].map((m) => (
            <button
              type="button"
              role="radio"
              aria-checked={interval === m}
              key={m}
              className={interval === m ? 'on' : ''}
              onClick={() => setInterval(m)}
            >
              {m} mi
            </button>
          ))}
        </div>
      </div>

      {formError && <p className="form-error" role="alert">{formError}</p>}

      <div className="actions">
        <button className="primary" type="submit" disabled={loading}>
          {loading ? (<><span className="spinner" /> Checking weather along 3 routes…</>) : 'Find safest route'}
        </button>
      </div>

      <div className="field">
        <span className="label">Or try a sample trip</span>
        <div className="chips">
          {DEMO_TRIPS.map((t) => (
            <button type="button" key={t.name} className="chip" onClick={() => useDemo(t)}>{t.name}</button>
          ))}
        </div>
      </div>
    </form>
  );
}