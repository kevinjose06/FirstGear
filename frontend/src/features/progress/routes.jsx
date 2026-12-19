import InstructorLessonNote from "./InstructorLessonNote";
import LearnerProgress from "./LearnerProgress";
import PracticeTest from "./PracticeTest";
import ReadinessList from "./ReadinessList";

export const routes = [
  { path: "/progress", element: <LearnerProgress />, roles: ["learner", "parent"] },
  { path: "/practice", element: <PracticeTest />, roles: ["learner"] },
  { path: "/readiness", element: <ReadinessList />, roles: ["staff", "owner", "instructor"] },
  { path: "/instructor/lesson/:lessonId/note", element: <InstructorLessonNote />, roles: ["instructor", "staff"] },
  { path: "/instructor/learners/:learnerId/progress", element: <LearnerProgress />, roles: ["instructor", "staff", "owner"] },
];

export const nav = [
  { label: "Progress", path: "/progress", roles: ["learner", "parent"] },
  { label: "Practice test", path: "/practice", roles: ["learner"] },
  { label: "Test readiness", path: "/readiness", roles: ["staff", "owner"] },
];
