type StatCardProps = {
  label: string;
  value: string;
  note: string;
};

export function StatCard({ label, value, note }: StatCardProps) {
  return (
    <article className="rounded-2xl border border-[#dfe5ef] bg-white p-5 shadow-[0_8px_30px_rgba(23,32,51,0.04)]">
      <p className="text-sm font-medium text-[#68748a]">{label}</p>
      <p className="mt-3 text-3xl font-bold tracking-tight text-[#172033]">{value}</p>
      <p className="mt-2 text-xs leading-5 text-[#7b879b]">{note}</p>
    </article>
  );
}
