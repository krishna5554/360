import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "../api";

/** Fetch JSON from the API; `reload()` refetches. Pass null to skip. */
export function useApi(path, deps = []) {
  const [state, setState] = useState({
    data: null,
    error: null,
    loading: !!path,
  });
  const seq = useRef(0);
  const load = useCallback(() => {
    if (!path) return;
    const n = ++seq.current;
    setState((s) => ({ ...s, loading: true, error: null }));
    api(path)
      .then(
        (data) =>
          n === seq.current && setState({ data, error: null, loading: false }),
      )
      .catch(
        (e) =>
          n === seq.current &&
          setState({ data: null, error: e.message, loading: false }),
      );
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path, ...deps]);
  useEffect(load, [load]);
  return {
    ...state,
    reload: load,
    setData: (data) => setState((s) => ({ ...s, data })),
  };
}

export function PageHead({ title, subtitle, children }) {
  return (
    <div className="page-head">
      <div className="grow">
        <h1>{title}</h1>
        {subtitle && <p>{subtitle}</p>}
      </div>
      {children}
    </div>
  );
}

export function Card({
  title,
  actions,
  children,
  pad = false,
  className = "",
  style,
}) {
  return (
    <div className={`card ${className}`} style={style}>
      {(title || actions) && (
        <div className="card-head">
          <h2 className="grow">{title}</h2>
          {actions}
        </div>
      )}
      {pad ? <div className="card-pad">{children}</div> : children}
    </div>
  );
}

export function Kpi({ label, value, sub, warn }) {
  return (
    <div className="card kpi">
      <div className="label">{label}</div>
      <div className={`value ${warn ? "warn" : ""}`}>{value}</div>
      {sub && <div className="sub">{sub}</div>}
    </div>
  );
}

const STATUS_TONE = {
  Active: "green",
  Inactive: "grey",
  Approved: "green",
  Draft: "grey",
  "SOW Lead Reviewed": "violet",
  "PMO Lead Reviewed": "blue",
  Pending: "amber",
  "Not Submitted": "amber",
  Reopened: "amber",
  Signed: "green",
  "PO requested": "amber",
  "Ready to invoice": "blue",
  Mock: "amber",
  Live: "green",
};

export function Pill({ children, tone }) {
  return (
    <span className={`pill ${tone || STATUS_TONE[children] || "grey"}`}>
      {children}
    </span>
  );
}

export function Tabs({ tabs, active, onChange }) {
  return (
    <div className="tabs" role="tablist">
      {tabs.map((t) => (
        <button
          key={t.key}
          role="tab"
          className={`tab ${active === t.key ? "active" : ""}`}
          onClick={() => onChange(t.key)}
        >
          {t.label}
        </button>
      ))}
    </div>
  );
}

export function Modal({ title, onClose, children, footer, tone, width }) {
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  return (
    <div
      className="overlay"
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}
    >
      <div
        className={`modal ${tone || ""}`}
        style={width ? { width } : undefined}
        role="dialog"
        aria-label={title}
      >
        <div className="modal-head">
          <h2 className="grow">{title}</h2>
          <button className="btn link" onClick={onClose}>
            Close
          </button>
        </div>
        <div className="modal-body">{children}</div>
        {footer && <div className="modal-foot">{footer}</div>}
      </div>
    </div>
  );
}

export function Loading() {
  return (
    <div className="skeleton">
      <div className="spinner" />
    </div>
  );
}

export function ErrorNote({ error }) {
  return error ? <div className="error-text">{error}</div> : null;
}

export function Empty({ children, colSpan }) {
  return (
    <tr>
      <td colSpan={colSpan} className="empty">
        {children}
      </td>
    </tr>
  );
}

export function Toast({ children, onDone, ms = 3500 }) {
  useEffect(() => {
    const t = setTimeout(onDone, ms);
    return () => clearTimeout(t);
  }, [onDone, ms]);
  return <div className="toast">{children}</div>;
}

export function ReleaseTag({ r }) {
  return <span className="release-tag">Release {r}</span>;
}

/** Form helper: a field bound to an object in state. */
export function Field({
  label,
  value,
  onChange,
  type = "text",
  options,
  ...rest
}) {
  return (
    <label className="field">
      {label}
      {options ? (
        <select
          className="input"
          value={value ?? ""}
          onChange={(e) => onChange(e.target.value)}
          {...rest}
        >
          {options.map((o) =>
            typeof o === "string" ? (
              <option key={o} value={o}>
                {o}
              </option>
            ) : (
              <option key={o.value} value={o.value}>
                {o.label}
              </option>
            ),
          )}
        </select>
      ) : (
        <input
          className="input"
          type={type}
          value={value ?? ""}
          onChange={(e) => onChange(e.target.value)}
          {...rest}
        />
      )}
    </label>
  );
}
