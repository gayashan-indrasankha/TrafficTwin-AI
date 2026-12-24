# LargeST flow data verification (TT-005)

Use the 2019 California file from [LargeST v1](https://www.kaggle.com/datasets/liuxu77/largest)
and its matching metadata. This single pre-pandemic year includes both candidate
corridors. Keep both files in the external TT_DATA_DIR folder. The manifest
checksum covers the uncompressed HDF5 file.

Credit Xu Liu et al., [LargeST, NeurIPS 2023](https://arxiv.org/abs/2306.08259).
The Kaggle dataset specifies [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
Retain attribution, link the licence, identify changes and limit use to
noncommercial purposes. No raw records are redistributed here.

## Checks run on 24 December 2026

- ca_meta.csv (570,431 bytes) SHA-256
  `57c5edb5e6f1d1802440426f2bd07f54d812859135989c740ab96b1448b087ee`.
- ca_his_raw_2019.h5 (7,233,256,952 bytes). The t/block0_values matrix has
  105,120 rows and 8,600 columns. Both t/axis0 and t/block0_items match
  the 8,600 unique CSV ID strings in order. Use ID, not the ID2 index.
- Every adjacent t/axis1 difference is 300 seconds. Source labels run from
  2019-01-01 00:00 to 2019-12-31 23:55. No timezone attribute was present.
  The manifest assumes Pacific time for the two January boundaries only.
- All latitudes and longitudes are in range. For each candidate route, filter
  District = 4, then Fwy starting with SR87- (44 stations) or US101-
  (731 stations). Both counts include both directions. All IDs occur in
  the matrix. Restrict by the selected segment and Direction after TT-007.
  These are route totals, not final station selections.

## Column interpretation

The [publishers' guide](https://github.com/liuxu77/LargeST) identifies the
annual HDF5 files as flow and the CSV as sensor metadata. The paper's
dataset description and appendix identify the five-minute cadence and
station attributes. Lat and Lng are coordinates in degrees, Fwy identifies
the highway, Direction gives travel direction, District is the PeMS district,
County gives the county, Lanes is lane count and Type identifies station type.

[Caltrans PeMS five-minute field specifications](https://pems.dot.ca.gov/)
define station Total Flow as vehicles across lanes per five minutes.
Use vehicles/interval for the raw flow series. Do not read it as speed or
vehicles/hour. These HDF5 columns represent stations, not the original
live-feed layout. No live-feed column positions were inferred.
