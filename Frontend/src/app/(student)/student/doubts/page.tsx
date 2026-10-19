import { DataNotice } from "@/components/ui/data-notice";
import { PageHeading } from "@/components/ui/page-heading";
import { StatusBadge } from "@/components/ui/status-badge";
import { getActiveStudent } from "@/features/profiles/server";
import { tutoringApi } from "@/features/tutoring/api";
import { captureApi } from "@/lib/api/result";
import { formatDate, formatTimestamp } from "@/lib/format";

export default async function DoubtsPage() {
  const result = await captureApi(async () => {
    const student = await getActiveStudent();
    if (!student) return null;
    return tutoringApi.list(student.id);
  });

  if (!result.ok) return <DataNotice tone="error" title="Question history is unavailable" description="Start the FastAPI backend and reload this page." />;
  if (!result.data) return <DataNotice title="No student profile found" description="Create a student profile to view question history." />;
  const doubts = result.data;
  return (
    <>
      <PageHeading eyebrow="Question history" title="Your doubts" description="Questions are saved immediately while AI answers are processed asynchronously." />
      {doubts.length === 0 ? <DataNotice title="No questions yet" description="Questions asked from the lecture workspace will appear here." /> : (
        <section className="mt-8 grid gap-4">
          {doubts.map((doubt) => (
            <article key={doubt.id} className="rounded-2xl border border-[#dfe5ef] bg-white p-5 sm:p-6">
              <div className="flex flex-wrap items-center gap-2"><StatusBadge status={doubt.status} /><span className="text-xs text-[#68748a]">At {formatTimestamp(doubt.timestamp_seconds)} · {formatDate(doubt.created_at)}</span></div>
              <h2 className="mt-4 font-semibold text-[#172033]">{doubt.question}</h2>
              <p className="mt-3 text-sm leading-6 text-[#68748a]">{doubt.answer ?? "Your question is queued for the AI worker."}</p>
            </article>
          ))}
        </section>
      )}
    </>
  );
}
