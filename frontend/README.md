# TrafficTwin frontend shell (TT-015)

## Dataset Explorer (TT-092)

`/datasets` lists every contract-valid manifest from `/api/v1/datasets` and reads
the selected detail. Source, licence, checksum, geography, time zone, nullable
period/interval, all split descriptions and limitations remain unchanged.
The count column extracts explicitly recorded runs/trips/rows/points from split
text. It does not infer dataset counts from dates or ratios. Other counts show
Not recorded. The synthetic PEMS fixture alone has permitted sample rows;
observed data and GPS trajectories are not exposed. Source fixture zeros and
invalid strings are retained, and blanks are Missing, never converted to zero.

After a production build, run `npm.cmd exec playwright test -- --config
playwright.datasets.config.ts` to check every committed manifest through the
real API/proxy/browser, with isolated storage and no raw-data installation.

## Model Evaluation (TT-036)

`/evaluation` reads `/api/v1/evaluations`. Each RQ has a record picker; datasets,
splits, models and labels remain separate. Tables align model and baseline
metrics by target, metric, unit, horizon and group. Missing cells are unavailable.
Existing RQ2, RQ3, RQ5 and RQ6 model cards are linked on GitHub.

Plots require saved pairs; aggregate MAE/RMSE cannot reconstruct them. The
optional `environment.diagnostic_points` string can hold JSON such as
`[{"target":"speed","unit":"km/h","horizon_min":15,"group":"sensor:example","points":[{"actual":5,"predicted":3}]}]`.
These example values are **synthetic**. Producers must retain the artifact's
label and identify the sample's scope. Each panel accepts at most 2,000 finite
pairs. The page shows predicted-vs-actual and residual (predicted minus actual)
scatter plots with target, units, horizon and group. Missing or invalid pairs
produce an explicit unavailable message; the page never runs inference.
Current committed artifacts contain summary metrics without diagnostic pairs,
so their plots are unavailable. No evaluation should be repeated to fill this gap.

After a production build, run `npm.cmd exec playwright test e2e/evaluation.spec.ts`
for the labelled synthetic fixture, then
`npm.cmd exec playwright test -- --config playwright.evaluation.config.ts` for
all existing saved artifacts through the real API. The second command starts
isolated API/web servers, needs no raw data or models, and performs no scoring.
See `../docs/testing/TT-036.md` for coverage and recorded evidence.

Run from `frontend/` with Node 24:

```powershell
npm ci
npm run contracts:generate
npm run typecheck
npm run lint
npm test
npm run build
npx playwright install --no-shell chromium
npm run dev
```

Open <http://localhost:3000>. The header checks `/api/v1/health` through the
same-origin Next.js proxy. Set `API_BASE_URL` to the backend origin, for example
`http://127.0.0.1:8000` during local development or `http://api:8000` in
Compose. If the backend is unavailable, the header says **API unavailable**.
No fake health or data values are displayed.

The shell links the architecture's nine page groups.

## Design

The look comes from road signs, so the tool has one clear idea behind it.

- **Colours** are CSS variables in `src/app/globals.css`, with a light and a dark
  set. Use the Tailwind names (`bg-surface`, `text-muted`, `bg-brand`), not hex
  values. Green is for actions and open roads. Orange is for closed roads and for
  results that are worse than a baseline.
- **The logo** (`BrandMark`) is a solid road with its dashed digital twin beside it.
  The browser-tab icon `src/app/icon.svg` has the same drawing; a test checks it.
- **Each data label has one colour** everywhere: badge, chart and side bar.
  `labelColor()` in `data-label-badge.tsx` returns it.
- **Each place has one sign** (`PlaceSign`): SR-87, Porto, Pettah and the six-node
  network. Put the sign in the `PageHeader`, so it is clear where the numbers
  come from. Data of two places never shares a chart.
- **Building blocks:** `Panel` and `Stat` (`ui/panel.tsx`), `Segmented`, `Button`,
  `ChartFrame`, and the CSS classes `panel`, `control`, `link` and `data-table`.
- **Theme:** the page follows the system until the user presses the button in the
  top bar. The choice is stored in the browser only.
- The cars in the road drawing show the route. They are not simulated traffic, and
  the page says so. They stop when the system asks for less motion.

## Contract types and shared components

`npm run contracts:generate` generates TypeScript types from `../contracts/`
into `src/lib/contracts/`. `src/lib/api/client.ts` uses the generated
`JobStatus` type. The API proxy preserves the backend's JSON response and
returns a structured error if the backend is unreachable. The proxy waits up
to five seconds for ordinary response headers and up to 60 seconds for uploads.
Once headers arrive, the timer is cleared so slow video bodies can stream.

Use `DataLabelBadge` next to every reported number. It accepts the contract
labels `observed`, `simulated`, `ml_estimate`, `forecast_replay` and `synthetic`:

```tsx
<DataLabelBadge label={result.label} />
```

`LoadingState`, `ErrorState` and `EmptyState` give modules consistent feedback.
After a simulation or video request returns a real `job_id`, poll it with:

```tsx
<JobStatusPoller jobId={jobId} />
```

The poller checks every two seconds while queued or running, stops on a
terminal state, cancels on unmount and offers a retry after a request error.
It first keeps checking through four failed requests in a row, because a heavy
job can keep the server busy for some seconds. A clear refusal, such as an
unknown job (404), is shown at once.
It shows progress with the job's own data label. Never use a made-up job ID in
the product UI.

The web image builds from the repository root so contract generation can read
`contracts/`:

```powershell
docker build -f frontend/Dockerfile -t traffictwin-web:tt-015 .
```

From the repository root, `docker compose up` starts both services.
Compose points the server proxy at `http://api:8000`. The proxy rejects
POST bodies above 200 MB including multipart framing. The backend video
route remains disabled pending TT-054.

New runtime dependencies are pinned: Next.js and React (MIT) provide the App
Router; Tailwind (MIT) styles the shell; shadcn/ui-style Button and Badge
use Radix Slot (MIT), class-variance-authority (Apache-2.0), clsx (MIT) and
tailwind-merge (MIT); lucide-react (ISC) supplies accessible icons;
`@fontsource-variable/overpass` (OFL-1.1) is the typeface, served from our own
build so that no page needs a font from the internet. Development
dependencies are pinned for TypeScript (Apache-2.0), ESLint and the Next.js
ESLint config (MIT), JSON Schema type
generation (MIT), Vitest and React Testing Library (MIT), jsdom (MIT),
PostCSS/Tailwind tooling (MIT) and type declarations (MIT).

## Shared map and charts (TT-016)

Open `/components-demo` to see the MapLibre map and Recharts components fed by
`data/fixtures/tt016_demo.json`. All values there are labelled **synthetic**;
they are not observations, forecasts or model scores. The demo network uses
the `six-node` workspace. It is not a Porto or Bay Area road network.

`NetworkMap` accepts a `NetworkSpec`, `selectedEdgeId`, and `onSelectEdge`.
It draws GeoJSON lines, highlights the selected edge and shows the network's
attribution plus OpenStreetMap tile attribution. Map clicks and the accessible
edge buttons select only IDs in `eligible_closures`. Other owners should still
validate requested closures in their API. Tiles come from OpenStreetMap's
standard service; do not bulk-download or prefetch them. The edge list remains
usable if tiles cannot load.

```tsx
<NetworkMap network={network} selectedEdgeId={selectedId} onSelectEdge={setSelectedId} />
```

`TimeSeriesChart` takes separate history and forecast arrays of UTC points;
`null` history values stay missing. The time axis uses elapsed UTC minutes,
and isolated history samples have visible dots. `ComparisonBarChart` takes
named values with a provenance label for each bar; `null` values remain missing.
`PredictionScatterChart` takes actual/predicted pairs and draws a y = x
reference line. Pass the correct unit and label for every series or bar.
History is solid blue and forecast is dashed orange.

```tsx
<TimeSeriesChart title="Speed" unit="km/h" label="forecast_replay" history={history} forecast={forecast} />
<ComparisonBarChart title="Travel time" unit="s" items={[{ name: "Run", value: 42, label: "simulated" }]} />
<PredictionScatterChart title="Predicted vs actual" unit="s" label="ml_estimate" points={points} />
```

Run the Playwright smoke test after `npm run build`. On Windows, start the
production server in one terminal with
`node node_modules/next/dist/bin/next start --port 3100`, then run
`npm run test:e2e` in another terminal. The test opens the shell and synthetic
demo, verifies the road source loads even with OSM tiles unavailable, and
checks visible history points and eligible edge selection. GitHub Actions starts the server
automatically and runs the smoke test in Chromium on each pull request.

New pinned dependencies: MapLibre GL JS (BSD-3-Clause) renders the map;
Recharts (MIT) renders charts; Playwright (Apache-2.0) runs the smoke test.

## CCTV page

`npm run test:e2e` checks the page with made-up API answers. The real journey needs a computer that can count (see `backend/README.md`). It takes some minutes and, like the page, saves the run in `TT_DATA_DIR`:

```powershell
npm run build
$env:TT_DATA_DIR = "D:\TrafficTwin-data"
npx playwright test --config playwright.cctv.config.ts
```
