# 16. Contribution of Gayashan

Drafted with Claude Code from the project records. Gayashan read it on 1 January 2027 and confirmed that it is true, also the part
"What I can explain".

## My work

**Vehicle counting (RQ3).** I was responsible for this experiment from the video to the web page. I counted 111 vehicles in the validation
section by hand, labelled 21 frames and checked the 26 frames of Lasal. I also watched the 31 errors of the tuned model and chose
a main reason for each one. I made the decisions about the data, for example to continue with two clips, and gave the go-ahead for each single test
run.

**Backend and setup.** I was responsible for the repository setup, the automatic checks on GitHub and the base of the API. The other members added
their own routes to this base.

**Planning and integration.** I worked on the plan, the requirements and the architecture, and shared the tasks between the members. I am also
responsible for the integration review, the release manifest and putting this report together. I opened all pages of the
application in Docker in the first two rounds of the review.

## How I worked with the others

I reviewed the RQ1 experiment of Lasal. I also reviewed or approved pull requests from all four members. Pasindu reviewed my RQ3
experiment and found that our split was not by clip, as the plan asked. We added this limit to the report. Hesara and Yasith made the two
separate counts of my test section, and Lasal filmed the clips. All five of us labelled the frames.

Hesara and Pasindu reviewed most of my pull requests.

## How I used AI, and how I checked it

I used Claude Code for most of my work. It wrote most of the code, tests and documents in my tasks, and it helped me to prepare reviews of
the work of others. It also corrected the labels of 112 frames.

I gave the tasks, answered the questions, made the decisions and approved each step before it was published. I checked the results by hand counting,
by opening the pages and by comparing five main results with their saved files. I have not reviewed all of the code and documents line by line. The AI
log shows which of my checks are still open.

## What I can explain

I can explain how our system counts vehicles: RF-DETR finds them in each frame, ByteTrack follows them, and each vehicle counts once when it
crosses a line. I can explain why we chose the settings on the validation section and used the test section only once for the final model.

I can also explain the main result: training on our own frames made counting by type much better, especially for three-wheelers, but the total
did not improve. I know the main limits: training and test use the same clip, and 101 of the corrected frames were not reviewed by a person.

## Records on GitHub, 1 January 2027

Most of the code and documents in these pull requests were written with Claude Code.

**Opened and merged (20):**

- [1](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/1) Stage 01: product discovery, review resolution and team approval
- [2](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/2) Stages 02-04: approved planning package (Jira TA-10)
- [3](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/3) TT-010: set up repository, agent rules, CI and starter tests
- [4](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/4) Planning: rebalance the workload between the five members
- [5](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/5) TT-003: add the Apache-2.0 licence
- [13](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/13) TT-002: close Stage 01 conditions C5 and C6
- [15](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/15) TT-013: build the FastAPI backend skeleton
- [22](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/22) TT-014: Finish CI on GitHub Actions
- [23](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/23) TT-012: Record the ML protocol reading confirmations
- [41](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/41) TT-050: count vehicles by direction and class in recorded clips
- [43](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/43) TT-051: add manual vehicle counts and counter agreement
- [44](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/44) TT-052: tune the counting settings and evaluate them once on the test section
- [45](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/45) TT-006 (TA-15): match step 3 to the two clips the team filmed
- [49](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/49) TT-053: fine-tune RF-DETR on our own frames
- [51](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/51) TT-054: CV API and CCTV Analytics page
- [52](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/52) TT-055: RQ3 model card
- [56](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/56) TA-71: make the CCTV page work in the Docker build
- [60](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/60) TA-75: delete unfinished CCTV replays when the server starts
- [69](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/69) TA-76: do not let the browser store the CCTV replay
- [71](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/71) TT-097: update the README to what works on main

**Reviews or approvals recorded on merged pull requests (47):** [11](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/11), [12](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/12), [14](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/14), [16](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/16), [17](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/17), [18](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/18), [19](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/19), [20](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/20), [21](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/21), [24](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/24), [25](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/25), [26](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/26), [27](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/27), [28](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/28), [29](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/29), [30](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/30), [31](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/31), [32](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/32), [33](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/33), [34](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/34), [35](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/35), [36](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/36), [37](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/37), [38](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/38), [39](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/39), [40](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/40), [42](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/42), [46](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/46), [47](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/47), [48](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/48), [50](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/50), [53](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/53), [54](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/54), [55](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/55), [57](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/57), [58](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/58), [61](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/61), [62](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/62), [63](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/63), [65](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/65), [67](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/67), [68](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/68), [72](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/72), [73](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/73), [74](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/74), [75](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/75), [76](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/76).

**Other work recorded in the repository:**

- Labelled 21 frames and checked the 26 frames of Lasal
- Counted the vehicles of the validation section
