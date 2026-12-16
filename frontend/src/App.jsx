import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth";
import Layout from "./components/Layout";
import { Loading } from "./components/ui";
import Admin from "./pages/Admin";
import Dashboard from "./pages/Dashboard";
import { Approvals, Exceptions } from "./pages/Home";
import Login from "./pages/Login";
import {
  Activities,
  Integrations,
  Invoicing,
  PipelineReport,
  PnlReport,
  PmoInbox,
  PurchaseOrders,
  SowTracker,
} from "./pages/Later";
import { Accounts, Deals } from "./pages/Sales";
import Timesheets from "./pages/Timesheets";

function Protected({ children, roles }) {
  const { user, ready } = useAuth();
  if (!ready) return <Loading />;
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role)) return <Navigate to="/" replace />;
  return children;
}

const DELIVERY = ["admin", "pmo", "finance", "management"];

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        element={
          <Protected>
            <Layout />
          </Protected>
        }
      >
        <Route index element={<Dashboard />} />
        <Route path="exceptions" element={<Exceptions />} />
        <Route path="approvals" element={<Approvals />} />
        <Route path="deals" element={<Deals />} />
        <Route path="accounts" element={<Accounts />} />
        <Route path="activities" element={<Activities />} />
        <Route path="pmo/inbox" element={<PmoInbox />} />
        <Route path="pmo/sows" element={<SowTracker />} />
        <Route path="pmo/pos" element={<PurchaseOrders />} />
        <Route
          path="delivery/timesheets"
          element={
            <Protected roles={DELIVERY}>
              <Timesheets />
            </Protected>
          }
        />
        <Route
          path="delivery/invoicing"
          element={
            <Protected roles={DELIVERY}>
              <Invoicing />
            </Protected>
          }
        />
        <Route path="reports/pipeline" element={<PipelineReport />} />
        <Route
          path="reports/pnl"
          element={
            <Protected roles={DELIVERY}>
              <PnlReport />
            </Protected>
          }
        />
        <Route path="setup/integrations" element={<Integrations />} />
        <Route path="setup/admin" element={<Admin />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
