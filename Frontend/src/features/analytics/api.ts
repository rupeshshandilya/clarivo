import { apiClient } from "@/lib/api/client";
import type { AnalyticsOverview, StudentProgressSummary } from "./types";

export const analyticsApi = {
  overview: (teacherId: string) =>
    apiClient.get<AnalyticsOverview>(`/teachers/${teacherId}/analytics/overview`),
  studentProgress: (teacherId: string) =>
    apiClient.get<StudentProgressSummary>(
      `/teachers/${teacherId}/analytics/student-progress`,
    ),
};
