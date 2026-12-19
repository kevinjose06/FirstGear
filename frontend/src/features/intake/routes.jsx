import EnquiriesPage from "./EnquiriesPage";
import LearnersPage from "./LearnersPage";
import LearnerProfilePage from "./LearnerProfilePage";
import EnrollmentWizard from "./EnrollmentWizard";
import LearnerHomePage from "./LearnerHomePage";

export const routes = [
  { path: "/enquiries", element: <EnquiriesPage />, roles: ["staff", "owner"] },
  { path: "/learners", element: <LearnersPage />, roles: ["staff", "owner"] },
  { path: "/learners/:id", element: <LearnerProfilePage />, roles: ["staff", "owner"] },
  { path: "/enroll/:learnerId", element: <EnrollmentWizard />, roles: ["staff", "owner"] },
  { path: "/home", element: <LearnerHomePage />, roles: ["learner", "parent"] },
];

export const nav = [
  { label: "Enquiries", path: "/enquiries", roles: ["staff", "owner"] },
  { label: "Learners", path: "/learners", roles: ["staff", "owner"] },
  { label: "Home", path: "/home", roles: ["learner", "parent"] },
];
