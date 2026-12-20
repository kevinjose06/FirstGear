import PlatformAdminPage from "./PlatformAdminPage";

export const routes = [
  { path: "/admin", element: <PlatformAdminPage />, roles: ["owner", "staff"] },
];

export const nav = [
  { label: "Staff Management", path: "/admin", roles: ["owner", "staff"] },
];
