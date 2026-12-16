import { useState } from "react";
import { api, fmt } from "../api";
import { can, useAuth } from "../auth";
import { UploadButton } from "../components/UploadButton";
import {
  Card,
  Empty,
  ErrorNote,
  Field,
  Loading,
  Modal,
  PageHead,
  Pill,
  Tabs,
  Toast,
  useApi,
} from "../components/ui";

const ALL = ["admin", "management", "sales", "pmo", "finance"];
const TABS = [
  { key: "rates", label: "Rate card", roles: ALL },
  {
    key: "employees",
    label: "Employees",
    roles: ["admin", "pmo", "finance", "management"],
  },
  { key: "billing", label: "Billing entities & tax", roles: ALL },
  { key: "fx", label: "FX rates", roles: ALL },
  {
    key: "budgets",
    label: "Budgets",
    roles: ["admin", "pmo", "finance", "management"],
  },
  { key: "clients", label: "Client names", roles: ["admin", "pmo"] },
  { key: "users", label: "Users", roles: ["admin"] },
  {
    key: "audit",
    label: "Audit log",
    roles: ["admin", "finance", "management"],
  },
];

export default function Admin() {
  const { user } = useAuth();
  const tabs = TABS.filter((t) => t.roles.includes(user.role));
  const [tab, setTab] = useState(tabs[0].key);
  const [toast, setToast] = useState("");
  const Comp = {
    rates: Rates,
    employees: Employees,
    billing: Billing,
    fx: Fx,
    budgets: Budgets,
    clients: ClientNames,
    users: Users,
    audit: Audit,
  }[tab];
  return (
    <>
      <PageHead
        title="Admin"
        subtitle="Reference data used across CRM, PMO and Finance."
      />
      <Tabs tabs={tabs} active={tab} onChange={setTab} />
      <Comp user={user} notify={setToast} />
      {toast && <Toast onDone={() => setToast("")}>{toast}</Toast>}
    </>
  );
}

/** A modal form that posts JSON and keeps any error on screen. */
function FormModal({ title, initial, fields, onSubmit, onClose }) {
  const [v, setV] = useState(initial);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function save(e) {
    e?.preventDefault();
    setBusy(true);
    setError("");
    try {
      await onSubmit(v);
      onClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <Modal
      title={title}
      onClose={onClose}
      footer={
        <>
          <button className="btn" onClick={onClose}>
            Cancel
          </button>
          <button className="btn primary" disabled={busy} onClick={save}>
            Save
          </button>
        </>
      }
    >
      <form className="grid2" onSubmit={save}>
        {fields.map((f) =>
          f.type === "checkbox" ? (
            <label key={f.key} className="field">
              {f.label}
              <span className="check">
                <input
                  type="checkbox"
                  checked={!!v[f.key]}
                  onChange={(e) => setV({ ...v, [f.key]: e.target.checked })}
                />{" "}
                {f.hint || ""}
              </span>
            </label>
          ) : (
            <Field
              key={f.key}
              label={f.label}
              type={f.type}
              options={f.options}
              placeholder={f.placeholder}
              value={v[f.key]}
              onChange={(x) => setV({ ...v, [f.key]: x })}
            />
          ),
        )}
        <button hidden />
      </form>
      {error && <div className="error-text mt">{error}</div>}
    </Modal>
  );
}

const num = (x) => (x === "" || x == null ? null : Number(x));

// ---------------------------------------------------------------- rate card
function Rates({ user, notify }) {
  const { data, error, loading, reload } = useApi("/api/admin/rate-card");
  const [adding, setAdding] = useState(false);
  const [costFor, setCostFor] = useState(null);
  const edit = can(user, "editRates");
  const money = can(user, "seeFinancials");
  return (
    <>
      <div className="row mb">
        <p className="muted small grow" style={{ margin: 0 }}>
          Upload columns: Class, Role, Location, Currency, Day Rate, Valid From,
          Valid To. Uploading again updates the same rows. The file has no day
          cost: add it to new rows here.
        </p>
        {edit && (
          <UploadButton
            label="Upload rate card"
            path="/api/admin/rate-card/upload"
            onDone={reload}
          />
        )}
        {edit && (
          <button className="btn primary" onClick={() => setAdding(true)}>
            Add rate
          </button>
        )}
      </div>
      <ErrorNote error={error} />
      {loading ? (
        <Loading />
      ) : (
        <Card>
          <table className="tbl">
            <thead>
              <tr>
                <th>Class</th>
                <th>Role</th>
                <th>Location</th>
                <th>Currency</th>
                <th className="num">Bill / day</th>
                {money && <th className="num">Cost / day</th>}
                {money && <th className="num">Margin</th>}
                <th>Valid</th>
              </tr>
            </thead>
            <tbody>
              {data.map((r) => (
                <tr key={r.id}>
                  <td>{r.klass || "—"}</td>
                  <td>{r.role}</td>
                  <td>{r.location}</td>
                  <td>{r.currency}</td>
                  <td className="num">{fmt.num(r.day_rate)}</td>
                  {money && (
                    <td className="num">
                      {r.cost_per_day != null ? (
                        fmt.num(r.cost_per_day)
                      ) : edit ? (
                        <button
                          className="pill amber"
                          style={{ border: 0, cursor: "pointer" }}
                          onClick={() => setCostFor(r)}
                        >
                          not set
                        </button>
                      ) : (
                        <Pill tone="amber">not set</Pill>
                      )}
                    </td>
                  )}
                  {money && (
                    <td className="num">
                      {r.margin == null ? "—" : `${fmt.num(r.margin, 1)}%`}
                    </td>
                  )}
                  <td>
                    {r.valid_from
                      ? `${fmt.date(r.valid_from)} – ${r.valid_to ? fmt.date(r.valid_to) : "open"}`
                      : "Always"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
      {adding && (
        <FormModal
          title="Add rate"
          initial={{
            klass: "",
            role: "",
            location: "",
            currency: "GBP",
            day_rate: "",
            cost_per_day: "",
            valid_from: "",
            valid_to: "",
          }}
          fields={[
            { key: "klass", label: "Class" },
            { key: "role", label: "Role *" },
            { key: "location", label: "Location *" },
            { key: "currency", label: "Currency *" },
            { key: "day_rate", label: "Day rate *", type: "number" },
            { key: "cost_per_day", label: "Cost per day", type: "number" },
            { key: "valid_from", label: "Valid from", type: "date" },
            { key: "valid_to", label: "Valid to", type: "date" },
          ]}
          onClose={() => setAdding(false)}
          onSubmit={async (v) => {
            await api("/api/admin/rate-card", {
              method: "POST",
              body: {
                ...v,
                day_rate: num(v.day_rate),
                cost_per_day: num(v.cost_per_day),
                valid_from: v.valid_from || null,
                valid_to: v.valid_to || null,
              },
            });
            notify("Rate added");
            reload();
          }}
        />
      )}
      {costFor && (
        <FormModal
          title={`Day cost for ${costFor.role} (${costFor.klass || "no class"})`}
          initial={{ cost_per_day: "" }}
          fields={[
            {
              key: "cost_per_day",
              label: `Cost per day (${costFor.currency})`,
              type: "number",
            },
          ]}
          onClose={() => setCostFor(null)}
          onSubmit={async (v) => {
            await api(`/api/admin/rate-card/${costFor.id}`, {
              method: "PATCH",
              body: { cost_per_day: num(v.cost_per_day) },
            });
            notify("Day cost saved");
            reload();
          }}
        />
      )}
    </>
  );
}

// ---------------------------------------------------------------- employees
function Employees({ user, notify }) {
  const { data, error, loading, reload } = useApi("/api/admin/employees");
  const [adding, setAdding] = useState(false);
  return (
    <>
      {can(user, "editEmployees") && (
        <div className="row mb" style={{ justifyContent: "flex-end" }}>
          <button className="btn primary" onClick={() => setAdding(true)}>
            Add employee
          </button>
        </div>
      )}
      <ErrorNote error={error} />
      {loading ? (
        <Loading />
      ) : (
        <Card>
          <table className="tbl">
            <thead>
              <tr>
                <th>Code</th>
                <th>Name</th>
                <th>Designation</th>
                <th>Location</th>
                <th>Type</th>
                <th className="num">Cost / day</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {data.map((e) => (
                <tr key={e.id}>
                  <td>{e.code}</td>
                  <td>
                    {e.name}
                    {e.email && <div className="sub">{e.email}</div>}
                  </td>
                  <td>{e.designation}</td>
                  <td>{e.location}</td>
                  <td>{e.type}</td>
                  <td className="num">
                    {fmt.money(
                      e.cost_per_day,
                      e.currency === "GBP" ? "£" : `${e.currency} `,
                    )}
                  </td>
                  <td>
                    <Pill>{e.active ? "Active" : "Inactive"}</Pill>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
      {adding && (
        <FormModal
          title="Add employee"
          initial={{
            code: "",
            name: "",
            designation: "",
            location: "India",
            type: "Employee",
            cost_per_day: "",
            currency: "GBP",
            email: "",
            active: true,
          }}
          fields={[
            { key: "code", label: "Employee code *", placeholder: "TST1001" },
            { key: "name", label: "Name *" },
            { key: "designation", label: "Designation" },
            {
              key: "location",
              label: "Location *",
              options: ["India", "UK", "USA"],
            },
            { key: "type", label: "Type", options: ["Employee", "Contractor"] },
            { key: "cost_per_day", label: "Cost per day *", type: "number" },
            {
              key: "currency",
              label: "Currency",
              options: ["GBP", "INR", "USD", "EUR"],
            },
            { key: "email", label: "Email", type: "email" },
            { key: "active", label: "Active", type: "checkbox" },
          ]}
          onClose={() => setAdding(false)}
          onSubmit={async (v) => {
            await api("/api/admin/employees", {
              method: "POST",
              body: { ...v, cost_per_day: num(v.cost_per_day) ?? -1 },
            });
            notify(`${v.code.toUpperCase()} added`);
            reload();
          }}
        />
      )}
    </>
  );
}

// ---------------------------------------------------------------- billing entities, FX, budgets
function Billing() {
  const { data, error, loading } = useApi("/api/admin/billing-entities");
  if (loading) return <Loading />;
  return (
    <>
      <ErrorNote error={error} />
      <Card>
        <table className="tbl">
          <thead>
            <tr>
              <th>Billing entity</th>
              <th>Country</th>
              <th>Currency</th>
              <th>Tax</th>
              <th className="num">Rate</th>
            </tr>
          </thead>
          <tbody>
            {data.map((b) => (
              <tr key={b.id}>
                <td>{b.name}</td>
                <td>{b.country}</td>
                <td>{b.currency}</td>
                <td>{b.tax_name}</td>
                <td className="num">{b.tax_rate}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </>
  );
}

function Fx({ user, notify }) {
  const { data, error, loading, reload } = useApi("/api/admin/fx-rates");
  const [adding, setAdding] = useState(false);
  return (
    <>
      <div className="row mb">
        <p className="muted small grow" style={{ margin: 0 }}>
          Exchange rates used to report every currency in GBP.
        </p>
        {can(user, "editFx") && (
          <button className="btn primary" onClick={() => setAdding(true)}>
            Add FX rate
          </button>
        )}
      </div>
      <ErrorNote error={error} />
      {loading ? (
        <Loading />
      ) : (
        <Card>
          <table className="tbl">
            <thead>
              <tr>
                <th>Currency</th>
                <th className="num">1 unit in GBP</th>
                <th>Valid from</th>
              </tr>
            </thead>
            <tbody>
              {data.map((f) => (
                <tr key={f.id}>
                  <td>{f.currency}</td>
                  <td className="num">{f.rate_to_gbp}</td>
                  <td>{fmt.date(f.valid_from)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
      {adding && (
        <FormModal
          title="Add FX rate"
          initial={{
            currency: "",
            rate_to_gbp: "",
            valid_from: new Date().toISOString().slice(0, 10),
          }}
          fields={[
            { key: "currency", label: "Currency *", placeholder: "USD" },
            { key: "rate_to_gbp", label: "1 unit in GBP *", type: "number" },
            { key: "valid_from", label: "Valid from *", type: "date" },
          ]}
          onClose={() => setAdding(false)}
          onSubmit={async (v) => {
            await api("/api/admin/fx-rates", {
              method: "POST",
              body: { ...v, rate_to_gbp: num(v.rate_to_gbp) },
            });
            notify("FX rate added");
            reload();
          }}
        />
      )}
    </>
  );
}

function Budgets() {
  const { data, error, loading } = useApi("/api/admin/budgets");
  if (loading) return <Loading />;
  return (
    <>
      <ErrorNote error={error} />
      <Card>
        <table className="tbl">
          <thead>
            <tr>
              <th>Account</th>
              <th>Year</th>
              <th className="num">Revenue</th>
              <th className="num">Cost</th>
              <th className="num">Margin</th>
            </tr>
          </thead>
          <tbody>
            {data.map((b) => (
              <tr key={b.id}>
                <td>{b.account}</td>
                <td>{b.year}</td>
                <td className="num">{fmt.money(b.revenue)}</td>
                <td className="num">{fmt.money(b.cost)}</td>
                <td className="num">{b.margin}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </>
  );
}

// ---------------------------------------------------------------- client names
function ClientNames({ notify }) {
  const { data, error, loading, reload } = useApi("/api/admin/client-names");
  const accounts = useApi("/api/accounts");
  const [alias, setAlias] = useState("");
  const [accountId, setAccountId] = useState("");
  const [formError, setFormError] = useState("");
  async function add(e) {
    e.preventDefault();
    setFormError("");
    try {
      await api("/api/admin/client-names", {
        method: "POST",
        body: { alias, account_id: Number(accountId) },
      });
      notify(`'${alias}' added`);
      setAlias("");
      reload();
    } catch (err) {
      setFormError(err.message);
    }
  }
  async function remove(id) {
    await api(`/api/admin/client-names/${id}`, { method: "DELETE" });
    reload();
  }
  return (
    <>
      <p className="muted small" style={{ marginTop: 0 }}>
        Other names a client uses in timesheets and job-code maps. Each name
        points to exactly one account.
      </p>
      <Card pad className="mb">
        <form className="row wrap" onSubmit={add}>
          <input
            className="input"
            placeholder="Client name, e.g. Vertex Group"
            value={alias}
            onChange={(e) => setAlias(e.target.value)}
            required
            style={{ width: 260 }}
          />
          <select
            className="input"
            value={accountId}
            onChange={(e) => setAccountId(e.target.value)}
            required
          >
            <option value="">Account…</option>
            {accounts.data?.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name}
              </option>
            ))}
          </select>
          <button className="btn primary">Add client name</button>
        </form>
        {formError && <div className="error-text mt">{formError}</div>}
      </Card>
      <ErrorNote error={error} />
      {loading ? (
        <Loading />
      ) : (
        <Card>
          <table className="tbl">
            <thead>
              <tr>
                <th>Client name</th>
                <th>Account</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {data.length === 0 && (
                <Empty colSpan={3}>No client names yet</Empty>
              )}
              {data.map((a) => (
                <tr key={a.id}>
                  <td>{a.alias}</td>
                  <td>{a.account}</td>
                  <td className="num">
                    <button
                      className="btn sm danger"
                      onClick={() => remove(a.id)}
                    >
                      Remove
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </>
  );
}

// ---------------------------------------------------------------- users
function Users({ notify }) {
  const { data, error, loading, reload } = useApi("/api/users");
  const opts = useApi("/api/users/options");
  const [editing, setEditing] = useState(null);
  const fields = [
    { key: "name", label: "Name *" },
    { key: "email", label: "Email *", type: "email" },
    { key: "role", label: "Role", options: opts.data?.roles || [] },
    {
      key: "title",
      label: "Title (drives reconciliation sign-off)",
      options: ["", ...(opts.data?.titles || [])],
    },
    { key: "password", label: "Password (set / reset)", type: "password" },
    {
      key: "phone",
      label: "Phone for the dialer (rings first)",
      placeholder: "+91 98xxxxxxxx",
    },
    { key: "active", label: "Active", type: "checkbox" },
  ];
  return (
    <>
      <div className="row mb" style={{ justifyContent: "flex-end" }}>
        <button
          className="btn primary"
          onClick={() =>
            setEditing({
              name: "",
              email: "",
              role: "pmo",
              title: "",
              password: "",
              phone: "",
              active: true,
            })
          }
        >
          Add user
        </button>
      </div>
      <ErrorNote error={error} />
      {loading ? (
        <Loading />
      ) : (
        <Card>
          <table className="tbl">
            <thead>
              <tr>
                <th>Name</th>
                <th>Email</th>
                <th>Role</th>
                <th>Title</th>
                <th>Phone (dialer)</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {data.map((u) => (
                <tr
                  key={u.id}
                  className="click"
                  onClick={() => setEditing({ ...u, password: "" })}
                  title="Edit user"
                >
                  <td>{u.name}</td>
                  <td>{u.email}</td>
                  <td>{u.role}</td>
                  <td>{u.title}</td>
                  <td>{u.phone}</td>
                  <td>
                    <Pill>{u.active ? "Active" : "Inactive"}</Pill>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
      {editing && (
        <FormModal
          title={editing.id ? "Edit user" : "Add user"}
          initial={editing}
          fields={fields}
          onClose={() => setEditing(null)}
          onSubmit={async (v) => {
            const body = { ...v, password: v.password || null };
            if (editing.id)
              await api(`/api/users/${editing.id}`, { method: "PUT", body });
            else await api("/api/users", { method: "POST", body });
            notify(editing.id ? "User updated" : `${v.name} added`);
            reload();
          }}
        />
      )}
    </>
  );
}

// ---------------------------------------------------------------- audit log
function Audit() {
  const { data, error, loading } = useApi("/api/admin/audit");
  if (loading) return <Loading />;
  return (
    <>
      <ErrorNote error={error} />
      <Card>
        <table className="tbl">
          <thead>
            <tr>
              <th>When</th>
              <th>User</th>
              <th>Action</th>
              <th>Entity</th>
              <th>Detail</th>
            </tr>
          </thead>
          <tbody>
            {data.length === 0 && <Empty colSpan={5}>No activity yet</Empty>}
            {data.map((a) => (
              <tr key={a.id}>
                <td style={{ whiteSpace: "nowrap" }}>{fmt.dateTime(a.at)}</td>
                <td>{a.user}</td>
                <td>
                  {a.action === "upload refused" ? (
                    <Pill tone="red">upload refused</Pill>
                  ) : (
                    a.action
                  )}
                </td>
                <td>
                  {a.entity}
                  {a.entity_id ? ` #${a.entity_id}` : ""}
                </td>
                <td>
                  <code style={{ wordBreak: "break-word" }}>
                    {JSON.stringify(a.detail)}
                  </code>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </>
  );
}
