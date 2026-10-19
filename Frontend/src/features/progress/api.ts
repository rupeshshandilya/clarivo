import { apiClient } from "@/lib/api/client";
import { withQuery } from "@/lib/api/query";
import type { LectureProgress, ProgressUpdate } from "./types";

export const progressApi = {
  list: (studentId: string, limit = 50) =>
    apiClient.get<LectureProgress[]>(
      withQuery(`/students/${studentId}/progress`, { limit }),
    ),
  update: (studentId: string, lectureId: string, payload: ProgressUpdate) =>
    apiClient.put<LectureProgress>(
      `/students/${studentId}/progress/${lectureId}`,
      payload,
    ),
};
