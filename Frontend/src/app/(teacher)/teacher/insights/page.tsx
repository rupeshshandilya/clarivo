import { DataNotice } from "@/components/ui/data-notice";
import { PageHeading } from "@/components/ui/page-heading";
import { StatCard } from "@/components/ui/stat-card";
import { analyticsApi } from "@/features/analytics/api";
import { getActiveTeacher } from "@/features/profiles/server";
import { captureApi } from "@/lib/api/result";

export default async function TeacherInsightsPage() {
  const result = await captureApi(async () => {
    const teacher = await getActiveTeacher();
    if (!teacher) return null;
    const [overview, studentProgress] = await Promise.all([
      analyticsApi.overview(teacher.id),
      analyticsApi.studentProgress(teacher.id),
    ]);
    return { overview, studentProgress };
  });

  if (!result.ok) return <DataNotice tone="error" title="Insights are unavailable" description="Start the FastAPI backend and reload this page." />;
  if (!result.data) return <DataNotice title="No teacher profile found" description="Create a teacher profile before viewing insights." />;
  const { overview, studentProgress } = result.data;
  return (
    <>
      <PageHeading eyebrow="Class analytics" title="Learning insights" description="Aggregated metrics protect individual student conversations." />
      <section aria-label="Class insights" className="mt-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Active students" value={String(studentProgress.active_students)} note="Students with learning activity" />
        <StatCard label="Completions" value={String(studentProgress.lecture_completions)} note="Completed lecture records" />
        <StatCard label="Understanding checks" value={String(studentProgress.understanding_checks)} note="Recorded comprehension checks" />
        <StatCard label="Questions" value={String(overview.total_questions)} note="Across published lectures" />
      </section>
      <DataNotice title="Detailed insights are preparing" description="Confusion hotspots and recommendations will populate when the backend AI workers begin producing aggregate events." />
    </>
  );
}
