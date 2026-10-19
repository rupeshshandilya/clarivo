import Link from "next/link";
import { DataNotice } from "@/components/ui/data-notice";
import { PageHeading } from "@/components/ui/page-heading";
import { StatCard } from "@/components/ui/stat-card";
import { lectureApi } from "@/features/lectures/api";
import { getActiveStudent } from "@/features/profiles/server";
import { progressApi } from "@/features/progress/api";
import { tutoringApi } from "@/features/tutoring/api";
import { captureApi } from "@/lib/api/result";
import { formatDuration } from "@/lib/format";

export default async function StudentDashboardPage() {
  const result = await captureApi(async () => {
    const student = await getActiveStudent();
    if (!student) return null;

    const [lectures, progress, doubts] = await Promise.all([
      lectureApi.listForStudent(student.id),
      progressApi.list(student.id),
      tutoringApi.list(student.id),
    ]);
    return { student, lectures, progress, doubts };
  });

  if (!result.ok) {
    return (
      <>
        <PageHeading eyebrow="Student dashboard" title="Student workspace" description="Live learning data from the Clarivo API." />
        <DataNotice tone="error" title="Student data is unavailable" description="Start the FastAPI backend and confirm NEXT_PUBLIC_API_BASE_URL, then reload this page." />
      </>
    );
  }

  if (!result.data) {
    return (
      <>
        <PageHeading eyebrow="Student dashboard" title="Student workspace" description="Connect a student profile to begin learning." />
        <DataNotice title="No student profile found" description="Create a student through the API, or set CLARIVO_DEFAULT_STUDENT_ID in .env.local." />
      </>
    );
  }

  const { student, lectures, progress, doubts } = result.data;
  const completed = progress.filter((item) => item.completed).length;
  const needsRevision = doubts.filter((item) => item.understanding_status === "needs_revision").length;
  const progressByLecture = new Map(progress.map((item) => [item.lecture_id, item]));
  const nextLecture = lectures.find((lecture) => !progressByLecture.get(lecture.id)?.completed) ?? lectures[0];

  return (
    <>
      <PageHeading eyebrow="Student dashboard" title={`Welcome back, ${student.display_name}`} description="Continue your classes, revisit difficult moments, and keep your learning momentum." />
      <section aria-label="Learning summary" className="mt-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Available lectures" value={String(lectures.length)} note="Published lectures you can study" />
        <StatCard label="Completed" value={String(completed)} note={`${progress.length} lectures started`} />
        <StatCard label="Saved questions" value={String(doubts.length)} note="Automatically saved question history" />
        <StatCard label="Needs revision" value={String(needsRevision)} note="Questions marked for another look" />
      </section>
      {nextLecture ? (
        <section className="mt-8 rounded-3xl border border-[#dfe5ef] bg-white p-5 sm:p-7">
          <div className="flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.15em] text-[#6c47e8]">Continue learning</p>
              <h2 className="mt-2 text-xl font-bold text-[#172033]">{nextLecture.title}</h2>
              <p className="mt-2 text-sm text-[#68748a]">{formatDuration(nextLecture.duration_seconds)}</p>
            </div>
            <Link href={`/student/learn?lectureId=${nextLecture.id}`} className="inline-flex min-h-11 items-center justify-center rounded-xl bg-[#335cff] px-5 text-sm font-semibold text-white hover:bg-[#2448d8]">Open lecture</Link>
          </div>
        </section>
      ) : <DataNotice title="No published lectures" description="A teacher must upload a recording, complete processing, and publish the lecture before students can watch it." />}
    </>
  );
}
