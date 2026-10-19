export type LectureStatus =
  | "draft"
  | "uploaded"
  | "queued"
  | "processing"
  | "ready"
  | "failed"
  | "published";

export type Lecture = {
  id: string;
  teacher_id: string;
  course_id: string;
  title: string;
  description: string | null;
  status: LectureStatus;
  original_filename: string | null;
  video_content_type: string | null;
  video_size_bytes: number | null;
  duration_seconds: number | null;
  processing_progress: number;
  processing_error: string | null;
  processing_started_at: string | null;
  published_at: string | null;
  created_at: string;
  updated_at: string;
};

export type ProcessingStatus = {
  lecture_id: string;
  status: LectureStatus;
  progress: number;
  error: string | null;
  started_at: string | null;
  estimated_remaining_seconds: number | null;
};

export type TranscriptSegment = {
  id: string;
  segment_index: number;
  start_seconds: number;
  end_seconds: number;
  text: string;
  language: string | null;
};

export type TranscriptPage = {
  segments: TranscriptSegment[];
  next_segment_index: number | null;
};

export type Course = {
  id: string;
  teacher_id: string;
  title: string;
  subject: string;
  level: string | null;
  description: string | null;
  created_at: string;
  updated_at: string;
};

export type LectureCreate = {
  course_id: string;
  title: string;
  description?: string;
};
