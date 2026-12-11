import { useEffect, useMemo, useRef, useState } from 'react';
import L from 'leaflet';
import { CircleMarker, MapContainer, Marker, Polyline, Popup, TileLayer, Tooltip, useMap } from 'react-leaflet';
import { LEVELS, ROUTE_COLORS, fmtDateTime } from '../lib/risk.js';

const pinIcon = (letter) =>
  L.divIcon({ className: 'map-pin', html: `<span>${letter}</span>`, iconSize: [30, 30], iconAnchor: [15, 15] });

function FitRoutes({ routes }) {
  const map = useMap();
  useEffect(() => {
    if (!routes?.length) return;
    const bounds = L.latLngBounds(routes.flatMap((r) => r.geometry));
    map.fitBounds(bounds, { padding: [48, 48] });
  }, [routes, map]);
  return null;
}

function FlyTo({ focus }) {
  const map = useMap();
  useEffect(() => {
    if (focus) map.flyTo([focus.lat, focus.lon], Math.max(map.getZoom(), 9), { duration: 0.8 });
  }, [focus, map]);
  return null;
}

/**
 * Weather heatmap: one soft circle per sampled point, filled with that point's exact
 * risk color and blurred together by CSS. Unlike an additive heat library, overlapping
 * points never make an area look worse than its real risk level.
 */
function HeatLayer({ heat, hour, visible, spacingMiles }) {
  const map = useMap();
  const circlesRef = useRef([]);
  const groupRef = useRef(null);

  useEffect(() => {
    if (!map.getPane('heat')) {
      const pane = map.createPane('heat');
      pane.style.zIndex = 350; // above tiles, below routes and markers
      pane.style.filter = 'blur(14px)';
      pane.style.opacity = '0.8';
      pane.style.pointerEvents = 'none';
    }
    const radius = Math.max(12000, spacingMiles * 1609 * 0.75);
    const group = L.layerGroup();
    circlesRef.current = heat.points.map((p) =>
      L.circle([p.lat, p.lon], { pane: 'heat', radius, stroke: false, fillOpacity: 0.65, interactive: false }).addTo(group)
    );
    groupRef.current = group;
    return () => { map.removeLayer(group); circlesRef.current = []; };
  }, [heat, spacingMiles, map]);

  // Recoloring ~100 circles per slider tick is cheap, so scrubbing stays smooth.
  useEffect(() => {
    const group = groupRef.current;
    if (!group) return;
    if (!visible) { map.removeLayer(group); return; }
    circlesRef.current.forEach((c, i) => c.setStyle({ fillColor: LEVELS[heat.points[i].levels[hour]].color }));
    if (!map.hasLayer(group)) group.addTo(map);
  }, [heat, hour, visible, map, spacingMiles]);

  return null;
}

function segmentsFor(route) {
  const out = [];
  const cps = route.checkpoints;
  for (let i = 0; i < cps.length - 1; i += 1) {
    const level = Math.max(cps[i].risk.level, cps[i + 1].risk.level);
    const coords = route.geometry.slice(cps[i].geom_idx, cps[i + 1].geom_idx + 2);
    if (coords.length > 1) out.push({ key: `${route.id}-${i}`, level, coords });
  }
  return out;
}

export default function MapView({ result, selectedId, onSelect, focus, hour, heatVisible }) {
  const routes = result?.routes;
  const selected = routes?.find((r) => r.id === selectedId);
  const segments = useMemo(() => (selected ? segmentsFor(selected) : []), [selected]);

  return (
    <MapContainer center={[39.5, -98.35]} zoom={5} className="map" zoomControl={false} preferCanvas>
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        maxZoom={19}
      />
      {routes && <FitRoutes routes={routes} />}
      <FlyTo focus={focus} />
      {result && <HeatLayer heat={result.heat} hour={hour} visible={heatVisible} spacingMiles={result.interval_miles} />}

      {routes?.map((r, i) => r.id !== selectedId && (
        <Polyline
          key={r.id}
          positions={r.geometry}
          pathOptions={{ color: ROUTE_COLORS[i % 3], weight: 5, opacity: 0.65, dashArray: '2 9', lineCap: 'round' }}
          eventHandlers={{ click: () => onSelect(r.id) }}
        >
          <Tooltip sticky>{r.label} · {r.summary}</Tooltip>
        </Polyline>
      ))}

      {selected && (
        <>
          <Polyline positions={selected.geometry} pathOptions={{ color: '#fff', weight: 11, opacity: 0.95 }} />
          {segments.map((s) => (
            <Polyline key={s.key} positions={s.coords} pathOptions={{ color: LEVELS[s.level].color, weight: 6, lineCap: 'butt' }} />
          ))}
        </>
      )}

      {routes?.map((r) => r.checkpoints.map((cp) => {
        const isSel = r.id === selectedId;
        const lvl = LEVELS[cp.risk.level];
        return (
          <CircleMarker
            key={`${r.id}-${cp.index}`}
            center={[cp.lat, cp.lon]}
            radius={isSel ? 7 : 4}
            pathOptions={{ color: '#fff', weight: isSel ? 2 : 1, fillColor: lvl.color, fillOpacity: 1 }}
            eventHandlers={{ click: () => !isSel && onSelect(r.id) }}
          >
            {isSel && (
              <Popup>
                <div className="popup">
                  <strong>{r.label}, mile {Math.round(cp.mile)}</strong>
                  <div className="popup-level" style={{ '--c': lvl.color }}>{lvl.label}</div>
                  <div>ETA {fmtDateTime(cp.eta)}</div>
                  <div>Wind {cp.weather.wind_mph.toFixed(0)} mph</div>
                  <div>Rain {cp.weather.rain_in_hr.toFixed(2)} in/hr</div>
                  <div>Snow {cp.weather.snow_in_hr.toFixed(2)} in/hr</div>
                  {cp.risk.drivers.map((d) => <div key={d} className="popup-driver">{d}</div>)}
                </div>
              </Popup>
            )}
          </CircleMarker>
        );
      }))}

      {result && (
        <>
          <Marker position={[result.origin.lat, result.origin.lon]} icon={pinIcon('A')} />
          <Marker position={[result.destination.lat, result.destination.lon]} icon={pinIcon('B')} />
        </>
      )}
    </MapContainer>
  );
}
