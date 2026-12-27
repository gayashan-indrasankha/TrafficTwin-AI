# PEMS-BAY-shaped corridor fixture

**Synthetic only.** No readings were copied or sampled from observed PEMS-BAY.
All speeds and anomalies are invented. The station IDs identify the approved
TT-007 cohort solely to exercise column selection. Licence: Apache-2.0, as in
the repository LICENSE. Attribution: TrafficTwin AI contributors.

The CSV uses the source reader's mph format and Pacific local timestamps, with
reversed station columns and an unrelated column that must be ignored. Its
synthetic window crosses the spring clock jump, but forms a continuous UTC
five-minute grid from `2017-03-12T09:30:00Z` to `2017-03-12T11:10:00Z` (end
exclusive). It contains 20 timestamps and yields 220 corridor observations.

There are three zero speeds, one blank, one negative and one `nan`. The prepared
fixture therefore has six null speeds and 214 valid readings. The first zero
is in training, the second in validation and the third in test under both
schemes. No random generator or seed is used.

Use [its manifest](../manifests/pems_bay_corridor_synthetic.json) for the CSV
checksum and exact synthetic split windows. `.gitattributes` fixes this CSV
to LF line endings so the byte checksum is portable across Windows and CI.
The production CLI must reject this CSV against the observed source checksum;
tests call the reader and preparation helpers with `label="synthetic"`.
