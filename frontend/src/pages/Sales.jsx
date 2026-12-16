import { useState } from "react";
import { fmt } from "../api";
import {
  Card,
  ErrorNote,
  Loading,
  PageHead,
  Pill,
  Tabs,
  useApi,
} from "../components/ui";

const STAGE_TONE = {
  "Closed-Won": "green",
  "Closed-Lost": "red",
  Negotiation: "blue",
  Proposal: "violet",
};

export function Deals() {
  const { data, error, loading } = useApi("/api/deals");
  const [stage, setStage] = useState("open");
  const rows = (data || []).filter((d) =>
    stage === "all"
      ? true
      : stage === "open"
        ? !d.stage.startsWith("Closed")
        : d.stage.startsWith("Closed"),
  );
  return (
    <>
      <PageHead
        title="Deals"
        subtitle="Deals stay in Zoho CRM; this is a read-only copy (live CRM sync arrives in Release 4)."
      />
      <Tabs
        tabs={[
          { key: "open", label: "Open" },
          { key: "closed", label: "Closed" },
          { key: "all", label: "All" },
        ]}
        active={stage}
        onChange={setStage}
      />
      <ErrorNote error={error} />
      {loading ? (
        <Loading />
      ) : (
        <Card>
          <table className="tbl">
            <thead>
              <tr>
                <th>Deal</th>
                <th>Stage</th>
                <th className="num">Value</th>
                <th className="num">Probability</th>
                <th>Owner</th>
                <th>Close date</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((d) => (
                <tr key={d.id}>
                  <td>
                    <strong>{d.name}</strong>
                    <div className="sub">{d.account}</div>
                  </td>
                  <td>
                    <Pill tone={STAGE_TONE[d.stage]}>{d.stage}</Pill>
                  </td>
                  <td className="num">{fmt.money(d.value)}</td>
                  <td className="num">{d.probability}%</td>
                  <td>{d.owner}</td>
                  <td>{fmt.date(d.close_date)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </>
  );
}

export function Accounts() {
  const { data, error, loading } = useApi("/api/accounts");
  return (
    <>
      <PageHead
        title="Accounts"
        subtitle="Client accounts. Client names used in timesheets are managed under Admin → Client names."
      />
      <ErrorNote error={error} />
      {loading ? (
        <Loading />
      ) : (
        <Card>
          <table className="tbl">
            <thead>
              <tr>
                <th>Account</th>
                <th>Industry</th>
                <th>Owner</th>
                <th className="num">Open pipeline</th>
                <th className="num">SOWs</th>
              </tr>
            </thead>
            <tbody>
              {data.map((a) => (
                <tr key={a.id}>
                  <td>
                    <strong>{a.name}</strong>
                  </td>
                  <td>{a.industry}</td>
                  <td>{a.owner}</td>
                  <td className="num">{fmt.money(a.open_pipeline)}</td>
                  <td className="num">{a.sows}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </>
  );
}
