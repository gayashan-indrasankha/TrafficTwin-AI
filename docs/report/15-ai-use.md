# 15. How we used AI

Gayashan read it. All members checked it and agreed on 1 January 2027 (reported by Gayashan).

The lecturer allows AI tools for the whole project. No format for the disclosure was given, so we keep a log in the repository
([AI_USE.md](../AI_USE.md)). Each row says what an AI tool made, who used it and if a person checked it.

## Tools

| Tool | Used by | Used for |
|---|---|---|
| Claude Code | Gayashan | Planning, documents, code, tests, reviews, corrections of image labels |
| Codex | Lasal, Yasith, Hesara, Pasindu | Code, tests, documents, experiments, reviews |
| ChatGPT | The team, before 9 December 2026 | Putting the first project description together |

## How much AI did

AI assistants did a large part of this project. They wrote much of the code, tests and documents in all modules. Members gave the tasks,
made the decisions, filmed the clips, counted the vehicles, labelled the frames, ran and checked parts of the work, and approved the
changes. Every merged pull request after the first one has the approval of another member on GitHub.

The shared sections of this report, the RQ3 section and the contribution page of Gayashan were drafted with Claude Code from the project
records. Gayashan read the RQ3 section and the contribution page and confirmed them on 1 January 2027. On the same day,
Gayashan also read sections 13, 14 and 15. On 2 January 2027, all five members agreed with sections 1, 4 and 17 (reported by Gayashan).
On the same day, Gayashan read sections 2, 3 and 18, and Lasal, Yasith, Hesara and Pasindu read the PDF of the report and agreed with it
(reported by Gayashan).

At Gayashan's request, Claude Code also made the first drafts of the sections RQ1, RQ2, RQ4, RQ5 and RQ6 and of the contribution pages of Lasal,
Yasith, Hesara and Pasindu, from the project records. Hesara then rewrote the sections RQ4 and RQ5 and the
contribution page with the help of Codex, and reviewed them on 1 January 2027. Pasindu checked and corrected the section RQ6 and the
contribution page with the help of Codex on the same day. Lasal corrected the section RQ1 and the contribution page with the help of Codex, read both
and confirmed them on the same day. Yasith read the section RQ2 and the contribution page of Yasith
and confirmed them too.

AI also touched the data of one experiment. In RQ3, Claude Code corrected the labels of 112 of the 139 frames. No person has reviewed
101 of them. The test result does not use these labels, because people counted the test vehicles by hand. But the model learned from
them.

## How we controlled it

- Shared rules for all AI assistants are in `AGENTS.md`. The most important rule is: never invent a result, a test or an approval.
- Every result must come from a saved file.
- Automatic tests run for every change.
- An AI assistant must not approve a change. A person does this.
- Private data and passwords are not given to AI tools.

## What was not checked by a person

In most rows of the log, a human check is still open or partly open. We do not hide this. The numbers were counted on 2 January 2027:

| Rows in the log | Rows with an open or partly open human check |
|---:|---:|
| 153 | 107 |

## What we learned about working with AI

_Gayashan collects one or two sentences from each member. For example: a mistake of an AI tool that you found, or a case where
it saved much time. Only real examples._

**Hesara:** In the review of [pull request 60](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/60), Codex reproduced an error in the cleanup of old files. It could
delete a finished CCTV replay. Hesara checked the correction personally before approving it.

**Pasindu:** In the review of RQ3, Pasindu used Codex and noticed that the training and test footage come from different times in the same clip,
although the plan asked for separate clips. The report names this limit and does not claim that the result holds for a new clip.

**Gayashan:** Claude Code told me that I could start the release check. I compared this with our roadmap, which showed that the task was still
waiting for other work, and asked if it was sure. It checked again and corrected itself: two tasks were not finished, so I could only prepare
the check, not complete it.

**Lasal:** Codex first wrote that the piecewise baseline was better than the trained models at high demand with the road open. In the review of
[pull request 72](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/72), we compared this with the saved results and corrected it: the baseline was better for delay and
journey time, but the trained model was better for speed.

**Yasith:** Codex saved time in writing tests for the Model Evaluation page. Gayashan noticed that several RQ1 choices on the page looked identical.
Yasith then used Codex to add the target names, and tests that checked unique labels across all 65 results that were saved at that time.
