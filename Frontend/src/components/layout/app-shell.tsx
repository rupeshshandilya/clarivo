import Link from "next/link";
import type { ReactNode } from "react";

export type NavigationItem = {
  label: string;
  href: string;
  icon: string;
};

type AppShellProps = {
  role: "Student" | "Teacher";
  navigation: NavigationItem[];
  children: ReactNode;
};

export function AppShell({ role, navigation, children }: AppShellProps) {
  return (
    <div className="min-h-dvh lg:grid lg:grid-cols-[16rem_minmax(0,1fr)]">
      <aside className="hidden border-r border-[#dfe5ef] bg-white lg:sticky lg:top-0 lg:flex lg:h-dvh lg:flex-col lg:p-6">
        <Brand role={role} />
        <nav aria-label={`${role} navigation`} className="mt-10 space-y-2">
          {navigation.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="flex min-h-11 items-center gap-3 rounded-xl px-3 text-sm font-medium text-[#4f5b70] transition hover:bg-[#eef2ff] hover:text-[#2448d8]"
            >
              <span aria-hidden="true">{item.icon}</span>
              {item.label}
            </Link>
          ))}
        </nav>
        <Link href="/" className="mt-auto text-sm font-medium text-[#68748a] hover:text-[#172033]">
          ← Switch workspace
        </Link>
      </aside>

      <div className="min-w-0">
        <header className="sticky top-0 z-20 flex min-h-16 items-center justify-between border-b border-[#dfe5ef] bg-white/90 px-5 backdrop-blur sm:px-8 lg:hidden">
          <Brand role={role} compact />
          <Link href="/" className="text-sm font-semibold text-[#335cff]">Switch</Link>
        </header>
        <main className="mx-auto w-full max-w-[96rem] px-5 pb-28 pt-7 sm:px-8 lg:px-10 lg:pb-10 lg:pt-10">
          {children}
        </main>
      </div>

      <nav
        aria-label={`${role} mobile navigation`}
        className="fixed inset-x-0 bottom-0 z-30 grid border-t border-[#dfe5ef] bg-white/95 px-2 pb-[max(0.5rem,env(safe-area-inset-bottom))] pt-2 shadow-[0_-8px_30px_rgba(23,32,51,0.08)] backdrop-blur lg:hidden"
        style={{ gridTemplateColumns: `repeat(${navigation.length}, minmax(0, 1fr))` }}
      >
        {navigation.map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className="flex min-h-12 flex-col items-center justify-center gap-1 rounded-xl px-1 text-[0.68rem] font-semibold text-[#68748a] hover:bg-[#eef2ff] hover:text-[#2448d8]"
          >
            <span aria-hidden="true" className="text-base">{item.icon}</span>
            <span className="max-w-full truncate">{item.label}</span>
          </Link>
        ))}
      </nav>
    </div>
  );
}

function Brand({ role, compact = false }: { role: string; compact?: boolean }) {
  return (
    <div className="flex items-center gap-3">
      <span className={`${compact ? "size-8" : "size-10"} grid place-items-center rounded-xl bg-[#335cff] text-sm font-bold text-white`}>
        C
      </span>
      <span>
        <span className="block font-bold leading-4 tracking-tight">Clarivo</span>
        <span className="text-xs text-[#68748a]">{role}</span>
      </span>
    </div>
  );
}
