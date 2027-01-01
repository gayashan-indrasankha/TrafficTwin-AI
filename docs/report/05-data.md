# 5. Data

Draft for Gayashan to edit. All members checked it and agreed on 1 January 2027 (reported by Gayashan).

## Sources

| Data | Place and time | Used for | Licence | Owner |
|---|---|---|---|---|
| Six-node simulation, v1 and v2 | Our own artificial network | RQ1 | Apache-2.0 | Lasal |
| PEMS-BAY speeds [10] | San José, USA, January to June 2017, every 5 minutes | RQ2 | CC BY 4.0 | Yasith |
| LargeST flow [9] | San José, USA, 2019, every 5 minutes | RQ4, RQ5 | CC BY-NC 4.0 | Hesara |
| Porto taxi trips [17] | Porto, Portugal, July and August 2013, one position every 15 seconds | RQ6 | CC BY 4.0 | Pasindu |
| Team video | Pettah, Colombo, Sri Lanka, 28 December 2026 | RQ3 | Not published | Gayashan |
| SR-87 road map [23] | San José, USA, downloaded 30 December 2026 | Road closures, RQ4 | ODbL 1.0, © OpenStreetMap contributors | Lasal |

Every dataset has a manifest in the repository with its source, licence, checksum, split and limits. The large files themselves stay
outside the repository. LargeST may be used only for noncommercial work.

## Four separate workspaces

The datasets are in four groups: `six-node`, `bay-area`, `porto` and `team-cctv`. They are never joined. The speed and flow
data come from the same freeway, SR-87 northbound, but from different years. We do not connect them either.

## Splits

| Experiment | Training | Validation | Test | How it is split |
|---|---|---|---|---|
| RQ1 v1 | 160 runs | 40 runs | 40 runs | By demand |
| RQ1 v2 | 600 runs | 200 runs | 200 in range and 200 at high demand | By design point |
| RQ2 70/15/15 | 1 January to 8 May 2017 | 8 May to 4 June | 4 June to 1 July | By time |
| RQ2 70/10/20 | 1 January to 8 May 2017 | 8 May to 26 May | 26 May to 1 July | By time |
| RQ3 | 124 frames | 75 s of video, 111 vehicles | 120 s of video, 155 vehicles | By time in the clip |
| RQ4 | 3 to 7 June 2019 | None | 10 to 14 June 2019, and one station that was never used for fitting | By time and station |
| RQ5 | January to August 2019 | September and October | November and December | By time |
| RQ6 | 176,175 trips | 31,742 trips | 31,621 trips | By time |

RQ1 runs with the same inputs but another random seed always stay in the same part. In RQ3, 15 seconds of video between the parts are
not used.

## Quality of the data

- **Missing values.** In PEMS-BAY, we treat a speed of zero as missing. Nothing is filled in.
- **Zero flow.** In LargeST, long periods with zero vehicles exist, and their cause is not known. They stay in the main result. A second
  result without them is also reported.
- **Repeated values.** Sensor 404452 repeats its values unusually often in PEMS-BAY. We kept it and report its effect.
- **GPS errors.** The taxi data was cleaned with fixed rules, but some GPS errors can remain. Long trips were not removed from the test.
- **Labels for the video.** The five members drew and checked boxes on 139 frames. An AI assistant then corrected 112 of them. No
  person has reviewed 101 of these. Section 9 explains what this means.

## Privacy

The video can show faces and number plates. Only results and counts are in the repository. Single taxi trips are also not
published, only averages over an area and hour.
