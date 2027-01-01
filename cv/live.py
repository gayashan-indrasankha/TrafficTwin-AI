"""Detect and count vehicles while a recorded clip plays, one frame after the other.

Vehicles are detected in every frame, with the same tracker and counter as `cv.pipeline.analyse`. It is faster, because
reading, steadying and detecting run at the same time, and because the camera movement is measured in every third frame
only and interpolated in between. When the computer is too slow, the clip plays slower and no frame is skipped.
The clip is a recording, so this is never a live camera.
"""

import queue
import threading
import time
from collections.abc import Iterator
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from cv.counting import LineCounter
from cv.pipeline import (
    MAX_UNMATCHED_SHARE,
    Section,
    class_ids,
    clip_fps,
    count_frame,
    follow,
    make_counter,
    make_tracker,
    read_frames,
)
from cv.steady import CameraMotionError, Steadier, move

SIZE = (1280, 720)
STEADY_THREADS = 2
STEADY_EVERY = 3  # measuring the camera movement is the slowest step, and it changes little in 0.1 s
WAITING_FRAMES = 8  # frames that are read ahead while the detector works
JPEG_QUALITY = 75


@dataclass
class LiveFrame:
    time_s: float  # time in the clip
    jpeg: bytes
    boxes: list[dict]  # pixels of the 1280 x 720 picture
    lines: list[dict]
    counter: LineCounter
    speed: float  # clip seconds per real second over the last second, so 1.0 is real time


def _picture(frame: np.ndarray) -> bytes:
    small = cv2.resize(frame, SIZE, interpolation=cv2.INTER_AREA)
    ok, data = cv2.imencode(".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY])
    if not ok:
        raise OSError("Cannot prepare the picture")
    return data.tobytes()


def read_reference(config: dict, clip: Path) -> np.ndarray:
    """The frame that the counting lines were drawn on."""
    return next(read_frames(clip, config["reference_s"], config["reference_s"] + 1))[1]


def watch(
    config: dict, clip: Path, section: Section, detect, reference: np.ndarray, *, real_time: bool = True
) -> Iterator[LiveFrame]:
    """Yield every frame of the section right after its vehicles were detected. Close the iterator to stop."""
    limits, classes = config["thresholds"], class_ids(config)
    fps = clip_fps(clip)
    counter, tracker = make_counter(config), make_tracker(config, fps)
    scale = np.array([SIZE[0] / reference.shape[1], SIZE[1] / reference.shape[0]])
    stop = threading.Event()
    waiting: queue.Queue = queue.Queue(maxsize=WAITING_FRAMES)
    own = threading.local()

    def prepare() -> None:
        own.steadier = Steadier(reference)  # OpenCV objects are not safe to share between threads

    helpers = ThreadPoolExecutor(STEADY_THREADS, thread_name_prefix="steady", initializer=prepare)
    pictures = ThreadPoolExecutor(1, thread_name_prefix="picture")

    def measure(frame: np.ndarray) -> np.ndarray | None:
        try:
            return own.steadier.to_reference(frame)
        except CameraMotionError:
            return None

    def put(item) -> bool:
        while not stop.is_set():
            try:
                waiting.put(item, timeout=0.1)
                return True
            except queue.Full:
                continue
        return False

    def read() -> None:
        try:
            before: Future | None = None  # the last measured camera position
            between: list = []  # frames after it
            for index, (time_s, frame) in enumerate(read_frames(clip, section.start_s, section.end_s)):
                item = (time_s, frame, pictures.submit(_picture, frame))
                if index % STEADY_EVERY:
                    between.append(item)
                    continue
                after = helpers.submit(measure, frame)
                for step, waited in enumerate(between, start=1):
                    if not put((*waited, before, after, step / STEADY_EVERY)):
                        return
                if not put((*item, after, after, 0.0)):
                    return
                before, between = after, []
            for waited in between:
                if not put((*waited, before, before, 0.0)):
                    return
            put(None)
        except Exception as error:  # noqa: BLE001 - handed over to the caller's thread
            put(error)

    reader = threading.Thread(target=read, name="read-clip", daemon=True)
    reader.start()
    frames = unmatched = 0
    matrix = None
    due = 0.0
    shown: list[float] = []
    try:
        while (item := waiting.get()) is not None:
            if isinstance(item, Exception):
                raise item
            time_s, frame, picture, before, after, share = item
            frames += 1
            tracked = follow(tracker, detect(frame, limits["confidence"]), limits["nms_iou"], classes)
            known = [(m, weight) for m, weight in ((before.result(), 1 - share), (after.result(), share)) if m is not None and weight]
            if known:
                matrix = sum(m * weight for m, weight in known) / sum(weight for _, weight in known)
            else:
                unmatched += 1  # keep the last known position, as in analyse()
                if matrix is None:
                    raise CameraMotionError("The camera position is unknown in the first frame")
            count_frame(counter, time_s, tracked, matrix, classes)
            boxes = []
            if len(tracked):
                corners = (tracked.xyxy.reshape(-1, 2) * scale).reshape(-1, 4).round().astype(int).tolist()
                boxes = [
                    {"box_px": box, "track_id": track, "class": counter.vehicle_class(track)}
                    for box, track in zip(corners, map(int, tracked.tracker_id), strict=True)
                ]
            back = cv2.invertAffineTransform(matrix)
            lines = [
                {"id": ln.id, "points_px": (move(back, [ln.start_px, ln.end_px]) * scale).round().astype(int).tolist()}
                for ln in counter.lines
            ]
            jpeg = picture.result()
            if real_time:
                # Never faster than the recording. After a slow part it does not rush to catch up.
                now = time.perf_counter()
                due = max(due + 1 / fps, now)
                time.sleep(due - now)
            shown = [*shown[-round(fps) :], time.perf_counter()]
            speed = (len(shown) - 1) / fps / (shown[-1] - shown[0]) if len(shown) > 1 else 0.0
            yield LiveFrame(time_s, jpeg, boxes, lines, counter, speed)
        if unmatched > MAX_UNMATCHED_SHARE * frames:
            raise CameraMotionError(f"The camera position is unknown in {unmatched} of {frames} frames")
    finally:
        stop.set()
        helpers.shutdown(cancel_futures=True)
        pictures.shutdown(cancel_futures=True)
        reader.join()
