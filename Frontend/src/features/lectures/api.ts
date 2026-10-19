import { apiClient } from "@/lib/api/client";
import { withQuery } from "@/lib/api/query";
import { env } from "@/lib/config/env";
import type {
  Course,
  Lecture,
  LectureCreate,
  ProcessingStatus,
  TranscriptPage,
  TranscriptSegment,
} from "./types";

export const lectureApi = {
  listForStudent: (studentId: string, limit = 50) =>
    apiClient.get<Lecture[]>(withQuery(`/students/${studentId}/lectures`, { limit })),
  getForStudent: (studentId: string, lectureId: string) =>
    apiClient.get<Lecture>(`/students/${studentId}/lectures/${lectureId}`),
  playbackUrl: (studentId: string, lectureId: string) =>
    `${env.apiBaseUrl}/students/${encodeURIComponent(studentId)}/lectures/${encodeURIComponent(lectureId)}/video`,
  listCourses: (teacherId: string, limit = 50) =>
    apiClient.get<Course[]>(withQuery(`/teachers/${teacherId}/courses`, { limit })),
  listForTeacher: (teacherId: string, limit = 50) =>
    apiClient.get<Lecture[]>(withQuery(`/teachers/${teacherId}/lectures`, { limit })),
  teacherPlaybackUrl: (teacherId: string, lectureId: string) =>
    `${env.apiBaseUrl}/teachers/${encodeURIComponent(teacherId)}/lectures/${encodeURIComponent(lectureId)}/video`,
  create: (teacherId: string, payload: LectureCreate) =>
    apiClient.post<Lecture>(`/teachers/${teacherId}/lectures`, payload),
  uploadVideo: (teacherId: string, lectureId: string, file: File) => {
    const formData = new FormData();
    formData.append("video", file);
    return apiClient.putForm<Lecture>(
      `/teachers/${teacherId}/lectures/${lectureId}/video`,
      formData,
    );
  },
  deleteVideo: (teacherId: string, lectureId: string) =>
    apiClient.delete<Lecture>(`/teachers/${teacherId}/lectures/${lectureId}/video`),
  queueProcessing: (teacherId: string, lectureId: string) =>
    apiClient.post<Lecture>(`/teachers/${teacherId}/lectures/${lectureId}/process`),
  processingStatus: (teacherId: string, lectureId: string) =>
    apiClient.get<ProcessingStatus>(
      `/teachers/${teacherId}/lectures/${lectureId}/processing-status`,
    ),
  reprocess: (teacherId: string, lectureId: string) =>
    apiClient.post<Lecture>(`/teachers/${teacherId}/lectures/${lectureId}/reprocess`),
  publish: (teacherId: string, lectureId: string) =>
    apiClient.post<Lecture>(`/teachers/${teacherId}/lectures/${lectureId}/publish`),
  unpublish: (teacherId: string, lectureId: string) =>
    apiClient.post<Lecture>(`/teachers/${teacherId}/lectures/${lectureId}/unpublish`),
  transcript: (teacherId: string, lectureId: string, afterSegmentIndex?: number) =>
    apiClient.get<TranscriptPage>(
      withQuery(`/teachers/${teacherId}/lectures/${lectureId}/transcript`, {
        limit: 100,
        after_segment_index: afterSegmentIndex,
      }),
    ),
  updateTranscriptSegment: (
    teacherId: string,
    lectureId: string,
    segmentId: string,
    text: string,
  ) =>
    apiClient.patch<TranscriptSegment>(
      `/teachers/${teacherId}/lectures/${lectureId}/transcript/${segmentId}`,
      { text },
    ),
};
