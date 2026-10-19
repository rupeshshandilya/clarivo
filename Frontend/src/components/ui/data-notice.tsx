type DataNoticeProps = {
  title: string;
  description: string;
  tone?: "neutral" | "error";
};

export function DataNotice({ title, description, tone = "neutral" }: DataNoticeProps) {
  const color = tone === "error" ? "border-[#f2c8c8] bg-[#fff7f7]" : "border-[#dfe5ef] bg-white";

  return (
    <section className={`mt-8 rounded-2xl border p-6 sm:p-8 ${color}`} role={tone === "error" ? "alert" : undefined}>
      <h2 className="text-lg font-bold text-[#172033]">{title}</h2>
      <p className="mt-2 max-w-2xl text-sm leading-6 text-[#68748a]">{description}</p>
    </section>
  );
}
