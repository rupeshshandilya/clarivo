export type LectureProgress = {
  id: string;
  student_id: string;
  lecture_id: string;
  position_seconds: number;
  watched_seconds: number;
  completed: boolean;
  last_watched_at: string;
  created_at: string;
  updated_at: string;
};

export type ProgressUpdate = {
  position_seconds: number;
  watched_seconds: number;
  completed: boolean;
};
