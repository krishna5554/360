// Pages for later releases (R2 to R5): navigable previews on top of the demo data.
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, fmt } from "../api";
import { can, useAuth } from "../auth";
import {
  Card,
  Empty,
  ErrorNote,
  Loading,
  PageHead,
  Pill,
  ReleaseTag,
  Toast,
  useApi,
} from "../components/ui";

function Table({ cols, rows, empty = "Nothing here yet" }) {
  return (
    <div className="table-wrap">
      <table className="tbl">
        <thead>
          <tr>
            {cols.map((c) => (
              <th key={c.label} className={c.num ? "num" : ""}>
                {c.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.length === 0 && <Empty colSpan={cols.length}>{empty}</Empty>}
          {rows.map((r, i) => (
            <tr key={r.id ?? i}>
              {cols.map((c) => (
                <td key={c.label} className={c.num ? "num" : ""}>
                  {c.render(r)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Preview({ release, children }) {
  return (
    <div className="banner amber mb small">
      <ReleaseTag r={release} />
      <span>{children}</span>
    </div>
  );
}

export function Activities() {
  return (
    <>
      <PageHead
        title="Calls & meetings"
        subtitle="Client activity logged against accounts and deals."
      />
      <Preview release="4">
        Activities come from Zoho CRM once the sync is live. CRM features in
        Project 360 are parked.
      </Preview>
      <Card pad>
        <p className="muted" style={{ margin: 0 }}>
          No activities yet. When Zoho CRM sync is switched on, calls, meetings
          and tasks for each account appear here.
        </p>
      </Card>
    </>
  );
}

export function PmoInbox() {
  const { user } = useAuth();
  const { data, error, loading, reload } = useApi("/api/pmo/inbox");
  const [toast, setToast] = useState("");
  const [failed, setFailed] = useState("");
  async function accept(id) {
    setFailed("");
    try {
      await api(`/api/pmo/inbox/${id}/accept`, { method: "POST" });
      setToast("Deal accepted into PMO");
      reload();
    } catch (e) {
      setFailed(e.message);
    }
  }
  return (
    <>
      <PageHead
        title="PMO inbox"
        subtitle="Closed-won deals waiting for the PMO to accept and start the SOW."
      />
      <Preview release="2">
        SOW creation from templates starts here in Release 2.
      </Preview>
      <ErrorNote error={error || failed} />
      {loading ? (
        <Loading />
      ) : (
        <Card>
          <Table
            empty="No closed-won deals waiting"
            rows={data}
            cols={[
              {
                label: "Deal",
                render: (d) => (
                  <>
                    <strong>{d.name}</strong>
                    <div className="sub">{d.account}</div>
                  </>
                ),
              },
              { label: "Value", num: true, render: (d) => fmt.money(d.value) },
              { label: "Won on", render: (d) => fmt.date(d.close_date) },
              { label: "Owner", render: (d) => d.owner },
              {
                label: "",
                render: (d) =>
                  can(user, "buildRecon") && (
                    <button
                      className="btn sm primary"
                      onClick={() => accept(d.id)}
                    >
                      Accept
                    </button>
                  ),
              },
            ]}
          />
        </Card>
      )}
      {toast && <Toast onDone={() => setToast("")}>{toast}</Toast>}
    </>
  );
}

export function SowTracker() {
  const { data, error, loading } = useApi("/api/sows");
  return (
    <>
      <PageHead
        title="SOW tracker"
        subtitle="Every statement of work, its billing type and its value."
      />
      <Preview release="2">
        SOW templates, review and client signature tracking arrive in Release 2.
      </Preview>
      <ErrorNote error={error} />
      {loading ? (
        <Loading />
      ) : (
        <Card>
          <Table
            rows={data}
            cols={[
              {
                label: "SOW",
                render: (s) => (
                  <>
                    <code>{s.code}</code>
                    <div className="sub">{s.title}</div>
                  </>
                ),
              },
              { label: "Account", render: (s) => s.account },
              { label: "Team", render: (s) => s.team },
              { label: "Billing", render: (s) => s.billing },
              { label: "Value", num: true, render: (s) => fmt.money(s.value) },
              {
                label: "Term",
                render: (s) => `${fmt.date(s.start)} – ${fmt.date(s.end)}`,
              },
              { label: "Status", render: (s) => <Pill>{s.status}</Pill> },
            ]}
          />
        </Card>
      )}
    </>
  );
}

export function PurchaseOrders() {
  const { data, error, loading } = useApi("/api/sows");
  return (
    <>
      <PageHead
        title="Purchase orders"
        subtitle="PO cover for each SOW. Work without a PO is flagged before it is invoiced."
      />
      <Preview release="2">
        PO requests, chasing and utilisation warnings arrive in Release 2.
      </Preview>
      <ErrorNote error={error} />
      {loading ? (
        <Loading />
      ) : (
        <Card>
          <Table
            rows={data}
            cols={[
              { label: "SOW", render: (s) => <code>{s.code}</code> },
              { label: "Account", render: (s) => s.account },
              {
                label: "PO number",
                render: (s) =>
                  s.po_number || <span className="faint">Awaiting client</span>,
              },
              {
                label: "PO value",
                num: true,
                render: (s) => (s.po_value ? fmt.money(s.po_value) : "—"),
              },
              {
                label: "Status",
                render: (s) => (
                  <Pill>{s.po_number ? "Received" : "PO requested"}</Pill>
                ),
              },
            ]}
          />
        </Card>
      )}
    </>
  );
}

export function Invoicing() {
  const { data, error, loading } = useApi("/api/invoicing/queue");
  return (
    <>
      <PageHead
        title="Invoicing"
        subtitle="T&M invoices can be raised once a month's reconciliation is Approved."
      />
      <Preview release="3">
        The billing queue, client invoice numbers and the invoice register
        arrive in Release 3. Posting to Zoho Books and Xero (Release 5) runs in
        mock mode.
      </Preview>
      <ErrorNote error={error} />
      {loading ? (
        <Loading />
      ) : (
        <Card title="Billing queue">
          <Table
            empty="No approved months with invoiceable days"
            rows={data}
            cols={[
              {
                label: "Account / month",
                render: (r) => (
                  <>
                    <strong>{r.account}</strong>
                    <div className="sub">{fmt.monthLong(r.month)}</div>
                  </>
                ),
              },
              { label: "SOW", render: (r) => <code>{r.sow}</code> },
              {
                label: "Approved days",
                num: true,
                render: (r) => fmt.days(r.days),
              },
              {
                label: "Amount",
                num: true,
                render: (r) => fmt.money(r.amount),
              },
              { label: "Status", render: (r) => <Pill>{r.status}</Pill> },
            ]}
          />
        </Card>
      )}
    </>
  );
}

export function PipelineReport() {
  const { data, error, loading } = useApi("/api/dashboard");
  return (
    <>
      <PageHead title="Pipeline" subtitle="Pipeline value by stage." />
      <ErrorNote error={error} />
      {loading ? (
        <Loading />
      ) : (
        <Card>
          <Table
            rows={data.pipeline_by_stage}
            cols={[
              { label: "Stage", render: (r) => r.stage },
              { label: "Value", num: true, render: (r) => fmt.money(r.value) },
              {
                label: "Share of total",
                render: (r) => {
                  const total =
                    data.pipeline_by_stage.reduce((a, b) => a + b.value, 0) ||
                    1;
                  return (
                    <div className="row">
                      <div className="bar-track" style={{ width: 200 }}>
                        <div
                          className="bar-fill"
                          style={{ width: `${(r.value / total) * 100}%` }}
                        />
                      </div>
                      <span className="small muted">
                        {Math.round((r.value / total) * 100)}%
                      </span>
                    </div>
                  );
                },
              },
            ]}
          />
        </Card>
      )}
    </>
  );
}

export function PnlReport() {
  const { data, error, loading } = useApi("/api/reports/pnl");
  return (
    <>
      <PageHead
        title="P&L by account and month"
        subtitle="Revenue is approved days × SOW day rate; cost is days × employee day cost."
      />
      <Preview release="5">
        Actuals from Zoho Books and Xero, and Zoho Analytics dashboards, arrive
        in Release 5.
      </Preview>
      <ErrorNote error={error} />
      {loading ? (
        <Loading />
      ) : (
        <Card>
          <Table
            rows={data}
            cols={[
              {
                label: "Account / month",
                render: (r) => (
                  <>
                    <strong>{r.account}</strong>
                    <div className="sub">{fmt.monthLong(r.month)}</div>
                  </>
                ),
              },
              { label: "Status", render: (r) => <Pill>{r.status}</Pill> },
              {
                label: "Revenue",
                num: true,
                render: (r) => fmt.money(r.revenue),
              },
              { label: "Cost", num: true, render: (r) => fmt.money(r.cost) },
              {
                label: "Margin",
                num: true,
                render: (r) =>
                  r.margin == null ? "—" : `${fmt.num(r.margin, 1)}%`,
              },
            ]}
          />
        </Card>
      )}
    </>
  );
}

export function Integrations() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const { data, error, loading } = useApi("/api/integrations");
  const [busy, setBusy] = useState(false);
  async function reset() {
    setBusy(true);
    try {
      await api("/api/system/reset-demo", { method: "POST" });
      logout();
      navigate("/login");
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <PageHead
        title="Integrations"
        subtitle="Connections to Zoho and accounting. Everything except file uploads runs in mock mode."
      >
        {user.role === "admin" && (
          <button className="btn danger" disabled={busy} onClick={reset}>
            {busy ? "Resetting…" : "Reset demo data"}
          </button>
        )}
      </PageHead>
      <ErrorNote error={error} />
      {loading ? (
        <Loading />
      ) : (
        <Card>
          <Table
            rows={data}
            cols={[
              { label: "System", render: (r) => <strong>{r.name}</strong> },
              { label: "What it does", render: (r) => r.detail },
              {
                label: "Release",
                render: (r) => <ReleaseTag r={r.release.slice(1)} />,
              },
              { label: "Mode", render: (r) => <Pill>{r.mode}</Pill> },
            ]}
          />
        </Card>
      )}
    </>
  );
}
