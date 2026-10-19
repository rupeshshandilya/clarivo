export type AnalyticsOverview = {
  teacher_id: string;
  courses: number;
  lectures: number;
  published_lectures: number;
  processing_lectures: number;
  total_questions: number;
  total_students: number;
};

export type StudentProgressSummary = {
  active_students: number;
  lecture_completions: number;
  understanding_checks: number;
  correct_check_rate: number | null;
};
