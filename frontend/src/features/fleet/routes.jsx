import FleetPage from "./FleetPage";

export const routes = [
  { path: "/fleet", element: <FleetPage />, roles: ["staff", "owner"] },
];

export const nav = [
  { label: "Fleet & fines", path: "/fleet", roles: ["staff", "owner"] },
];
