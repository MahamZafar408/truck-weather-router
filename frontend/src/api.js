const BASE = import.meta.env.VITE_API_URL || '';

async function request(path, options) {
  let res;
  try {
    res = await fetch(`${BASE}${path}`, options);
  } catch {
    throw new Error('Cannot reach the server. Check that the backend is running.');
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
  return data;
}

export const geocode = (q, signal) =>
  request(`/api/geocode/?q=${encodeURIComponent(q)}`, { signal }).then((d) => d.results);

export const planRoute = (payload) =>
  request('/api/plan/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
