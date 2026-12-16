import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api, fmt } from "../api";
import { can, useAuth } from "../auth";
import { UploadButton, UploadResult } from "../components/UploadButton";
import {
  Card,
  Empty,
  ErrorNote,
  Field,
  Kpi,
  Loading,
  Modal,
  PageHead,
  Pill,
  Tabs,
  Toast,
  useApi,
} from "../components/ui";

const TABS = [
  { key: "recon", label: "Month-end reconciliation" },
  { key: "ctr", label: "Timesheets (CTR)" },
  { key: "roster", label: "Account roster" },
  { key: "jobs", label: "Job code mapping" },
  { key: "leave", label: "Holidays & leave" },
];

export const DEFAULT_MONTH = "2026-12";

export default function Timesheets() {
  const [params] = useSearchParams();
  const [tab, setTab] = useState(params.get("tab") || "recon");
  const [month, setMonth] = useState(DEFAULT_MONTH);
  const [toast, setToast] = useState("");
  return (
    <>
      <PageHead
        title="Timesheets & reconciliation"
        subtitle="Pull the Consolidated Timesheet Report from Zoho, map it to SOWs automatically, check it against the roster and forecast, review, then invoice."
      />
      <Tabs tabs={TABS} active={tab} onChange={setTab} />
      {tab === "recon" && (
        <Recon initialId={params.get("recon")} notify={setToast} />
      )}
      {tab === "ctr" && <Ctr month={month} setMonth={setMonth} />}
      {tab === "roster" && <Roster month={month} setMonth={setMonth} />}
      {tab === "jobs" && <JobCodes notify={setToast} />}
      {tab === "leave" && <HolidaysLeave notify={setToast} />}
      {toast && <Toast onDone={() => setToast("")}>{toast}</Toast>}
    </>
  );
}

// ============================================================ reconciliation
const SIGNER = {
  "SOW Lead Reviewed": "SOW Lead",
  "PMO Lead Reviewed": "PMO Lead",
  Approved: "PMO Head",
};
const ORDER = ["Draft", "SOW Lead Reviewed", "PMO Lead Reviewed", "Approved"];

function Recon({ initialId, notify }) {
  const { user } = useAuth();
  const list = useApi("/api/recon");
  const accounts = useApi("/api/accounts");
  const [accountId, setAccountId] = useState("");
  const [month, setMonth] = useState(DEFAULT_MONTH);
  const [selected, setSelected] = useState(
    initialId ? Number(initialId) : null,
  );
  const [detail, setDetail] = useState(null);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  // Always fetch the selected reconciliation fresh, so the panel never shows stale figures (Bug 1).
  async function open(id) {
    setSelected(id);
    setError("");
    setLoadingDetail(true);
    try {
      setDetail(await api(`/api/recon/${id}`));
    } catch (e) {
      setError(e.message);
    } finally {
      setLoadingDetail(false);
    }
  }

  useEffect(() => {
    if (selected) open(selected);
    else if (list.data?.length) open(list.data[0].id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [list.data === null]);

  async function build() {
    setBusy(true);
    setError("");
    try {
      const res = await api("/api/recon/build", {
        method: "POST",
        body: { account_id: Number(accountId), month },
      });
      setSelected(res.id);
      setDetail(res); // the build response is the new snapshot: show it straight away
      list.reload();
      notify(`Built ${res.account} · ${fmt.month(res.month)}`);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  async function act(path, body) {
    setError("");
    try {
      const res = await api(path, { method: "POST", body });
      setDetail(res);
      list.reload();
      return res;
    } catch (e) {
      setError(e.message);
    }
  }

  return (
    <>
      <Card pad className="mb">
        <div className="row wrap">
          <select
            className="input"
            style={{ width: 240 }}
            value={accountId}
            onChange={(e) => setAccountId(e.target.value)}
          >
            <option value="">Client account…</option>
            {accounts.data?.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name}
              </option>
            ))}
          </select>
          <input
            className="input"
            type="month"
            value={month}
            onChange={(e) => setMonth(e.target.value)}
          />
          {can(user, "buildRecon") && (
            <button
              className="btn primary"
              disabled={!accountId || !month || busy}
              onClick={build}
            >
              {busy ? "Building…" : "Build / rebuild reconciliation"}
            </button>
          )}
          <span className="muted small">
            Tip: sync timesheets first (Timesheets tab) so the CTR is current.
          </span>
        </div>
      </Card>
      <div className="split">
        <Card>
          <table className="tbl">
            <thead>
              <tr>
                <th>Account / month</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {list.data?.length === 0 && (
                <Empty colSpan={2}>No reconciliations yet</Empty>
              )}
              {list.data?.map((r) => (
                <tr
                  key={r.id}
                  className={`click ${selected === r.id ? "selected" : ""}`}
                  onClick={() => open(r.id)}
                >
                  <td>
                    <strong
                      style={{ fontWeight: selected === r.id ? 600 : 500 }}
                    >
                      {r.account}
                    </strong>
                    <div className="sub">{fmt.month(r.month)}</div>
                  </td>
                  <td>
                    <Pill>{r.status}</Pill>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
        <div>
          {error && <div className="error-text mb">{error}</div>}
          {loadingDetail && !detail ? (
            <Loading />
          ) : detail ? (
            <ReconDetail r={detail} user={user} act={act} />
          ) : (
            <Card pad>
              <p className="muted" style={{ margin: 0 }}>
                Choose an account and month, then build the reconciliation.
              </p>
            </Card>
          )}
        </div>
      </div>
    </>
  );
}

function ReconDetail({ r, user, act }) {
  const s = r.snapshot;
  const [comment, setComment] = useState("");
  const [sub, setSub] = useState("exceptions");
  const idx = ORDER.indexOf(r.status);
  const variance = s.actual - s.forecast;
  return (
    <>
      <Card pad className="mb">
        <div className="row sp wrap">
          <h2>
            {r.account} · {fmt.month(r.month)}
          </h2>
          <span className="muted small">
            Built {fmt.dateTime(r.built_at)} · {s.auto_mapped ?? 0} CTR lines
            auto-mapped to SOWs on this build
          </span>
        </div>
        <div className="steps mt" style={{ marginTop: 10 }}>
          {ORDER.map((st, i) => (
            <span key={st} className="row" style={{ gap: 6 }}>
              <span
                className={`step ${i < idx ? "done" : i === idx ? "current" : ""}`}
              >
                {st}
              </span>
              {i < ORDER.length - 1 && <span className="sep">›</span>}
            </span>
          ))}
        </div>
        {r.status === "Approved" ? (
          <div className="banner green mt">
            <span className="grow">
              Approved by PMO Head. T&amp;M invoices for this month can now be
              raised from Invoicing.
            </span>
            {(user.title === "PMO Head" || user.role === "admin") && (
              <button
                className="btn sm"
                onClick={() =>
                  act(`/api/recon/${r.id}/reopen`, {
                    comment: "Reopened from the panel",
                  })
                }
              >
                Reopen
              </button>
            )}
          </div>
        ) : (
          can(user, "signOff") && (
            <div className="row mt">
              <input
                className="input grow"
                placeholder="Review comment"
                value={comment}
                onChange={(e) => setComment(e.target.value)}
              />
              <button
                className="btn primary"
                onClick={async () =>
                  (await act(`/api/recon/${r.id}/signoff`, { comment })) &&
                  setComment("")
                }
              >
                Sign off as {SIGNER[r.next_status]}
              </button>
              {r.status !== "Draft" &&
                (user.title === "PMO Head" || user.role === "admin") && (
                  <button
                    className="btn"
                    onClick={() =>
                      act(`/api/recon/${r.id}/reopen`, { comment })
                    }
                  >
                    Reopen
                  </button>
                )}
            </div>
          )
        )}
        <p className="muted small" style={{ marginBottom: 0 }}>
          Your title: <strong>{user.title || "—"}</strong>. Sign-off order is
          SOW Lead → PMO Lead → PMO Head. Once approved the month is locked:
          uploads for it are refused until it is reopened.
        </p>
      </Card>
      <div className="kpis">
        <Kpi label="Forecast mandays" value={fmt.days(s.forecast)} />
        <Kpi
          label="Actual mandays"
          value={fmt.days(s.actual)}
          sub={`${variance >= 0 ? "+" : ""}${fmt.days(variance)} vs forecast`}
        />
        <Kpi
          label="Invoiceable value"
          value={fmt.money(s.invoiceable)}
          sub="approved days × SOW day rate"
        />
        <Kpi
          label="Exceptions"
          value={s.exception_count}
          warn={s.exception_count > 0}
          sub={`cost ${fmt.money(s.exception_cost)}`}
        />
      </div>
      <Tabs
        tabs={[
          { key: "exceptions", label: "Exceptions" },
          { key: "fva", label: "Forecast vs actual" },
          { key: "sow", label: "By SOW" },
          { key: "trail", label: "Review trail" },
        ]}
        active={sub}
        onChange={setSub}
      />
      {sub === "exceptions" && <ExceptionCards ex={s.exceptions} />}
      {sub === "fva" && (
        <SimpleTable
          cols={["Staff", "Code", "Forecast", "Actual", "Variance"]}
          rows={s.by_person.map((p) => [
            p.staff,
            p.code,
            fmt.days(p.forecast),
            fmt.days(p.actual),
            <Var v={p.variance} key="v" />,
          ])}
          numFrom={2}
        />
      )}
      {sub === "sow" && (
        <SimpleTable
          cols={[
            "SOW",
            "Team",
            "Forecast",
            "Actual",
            "Approved",
            "Invoiceable",
          ]}
          rows={s.by_sow.map((x) => [
            <code key="c">{x.sow}</code>,
            x.team,
            fmt.days(x.forecast),
            fmt.days(x.actual),
            fmt.days(x.approved),
            fmt.money(x.invoiceable),
          ])}
          numFrom={2}
        />
      )}
      {sub === "trail" && (
        <SimpleTable
          cols={["When", "Status", "By", "Comment"]}
          rows={r.reviews.map((v) => [
            fmt.dateTime(v.at),
            <Pill key="p">{v.status}</Pill>,
            `${v.user} (${v.title})`,
            v.comment || "—",
          ])}
          empty="No sign-offs yet"
        />
      )}
    </>
  );
}

const Var = ({ v }) => (
  <span
    style={{
      color: v < 0 ? "var(--amber)" : v > 0 ? "var(--green)" : undefined,
    }}
  >
    {v > 0 ? "+" : ""}
    {fmt.days(v)}
  </span>
);

function SimpleTable({
  cols,
  rows,
  numFrom = 99,
  empty = "Nothing to show",
  note,
}) {
  return (
    <>
      <div className="table-wrap">
        <table className="tbl">
          <thead>
            <tr>
              {cols.map((c, i) => (
                <th key={c} className={i >= numFrom ? "num" : ""}>
                  {c}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 && <Empty colSpan={cols.length}>{empty}</Empty>}
            {rows.map((r, i) => (
              <tr key={i}>
                {r.map((c, j) => (
                  <td key={j} className={j >= numFrom ? "num" : ""}>
                    {c}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {note && (
        <p className="muted small" style={{ padding: "0 16px 6px" }}>
          {note}
        </p>
      )}
    </>
  );
}

function ExceptionCards({ ex }) {
  const box = (title, n, body) => <Card title={`${title} (${n})`}>{body}</Card>;
  return (
    <div className="two">
      {box(
        "Timesheet defaulters",
        ex.defaulters.length,
        <SimpleTable
          cols={["Staff", "Expected", "Logged", "Missing dates"]}
          numFrom={1}
          empty="Everyone has logged every working day"
          rows={ex.defaulters.map((d) => [
            <span key="s">
              {d.staff}
              <div className="sub">{d.code}</div>
            </span>,
            d.expected,
            d.logged,
            <span
              key="m"
              className="small"
              style={{ textAlign: "left", display: "block" }}
            >
              {d.missing.join(", ")}
            </span>,
          ])}
        />,
      )}
      {box(
        "Unmapped job codes",
        ex.unmapped.length,
        <SimpleTable
          cols={["Job code", "Description", "Days", "Hours", "Staff"]}
          numFrom={2}
          empty="All job codes map to a SOW"
          rows={ex.unmapped.map((u) => [
            <code key="j">{u.job_code}</code>,
            u.description,
            fmt.days(u.days),
            fmt.days(u.hours),
            u.staff,
          ])}
        />,
      )}
      {box(
        "Days not approved",
        ex.not_approved.length,
        <SimpleTable
          cols={["Staff", "SOW", "Status", "Days"]}
          numFrom={3}
          empty="All days are approved"
          note="Not billed until approved in Zoho. Chase the approving manager, upload again, then rebuild."
          rows={ex.not_approved.map((d) => [
            <span key="s">
              {d.staff}
              <div className="sub">{d.code}</div>
            </span>,
            d.sow,
            <Pill key="p">{d.status}</Pill>,
            fmt.days(d.days),
          ])}
        />,
      )}
      {box(
        "On roster, missing from CTR",
        ex.missing_from_ctr.length,
        <SimpleTable
          cols={["Staff", "Code", "Team"]}
          empty="Every rostered person appears in the CTR"
          rows={ex.missing_from_ctr.map((d) => [d.staff, d.code, d.team])}
        />,
      )}
      {box(
        "In CTR, not on roster",
        ex.not_on_roster.length,
        <SimpleTable
          cols={["Staff", "Code"]}
          empty="Everyone in the CTR is on the roster"
          rows={ex.not_on_roster.map((d) => [d.staff, d.code])}
        />,
      )}
      {box(
        "Days with no SOW rate",
        ex.no_rate.length,
        <SimpleTable
          cols={["Staff", "SOW", "Days"]}
          numFrom={2}
          empty="Every approved day has a rate"
          note="Add the person to the SOW's resource forecast, or give the job code a day rate, so their days can be billed."
          rows={ex.no_rate.map((d) => [d.staff, d.sow, fmt.days(d.days)])}
        />,
      )}
    </div>
  );
}

// ============================================================ CTR
function Ctr({ month, setMonth }) {
  const { user } = useAuth();
  const [unmapped, setUnmapped] = useState(false);
  const { data, error, loading, reload } = useApi(
    `/api/timesheets?month=${month}&unmapped=${unmapped}`,
  );
  const [mock, setMock] = useState(null);
  const pmo = can(user, "uploadTimesheets");
  async function runMock(path) {
    try {
      setMock({
        ok: true,
        file: "—",
        ...(await api(path, { method: "POST" })),
      });
    } catch (e) {
      setMock({ ok: false, file: "—", message: e.message });
    }
  }
  return (
    <>
      <Card pad className="mb">
        <div className="row wrap">
          <input
            className="input"
            type="month"
            value={month}
            onChange={(e) => setMonth(e.target.value)}
          />
          {pmo && (
            <>
              <button
                className="btn primary"
                onClick={() => runMock("/api/timesheets/sync-zoho-people")}
              >
                Sync from Zoho People
              </button>
              <button
                className="btn"
                onClick={() => runMock("/api/timesheets/pull-analytics")}
              >
                Pull CTR from Zoho Analytics
              </button>
              <UploadButton
                label="Upload timesheets (Excel or CSV)"
                path="/api/timesheets/upload"
                onDone={reload}
              />
              <UploadButton
                label="Upload leave"
                path="/api/leave/upload"
                onDone={reload}
              />
              <UploadButton
                label="Upload holidays"
                path="/api/holidays/upload"
                onDone={reload}
              />
            </>
          )}
        </div>
        <label className="check mt" style={{ marginTop: 10 }}>
          <input
            type="checkbox"
            checked={unmapped}
            onChange={(e) => setUnmapped(e.target.checked)}
          />{" "}
          Unmapped lines only
        </label>
        <p className="muted small" style={{ marginBottom: 0, lineHeight: 1.6 }}>
          The CSV may be long (one row per person per day) or wide (one column
          per day of the month). Columns: Staff Name, Employee ID, Job Code,
          Project Description, Approving Manager, Date, Hours. The Zoho
          Analytics timelog (Emp ID, Emp Name, Job Name, Status, one column per
          day, Total Divided Hours) is read in days; only Approved days are
          billed. Uploading the timelog again replaces each person's timelog
          lines for the days in the file.
          <br />
          Leave sheet: Employee ID (or Zoho ID or Email), Date (or From and To),
          Days, Leave Type. Holidays: Location, Date, Name. Uploading a file
          again updates it in place.
        </p>
      </Card>
      <ErrorNote error={error} />
      {loading ? (
        <Loading />
      ) : (
        <Card
          title={`${fmt.month(month)}: ${data.lines} CTR lines, ${data.people} people`}
        >
          <table className="tbl">
            <thead>
              <tr>
                <th>Staff</th>
                <th className="num">Dates logged</th>
                <th className="num">Days</th>
                <th className="num">Not approved</th>
                <th className="num">Hours</th>
                <th>Job codes</th>
                <th>Mapped SOW</th>
              </tr>
            </thead>
            <tbody>
              {data.rows.length === 0 && (
                <Empty colSpan={7}>No timesheet lines for this month</Empty>
              )}
              {data.rows.map((r) => (
                <tr key={r.code}>
                  <td>
                    {r.staff}
                    <div className="sub">{r.code}</div>
                  </td>
                  <td className="num">{r.dates_logged}</td>
                  <td className="num">{fmt.days(r.days)}</td>
                  <td className="num">
                    {r.not_approved ? (
                      <Pill tone="amber">{fmt.days(r.not_approved)}</Pill>
                    ) : (
                      ""
                    )}
                  </td>
                  <td className="num">{fmt.days(r.hours)}</td>
                  <td>
                    <code>{r.job_codes.join(", ")}</code>
                  </td>
                  <td>
                    {r.sows.map((s) =>
                      s === "Unmapped" ? (
                        <Pill key={s} tone="red">
                          Unmapped
                        </Pill>
                      ) : (
                        <div key={s}>{s}</div>
                      ),
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
      {mock && <UploadResult result={mock} onClose={() => setMock(null)} />}
    </>
  );
}

// ============================================================ roster
function Roster({ month, setMonth }) {
  const { data, error, loading } = useApi(`/api/roster?month=${month}`);
  return (
    <>
      <div className="row mb">
        <input
          className="input"
          type="month"
          value={month}
          onChange={(e) => setMonth(e.target.value)}
        />
        <span className="muted small">
          Who is forecast on each SOW this month, and at what day rate. Forecast
          editing arrives with the SOW tracker in Release 2.
        </span>
      </div>
      <ErrorNote error={error} />
      {loading ? (
        <Loading />
      ) : (
        <Card>
          <SimpleTable
            cols={[
              "Account",
              "SOW",
              "Team",
              "Staff",
              "Forecast days",
              "Day rate",
            ]}
            numFrom={4}
            empty="No roster for this month"
            rows={data.map((r) => [
              r.account,
              <code key="c">{r.sow}</code>,
              r.team,
              <span key="s">
                {r.staff}
                <div className="sub">{r.code}</div>
              </span>,
              fmt.days(r.forecast_days),
              fmt.money(r.day_rate),
            ])}
          />
        </Card>
      )}
    </>
  );
}

// ============================================================ job codes
function JobCodes({ notify }) {
  const { user } = useAuth();
  const { data, error, loading, reload } = useApi("/api/job-codes");
  const sows = useApi("/api/sows");
  const [editing, setEditing] = useState(null);
  const [lastUpload, setLastUpload] = useState(null);
  const [rowError, setRowError] = useState("");
  const pmo = can(user, "editJobCodes");
  async function remove(id) {
    setRowError("");
    try {
      await api(`/api/job-codes/${id}`, { method: "DELETE" });
      reload();
    } catch (e) {
      setRowError(e.message);
    }
  }
  return (
    <>
      <div className="row mb">
        <p className="muted grow" style={{ margin: 0 }}>
          Map each Zoho job to a SOW and client work item once. Every timesheet
          line is then tagged automatically.
        </p>
        {pmo && (
          <>
            <UploadButton
              label="Upload job-code map"
              path="/api/job-codes/upload"
              onDone={(res) => {
                setLastUpload(res);
                reload();
              }}
            />
            <button
              className="btn primary"
              onClick={() =>
                setEditing({
                  job: "",
                  project: "",
                  client: "",
                  sow_id: "",
                  work_item_code: "",
                  budget_group: "",
                  description: "",
                  day_rate: "",
                })
              }
            >
              Add mapping
            </button>
          </>
        )}
      </div>
      <p className="muted small" style={{ marginTop: -6 }}>
        Upload columns: Job, Project, Client, SOW, Work item code, Budget group,
        Description, WBS, CC, AUC, Day rate. Job codes match whatever the spaces
        or case. Fill Project and Client for generic jobs such as Development or
        HLD; the most specific row wins. Client names match the account name or
        a client name added under Admin → Client names.
      </p>
      {lastUpload && (
        <Card className="inline-result">
          <strong className="grow">Upload: {lastUpload.summary}</strong>
          <button className="btn sm" onClick={() => setLastUpload(null)}>
            Close
          </button>
        </Card>
      )}
      {rowError && <div className="error-text mb">{rowError}</div>}
      <ErrorNote error={error} />
      {loading ? (
        <Loading />
      ) : (
        <Card>
          <table className="tbl">
            <thead>
              <tr>
                <th>Job</th>
                <th>Project</th>
                <th>Client</th>
                <th>SOW</th>
                <th>Team</th>
                <th>Client work item</th>
                <th className="num">Rate</th>
                {pmo && <th />}
              </tr>
            </thead>
            <tbody>
              {data.map((m) => (
                <tr key={m.id}>
                  <td>
                    <code>{m.job}</code>
                  </td>
                  <td>{m.project || "Any"}</td>
                  <td>
                    {m.client || "Any"}
                    {m.client && <div className="sub">{m.client_account}</div>}
                  </td>
                  <td>{m.sow}</td>
                  <td>{m.team}</td>
                  <td>
                    {m.work_item_code ? <code>{m.work_item_code}</code> : "—"}
                    {m.work_item_code && (
                      <div className="sub">{m.description}</div>
                    )}
                  </td>
                  <td className="num">{m.day_rate ?? "—"}</td>
                  {pmo && (
                    <td style={{ whiteSpace: "nowrap" }}>
                      <button
                        className="btn sm"
                        onClick={() =>
                          setEditing({ ...m, day_rate: m.day_rate ?? "" })
                        }
                      >
                        Edit
                      </button>{" "}
                      <button
                        className="btn sm danger"
                        onClick={() => remove(m.id)}
                      >
                        Remove
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
      {editing && (
        <JobModal
          initial={editing}
          sows={sows.data || []}
          onClose={() => setEditing(null)}
          onSaved={() => {
            notify("Mapping saved");
            reload();
          }}
        />
      )}
    </>
  );
}

function JobModal({ initial, sows, onClose, onSaved }) {
  const [v, setV] = useState(initial);
  const [error, setError] = useState("");
  const set = (k) => (x) => setV({ ...v, [k]: x });
  async function save() {
    setError("");
    try {
      const body = {
        job: v.job,
        project: v.project,
        client: v.client,
        sow_id: Number(v.sow_id),
        work_item_code: v.work_item_code,
        budget_group: v.budget_group,
        description: v.description,
        day_rate: v.day_rate === "" ? null : Number(v.day_rate),
      };
      if (initial.id)
        await api(`/api/job-codes/${initial.id}`, { method: "PUT", body });
      else await api("/api/job-codes", { method: "POST", body });
      onSaved();
      onClose();
    } catch (e) {
      setError(e.message);
    }
  }
  return (
    <Modal
      title={initial.id ? "Edit mapping" : "Add mapping"}
      onClose={onClose}
      footer={
        <>
          <button className="btn" onClick={onClose}>
            Cancel
          </button>
          <button className="btn primary" onClick={save}>
            Save
          </button>
        </>
      }
    >
      <div className="grid2">
        <Field label="Job *" value={v.job} onChange={set("job")} />
        <Field
          label="SOW *"
          value={v.sow_id}
          onChange={set("sow_id")}
          options={[
            { value: "", label: "Choose…" },
            ...sows.map((s) => ({
              value: s.id,
              label: `${s.code} · ${s.account}`,
            })),
          ]}
        />
        <Field
          label="Project (generic jobs)"
          value={v.project}
          onChange={set("project")}
        />
        <Field
          label="Client (generic jobs)"
          value={v.client}
          onChange={set("client")}
        />
        <Field
          label="Work item code"
          value={v.work_item_code}
          onChange={set("work_item_code")}
          placeholder="RLS-1101"
        />
        <Field
          label="Budget group / team"
          value={v.budget_group}
          onChange={set("budget_group")}
        />
        <Field
          label="Description"
          value={v.description}
          onChange={set("description")}
        />
        <Field
          label="Day rate"
          type="number"
          value={v.day_rate}
          onChange={set("day_rate")}
        />
      </div>
      {error && <div className="error-text mt">{error}</div>}
    </Modal>
  );
}

// ============================================================ holidays and leave
function HolidaysLeave({ notify }) {
  const { user } = useAuth();
  const hol = useApi("/api/holidays");
  const leave = useApi("/api/leave");
  const [adding, setAdding] = useState(null);
  const [error, setError] = useState("");
  const pmo = can(user, "editLeave");
  async function del(path, reload) {
    setError("");
    try {
      await api(path, { method: "DELETE" });
      reload();
    } catch (e) {
      setError(e.message);
    }
  }
  async function save() {
    setError("");
    try {
      if (adding.kind === "holiday")
        await api("/api/holidays", { method: "POST", body: adding.v });
      else
        await api("/api/leave", {
          method: "POST",
          body: { ...adding.v, days: Number(adding.v.days) },
        });
      notify(adding.kind === "holiday" ? "Holiday added" : "Leave added");
      (adding.kind === "holiday" ? hol : leave).reload();
      setAdding(null);
    } catch (e) {
      setError(e.message);
    }
  }
  const set = (k) => (x) =>
    setAdding({ ...adding, v: { ...adding.v, [k]: x } });
  const xBtn = (onClick) => (
    <button className="btn sm danger" aria-label="Remove" onClick={onClick}>
      ×
    </button>
  );
  return (
    <>
      {pmo && (
        <div className="row mb" style={{ justifyContent: "flex-end" }}>
          <UploadButton
            label="Upload leave"
            path="/api/leave/upload"
            onDone={leave.reload}
          />
          <UploadButton
            label="Upload holidays"
            path="/api/holidays/upload"
            onDone={hol.reload}
          />
        </div>
      )}
      {error && !adding && <div className="error-text mb">{error}</div>}
      <div className="two">
        <Card
          title="Public holidays"
          actions={
            pmo && (
              <button
                className="btn sm"
                onClick={() =>
                  setAdding({
                    kind: "holiday",
                    v: { location: "India", date: "", name: "" },
                  })
                }
              >
                Add
              </button>
            )
          }
        >
          {hol.loading ? (
            <Loading />
          ) : (
            <SimpleTable
              cols={["Date", "Location", "Holiday", ""]}
              rows={hol.data.map((h) => [
                fmt.date(h.date),
                h.location,
                h.name,
                pmo ? xBtn(() => del(`/api/holidays/${h.id}`, hol.reload)) : "",
              ])}
            />
          )}
        </Card>
        <Card
          title="Leave"
          actions={
            pmo && (
              <button
                className="btn sm"
                onClick={() =>
                  setAdding({
                    kind: "leave",
                    v: { employee_code: "", date: "", days: 1, type: "Annual" },
                  })
                }
              >
                Add
              </button>
            )
          }
        >
          {leave.loading ? (
            <Loading />
          ) : (
            <SimpleTable
              cols={["Date", "Staff", "Days", "Type", ""]}
              rows={leave.data.map((l) => [
                fmt.date(l.date),
                <span key="s">
                  {l.staff}
                  <div className="sub">{l.code}</div>
                </span>,
                fmt.days(l.days),
                l.type,
                pmo ? xBtn(() => del(`/api/leave/${l.id}`, leave.reload)) : "",
              ])}
            />
          )}
        </Card>
      </div>
      {adding && (
        <Modal
          title={adding.kind === "holiday" ? "Add holiday" : "Add leave"}
          onClose={() => setAdding(null)}
          footer={
            <>
              <button className="btn" onClick={() => setAdding(null)}>
                Cancel
              </button>
              <button className="btn primary" onClick={save}>
                Save
              </button>
            </>
          }
        >
          <div className="grid2">
            {adding.kind === "holiday" ? (
              <>
                <Field
                  label="Location"
                  value={adding.v.location}
                  onChange={set("location")}
                  options={["India", "UK"]}
                />
                <Field
                  label="Date"
                  type="date"
                  value={adding.v.date}
                  onChange={set("date")}
                />
                <Field
                  label="Name"
                  value={adding.v.name}
                  onChange={set("name")}
                />
              </>
            ) : (
              <>
                <Field
                  label="Employee code"
                  value={adding.v.employee_code}
                  onChange={set("employee_code")}
                  placeholder="TST1001"
                />
                <Field
                  label="Date"
                  type="date"
                  value={adding.v.date}
                  onChange={set("date")}
                />
                <Field
                  label="Days (0.5 or 1)"
                  type="number"
                  step="0.5"
                  value={adding.v.days}
                  onChange={set("days")}
                />
                <Field
                  label="Leave type"
                  value={adding.v.type}
                  onChange={set("type")}
                />
              </>
            )}
          </div>
          {error && <div className="error-text mt">{error}</div>}
        </Modal>
      )}
    </>
  );
}
