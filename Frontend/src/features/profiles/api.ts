import { apiClient } from "@/lib/api/client";
import { withQuery } from "@/lib/api/query";
import type { Student, Teacher } from "./types";

export const profileApi = {
  listStudents: (limit = 50) =>
    apiClient.get<Student[]>(withQuery("/students", { limit })),
  getStudent: (studentId: string) => apiClient.get<Student>(`/students/${studentId}`),
  listTeachers: (limit = 50) =>
    apiClient.get<Teacher[]>(withQuery("/teachers", { limit })),
  getTeacher: (teacherId: string) => apiClient.get<Teacher>(`/teachers/${teacherId}`),
};
