import VehicleCareHome from "./VehicleCareHome";
import VehicleSummary from "./VehicleSummary";

export const routes = [
  { path: "/vehicle-care", element: <VehicleCareHome />, roles: ["staff", "owner"] },
  { path: "/vehicle-care/:vehicleId", element: <VehicleSummary />, roles: ["staff", "owner"] },
];

export const nav = [
  { label: "Vehicle care", path: "/vehicle-care", roles: ["staff", "owner"] },
];
