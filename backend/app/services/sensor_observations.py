"""Read bounded windows from the TT-040 observation exports."""

from datetime import UTC, datetime, timedelta
from math import isfinite

import pyarrow as pa
import pyarrow.parquet as pq

from backend.app.errors import ApiError
from ingestion.sensors.grid import STEP
from ingestion.sensors.sources import FLOW, SPEED, SR87

SOURCES = {source.metric: source for source in (FLOW, SPEED)}


def utc_stamp(time):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ")


def grid_time(value):
    try:
        time = datetime.fromisoformat(value)
        if value.endswith("Z") and time.tzinfo == UTC and not (time.minute % 5 or time.second or time.microsecond):
            return time
    except ValueError:
        pass
    raise ApiError(400, "invalid_time", "Choose a five-minute UTC timestamp ending in Z.")


def observations(settings, source, station, start, end):
    if station not in SR87:
        raise ApiError(422, "unsupported_domain", "Choose one of the supported SR-87 sensors.")
    if not source.start <= start < end <= source.end or end - start > timedelta(days=1):
        raise ApiError(422, "unsupported_domain", "Choose a window of up to one day within the recorded period.")
    if settings.data_dir is None:
        raise ApiError(503, "sensor_data_unavailable", "Prepare the recorded sensor data to view this series.")
    try:
        path = (settings.data_dir / "sensors" / f"{source.version}.parquet").resolve()
        if not path.is_relative_to(settings.data_dir) or not path.is_file():
            raise ValueError("Unavailable observation file")
        with path.open("rb") as file:
            table = pq.read_table(
                file,
                filters=[
                    ("location_id", "=", station),
                    ("timestamp_utc", ">=", utc_stamp(start)),
                    ("timestamp_utc", "<", utc_stamp(end)),
                ],
            )
        rows = table.sort_by("timestamp_utc").to_pylist()
        expected = int((end - start) // STEP)
        if len(rows) != expected:
            raise ValueError("Incomplete prepared observation grid")
        for i, row in enumerate(rows):
            value = row["value"]
            flag = row["quality_flag"]
            if flag not in {"valid", "missing", "suspect"} or (
                value is None and flag != "missing"
                or value is not None and (not isfinite(value) or value < 0 or flag == "missing")
            ):
                raise ValueError("Invalid observation value")
            if row != source.observation(station, start + i * STEP, value, flag, "observed"):
                raise ValueError("Unexpected observation metadata or timestamp")
        return rows
    except (OSError, ValueError, KeyError, TypeError, pa.ArrowException) as exc:
        raise ApiError(503, "sensor_data_unavailable", "Recorded sensor data is missing or invalid.") from exc
