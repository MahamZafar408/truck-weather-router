import { useEffect, useId, useRef, useState } from 'react';
import { geocode } from '../api.js';

export default function PlaceInput({ label, value, onChange, marker }) {
  const [text, setText] = useState(value?.label || '');
  const [options, setOptions] = useState([]);
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [active, setActive] = useState(-1);
  const id = useId();
  const abortRef = useRef(null);

  // Keep the text in sync when the parent sets a place (e.g. demo trip, swap).
  useEffect(() => setText(value?.label || ''), [value]);

  useEffect(() => {
    if (!open || text.trim().length < 3 || text === value?.label) return undefined;
    const timer = setTimeout(async () => {
      abortRef.current?.abort();
      const ctrl = new AbortController();
      abortRef.current = ctrl;
      setBusy(true);
      try {
        setOptions(await geocode(text, ctrl.signal));
        setActive(-1);
      } catch (e) {
        if (e.name !== 'AbortError') setOptions([]);
      } finally {
        setBusy(false);
      }
    }, 400);
    return () => clearTimeout(timer);
  }, [text, open, value]);

  const pick = (opt) => {
    onChange(opt);
    setText(opt.label);
    setOpen(false);
  };

  const onKeyDown = (e) => {
    if (!options.length) return;
    if (e.key === 'ArrowDown') { e.preventDefault(); setActive((a) => (a + 1) % options.length); }
    if (e.key === 'ArrowUp') { e.preventDefault(); setActive((a) => (a <= 0 ? options.length - 1 : a - 1)); }
    if (e.key === 'Enter' && active >= 0) { e.preventDefault(); pick(options[active]); }
    if (e.key === 'Escape') setOpen(false);
  };

  return (
    <div className="field place">
      <label htmlFor={id}>{label}</label>
      <div className="place-box">
        <span className="pin-dot" aria-hidden="true">{marker}</span>
        <input
          id={id}
          value={text}
          placeholder="City, address or place"
          autoComplete="off"
          role="combobox"
          aria-expanded={open && options.length > 0}
          onChange={(e) => {
            setText(e.target.value);
            setOpen(true);
            if (value) onChange(null); // typing invalidates the previously chosen place
          }}
          onFocus={() => setOpen(true)}
          onBlur={() => setTimeout(() => setOpen(false), 150)}
          onKeyDown={onKeyDown}
        />
        {busy && <span className="spinner small" aria-label="Searching" />}
      </div>
      {open && options.length > 0 && (
        <ul className="suggestions" role="listbox">
          {options.map((o, i) => (
            <li
              key={`${o.lat},${o.lon}`}
              role="option"
              aria-selected={i === active}
              className={i === active ? 'active' : ''}
              onMouseDown={() => pick(o)}
            >
              {o.label}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
