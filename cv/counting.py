"""Count each tracked vehicle once per line, by direction and class. No video or AI library is needed here."""

import math
from collections import defaultdict
from dataclasses import dataclass, field

# COCO category IDs used by the pretrained detector. COCO has no three-wheeler class, so three-wheelers
# are missed or land in one of these classes until the detector is fine-tuned (TT-053).
COCO_CLASSES = {2: "other", 3: "car", 4: "motorcycle", 6: "bus", 8: "truck"}  # 2 is bicycle
CLASSES = ("car", "motorcycle", "bus", "truck", "other")
# Our own fine-tuned models (TT-053) number their types in this order, starting at 0.
OWN_CLASSES = ("car", "three_wheeler", "motorcycle", "bus", "truck", "other")


@dataclass(frozen=True)
class Line:
    """A counting line. `to_left` names the direction of a vehicle that ends on the left of start -> end."""

    id: str
    start_px: tuple[int, int]
    end_px: tuple[int, int]
    to_left: str
    to_right: str

    def __post_init__(self):
        if tuple(self.start_px) == tuple(self.end_px):
            raise ValueError(f"Line {self.id} has no length")
        if self.to_left == self.to_right:
            raise ValueError(f"Line {self.id} needs two different direction names")

    def offset(self, point) -> float:
        """Distance from the line in pixels. Positive is left of start -> end, as seen on screen."""
        (x0, y0), (x1, y1) = self.start_px, self.end_px
        return ((y1 - y0) * (point[0] - x0) - (x1 - x0) * (point[1] - y0)) / math.dist(self.start_px, self.end_px)

    def crossed_between(self, a, b) -> bool:
        """True when the step a -> b passes through the line itself, not beside one of its ends."""
        da, db = self.offset(a), self.offset(b)
        share = da / (da - db)
        x, y = a[0] + share * (b[0] - a[0]), a[1] + share * (b[1] - a[1])
        (x0, y0), (x1, y1) = self.start_px, self.end_px
        along = ((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / math.dist(self.start_px, self.end_px) ** 2
        return 0 <= along <= 1


@dataclass(frozen=True)
class Crossing:
    track_id: int
    line_id: str
    direction: str
    time_s: float


@dataclass
class _Side:
    """Where one track is relative to one line."""

    point: tuple[float, float]  # last position on the settled side
    left: bool
    pending: list = field(default_factory=list)  # (time, position) of readings in a row on the other side


class LineCounter:
    """Feed it every tracked position in time order, then ask for the counts.

    A crossing needs `confirm_frames` readings in a row on the far side, at least `margin_px` from the line,
    so a shaking box or a vehicle stopped on the line is not counted. A reading back at the line or on the
    first side starts the run again. A frame where the vehicle was not seen gives no reading: it does not
    confirm the crossing and does not restart the run, because its position is not known.
    The crossing has the time of the first reading of the run. Each track counts once per line.
    """

    def __init__(self, lines, *, margin_px: float = 4, confirm_frames: int = 3, classes: tuple[str, ...] = CLASSES):
        self.lines = tuple(lines)
        self.classes = tuple(classes)  # only the types the detector can name, so a missing type is never shown as 0
        if not self.lines or len({line.id for line in self.lines}) != len(self.lines):
            raise ValueError("Give at least one line, each with its own id")
        if margin_px < 0 or confirm_frames < 1:
            raise ValueError("margin_px must be 0 or more and confirm_frames 1 or more")
        self.margin_px = margin_px
        self.confirm_frames = confirm_frames
        self.crossings: list[Crossing] = []
        self._sides: dict[tuple[int, str], _Side] = {}
        self._votes = defaultdict(lambda: defaultdict(float))
        self._counted: set[tuple[int, str]] = set()

    def add(self, time_s: float, track_id: int, point, vehicle_class: str, confidence: float) -> None:
        """Add one tracked vehicle in one frame. `point` is where it touches the road."""
        if vehicle_class not in self.classes:
            raise ValueError(f"Unknown class {vehicle_class}")
        self._votes[track_id][vehicle_class] += confidence
        for line in self.lines:
            key = (track_id, line.id)
            offset = line.offset(point)
            if key in self._counted:
                continue
            side = self._sides.get(key)
            if abs(offset) <= self.margin_px:  # too close to tell the side, so the run is broken
                if side is not None:
                    side.pending.clear()
            elif side is None:
                self._sides[key] = _Side(point, offset > 0)
            elif side.left == (offset > 0):
                side.point = point
                side.pending.clear()
            else:
                side.pending.append((time_s, point))
                if len(side.pending) < self.confirm_frames:
                    continue
                first_time, first_point = side.pending[0]
                if line.crossed_between(side.point, first_point):
                    self._counted.add(key)
                    direction = line.to_left if offset > 0 else line.to_right
                    self.crossings.append(Crossing(track_id, line.id, direction, first_time))
                else:  # it went round the end of the line
                    self._sides[key] = _Side(point, offset > 0)

    def vehicle_class(self, track_id: int) -> str:
        """The class with the most confidence over the whole track, so one odd frame cannot change it."""
        votes = self._votes[track_id]
        return max(self.classes, key=lambda name: votes.get(name, 0.0))

    def counts(self, start_s: float, end_s: float, interval_s: int) -> list[dict]:
        """VideoAnalysis count rows for start_s <= time < end_s. Every processed interval is listed, so 0 means 0."""
        if interval_s < 1 or end_s <= start_s:
            raise ValueError("Give a positive interval and an end after the start")
        steps = (end_s - start_s) / interval_s
        if abs(steps - round(steps)) > 1e-6:
            raise ValueError("The section must hold a whole number of intervals")
        totals = defaultdict(int)
        for item in self.crossings:
            if start_s <= item.time_s < end_s:
                step = int((item.time_s - start_s) // interval_s)
                totals[step, item.line_id, item.direction, self.vehicle_class(item.track_id)] += 1
        return [
            {
                "zone_id": line.id,
                "start_s": start_s + step * interval_s,
                "interval_s": interval_s,
                "direction": direction,
                "class": name,
                "count": totals[step, line.id, direction, name],
            }
            for step in range(round(steps))
            for line in self.lines
            for direction in (line.to_left, line.to_right)
            for name in self.classes
        ]
