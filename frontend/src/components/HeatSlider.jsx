import { useEffect, useMemo } from 'react';
import { LEVELS } from '../lib/risk.js';

export default function HeatSlider({ heat, departure, hour, setHour, visible, setVisible, playing, setPlaying }) {
  useEffect(() => {
    if (!playing) return undefined;
    const t = setInterval(() => setHour((h) => (h >= heat.hours ? 0 : h + 1)), 450);
    return () => clearInterval(t);
  }, [playing, heat.hours, setHour]);

  const summary = useMemo(() => {
    let worst = 0;
    let wind = 0;
    for (const p of heat.points) {
      worst = Math.max(worst, p.levels[hour]);
      wind = Math.max(wind, p.wind[hour]);
    }
    return { worst, wind };
  }, [heat, hour]);

  const time = new Date(new Date(departure).getTime() + hour * 3600 * 1000);
  const pct = (hour / heat.hours) * 100;

  return (
    <div className="heat-panel" role="group" aria-label="Weather heatmap forecast">
      <div className="heat-top">
        <button className="play" onClick={() => setPlaying(!playing)} aria-label={playing ? 'Pause' : 'Play forecast'} disabled={!visible}>
          {playing ? '❚❚' : '▶'}
        </button>
        <div className="heat-time">
          <strong>{hour === 0 ? 'At departure' : `+${hour} h`}</strong>
          <span>{time.toLocaleString([], { weekday: 'short', hour: 'numeric', minute: '2-digit' })}</span>
        </div>
        <div className="heat-worst" style={{ '--c': LEVELS[summary.worst].color }}>
          <i /> Worst on corridor: <b>{LEVELS[summary.worst].label}</b>, winds up to <b>{Math.round(summary.wind)} mph</b>
        </div>
        <label className="toggle">
          <input type="checkbox" checked={visible} onChange={(e) => { setVisible(e.target.checked); if (!e.target.checked) setPlaying(false); }} />
          <span>Heatmap</span>
        </label>
      </div>
      <input
        className="range"
        type="range"
        min="0"
        max={heat.hours}
        step="1"
        value={hour}
        disabled={!visible}
        onChange={(e) => { setPlaying(false); setHour(Number(e.target.value)); }}
        style={{ '--pct': `${pct}%` }}
        aria-label="Hours after departure"
        aria-valuetext={`${hour} hours after departure`}
      />
      <div className="ticks"><span>0 h</span><span>12 h</span><span>24 h</span><span>36 h</span><span>48 h</span></div>
    </div>
  );
}
