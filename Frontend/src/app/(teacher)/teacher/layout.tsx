import { AppShell, type NavigationItem } from "@/components/layout/app-shell";

const navigation: NavigationItem[] = [
  { label: "Home", href: "/teacher", icon: "⌂" },
  { label: "Lectures", href: "/teacher/lectures", icon: "▤" },
  { label: "Upload", href: "/teacher/lectures/new", icon: "+" },
  { label: "Insights", href: "/teacher/insights", icon: "↗" },
];

export const dynamic = "force-dynamic";

export default function TeacherLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <AppShell role="Teacher" navigation={navigation}>{children}</AppShell>;
}
