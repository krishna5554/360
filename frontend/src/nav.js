// Left menu. `roles` limits a group or item; no roles means everyone.
export const NAV = [
  {
    key: "home",
    label: "Home",
    items: [
      { to: "/", label: "Dashboard" },
      { to: "/exceptions", label: "Exceptions", badge: "exceptions" },
      { to: "/approvals", label: "Approvals", badge: "approvals" },
    ],
  },
  {
    key: "sales",
    label: "Sales",
    items: [
      { to: "/deals", label: "Deals" },
      { to: "/accounts", label: "Accounts" },
    ],
  },
  {
    key: "activities",
    label: "Activities",
    items: [{ to: "/activities", label: "Calls & meetings" }],
  },
  {
    key: "pmo",
    label: "PMO",
    badge: "pmo",
    items: [
      { to: "/pmo/inbox", label: "PMO inbox" },
      { to: "/pmo/sows", label: "SOW tracker" },
      { to: "/pmo/pos", label: "Purchase orders" },
    ],
  },
  {
    key: "delivery",
    label: "Delivery & Billing",
    roles: ["admin", "pmo", "finance", "management"],
    items: [
      { to: "/delivery/timesheets", label: "Timesheets & recon" },
      { to: "/delivery/invoicing", label: "Invoicing" },
    ],
  },
  {
    key: "reports",
    label: "Reports",
    items: [
      { to: "/reports/pipeline", label: "Pipeline" },
      {
        to: "/reports/pnl",
        label: "P&L",
        roles: ["admin", "pmo", "finance", "management"],
      },
    ],
  },
  {
    key: "setup",
    label: "Setup",
    items: [
      { to: "/setup/integrations", label: "Integrations" },
      { to: "/setup/admin", label: "Admin" },
    ],
  },
];

export const visibleNav = (role) =>
  NAV.filter((g) => !g.roles || g.roles.includes(role)).map((g) => ({
    ...g,
    items: g.items.filter((i) => !i.roles || i.roles.includes(role)),
  }));
