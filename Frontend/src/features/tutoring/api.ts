import { apiClient } from "@/lib/api/client";
import { withQuery } from "@/lib/api/query";
import { env } from "@/lib/config/env";
import type { Doubt, DoubtCreate } from "./types";

export const tutoringApi = {
  list: (studentId: string, limit = 50) =>
    apiClient.get<Doubt[]>(withQuery(`/students/${studentId}/doubts`, { limit })),
  create: (studentId: string, payload: DoubtCreate) =>
    apiClient.post<Doubt>(`/students/${studentId}/doubts`, payload),
  get: (studentId: string, doubtId: string) =>
    apiClient.get<Doubt>(`/students/${studentId}/doubts/${doubtId}`),
  streamUrl: (studentId: string, doubtId: string) =>
    `${env.apiBaseUrl}/students/${encodeURIComponent(studentId)}/doubts/${encodeURIComponent(doubtId)}/stream`,
  listRevision: (studentId: string, limit = 50) =>
    apiClient.get<Doubt[]>(withQuery(`/students/${studentId}/revision`, { limit })),
};
