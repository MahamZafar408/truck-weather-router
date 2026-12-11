import { LEVELS, fmtShortTime } from '../lib/risk.js';

export function LevelPill({ level }) {
  const l = LEVELS[level];
  return <span className="pill" style={{ '--c': l.color }}>{l.label}</span>;
}

export default function CheckpointTable({ route, onFocus }) {
  return (
    <section aria-label={`${route.label} checkpoints`} className="checkpoints">
      <h3>{route.label} checkpoints</h3>
      <p className="muted">Weather is read for each checkpoint at the time the truck is expected to be there.</p>
      <div className="table-wrap">
        <table>
          <thead>
            <tr><th>Mile</th><th>ETA</th><th>Wind</th><th>Rain</th><th>Snow</th><th>Risk</th></tr>
          </thead>
          <tbody>
            {route.checkpoints.map((cp) => (
              <tr key={cp.index} tabIndex={0} onClick={() => onFocus(cp)} onKeyDown={(e) => e.key === 'Enter' && onFocus(cp)}
                  title={cp.risk.drivers.join('\n') || 'No weather concerns'}>
                <td>{Math.round(cp.mile)}</td>
                <td>{fmtShortTime(cp.eta)}</td>
                <td>{cp.weather.wind_mph.toFixed(0)}<small> mph</small></td>
                <td>{cp.weather.rain_in_hr.toFixed(2)}</td>
                <td>{cp.weather.snow_in_hr.toFixed(2)}</td>
                <td><LevelPill level={cp.risk.level} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="muted small">Rain and snow in inches per hour. Click a row to find it on the map.</p>
    </section>
  );
}
