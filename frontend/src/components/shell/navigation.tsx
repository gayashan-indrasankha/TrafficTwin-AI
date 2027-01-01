"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { pages } from "@/lib/navigation";
import { cn } from "@/lib/utils";

export function Navigation({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();

  return (
    <nav aria-label="Main navigation" className="space-y-1">
      {pages.map(({ href, title, icon: Icon }) => {
        const active = pathname === href || (href === "/scenario" && pathname.startsWith("/scenario/"));
        return (
          <Link
            key={href}
            href={href}
            aria-current={active ? "page" : undefined}
            onClick={onNavigate}
            className={cn(
              "flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-300",
              active ? "bg-blue-600 text-white" : "text-slate-300 hover:bg-slate-800 hover:text-white",
            )}
          >
            <Icon aria-hidden="true" className="size-4 shrink-0" />
            <span>{title}</span>
          </Link>
        );
      })}
    </nav>
  );
}
