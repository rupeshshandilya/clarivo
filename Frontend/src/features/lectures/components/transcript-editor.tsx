"use client";

import { useState } from "react";
import { lectureApi } from "@/features/lectures/api";
import type { TranscriptSegment } from "@/features/lectures/types";
import { formatTimestamp } from "@/lib/format";

type TranscriptEditorProps = {
  teacherId: string;
  lectureId: string;
};

export function TranscriptEditor({ teacherId, lectureId }: TranscriptEditorProps) {
  const [segments, setSegments] = useState<TranscriptSegment[]>();
  const [nextSegmentIndex, setNextSegmentIndex] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);
  const [savingId, setSavingId] = useState<string>();
  const [error, setError] = useState<string>();

  async function load(afterSegmentIndex?: number) {
    setLoading(true);
    setError(undefined);
    try {
      const page = await lectureApi.transcript(teacherId, lectureId, afterSegmentIndex);
      setSegments((current) => (afterSegmentIndex === undefined ? page.segments : [...(current ?? []), ...page.segments]));
      setNextSegmentIndex(page.next_segment_index);
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : "Transcript could not be loaded.");
    } finally {
      setLoading(false);
    }
  }

  async function save(segment: TranscriptSegment, text: string) {
    const trimmed = text.trim();
    if (!trimmed || trimmed === segment.text) return;
    setSavingId(segment.id);
    setError(undefined);
    try {
      const updated = await lectureApi.updateTranscriptSegment(
        teacherId,
        lectureId,
        segment.id,
        trimmed,
      );
      setSegments((current) => current?.map((item) => (item.id === updated.id ? updated : item)));
    } catch (saveError) {
      setError(saveError instanceof Error ? saveError.message : "Transcript could not be saved.");
    } finally {
      setSavingId(undefined);
    }
  }

  if (!segments) {
    return (
      <div className="mt-4 border-t border-[#edf0f5] pt-4">
        <button
          type="button"
          onClick={() => void load()}
          disabled={loading}
          className="min-h-10 rounded-xl border border-[#cbd5e5] px-4 text-sm font-semibold text-[#335cff] hover:bg-[#f3f6ff] disabled:cursor-wait disabled:opacity-60"
        >
          {loading ? "Loading transcript…" : "Review transcript"}
        </button>
        {error ? <p role="alert" className="mt-2 text-xs text-[#b72f2f]">{error}</p> : null}
      </div>
    );
  }

  return (
    <section className="mt-4 border-t border-[#edf0f5] pt-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-bold text-[#172033]">Transcript review</h3>
          <p className="mt-1 text-xs text-[#68748a]">Correct a segment, then save it. New tutor questions use the corrected text.</p>
        </div>
        <button type="button" onClick={() => setSegments(undefined)} className="text-xs font-semibold text-[#68748a] hover:text-[#335cff]">Hide</button>
      </div>
      {segments.length === 0 ? <p className="mt-3 text-sm text-[#68748a]">Transcript is not available until processing finishes.</p> : (
        <div className="mt-3 grid max-h-96 gap-3 overflow-y-auto pr-1">
          {segments.map((segment) => <TranscriptRow key={segment.id} segment={segment} saving={savingId === segment.id} onSave={save} />)}
        </div>
      )}
      {nextSegmentIndex !== null ? <button type="button" onClick={() => void load(nextSegmentIndex)} disabled={loading} className="mt-3 text-sm font-semibold text-[#335cff] disabled:opacity-60">{loading ? "Loading…" : "Load more"}</button> : null}
      {error ? <p role="alert" className="mt-2 text-xs text-[#b72f2f]">{error}</p> : null}
    </section>
  );
}

function TranscriptRow({ segment, saving, onSave }: { segment: TranscriptSegment; saving: boolean; onSave: (segment: TranscriptSegment, text: string) => Promise<void> }) {
  const [text, setText] = useState(segment.text);
  const changed = text.trim() !== segment.text;

  return (
    <div className="rounded-xl bg-[#f5f7fb] p-3">
      <div className="mb-2 flex items-center justify-between gap-3 text-xs font-semibold text-[#68748a]"><span>{formatTimestamp(Math.floor(segment.start_seconds))} – {formatTimestamp(Math.floor(segment.end_seconds))}</span><button type="button" disabled={!changed || saving} onClick={() => void onSave(segment, text)} className="text-[#335cff] disabled:opacity-40">{saving ? "Saving…" : "Save"}</button></div>
      <textarea value={text} onChange={(event) => setText(event.target.value)} rows={3} className="w-full resize-y rounded-lg border border-[#d5ddea] bg-white p-2 text-sm leading-5 text-[#172033] outline-none focus:border-[#335cff]" aria-label={`Transcript at ${formatTimestamp(Math.floor(segment.start_seconds))}`} />
    </div>
  );
}
