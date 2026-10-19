export type Student = {
  id: string;
  display_name: string;
  email: string | null;
  institution_name: string | null;
  education_level: string | null;
  preferred_language: "english" | "hindi" | "hinglish";
  explanation_style: "simple" | "example" | "step_by_step" | "analogy" | "visual";
  created_at: string;
  updated_at: string;
};

export type Teacher = {
  id: string;
  display_name: string;
  email: string | null;
  institution_name: string;
  institution_type: "school" | "coaching_center" | "institute" | "university";
  created_at: string;
  updated_at: string;
};
