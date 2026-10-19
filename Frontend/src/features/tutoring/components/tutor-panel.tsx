"use client";

import { useEffect, useRef, useState } from "react";
import { tutoringApi } from "@/features/tutoring/api";
import type { Doubt } from "@/features/tutoring/types";
import { formatTimestamp } from "@/lib/format";

type TutorPanelProps = {
  studentId: string;
  lectureId: string;
  timestampSeconds: number;
};

export function TutorPanel({ studentId, lectureId, timestampSeconds }: TutorPanelProps) {
  const form = useRef<HTMLFormElement>(null);
  const [status, setStatus] = useState<"idle" | "saving" | "saved" | "error">("idle");
  const [doubt, setDoubt] = useState<Doubt>();
  const [errorMessage, setErrorMessage] = useState<string>();
  const doubtId = doubt?.id;
  const doubtStatus = doubt?.status;

  useEffect(() => {
    if (
      !doubtId ||
      (doubtStatus !== "queued" && doubtStatus !== "processing")
    ) {
      return;
    }

    const stream = new EventSource(tutoringApi.streamUrl(studentId, doubtId));
    stream.addEventListener("doubt", (event) => {
      setDoubt(JSON.parse((event as MessageEvent<string>).data) as Doubt);
    });
    stream.onerror = () => stream.close();
    return () => stream.close();
  }, [doubtId, doubtStatus, studentId]);

  async function askQuestion(formData: FormData) {
    const question = String(formData.get("question") ?? "").trim();
    if (!question) return;

    try {
      setStatus("saving");
      const savedDoubt = await tutoringApi.create(studentId, {
        lecture_id: lectureId,
        timestamp_seconds: timestampSeconds,
        question,
      });
      form.current?.reset();
      setDoubt(savedDoubt);
      setErrorMessage(undefined);
      setStatus("saved");
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Question could not be saved.");
      setStatus("error");
    }
  }

  return (
    <aside className="flex min-h-80 flex-col rounded-2xl border border-[#dfe5ef] bg-white p-5 shadow-[0_8px_30px_rgba(23,32,51,0.04)] sm:rounded-3xl sm:p-6 xl:max-h-[calc(100dvh-12rem)]">
      <div>
        <p className="text-xs font-semibold uppercase tracking-[0.15em] text-[#6c47e8]">Lecture assistant</p>
        <h2 className="mt-2 text-lg font-bold text-[#172033]">Ask about this moment</h2>
        <p className="mt-2 text-sm leading-6 text-[#68748a]">
          Current timestamp: {formatTimestamp(timestampSeconds)}. Answers use this frame, two minutes before, and three minutes after.
        </p>
      </div>
      <div className="my-5 flex-1 overflow-y-auto rounded-2xl bg-[#f5f7fb] p-4 text-sm leading-6 text-[#68748a]">
        {!doubt && !errorMessage
          ? "Ask a question about the paused moment to receive a transcript-grounded answer."
          : null}
        {doubt ? <p className="font-medium text-[#172033]">{doubt.question}</p> : null}
        {doubt?.status === "queued" || doubt?.status === "processing" ? (
          <>
            {doubt.answer ? <p className="mt-3 whitespace-pre-wrap">{doubt.answer}</p> : null}
            <p className="mt-3">{doubt.status === "queued" ? "Waiting for the tutor worker…" : "Preparing an answer from this lecture moment…"}</p>
          </>
        ) : null}
        {doubt?.status === "answered" ? (
          <p className="mt-3 whitespace-pre-wrap">{doubt.answer}</p>
        ) : null}
        {doubt?.status === "failed" ? (
          <p className="mt-3 text-[#b42318]">{doubt.answer_error || "Question could not be answered."}</p>
        ) : null}
        {errorMessage ? <p className="text-[#b42318]">{errorMessage}</p> : null}
      </div>
      <form ref={form} action={askQuestion} className="flex gap-2">
        <label htmlFor="question" className="sr-only">Ask a question</label>
        <input
          id="question"
          name="question"
          type="text"
          placeholder="What does this mean?"
          className="min-h-11 min-w-0 flex-1 rounded-xl border border-[#d5ddea] bg-white px-3 text-sm outline-none placeholder:text-[#96a0b2] focus:border-[#335cff]"
        />
        <button disabled={status === "saving"} type="submit" className="min-h-11 shrink-0 rounded-xl bg-[#335cff] px-4 text-sm font-semibold text-white hover:bg-[#2448d8] disabled:cursor-wait disabled:opacity-60">
          {status === "saving" ? "Saving…" : "Ask"}
        </button>
      </form>
    </aside>
  );
}
