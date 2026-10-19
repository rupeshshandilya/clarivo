import Link from "next/link";
import { RoleCard } from "@/components/ui/role-card";

export default function HomePage() {
  return (
    <main className="mx-auto flex min-h-dvh w-full max-w-6xl flex-col justify-center px-5 py-12 sm:px-8 lg:px-12">
      <div className="mb-10 max-w-3xl">
        <Link href="/" className="mb-8 inline-flex items-center gap-2 text-lg font-bold tracking-tight">
          <span className="grid size-9 place-items-center rounded-xl bg-[#335cff] text-sm text-white">C</span>
          Clarivo
        </Link>
        <p className="mb-3 text-sm font-semibold uppercase tracking-[0.18em] text-[#335cff]">
          AI learning companion
        </p>
        <h1 className="text-balance text-4xl font-bold tracking-[-0.04em] text-[#172033] sm:text-5xl lg:text-6xl">
          A clearer path from every lecture to real understanding.
        </h1>
        <p className="mt-5 max-w-2xl text-pretty text-base leading-7 text-[#68748a] sm:text-lg">
          Record, revisit, ask questions, and turn classroom content into focused learning.
        </p>
      </div>

      <section aria-label="Choose your workspace" className="grid gap-4 md:grid-cols-2">
        <RoleCard
          eyebrow="Student workspace"
          title="Continue learning"
          description="Watch lectures, ask timestamp-aware questions, and track revision progress."
          href="/student"
          accent="blue"
        />
        <RoleCard
          eyebrow="Teacher workspace"
          title="Manage teaching"
          description="Upload lectures, organize course content, and review class insights."
          href="/teacher"
          accent="violet"
        />
      </section>
    </main>
  );
}
