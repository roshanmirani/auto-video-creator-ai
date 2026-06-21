"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Film, History, LayoutDashboard, LogOut, Plus } from "lucide-react";
import { useAuthStore } from "@/lib/auth-store";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/dashboard/history", label: "History", icon: History },
];

export function DashboardShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, logout } = useAuthStore();

  function handleLogout() {
    logout();
    router.push("/login");
  }

  return (
    <div className="flex min-h-screen bg-surface">
      {/* ---- Sidebar ---- */}
      <aside className="flex w-60 flex-col border-r border-surface-border px-4 py-6">
        <Link href="/dashboard" className="mb-8 flex items-center gap-2.5 px-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600">
            <Film className="h-4.5 w-4.5 text-white" strokeWidth={2.5} />
          </div>
          <span className="text-sm font-semibold leading-tight text-white">
            Auto Video
            <br />
            Creator AI
          </span>
        </Link>

        <Link href="/new-project" className="btn-primary mb-6 w-full">
          <Plus className="h-4 w-4" />
          New project
        </Link>

        <nav className="flex-1 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition ${
                  active
                    ? "bg-brand-600/15 text-brand-300"
                    : "text-zinc-400 hover:bg-white/5 hover:text-zinc-200"
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="border-t border-surface-border pt-4">
          <div className="mb-3 px-2">
            <div className="truncate text-sm font-medium text-zinc-200">
              {user?.full_name || user?.email}
            </div>
            <div className="text-xs capitalize text-zinc-500">{user?.plan} plan</div>
          </div>
          <button
            onClick={handleLogout}
            className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium text-zinc-400 transition hover:bg-white/5 hover:text-zinc-200"
          >
            <LogOut className="h-4 w-4" />
            Log out
          </button>
        </div>
      </aside>

      {/* ---- Main content ---- */}
      <div className="flex-1 overflow-y-auto">{children}</div>
    </div>
  );
}
