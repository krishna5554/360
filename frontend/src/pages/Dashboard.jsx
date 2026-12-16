import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { fmt } from "../api";
import { useAuth } from "../auth";
import {
  Card,
  ErrorNote,
  Kpi,
  Loading,
  PageHead,
  useApi,
} from "../components/ui";

const kFmt = (v) => (v >= 1000 ? `${Math.round(v / 1000)}k` : v);

function ChartTip({ active, payload, label, money = true }) {
  if (!active || !payload?.length) return null;
  return (
    <div
      className="card"
      style={{ padding: "8px 12px", boxShadow: "var(--shadow-lg)" }}
    >
      <div className="small muted">{label}</div>
      <div style={{ fontWeight: 600 }}>
        {money ? fmt.money(payload[0].value) : fmt.days(payload[0].value)}
      </div>
    </div>
  );
}

function SingleBars({ data, x, y, color = "#7b6cf0" }) {
  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart
        data={data}
        margin={{ top: 8, right: 8, left: 0, bottom: 0 }}
        barCategoryGap="18%"
      >
        <CartesianGrid vertical={false} stroke="#eef0f4" />
        <XAxis
          dataKey={x}
          tickLine={false}
          axisLine={{ stroke: "#d5d9e3" }}
          tick={{ fontSize: 12, fill: "#667085" }}
        />
        <YAxis
          tickFormatter={kFmt}
          tickLine={false}
          axisLine={false}
          tick={{ fontSize: 12, fill: "#667085" }}
          width={48}
        />
        <Tooltip
          content={<ChartTip />}
          cursor={{ fill: "rgba(47,111,222,0.06)" }}
        />
        <Bar dataKey={y} fill={color} radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}

export default function Dashboard() {
  const { user } = useAuth();
  const { data, error, loading } = useApi("/api/dashboard");
  if (loading) return <Loading />;
  if (error) return <ErrorNote error={error} />;
  const fin = data.financials;
  return (
    <>
      <PageHead
        title="Dashboard"
        subtitle={`Pipeline and delivery status${fin ? "" : " · company financials are visible to Management, Finance and PMO"}`}
      >
        <Link className="btn primary" to="/deals">
          Open deals
        </Link>
      </PageHead>
      <div className="kpis">
        <Kpi
          label="Open pipeline"
          value={fmt.money(data.open_pipeline)}
          sub={`${fmt.money(data.weighted_pipeline)} weighted`}
        />
        <Kpi label="Win rate" value={`${fmt.num(data.win_rate, 1)}%`} />
        <Kpi
          label="Closed-won awaiting PMO"
          value={data.awaiting_pmo}
          warn={data.awaiting_pmo > 0}
        />
        <Kpi
          label="POs awaiting client"
          value={data.pos_awaiting}
          warn={data.pos_awaiting > 0}
          sub={
            data.po_followups_overdue
              ? `${data.po_followups_overdue} follow-up(s) overdue`
              : undefined
          }
        />
      </div>
      {fin && (
        <div className="kpis">
          <Kpi label="Months approved" value={fin.approved_months} />
          <Kpi
            label="Months awaiting sign-off"
            value={fin.awaiting_signoff}
            warn={fin.awaiting_signoff > 0}
          />
          <Kpi
            label="Open reconciliation exceptions"
            value={fin.open_exceptions}
            warn={fin.open_exceptions > 0}
          />
          <Kpi
            label="Invoiceable (latest month built)"
            value={fmt.money(fin.by_month.at(-1)?.invoiceable)}
            sub={
              fin.by_month.length
                ? fmt.monthLong(fin.by_month.at(-1).month)
                : ""
            }
          />
        </div>
      )}
      <div className={fin ? "two" : ""}>
        <Card title="Pipeline by stage" pad>
          <SingleBars data={data.pipeline_by_stage} x="stage" y="value" />
        </Card>
        {fin && (
          <Card title="Invoiceable value by month" pad>
            <SingleBars
              data={fin.by_month.map((m) => ({
                ...m,
                label: fmt.month(m.month),
              }))}
              x="label"
              y="invoiceable"
              color="#2f6fde"
            />
          </Card>
        )}
      </div>
      {!fin && user.role === "sales" && (
        <p className="muted small mt">
          Delivery, billing and P&amp;L figures are not shown to the sales role.
        </p>
      )}
    </>
  );
}
