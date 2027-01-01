import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ThemeToggle } from "@/components/shell/theme-toggle";
import { useIsDark } from "./theme";
import { themeKey, themeScript } from "./theme-script";

const theme = () => document.documentElement.dataset.theme;
const runScript = () => new Function(themeScript)();
const system = (dark: boolean) => vi.stubGlobal("matchMedia", () => ({ matches: dark }));

beforeEach(() => { localStorage.clear(); delete document.documentElement.dataset.theme; });
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

it("follows the system until the user chooses, then keeps the choice", () => {
  system(true); runScript();
  expect(theme()).toBe("dark");
  render(<ThemeToggle />);
  fireEvent.click(screen.getByRole("button", { name: "Switch between light and dark" }));
  expect(theme()).toBe("light");
  delete document.documentElement.dataset.theme;
  runScript();
  expect(theme()).toBe("light");
});

it("ignores a broken saved value", () => {
  system(false); localStorage.setItem(themeKey, "purple"); runScript();
  expect(theme()).toBe("light");
});

it("tells the maps when the theme changes", () => {
  function Map() { return <p>{useIsDark() ? "dark map" : "light map"}</p>; }
  render(<><ThemeToggle /><Map /></>);
  expect(screen.getByText("light map")).toBeTruthy();
  act(() => screen.getByRole("button").click());
  expect(screen.getByText("dark map")).toBeTruthy();
});
