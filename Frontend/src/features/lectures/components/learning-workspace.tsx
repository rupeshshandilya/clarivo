"use client";

import { useRef, useState } from "react";
import { lectureApi } from "@/features/lectures/api";
import type { Lecture } from "@/features/lectures/types";
import { progressApi } from "@/features/progress/api";
import type { LectureProgress } from "@/features/progress/types";
import { TutorPanel } from "@/features/tutoring/components/tutor-panel";
import { LecturePlayer } from "./lecture-player";

type LearningWorkspaceProps = {
  studentId: string;
  lecture: Lecture;
  initialProgress?: LectureProgress;
};

export function LearningWorkspace({ studentId, lecture, initialProgress }: LearningWorkspaceProps) {
  const [currentSecond, setCurrentSecond] = useState(initialProgress?.position_seconds ?? 0);
  const watchedSeconds = useRef(initialProgress?.watched_seconds ?? 0);
  const previousSecond = useRef(currentSecond);
  const lastSyncedSecond = useRef(currentSecond);
  const playbackUrl = lectureApi.playbackUrl(studentId, lecture.id);

  /**
   * Tracks meaningful playback movement and saves progress at bounded 15-second intervals.
   * Returns nothing; failed background writes are made eligible for a later retry.
   */
  function handleTimeUpdate(time: number) {
    const nextSecond = Math.max(0, Math.floor(time));
    if (nextSecond === previousSecond.current) return;

    const delta = nextSecond - previousSecond.current;
    if (delta > 0 && delta <= 5) watchedSeconds.current += delta;
    previousSecond.current = nextSecond;
    setCurrentSecond(nextSecond);

    if (Math.abs(nextSecond - lastSyncedSecond.current) < 15) return;
    lastSyncedSecond.current = nextSecond;
    void progressApi.update(studentId, lecture.id, {
      position_seconds: nextSecond,
      watched_seconds: watchedSeconds.current,
      completed: lecture.duration_seconds !== null && nextSecond >= lecture.duration_seconds - 10,
    }).catch(() => {
      lastSyncedSecond.current = previousSecond.current - 15;
    });
  }

  return (
    <div className="mt-7 grid min-w-0 gap-5 xl:grid-cols-[minmax(0,1.7fr)_minmax(20rem,0.8fr)]">
      <LecturePlayer
        source={playbackUrl}
        contentType={lecture.video_content_type ?? "video/mp4"}
        title={lecture.title}
        initialTime={initialProgress?.position_seconds}
        onTimeUpdate={handleTimeUpdate}
      />
      <TutorPanel studentId={studentId} lectureId={lecture.id} timestampSeconds={currentSecond} />
    </div>
  );
}
