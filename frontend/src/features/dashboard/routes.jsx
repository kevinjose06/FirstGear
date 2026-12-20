import DashboardPage from "./DashboardPage";

export const routes = [
  { path: "/dashboard", element: <DashboardPage />, roles: ["owner", "staff"] },
];

export const nav = [
  { label: "Dashboard", path: "/dashboard", roles: ["owner"] },
];
