"use client";

import { Moon, Sun } from "lucide-react";

import { setTheme } from "@/lib/theme";

export function ThemeToggle() {
  function toggle() {
    setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
  }
  return (
    <button type="button" onClick={toggle} aria-label="Switch between light and dark"
      className="inline-flex size-9 items-center justify-center rounded-control text-muted hover:bg-sunken hover:text-ink">
      <Moon aria-hidden="true" className="size-[1.125rem] dark:hidden" />
      <Sun aria-hidden="true" className="hidden size-[1.125rem] dark:block" />
    </button>
  );
}
