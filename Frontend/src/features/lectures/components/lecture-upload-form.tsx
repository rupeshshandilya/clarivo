"use client";

import { useRef, useState } from "react";
import { lectureApi } from "@/features/lectures/api";
import type { Course } from "@/features/lectures/types";

type UploadState = "idle" | "creating" | "uploading" | "queueing" | "complete" | "error";

export function LectureUploadForm({ teacherId, courses }: { teacherId: string; courses: Course[] }) {
  const [state, setState] = useState<UploadState>("idle");
  const [message, setMessage] = useState("");
  const pendingLectureId = useRef<string | null>(null);

  async function handleSubmit(formData: FormData) {
    const file = formData.get("video");
    if (!(file instanceof File) || file.size === 0) return;

    try {
      setMessage("");
      let lectureId = pendingLectureId.current;
      if (!lectureId) {
        setState("creating");
        const lecture = await lectureApi.create(teacherId, {
          course_id: String(formData.get("courseId")),
          title: String(formData.get("title")),
          description: String(formData.get("description") || "") || undefined,
        });
        lectureId = lecture.id;
        pendingLectureId.current = lecture.id;
      }
      setState("uploading");
      await lectureApi.uploadVideo(teacherId, lectureId, file);
      setState("queueing");
      await lectureApi.queueProcessing(teacherId, lectureId);
      pendingLectureId.current = null;
      setState("complete");
      setMessage("Lecture uploaded and queued for processing.");
    } catch (error) {
      setState("error");
      setMessage(error instanceof Error ? error.message : "The upload could not be completed.");
    }
  }

  const busy = state === "creating" || state === "uploading" || state === "queueing";
  const buttonLabel = {
    idle: "Upload and process",
    creating: "Creating lecture…",
    uploading: "Uploading video…",
    queueing: "Queueing processing…",
    complete: "Upload another lecture",
    error: "Try again",
  }[state];

  return (
    <form action={handleSubmit} className="mt-8 grid gap-5 rounded-3xl border border-[#dfe5ef] bg-white p-5 sm:p-8">
      <div className="grid gap-5 md:grid-cols-2">
        <label className="grid gap-2 text-sm font-semibold text-[#172033]">
          Course
          <select name="courseId" required className="min-h-11 rounded-xl border border-[#d5ddea] bg-white px-3 font-normal">
            {courses.map((course) => <option key={course.id} value={course.id}>{course.title} · {course.subject}</option>)}
          </select>
        </label>
        <label className="grid gap-2 text-sm font-semibold text-[#172033]">
          Lecture title
          <input name="title" required maxLength={240} className="min-h-11 rounded-xl border border-[#d5ddea] px-3 font-normal" placeholder="Newton's Laws" />
        </label>
      </div>
      <label className="grid gap-2 text-sm font-semibold text-[#172033]">
        Description <span className="font-normal text-[#7b879b]">(optional)</span>
        <textarea name="description" rows={4} className="resize-y rounded-xl border border-[#d5ddea] p-3 font-normal" placeholder="What students will learn" />
      </label>
      <label className="grid gap-2 text-sm font-semibold text-[#172033]">
        Recorded lecture
        <input name="video" type="file" required accept="video/mp4,video/quicktime,video/webm,video/x-matroska" className="min-h-12 min-w-0 rounded-xl border border-dashed border-[#b9c4d6] p-2 font-normal file:mr-3 file:rounded-lg file:border-0 file:bg-[#eef2ff] file:px-3 file:py-2 file:font-semibold file:text-[#335cff]" />
      </label>
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <p role="status" className={`text-sm ${state === "error" ? "text-[#b72f2f]" : "text-[#197447]"}`}>{message}</p>
        <button disabled={busy} className="min-h-11 rounded-xl bg-[#335cff] px-5 text-sm font-semibold text-white hover:bg-[#2448d8] disabled:cursor-wait disabled:opacity-60">{buttonLabel}</button>
      </div>
    </form>
  );
}
