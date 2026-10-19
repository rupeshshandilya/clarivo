import { DataNotice } from "@/components/ui/data-notice";
import { PageHeading } from "@/components/ui/page-heading";
import { lectureApi } from "@/features/lectures/api";
import { LearningWorkspace } from "@/features/lectures/components/learning-workspace";
import { getActiveStudent } from "@/features/profiles/server";
import { progressApi } from "@/features/progress/api";
import { captureApi } from "@/lib/api/result";

export default async function LearnPage({ searchParams }: { searchParams: Promise<{ lectureId?: string }> }) {
  const result = await captureApi(async () => {
    const student = await getActiveStudent();
    if (!student) return null;

    const [{ lectureId }, lectures, progress] = await Promise.all([
      searchParams,
      lectureApi.listForStudent(student.id),
      progressApi.list(student.id),
    ]);
    const lecture = lectures.find((item) => item.id === lectureId) ?? lectures[0];
    return { student, lecture, progress };
  });

  if (!result.ok) return <DataNotice tone="error" title="Lecture data is unavailable" description="Start the FastAPI backend and reload this page." />;
  if (!result.data) return <DataNotice title="No student profile found" description="Create a student profile before opening a lecture." />;
  const { student, lecture, progress } = result.data;
  if (!lecture) {
    return (
      <>
        <PageHeading eyebrow="Lecture workspace" title="No lecture selected" description="A published lecture is required before learning can begin." />
        <DataNotice title="No published lectures" description="A teacher must upload a recording, complete processing, and publish the lecture first." />
      </>
    );
  }

  const savedProgress = progress.find((item) => item.lecture_id === lecture.id);
  return (
    <>
      <PageHeading eyebrow="Lecture workspace" title={lecture.title} description="The assistant saves each question with the current lecture timestamp." />
      <LearningWorkspace studentId={student.id} lecture={lecture} initialProgress={savedProgress} />
    </>
  );
}
