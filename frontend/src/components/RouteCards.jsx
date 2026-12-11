import { LEVELS, ROUTE_COLORS, fmtDateTime, fmtDuration, fmtMiles } from '../lib/risk.js';

export function RiskBar({ miles }) {
  const total = Object.values(miles).reduce((a, b) => a + b, 0) || 1;
  return (
    <div className="riskbar" role="img" aria-label={LEVELS.map((l) => `${l.label} ${Math.round(miles[l.key])} miles`).join(', ')}>
      {LEVELS.map((l) => miles[l.key] > 0 && (
        <span key={l.key} style={{ flexGrow: miles[l.key] / total, background: l.color }} title={`${l.label}: ${Math.round(miles[l.key])} mi`} />
      ))}
    </div>
  );
}

export default function RouteCards({ result, selectedId, onSelect }) {
  const { routes, recommendation } = result;
  return (
    <section aria-label="Route options">
      <div className={`verdict ${recommendation.warnings.length ? 'warn' : ''}`}>
        <strong>
          {recommendation.warnings.length ? 'No safe option at this time' : `${routes.find((r) => r.recommended)?.label} is recommended`}
        </strong>
        <p>{recommendation.reason}</p>
        {recommendation.warnings.map((w) => <p key={w} className="warn-text">{w}</p>)}
        {result.notes.map((n) => <p key={n} className="muted">{n}</p>)}
      </div>

      <ul className="route-list">
        {routes.map((r, i) => {
          const m = r.metrics;
          return (
            <li key={r.id}>
              <button
                className={`route-card ${selectedId === r.id ? 'selected' : ''}`}
                onClick={() => onSelect(r.id)}
                aria-pressed={selectedId === r.id}
              >
                <div className="route-head">
                  <span className="swatch" style={{ background: ROUTE_COLORS[i % 3] }} />
                  <strong>{r.label}</strong>
                  <span className="summary">{r.summary}</span>
                  {r.recommended && <span className="badge">Recommended</span>}
                  {m.blocked && <span className="badge bad">No Travel</span>}
                </div>
                <div className="route-stats">
                  <span><b>{fmtDuration(m.duration_hours)}</b> drive</span>
                  <span><b>{fmtMiles(m.distance_miles)}</b></span>
                  <span>arrive <b>{fmtDateTime(r.arrival)}</b></span>
                </div>
                <RiskBar miles={m.miles_by_level} />
                <div className="route-risk">
                  <span><i style={{ background: LEVELS[3].color }} />{Math.round(m.severe_miles)} mi severe</span>
                  <span><i style={{ background: LEVELS[2].color }} />{Math.round(m.high_miles)} mi high</span>
                  <span>avg risk <b>{m.avg_risk.toFixed(2)}</b>/4</span>
                </div>
              </button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
