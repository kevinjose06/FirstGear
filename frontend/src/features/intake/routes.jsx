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
  { label: "Overview & Profile", path: "/home", roles: ["learner", "parent"] },
  { label: "My Course", path: "/home?tab=course", roles: ["learner", "parent"] },
  { label: "Course Catalog", path: "/home?tab=catalog", roles: ["learner", "parent"] },
  { label: "Documents & LL", path: "/home?tab=documents", roles: ["learner", "parent"] },
  { label: "Billing & Invoices", path: "/home?tab=billing", roles: ["learner", "parent"] },
  { label: "Recent Activity", path: "/home?tab=activity", roles: ["learner", "parent"] },
];
