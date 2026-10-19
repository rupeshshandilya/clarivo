"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { lectureApi } from "@/features/lectures/api";
import type { LectureStatus } from "@/features/lectures/types";

type LectureLifecycleActionProps = {
  teacherId: string;
  lectureId: string;
  status: LectureStatus;
  progress: number;
  processingError: string | null;
};

const labels: Partial<Record<LectureStatus, string>> = {
  uploaded: "Start processing",
  failed: "Retry processing",
  ready: "Publish to students",
  published: "Unpublish",
};

function estimatedTimeRemaining(remainingSeconds: number | null) {
  if (remainingSeconds === null) return "Calculating an estimate…";
  if (remainingSeconds <= 0) return "Finishing soon";
  if (remainingSeconds < 90) return "About 1 minute remaining";
  if (remainingSeconds < 3600) {
    return `About ${Math.ceil(remainingSeconds / 60)} minutes remaining`;
  }
  const totalMinutes = Math.ceil(remainingSeconds / 60);
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;
  return minutes === 0
    ? `About ${hours}h remaining`
    : `About ${hours}h ${minutes}m remaining`;
}

export function LectureLifecycleAction({
  teacherId,
  lectureId,
  status,
  progress,
  processingError,
}: LectureLifecycleActionProps) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [processing, setProcessing] = useState({
    status,
    progress,
    error: processingError,
    estimatedRemainingSeconds: null as number | null,
  });
  const label = labels[processing.status];

  useEffect(() => {
    if (status !== "queued" && status !== "processing") return;
    let active = true;
    let timeout: number | undefined;

    async function refreshStatus() {
      let shouldPoll = true;
      try {
        const next = await lectureApi.processingStatus(teacherId, lectureId);
        if (!active) return;
        setProcessing({
          status: next.status,
          progress: next.progress,
          error: next.error,
          estimatedRemainingSeconds: next.estimated_remaining_seconds,
        });
        if (next.status !== "queued" && next.status !== "processing") {
          shouldPoll = false;
          router.refresh();
        }
      } catch {
        // Keep the last successful status; the next poll can recover.
      } finally {
        if (active && shouldPoll) timeout = window.setTimeout(refreshStatus, 5000);
      }
    }

    void refreshStatus();
    return () => {
      active = false;
      if (timeout !== undefined) window.clearTimeout(timeout);
    };
  }, [teacherId, lectureId, status, router]);

  if (!label) {
    if (processing.status === "queued" || processing.status === "processing") {
      const shownProgress = processing.status === "queued" ? 0 : processing.progress;
      return (
        <div className="grid w-full gap-2" aria-live="polite">
          <div className="flex items-center justify-between gap-3 text-xs font-semibold text-[#4f5b70]">
            <span>{processing.status === "queued" ? "Waiting for a worker" : "Processing video"}</span>
            <span>{shownProgress}%</span>
          </div>
          <div
            role="progressbar"
            aria-label="Lecture processing progress"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={shownProgress}
            className="h-2.5 overflow-hidden rounded-full bg-[#e8edf5]"
          >
            <div
              className={`h-full rounded-full bg-[#335cff] transition-[width] duration-500 ${processing.status === "queued" ? "animate-pulse" : ""}`}
              style={{ width: `${processing.status === "queued" ? 4 : shownProgress}%` }}
            />
          </div>
          <p className="text-xs text-[#68748a]">
            {processing.status === "queued"
              ? "Processing starts when a worker is available."
              : estimatedTimeRemaining(processing.estimatedRemainingSeconds)}
          </p>
          {processing.error ? <p className="text-xs text-[#b72f2f]">{processing.error}</p> : null}
        </div>
      );
    }
    if (processing.status === "draft") {
      return <p className="text-xs text-[#68748a]">Upload a recording to continue.</p>;
    }
    return null;
  }

  async function handleAction() {
    setBusy(true);
    setError("");
    try {
      if (processing.status === "uploaded") await lectureApi.queueProcessing(teacherId, lectureId);
      if (processing.status === "failed") await lectureApi.reprocess(teacherId, lectureId);
      if (processing.status === "ready") await lectureApi.publish(teacherId, lectureId);
      if (processing.status === "published") await lectureApi.unpublish(teacherId, lectureId);
      router.refresh();
    } catch (actionError) {
      setError(actionError instanceof Error ? actionError.message : "The lecture could not be updated.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid justify-items-start gap-2">
      <button
        type="button"
        disabled={busy}
        onClick={handleAction}
        className="min-h-10 rounded-xl border border-[#cbd5e5] px-4 text-sm font-semibold text-[#335cff] hover:bg-[#f3f6ff] disabled:cursor-wait disabled:opacity-60"
      >
        {busy ? "Updating…" : label}
      </button>
      {error ? <p role="alert" className="text-xs text-[#b72f2f]">{error}</p> : null}
    </div>
  );
}
