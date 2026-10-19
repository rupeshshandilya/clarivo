export type DoubtStatus = "queued" | "processing" | "answered" | "failed";
export type UnderstandingStatus = "unreviewed" | "understood" | "needs_revision";

export type Doubt = {
  id: string;
  student_id: string;
  lecture_id: string;
  parent_doubt_id: string | null;
  timestamp_seconds: number;
  question: string;
  answer: string | null;
  answer_error: string | null;
  status: DoubtStatus;
  language: "english" | "hindi" | "hinglish";
  explanation_style: "simple" | "example" | "step_by_step" | "analogy" | "visual";
  understanding_status: UnderstandingStatus;
  selection_x: number | null;
  selection_y: number | null;
  selection_width: number | null;
  selection_height: number | null;
  created_at: string;
  updated_at: string;
};

export type DoubtCreate = {
  lecture_id: string;
  timestamp_seconds: number;
  question: string;
};
