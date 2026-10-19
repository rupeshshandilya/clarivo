import Link from "next/link";
import { DataNotice } from "@/components/ui/data-notice";
import { PageHeading } from "@/components/ui/page-heading";
import { lectureApi } from "@/features/lectures/api";
import { getActiveStudent } from "@/features/profiles/server";
import { progressApi } from "@/features/progress/api";
import { captureApi } from "@/lib/api/result";
import { formatDate, formatTimestamp } from "@/lib/format";

export default async function ProgressPage() {
  const result = await captureApi(async () => {
    const student = await getActiveStudent();
    if (!student) return null;
    const [progress, lectures] = await Promise.all([
      progressApi.list(student.id),
      lectureApi.listForStudent(student.id),
    ]);
    return { progress, lectures };
  });

  if (!result.ok) return <DataNotice tone="error" title="Progress is unavailable" description="Start the FastAPI backend and reload this page." />;
  if (!result.data) return <DataNotice title="No student profile found" description="Create a student profile to track learning progress." />;
  const { progress, lectures } = result.data;
  const lectureById = new Map(lectures.map((lecture) => [lecture.id, lecture]));

  return (
    <>
      <PageHeading eyebrow="Learning analytics" title="Your progress" description="Resume positions and completion states are synchronized with the API." />
      {progress.length === 0 ? <DataNotice title="No progress recorded" description="Start a published lecture to create your first progress record." /> : (
        <section className="mt-8 grid gap-4 md:grid-cols-2">
          {progress.map((item) => (
            <article key={item.id} className="rounded-2xl border border-[#dfe5ef] bg-white p-5 sm:p-6">
              <p className="text-xs font-semibold uppercase tracking-[0.12em] text-[#335cff]">{item.completed ? "Completed" : "In progress"}</p>
              <h2 className="mt-2 text-lg font-bold text-[#172033]">{lectureById.get(item.lecture_id)?.title ?? "Lecture"}</h2>
              <p className="mt-2 text-sm text-[#68748a]">Resume at {formatTimestamp(item.position_seconds)} · {formatDate(item.last_watched_at)}</p>
              <Link href={`/student/learn?lectureId=${item.lecture_id}`} className="mt-5 inline-flex text-sm font-semibold text-[#335cff]">Continue →</Link>
            </article>
          ))}
        </section>
      )}
    </>
  );
}
