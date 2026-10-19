import Link from "next/link";
import { DataNotice } from "@/components/ui/data-notice";
import { PageHeading } from "@/components/ui/page-heading";
import { StatusBadge } from "@/components/ui/status-badge";
import { lectureApi } from "@/features/lectures/api";
import { LectureLifecycleAction } from "@/features/lectures/components/lecture-lifecycle-action";
import { LecturePlayer } from "@/features/lectures/components/lecture-player";
import { LectureVideoDeleteAction } from "@/features/lectures/components/lecture-video-delete-action";
import { TranscriptEditor } from "@/features/lectures/components/transcript-editor";
import { getActiveTeacher } from "@/features/profiles/server";
import { captureApi } from "@/lib/api/result";
import { formatBytes, formatDate, formatDuration } from "@/lib/format";

export default async function TeacherLecturesPage() {
  const result = await captureApi(async () => {
    const teacher = await getActiveTeacher();
    if (!teacher) return null;
    return lectureApi.listForTeacher(teacher.id);
  });

  if (!result.ok) return <DataNotice tone="error" title="Lectures are unavailable" description="Start the FastAPI backend and reload this page." />;
  if (!result.data) return <DataNotice title="No teacher profile found" description="Create a teacher profile before managing lectures." />;
  const lectures = result.data;
  return (
    <>
      <PageHeading eyebrow="Content library" title="Lectures" description="Uploaded, processing, and published lecture metadata from the API." action={<Link href="/teacher/lectures/new" className="text-sm font-semibold text-[#335cff]">+ New lecture</Link>} />
      {lectures.length === 0 ? <DataNotice title="No lectures yet" description="Create your first lecture and upload its recording." /> : (
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          {lectures.map((lecture) => (
            <article key={lecture.id} className="min-w-0 rounded-2xl border border-[#dfe5ef] bg-white p-5 sm:p-6">
              <div className="flex flex-wrap items-start justify-between gap-3"><h2 className="min-w-0 break-words text-lg font-bold text-[#172033]">{lecture.title}</h2><StatusBadge status={lecture.status} /></div>
              <p className="mt-3 line-clamp-2 text-sm leading-6 text-[#68748a]">{lecture.description ?? "No description provided."}</p>
              {lecture.video_size_bytes !== null ? (
                <div className="mt-5">
                  <LecturePlayer title={`${lecture.title} preview`} source={lectureApi.teacherPlaybackUrl(lecture.teacher_id, lecture.id)} />
                </div>
              ) : null}
              <div className="mt-5 flex flex-wrap gap-x-4 gap-y-2 text-xs text-[#7b879b]"><span>{formatBytes(lecture.video_size_bytes)}</span><span>{formatDuration(lecture.duration_seconds)}</span><span>{formatDate(lecture.updated_at)}</span></div>
              <div className="mt-5 flex flex-wrap items-start justify-between gap-3 border-t border-[#edf0f5] pt-4">
                <LectureLifecycleAction
                  key={`${lecture.status}-${lecture.processing_progress}`}
                  teacherId={lecture.teacher_id}
                  lectureId={lecture.id}
                  status={lecture.status}
                  progress={lecture.processing_progress}
                  processingError={lecture.processing_error}
                />
                {lecture.video_size_bytes !== null && !["queued", "processing"].includes(lecture.status) ? (
                  <LectureVideoDeleteAction teacherId={lecture.teacher_id} lectureId={lecture.id} />
                ) : null}
              </div>
              {(lecture.status === "ready" || lecture.status === "published") ? <TranscriptEditor teacherId={lecture.teacher_id} lectureId={lecture.id} /> : null}
            </article>
          ))}
        </section>
      )}
    </>
  );
}
