import SimulatorPage from "./SimulatorPage";

export const routes = [
  { path: "/simulator", element: <SimulatorPage />, roles: ["staff", "owner", "learner"] },
];

export const nav = [];
