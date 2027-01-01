"use client";

import { usePathname } from "next/navigation";

import { isActive, navigation } from "@/lib/navigation";

/** Where the user is. The page title itself is the h1 below. */
export function Breadcrumb() {
  const pathname = usePathname();
  const group = navigation.find((item) => item.pages.some((page) => isActive(page.href, pathname)));
  const page = group?.pages.find((item) => isActive(item.href, pathname));
  if (!group || !page) return null;
  return <p className="hidden text-sm text-muted lg:block">{group.name}<span aria-hidden="true" className="mx-2">/</span>{page.title}</p>;
}
