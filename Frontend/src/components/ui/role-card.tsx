import Link from "next/link";

type RoleCardProps = {
  eyebrow: string;
  title: string;
  description: string;
  href: string;
  accent: "blue" | "violet";
};

const accents = {
  blue: "from-[#335cff] to-[#5b7cff]",
  violet: "from-[#6c47e8] to-[#916fff]",
};

export function RoleCard({ eyebrow, title, description, href, accent }: RoleCardProps) {
  return (
    <Link
      href={href}
      className="group rounded-3xl border border-[#dfe5ef] bg-white p-6 shadow-[0_16px_50px_rgba(23,32,51,0.06)] transition hover:-translate-y-1 hover:shadow-[0_20px_60px_rgba(23,32,51,0.1)] sm:p-8"
    >
      <div className={`mb-8 h-2 w-16 rounded-full bg-gradient-to-r ${accents[accent]}`} />
      <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[#68748a]">{eyebrow}</p>
      <h2 className="mt-2 text-2xl font-bold tracking-tight text-[#172033]">{title}</h2>
      <p className="mt-3 max-w-md leading-6 text-[#68748a]">{description}</p>
      <span className="mt-8 inline-flex items-center gap-2 font-semibold text-[#335cff]">
        Open workspace <span aria-hidden="true" className="transition group-hover:translate-x-1">→</span>
      </span>
    </Link>
  );
}
