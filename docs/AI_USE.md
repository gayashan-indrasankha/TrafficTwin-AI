# AI Assistance Log

Running record of AI assistance on TrafficTwin AI, kept for academic disclosure. AI tools are **not** listed as Git co-authors; this file is the disclosure record instead. Adjust the format once the lecturer's AI policy is known (open question Q2).

**Rules**
- Add a row for each piece of AI-assisted work you commit or submit: date, stage, tool, what the AI produced, and **who verified it and how**.
- "Verified" means a member read, ran or tested the output, not that another AI agreed with it.
- Name the tool: M01 uses Claude Code; M02–M05 use Codex (`docs/discovery/APPROVAL_RECORD.md` §1a). Name any other tool used.
- Never paste personal data, credentials or restricted datasets into AI tools.

| Date | Stage | Tool and mode | What the AI produced | Human verification | Location |
|---|---|---|---|---|---|
| before 2026-12-09 | 01 | AI-assisted (tool to be confirmed by M01) | Consolidated `PROJECT_CONTEXT.md` v1.0 from team discussion | M01 to confirm | `PROJECT_CONTEXT.md` |
| 2026-12-09 | 01 | Claude Code (session with M01) | Repo and machine inspection; web research on datasets, licences and SUMO; six-node SUMO pilot and PeMS feed spikes; discovery docs v1.0; feed collector v0.1; Stage 01 team page (Claude Docs) | M01 answered the discovery interview and made the scope decisions. Pilot results are machine outputs (CSV committed). Docs not yet reviewed by M02–M05 | `docs/discovery/`, `spikes/` |
| 2026-12-09 | 01 | Claude Code with the Google Drive connector (read-only) | Read the idea sheet to check submission status; no edits | M01 edits the sheet manually | — |
| 2026-12-09 | 01 | Claude Code, fresh session with no prior context | Independent review of Stage 01, including re-runs of the pilot and feed, PyPI and licence checks | M01 read the findings and accepted the verdict | `docs/discovery/INDEPENDENT_REVIEW.md` |
| 2026-12-09 | 01 | Claude Code (session with M01) | Review resolution: `PROJECT_CONTEXT.md` v1.1, discovery docs v1.1, approval record, this log; collector v0.2 with validation; started the bridge collector | M01 set the resolution decisions. Collector tested live and with six validation cases. Docs pending review by M01–M05 | `PROJECT_CONTEXT.md`, `docs/`, `spikes/pems_feed_collector/` |
| 2026-12-09 | 01 | Claude Code (session with M01) | Approval preparation: hardware correction, GPS ownership split, collector health check, team approval checklist, team page update, repository privacy and sensitive-content check, pull-request preparation | M01 gave the hardware facts and requested the changes. Docs pending review by M01–M05 | `docs/discovery/APPROVAL_RECORD.md` §6, discovery docs |
| 2026-12-09 | 01 | Claude Code (session with M01) | AI-tool correction: hybrid allocation (M01 Claude Code, M02–M05 Codex), `AGENTS.md`/`CLAUDE.md` plan and review workflow across the context, discovery docs, approval record and team page | M01 confirmed the allocation and requested the changes. Pending review by M01–M05 | `PROJECT_CONTEXT.md` §2, §10, §11, §13, §16; `APPROVAL_RECORD.md` §1a |
| 2026-12-09 | 01 | Claude Code (session with M01) | Workload redesign proposal: one ML experiment per member, learning-outcome matrix, effort estimates, dependencies, risks; updates to the context, discovery docs, approval record and team page | M01 set the objectives and proposed allocation; the critique and estimates are AI-drafted and unverified. Pending approval by M01–M05 | `APPROVAL_RECORD.md` §5; `PROJECT_CONTEXT.md` §4, §7, §10, §12 |
