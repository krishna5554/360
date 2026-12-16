import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { api } from "../api";
import { useAuth } from "../auth";
import { visibleNav } from "../nav";
import { LogoMark } from "./Logo";

const FLOW = [
  "Lead",
  "Deal",
  "PMO",
  "SOW",
  "PO",
  "Timesheets",
  "Invoice",
  "P&L",
];

function Folder() {
  return (
    <svg
      className="folder"
      viewBox="0 0 14 11"
      fill="currentColor"
      aria-hidden="true"
    >
      <path d="M0 1.5C0 .7.7 0 1.5 0h3.3l1.4 1.5h6.3c.8 0 1.5.7 1.5 1.5v6.5c0 .8-.7 1.5-1.5 1.5h-11C.7 11 0 10.3 0 9.5v-8z" />
    </svg>
  );
}

export default function Layout() {
  const { user, logout } = useAuth();
  const nav = visibleNav(user.role);
  const loc = useLocation();
  const navigate = useNavigate();
  const [badges, setBadges] = useState({});
  const [open, setOpen] = useState(() => {
    const init = { home: true, sales: true };
    for (const g of nav)
      if (g.items.some((i) => i.to !== "/" && loc.pathname.startsWith(i.to)))
        init[g.key] = true;
    return init;
  });

  useEffect(() => {
    const refresh = () =>
      api("/api/nav")
        .then(setBadges)
        .catch(() => {});
    window.addEventListener("p360:refresh-badges", refresh);
    return () => window.removeEventListener("p360:refresh-badges", refresh);
  }, []);

  useEffect(() => {
    api("/api/nav")
      .then(setBadges)
      .catch(() => {});
    for (const g of nav)
      if (g.items.some((i) => i.to !== "/" && loc.pathname.startsWith(i.to)))
        setOpen((o) => ({ ...o, [g.key]: true }));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [loc.pathname]);

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">
            <LogoMark />
          </div>
          <div>
            <div className="brand-name">Project 360</div>
            <div className="brand-sub">Sandhata Lead-to-Cash</div>
          </div>
        </div>
        <nav>
          {nav.map((g) => (
            <div className="nav-group" key={g.key}>
              <button
                className={`nav-head ${open[g.key] ? "open" : ""}`}
                onClick={() => setOpen((o) => ({ ...o, [g.key]: !o[g.key] }))}
              >
                <Folder />
                {g.label}
                {g.badge && badges[g.badge] > 0 && (
                  <span className="nav-badge" style={{ marginLeft: "auto" }}>
                    {badges[g.badge]}
                  </span>
                )}
                <span
                  className="chev"
                  style={
                    g.badge && badges[g.badge] > 0
                      ? { marginLeft: 8 }
                      : undefined
                  }
                >
                  ›
                </span>
              </button>
              {open[g.key] &&
                g.items.map((i) => (
                  <NavLink
                    key={i.to}
                    to={i.to}
                    end={i.to === "/"}
                    className={({ isActive }) =>
                      `nav-item ${isActive ? "active" : ""}`
                    }
                  >
                    {i.label}
                    {i.badge && badges[i.badge] > 0 && (
                      <span className="nav-badge">{badges[i.badge]}</span>
                    )}
                  </NavLink>
                ))}
            </div>
          ))}
        </nav>
      </aside>
      <div className="main">
        <header className="topbar">
          <div className="crumbs">
            {FLOW.map((s, i) => (
              <span key={s} className="row" style={{ gap: 6 }}>
                {s}
                {i < FLOW.length - 1 && <span className="arrow">→</span>}
              </span>
            ))}
          </div>
          <span className="who">
            {user.name} · {user.title || user.role}
          </span>
          <button
            className="btn sm"
            onClick={() => {
              logout();
              navigate("/login");
            }}
          >
            Sign out
          </button>
        </header>
        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
