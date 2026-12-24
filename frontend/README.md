# TrafficTwin frontend shell (TT-015)

Run from `frontend/` with Node 24:

```powershell
npm ci
npm run contracts:generate
npm run typecheck
npm run lint
npm test
npm run build
npm run dev
```

Open <http://localhost:3000>. The header checks `/api/v1/health` through the
same-origin Next.js proxy. Set `API_BASE_URL` to the backend origin, for example
`http://127.0.0.1:8000` during local development or `http://api:8000` in
Compose. If the backend is unavailable, the header says **API unavailable**.
No fake health or data values are displayed.

The shell links the architecture's nine page groups. Module pages explicitly
say **Not built yet** until their owners add content. The dashboard, map,
charts and full workflows belong to later tasks.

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
It shows progress with the job's own data label. Never use a made-up job ID in
the product UI.

The web image builds from the repository root so contract generation can read
`contracts/`:

```powershell
docker build -f frontend/Dockerfile -t traffictwin-web:tt-015 .
```

The Docker Compose integration with the real backend needs TT-013 and the
deployment configuration. The shell itself does not supply a mock API.

New runtime dependencies are pinned: Next.js and React (MIT) provide the App
Router; Tailwind (MIT) styles the shell; shadcn/ui-style Button, Badge and Card
use Radix Slot (MIT), class-variance-authority (Apache-2.0), clsx (MIT) and
tailwind-merge (MIT); lucide-react (ISC) supplies accessible icons. Development
dependencies are pinned for TypeScript (Apache-2.0), ESLint and the Next.js
ESLint config (MIT), JSON Schema type
generation (MIT), Vitest and React Testing Library (MIT), jsdom (MIT),
PostCSS/Tailwind tooling (MIT) and type declarations (MIT).
