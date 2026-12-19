import PlatformAdminPage from "./PlatformAdminPage";

export const routes = [
  { path: "/admin", element: <PlatformAdminPage />, roles: ["owner", "staff"] },
];

export const nav = [
  { label: "Admin & Audit", path: "/admin", roles: ["owner", "staff"] },
];
