import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";
import { LogoMark } from "../components/Logo";

const QUICK = [
  ["CFO (management)", "cfo@sandhata.com"],
  ["Account Head (sales)", "accounthead@sandhata.com"],
  ["SOW Lead (PMO)", "sowlead@sandhata.com"],
  ["PMO Lead", "pmolead@sandhata.com"],
  ["PMO Head", "pmohead@sandhata.com"],
  ["Finance", "finance@sandhata.com"],
  ["Admin", "admin@sandhata.com"],
];

const STEPS = [
  "Deal closed-won → PMO inbox, automatically",
  "SOW from template → review → client signature",
  "PO requested, chased and received",
  "Zoho People timesheets reconciled against forecast",
  "Milestone or month-end invoice → Revenue, cost, P&L",
];

export default function Login() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to="/" replace />;

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await login(email, password);
      navigate("/");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login">
      <section className="login-left">
        <div className="login-brand">
          <span className="brand-mark" style={{ width: 26, height: 26 }}>
            <LogoMark size={17} />
          </span>
          Sandhata
        </div>
        <div className="login-hero">
          <h1>Project 360</h1>
          <p>
            One system from the first conversation with a client to cash in the
            bank: CRM, PMO hand-off, SOWs, purchase orders, resource forecasts,
            timesheet reconciliation, invoicing and live P&amp;L.
          </p>
        </div>
        <ol className="login-steps">
          {STEPS.map((s, i) => (
            <li key={s}>
              <span className="n">{i + 1}</span>
              {s}
            </li>
          ))}
        </ol>
      </section>
      <section className="login-right">
        <form className="login-form" onSubmit={submit}>
          <h2>Sign in</h2>
          <label className="field">
            Email
            <input
              className="input"
              type="email"
              autoComplete="username"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </label>
          <label className="field">
            Password
            <input
              className="input"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </label>
          {error && <div className="error-text">{error}</div>}
          <button
            className="btn primary"
            style={{ justifyContent: "center", padding: "10px" }}
            disabled={busy}
          >
            {busy ? "Signing in…" : "Sign in"}
          </button>
          <div className="muted small">
            Demo users (password <code>Project360!</code>):
          </div>
          <div className="chips">
            {QUICK.map(([label, mail]) => (
              <button
                type="button"
                key={mail}
                className="chip"
                onClick={() => {
                  setEmail(mail);
                  setPassword("Project360!");
                }}
              >
                {label}
              </button>
            ))}
          </div>
        </form>
      </section>
    </div>
  );
}
