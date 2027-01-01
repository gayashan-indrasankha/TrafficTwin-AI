/** The key under which the chosen theme is saved in the browser. */
export const themeKey = "traffictwin-theme";

/** Runs before the first paint, so a dark page never flashes white. */
export const themeScript = `try{var t=localStorage.getItem("${themeKey}");document.documentElement.dataset.theme=t==="dark"||t==="light"?t:matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light"}catch(e){document.documentElement.dataset.theme="light"}`;
