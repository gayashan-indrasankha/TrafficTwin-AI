# ADR-004: Apache-2.0 for our code, and no AGPL dependencies

**Status:** Accepted, 24 Dec 2026. All five members agreed, as reported by Gayashan.
**Decision ID:** D4 in the [PRD](../requirements/PRD.md). Closes open question Q9.
**Task:** TT-003 (Jira TA-12)

## Context

The repository is public. Without a licence, other people have no clear permission to use our code. The licence must also work with the main libraries we plan to use, above all the RF-DETR detector.

## Decision

- Our source code is licensed under the [Apache License 2.0](../../LICENSE).
- We do not add dependencies under the AGPL (for example, no Ultralytics). We install `rfdetr` without `[plus]`.

## Reasons

- Apache-2.0 lets anyone use, change and share the code if they keep the licence and notices. It also includes a patent licence.
- The RF-DETR sizes we plan to use are also Apache-2.0 (Stage 01, decision D4 in [PRODUCT_DISCOVERY.md](../discovery/PRODUCT_DISCOVERY.md)).
- The AGPL can require people who offer a changed program over a network to share its source code under the AGPL. Avoiding it keeps our licence simple.

## What it does not cover

- Datasets, map data and third-party libraries keep their own licences. Each dataset manifest records its licence.
- Team video clips are not in the repository, so this licence does not apply to them.

## Consequences

- Every new dependency needs its licence checked and stated in the pull request (see [AGENTS.md](../../AGENTS.md)).
- Changing the licence later needs the agreement of everyone who wrote the code.
