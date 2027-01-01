"use client";

import { useSyncExternalStore } from "react";

import { themeKey } from "./theme-script";

const changed = "traffictwin-theme-change";

export function setTheme(theme: "light" | "dark") {
  document.documentElement.dataset.theme = theme;
  try { localStorage.setItem(themeKey, theme); } catch { /* private windows may refuse storage */ }
  window.dispatchEvent(new Event(changed));
}

function subscribe(listener: () => void) {
  window.addEventListener(changed, listener);
  return () => window.removeEventListener(changed, listener);
}

/** Only for things that CSS cannot colour, such as map tiles. */
export const useIsDark = () =>
  useSyncExternalStore(subscribe, () => document.documentElement.dataset.theme === "dark", () => false);
