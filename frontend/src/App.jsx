import { useCallback, useState } from 'react';
import { planRoute } from './api.js';
import SearchForm from './components/SearchForm.jsx';
import RouteCards from './components/RouteCards.jsx';
import CheckpointTable from './components/CheckpointTable.jsx';
import MapView from './components/MapView.jsx';
import HeatSlider from './components/HeatSlider.jsx';
import { LEVELS } from './lib/risk.js';

export default function App() {
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [selectedId, setSelectedId] = useState(null);
  const [focus, setFocus] = useState(null);
  const [hour, setHour] = useState(0);
  const [heatVisible, setHeatVisible] = useState(true);
  const [playing, setPlaying] = useState(false);

  const onSubmit = useCallback(async (payload) => {
    setLoading(true);
    setError('');
    setPlaying(false);
    try {
      const data = await planRoute(payload);
      setResult(data);
      setSelectedId(data.recommendation.route_id);
      setHour(0);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, []);

  const selected = result?.routes.find((r) => r.id === selectedId);

  return (
    <div className="app">
      <aside className="panel">
        <header className="brand">
          <span className="logo" aria-hidden="true">
            {LEVELS.map((l) => <i key={l.key} style={{ background: l.color }} />)}
          </span>
          <div>
            <h1>Weather-aware truck routing</h1>
            <p>Compare three routes by the weather your truck will actually meet, at the time it gets there.</p>
          </div>
        </header>

        <SearchForm onSubmit={onSubmit} loading={loading} />

        {error && <div className="error" role="alert"><strong>Could not plan the trip.</strong> {error}</div>}

        {!result && !loading && !error && (
          <div className="empty">
            <p>Enter a trip to see three route options, their weather risk and the best pick.</p>
            <ul className="legend-list">
              {LEVELS.map((l) => <li key={l.key}><i style={{ background: l.color }} />{l.label}</li>)}
            </ul>
          </div>
        )}

        {result && (
          <>
            <RouteCards result={result} selectedId={selectedId} onSelect={setSelectedId} />
            {selected && <CheckpointTable route={selected} onFocus={(cp) => setFocus({ lat: cp.lat, lon: cp.lon, t: Date.now() })} />}
          </>
        )}

        <footer className="foot">
          Routes by OpenRouteService / OSRM, forecasts by Open-Meteo, map data by OpenStreetMap. Times are shown in your local time zone.
        </footer>
      </aside>

      <main className="map-area">
        <MapView
          result={result}
          selectedId={selectedId}
          onSelect={setSelectedId}
          focus={focus}
          hour={hour}
          heatVisible={heatVisible}
        />
        {result && (
          <HeatSlider
            heat={result.heat}
            departure={result.departure}
            hour={hour}
            setHour={setHour}
            visible={heatVisible}
            setVisible={setHeatVisible}
            playing={playing}
            setPlaying={setPlaying}
          />
        )}
        {loading && <div className="map-loading"><span className="spinner" /> Routing and pulling forecasts…</div>}
      </main>
    </div>
  );
}
