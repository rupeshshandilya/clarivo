"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { lectureApi } from "@/features/lectures/api";

type LectureVideoDeleteActionProps = {
  teacherId: string;
  lectureId: string;
};

export function LectureVideoDeleteAction({ teacherId, lectureId }: LectureVideoDeleteActionProps) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function handleDelete() {
    const confirmed = window.confirm(
      "Delete this video? Its transcript and keyframes are removed, students lose access, and the lecture returns to draft.",
    );
    if (!confirmed) return;
    setBusy(true);
    setError("");
    try {
      await lectureApi.deleteVideo(teacherId, lectureId);
      router.refresh();
    } catch (deleteError) {
      setError(deleteError instanceof Error ? deleteError.message : "The video could not be deleted.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid justify-items-start gap-2">
      <button
        type="button"
        disabled={busy}
        onClick={handleDelete}
        className="min-h-10 rounded-xl border border-[#f0c9c9] px-4 text-sm font-semibold text-[#b72f2f] hover:bg-[#fff5f5] disabled:cursor-wait disabled:opacity-60"
      >
        {busy ? "Deleting…" : "Delete video"}
      </button>
      {error ? <p role="alert" className="text-xs text-[#b72f2f]">{error}</p> : null}
    </div>
  );
}
