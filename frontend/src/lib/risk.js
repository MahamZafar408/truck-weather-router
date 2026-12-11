export const LEVELS = [
  { key: 'low', label: 'Low', color: '#2e9e6a', heat: 0.12 },
  { key: 'moderate', label: 'Moderate', color: '#e0b000', heat: 0.32 },
  { key: 'high', label: 'High', color: '#f07a1a', heat: 0.52 },
  { key: 'severe', label: 'Severe', color: '#d62839', heat: 0.78 },
  { key: 'no_travel', label: 'No Travel', color: '#5b1a6b', heat: 1.0 },
];

export const ROUTE_COLORS = ['#2f6fed', '#8b5cf6', '#0e9fb3'];

export const HEAT_GRADIENT = {
  0.1: '#2e9e6a',
  0.3: '#e0b000',
  0.5: '#f07a1a',
  0.75: '#d62839',
  1.0: '#5b1a6b',
};

export const fmtDuration = (hours) => {
  const total = Math.round(hours * 60);
  const h = Math.floor(total / 60);
  const m = total % 60;
  return h ? `${h} h ${String(m).padStart(2, '0')} m` : `${m} m`;
};

export const fmtDateTime = (iso) =>
  new Date(iso).toLocaleString([], { weekday: 'short', hour: 'numeric', minute: '2-digit' });

export const fmtShortTime = (iso) =>
  new Date(iso).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });

export const fmtMiles = (m) => `${Math.round(m).toLocaleString()} mi`;

export const DEMO_TRIPS = [
  {
    name: 'Chicago to Atlanta',
    origin: { label: 'Chicago, Illinois, USA', lat: 41.8781, lon: -87.6298 },
    destination: { label: 'Atlanta, Georgia, USA', lat: 33.749, lon: -84.388 },
  },
  {
    name: 'Dallas to Kansas City',
    origin: { label: 'Dallas, Texas, USA', lat: 32.7767, lon: -96.797 },
    destination: { label: 'Kansas City, Missouri, USA', lat: 39.0997, lon: -94.5786 },
  },
  {
    name: 'Minneapolis to Chicago',
    origin: { label: 'Minneapolis, Minnesota, USA', lat: 44.9778, lon: -93.265 },
    destination: { label: 'Chicago, Illinois, USA', lat: 41.8781, lon: -87.6298 },
  },
  {
    name: 'Los Angeles to Las Vegas',
    origin: { label: 'Los Angeles, California, USA', lat: 34.0522, lon: -118.2437 },
    destination: { label: 'Las Vegas, Nevada, USA', lat: 36.1699, lon: -115.1398 },
  },
  {
    name: 'Denver to Salt Lake City (mountains)',
    origin: { label: 'Denver, Colorado, USA', lat: 39.7392, lon: -104.9903 },
    destination: { label: 'Salt Lake City, Utah, USA', lat: 40.7608, lon: -111.891 },
  },
];