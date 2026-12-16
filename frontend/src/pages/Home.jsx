import { Link } from "react-router-dom";
import { fmt } from "../api";
import {
  Card,
  Empty,
  ErrorNote,
  Loading,
  PageHead,
  Pill,
  useApi,
} from "../components/ui";

const LABELS = {
  defaulters: "Timesheet defaulters",
  unmapped: "Unmapped job codes",
  not_approved: "Days not approved",
  missing_from_ctr: "On roster, missing from CTR",
  not_on_roster: "In CTR, not on roster",
  no_rate: "Days with no SOW rate",
};

export function Exceptions() {
  const { data, error, loading } = useApi("/api/exceptions");
  return (
    <>
      <PageHead
        title="Exceptions"
        subtitle="What stops each account's latest month from being signed off and invoiced."
      />
      <ErrorNote error={error} />
      {loading ? (
        <Loading />
      ) : (
        <Card>
          <div className="table-wrap">
            <table className="tbl">
              <thead>
                <tr>
                  <th>Account / month</th>
                  <th>Status</th>
                  {Object.values(LABELS).map((l) => (
                    <th key={l} className="num">
                      {l}
                    </th>
                  ))}
                  <th />
                </tr>
              </thead>
              <tbody>
                {data?.length === 0 && (
                  <Empty colSpan={9}>No reconciliations built yet</Empty>
                )}
                {data?.map((r) => (
                  <tr key={r.recon_id}>
                    <td>
                      <strong>{r.account}</strong>
                      <div className="sub">{fmt.monthLong(r.month)}</div>
                    </td>
                    <td>
                      <Pill>{r.status}</Pill>
                    </td>
                    {Object.keys(LABELS).map((k) => (
                      <td
                        key={k}
                        className="num"
                        style={{
                          color: r.counts[k] ? "var(--amber)" : "var(--faint)",
                          fontWeight: r.counts[k] ? 600 : 400,
                        }}
                      >
                        {r.counts[k] || 0}
                      </td>
                    ))}
                    <td>
                      <Link to={`/delivery/timesheets?recon=${r.recon_id}`}>
                        Open
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </>
  );
}

export function Approvals() {
  const { data, error, loading } = useApi("/api/approvals");
  return (
    <>
      <PageHead
        title="Approvals"
        subtitle="Reconciliations waiting for your sign-off level (SOW Lead → PMO Lead → PMO Head)."
      />
      <ErrorNote error={error} />
      {loading ? (
        <Loading />
      ) : (
        <Card>
          <table className="tbl">
            <thead>
              <tr>
                <th>Account / month</th>
                <th>Current status</th>
                <th>Your sign-off</th>
                <th className="num">Invoiceable</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {data?.length === 0 && (
                <Empty colSpan={5}>Nothing is waiting for you</Empty>
              )}
              {data?.map((r) => (
                <tr key={r.recon_id}>
                  <td>
                    <strong>{r.account}</strong>
                    <div className="sub">{fmt.monthLong(r.month)}</div>
                  </td>
                  <td>
                    <Pill>{r.status}</Pill>
                  </td>
                  <td>{r.next_status}</td>
                  <td className="num">{fmt.money(r.invoiceable)}</td>
                  <td>
                    <Link
                      className="btn sm"
                      to={`/delivery/timesheets?recon=${r.recon_id}`}
                    >
                      Review
                    </Link>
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
