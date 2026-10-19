const styles: Record<string, string> = {
  published: "bg-[#e9f8ef] text-[#197447]",
  ready: "bg-[#eef2ff] text-[#335cff]",
  processing: "bg-[#fff4da] text-[#966300]",
  queued: "bg-[#fff4da] text-[#966300]",
  uploaded: "bg-[#eef2ff] text-[#335cff]",
  failed: "bg-[#fff0f0] text-[#b72f2f]",
  draft: "bg-[#f0f2f5] text-[#5f6b7c]",
  answered: "bg-[#e9f8ef] text-[#197447]",
};

export function StatusBadge({ status }: { status: string }) {
  return (
    <span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold capitalize ${styles[status] ?? styles.draft}`}>
      {status.replaceAll("_", " ")}
    </span>
  );
}
