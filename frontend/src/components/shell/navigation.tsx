"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { isActive, navigation } from "@/lib/navigation";
import { cn } from "@/lib/utils";

export function Navigation({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();
  return (
    <nav aria-label="Main navigation" className="space-y-5">
      {navigation.map((group) => (
        <div key={group.name}>
          <p className="mb-1.5 px-3 text-[0.8125rem] text-[#93a5a0]">{group.name}</p>
          <ul className="space-y-0.5">
            {group.pages.map(({ href, title, icon: Icon }) => {
              const active = isActive(href, pathname);
              return (
                <li key={href}>
                  <Link href={href} aria-current={active ? "page" : undefined} onClick={onNavigate}
                    className={cn(
                      "flex h-9 items-center gap-3 rounded-control px-3 text-[0.9375rem] font-medium transition-colors focus-visible:outline-white",
                      active ? "bg-[#00674f] font-bold text-white shadow-[inset_0_0_0_1.5px_#00674f,inset_0_0_0_2.5px_rgb(255_255_255/0.85)]"
                        : "text-[#d3dcd9] hover:bg-white/8 hover:text-white",
                    )}>
                    <Icon aria-hidden="true" className="size-[1.0625rem] shrink-0" />{title}
                  </Link>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </nav>
  );
}
