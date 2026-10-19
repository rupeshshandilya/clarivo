import "server-only";

import { profileApi } from "./api";

export async function getActiveStudent() {
  const configuredId = process.env.CLARIVO_DEFAULT_STUDENT_ID;
  if (configuredId) return profileApi.getStudent(configuredId);
  return (await profileApi.listStudents(1))[0] ?? null;
}

export async function getActiveTeacher() {
  const configuredId = process.env.CLARIVO_DEFAULT_TEACHER_ID;
  if (configuredId) return profileApi.getTeacher(configuredId);
  return (await profileApi.listTeachers(1))[0] ?? null;
}
