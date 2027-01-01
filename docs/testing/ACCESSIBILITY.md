# Browser accessibility check — 1 January 2027

Checked the built frontend at 1366 × 900 and the navigation at 375 × 812 in Chromium. The API was unavailable, so data-dependent result states were not assessed in this pass.

## Findings and fixes

| Area | Finding | Change |
|---|---|---|
| Sidebar | The small “Workspace” label measured 4.23:1 against its dark background | Use `text-slate-400` |
| Header | “Traffic decision support” measured 4.43:1 against its light background | Use `text-slate-600` |
| Time-series chart | The Forecast legend text measured 3.56:1 against white | Darken the Forecast line/legend colour to `#9a3412`; the dashed line still distinguishes it from History |

The text check sampled visible short text across Dashboard, Scenario, Forecasting, GPS, CCTV, Calibration, Evaluation, Datasets, About and the component demo. It was a targeted contrast check, not a complete WCAG audit. The added Playwright test requires at least 4.5:1 for the three corrected text items.

## Keyboard and chart checks

- The first Tab reaches “Skip to content”; pressing Enter and Tab moves to the first link in the main content on About.
- At phone width, the second Tab reaches the menu summary; Enter opens it and the next Tab reaches Dashboard.
- The component demo shows separate History and Forecast legend text, a labelled list of bar values and data labels, and a `y = x` reference label on the predicted-versus-actual scatter chart.
- `frontend/e2e/accessibility.spec.ts` exercises these checks in Chromium with the built site.

Charts shown only after API responses, and the pages from PRs #67 and #68, need another check after those PRs merge. This pass does not claim that every chart, control or colour combination meets WCAG.

## New design — 1 January 2027 (TA-80)

The new design replaced the colours in the table above. The built site was checked again in Chromium, this time with the real API and data.

- **Contrast:** a script measured the visible text on the nine pages and the component demo, in the light and the dark theme. At first, chart axis text and the "/" in the page path were too pale. After the fix, all measured text had at least 4.5:1, or 3:1 for large text.
- **Width:** no page scrolled sideways at 1440 or 375 pixels.
- **Keyboard:** the tests in `frontend/e2e/accessibility.spec.ts` passed with the new design.

The script is not in the repository. The logo was added after this check. This is not a complete WCAG audit: a screen reader was not tested, and text inside the map images was not measured.
