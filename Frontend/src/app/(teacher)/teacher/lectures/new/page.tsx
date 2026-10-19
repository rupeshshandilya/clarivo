import { DataNotice } from "@/components/ui/data-notice";
import { PageHeading } from "@/components/ui/page-heading";
import { lectureApi } from "@/features/lectures/api";
import { LectureUploadForm } from "@/features/lectures/components/lecture-upload-form";
import { getActiveTeacher } from "@/features/profiles/server";
import { captureApi } from "@/lib/api/result";

export default async function UploadLecturePage() {
  const result = await captureApi(async () => {
    const teacher = await getActiveTeacher();
    if (!teacher) return null;
    const courses = await lectureApi.listCourses(teacher.id);
    return { teacher, courses };
  });

  if (!result.ok) return <DataNotice tone="error" title="Upload setup is unavailable" description="Start the FastAPI backend and reload this page." />;
  if (!result.data) return <DataNotice title="No teacher profile found" description="Create a teacher profile before uploading lectures." />;
  const { teacher, courses } = result.data;
  return (
    <>
      <PageHeading eyebrow="Lecture ingestion" title="Upload a lecture" description="Create metadata, stream the video to FastAPI, and queue processing in one workflow." />
      {courses.length === 0 ? <DataNotice title="Create a course first" description="A lecture must belong to a teacher-owned course. Create one through the teacher course API." /> : <LectureUploadForm teacherId={teacher.id} courses={courses} />}
    </>
  );
}
