import BillingPage from "./BillingPage";

export const routes = [
  { path: "/billing", element: <BillingPage />, roles: ["staff", "owner"] },
];

export const nav = [
  { label: "Billing", path: "/billing", roles: ["staff", "owner"] },
];
