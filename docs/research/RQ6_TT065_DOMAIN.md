# TT-065 Porto GPS API support rule

The old TT-063 model manifest records the minimum and maximum coordinates of
all training trips. Those extreme bounds include places far outside Porto and
are not suitable as an API support check.

`artifacts/gps_travel_time/tt065_supported_cells.json` uses the frozen TT-062
training partition of the observed TT-016 v2 Porto features. Each supported
cell occurs as an origin or a destination in at least 20 eligible training
trips. The count is based only on train, with the same duplicate and boundary
exclusions as TT-062. The source checksum is recorded in the manifest. There
are 249 supported cells. Their cell-centre longitude range is -8.715 to
-8.325 degrees and latitude range is 41.005 to 41.265 degrees. No Lisbon cell
meets the rule. Neither validation nor test trips set this support area.

Both input cells must be supported. The API returns `422 unsupported_domain`
otherwise. Departure must be in the July-August 2013 bounded period. This is a coverage rule, not a guarantee of accuracy for every
origin-destination pair. The prediction still requires a user-supplied
destination and UTC departure. The API loads the trusted frozen TT-063 model
from `TT_DATA_DIR` only after verifying its checksum. The recorded aggregate
JSONL is also verified against its manifest and filtered to supported cells.
Only aggregate speeds are returned; raw GPS trajectories stay outside the
repository.
