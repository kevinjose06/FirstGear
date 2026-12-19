import BookLesson from "./BookLesson";
import MyLessons from "./MyLessons";
import InstructorToday from "./InstructorToday";
import TimetableBoard from "./TimetableBoard";

export const routes = [
  { path: "/book", element: <BookLesson />, roles: ["learner", "staff", "owner"] },
  { path: "/my-lessons", element: <MyLessons />, roles: ["learner", "parent"] },
  { path: "/instructor/today", element: <InstructorToday />, roles: ["instructor", "staff", "owner"] },
  { path: "/scheduling/board", element: <TimetableBoard />, roles: ["staff", "owner"] },
];

export const nav = [
  { label: "Book lesson", path: "/book", roles: ["learner"] },
  { label: "My lessons", path: "/my-lessons", roles: ["learner", "parent"] },
  { label: "Today's lessons", path: "/instructor/today", roles: ["instructor"] },
  { label: "Timetable board", path: "/scheduling/board", roles: ["staff", "owner"] },
];
