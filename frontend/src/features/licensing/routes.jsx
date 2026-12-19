import LicenceBoard from "./LicenceBoard";
import MyLicence from "./MyLicence";

export const routes = [
  { path: "/licensing", element: <LicenceBoard />, roles: ["staff", "owner"] },
  { path: "/my-licence", element: <MyLicence />, roles: ["learner", "parent"] },
];

export const nav = [
  { label: "Licence board", path: "/licensing", roles: ["staff", "owner"] },
  { label: "My licence", path: "/my-licence", roles: ["learner", "parent"] },
];
