import Link from "next/link";
import { DataNotice } from "@/components/ui/data-notice";
import { PageHeading } from "@/components/ui/page-heading";
import { StatCard } from "@/components/ui/stat-card";
import { analyticsApi } from "@/features/analytics/api";
import { getActiveTeacher } from "@/features/profiles/server";
import { captureApi } from "@/lib/api/result";

export default async function TeacherDashboardPage() {
  const result = await captureApi(async () => {
    const teacher = await getActiveTeacher();
    if (!teacher) return null;
    const overview = await analyticsApi.overview(teacher.id);
    return { teacher, overview };
  });

  if (!result.ok) {
    return (
      <>
        <PageHeading eyebrow="Teacher dashboard" title="Teaching overview" description="Live teaching data from the Clarivo API." />
        <DataNotice tone="error" title="Teacher data is unavailable" description="Start the FastAPI backend and confirm NEXT_PUBLIC_API_BASE_URL, then reload this page." />
      </>
    );
  }

  if (!result.data) return <DataNotice title="No teacher profile found" description="Create a teacher through the API, or set CLARIVO_DEFAULT_TEACHER_ID in .env.local." />;
  const { teacher, overview } = result.data;
  return (
    <>
      <PageHeading eyebrow={`${teacher.institution_name} · Teacher dashboard`} title={`Welcome, ${teacher.display_name}`} description="Manage recorded lectures and see where students need more explanation." action={<Link href="/teacher/lectures/new" className="inline-flex min-h-11 items-center justify-center rounded-xl bg-[#335cff] px-5 text-sm font-semibold text-white hover:bg-[#2448d8]">Upload lecture</Link>} />
      <section aria-label="Teaching summary" className="mt-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Courses" value={String(overview.courses)} note="Subjects organized for teaching" />
        <StatCard label="Lectures" value={String(overview.lectures)} note={`${overview.published_lectures} currently published`} />
        <StatCard label="Processing" value={String(overview.processing_lectures)} note="Queued or actively processing" />
        <StatCard label="Student questions" value={String(overview.total_questions)} note={`${overview.total_students} participating students`} />
      </section>
    </>
  );
}
