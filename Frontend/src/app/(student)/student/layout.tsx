import { AppShell, type NavigationItem } from "@/components/layout/app-shell";

const navigation: NavigationItem[] = [
  { label: "Home", href: "/student", icon: "⌂" },
  { label: "Learn", href: "/student/learn", icon: "▶" },
  { label: "Doubts", href: "/student/doubts", icon: "?" },
  { label: "Progress", href: "/student/progress", icon: "↗" },
];

export const dynamic = "force-dynamic";

export default function StudentLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <AppShell role="Student" navigation={navigation}>{children}</AppShell>;
}
