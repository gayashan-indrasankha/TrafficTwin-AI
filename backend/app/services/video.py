"""Counts vehicles in the approved clip and keeps the results outside the repository (TT-054).

The detector and OpenCV are large and optional, so cv/ is imported only when a clip is checked or counted.
"""

import hashlib
import importlib.util
import json
import logging
import re
import shutil
import struct
import subprocess
import tempfile
import threading
from collections.abc import AsyncIterator, Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from starlette.concurrency import run_in_threadpool

from backend.app.errors import ApiError
from backend.app.jobs.runner import JobContext, JobFailed
from backend.app.settings import REPO_ROOT

logger = logging.getLogger(__name__)

CONFIGS = REPO_ROOT / "cv/configs"
MANUAL_COUNTS = {"pettah-a": REPO_ROOT / "data/ground_truth/team-cctv/validation_gayashan.csv"}
RESULTS = "team-cctv/analyses/web"
# Users can count this section only. The test section was used once for the final results and is never run here.
SECTION = "validation"
OLD_ID_LENGTH = 8  # older result folders end with only the start of a job ID, new ones with the full ID
PACKAGES = ("cv2", "rfdetr", "supervision", "torch", "trackers")

MAX_UPLOAD_BYTES = 200_000_000
MAX_CLIP_S = 300
CLIP_LENGTH_TOLERANCE_S = 1  # the approved clip is 300.03 s, because a video ends on a whole frame

VersionId = Literal["default", "tuned", "finetuned"]

live_slot = threading.Lock()  # held while a clip is played with detection: the graphics card can serve only one
# The last detector stays in memory, so the next start takes seconds. Playing and counting share it: it needs
# about 4 GB, and a second copy can fill the memory of a laptop.
_loaded: dict[str, Callable] = {}
_references: dict[str, Any] = {}  # the reference frame of each version's settings, for the camera position


@dataclass(frozen=True)
class Version:
    name: str
    description: str
    config: str


VERSIONS: dict[VersionId, Version] = {
    "finetuned": Version("Fine-tuned Nano", "Trained on 124 frames of our own clips", "pettah-a-finetuned.json"),
    "tuned": Version("Tuned Small", "Pretrained model with tuned settings", "pettah-a-tuned.json"),
    "default": Version("Default Nano", "Pretrained model with default settings", "pettah-a.json"),
}


def read_config(version: VersionId) -> dict[str, Any]:
    return json.loads((CONFIGS / VERSIONS[version].config).read_text(encoding="utf-8"))


def approved_clips() -> dict[str, dict[str, Any]]:
    """The approved list: every clip that has a counting configuration, by clip ID."""
    return {config["clip_id"]: config for config in (read_config(version) for version in VERSIONS)}


def missing_programs() -> list[str]:
    """What this computer lacks for counting. Docker and GitHub do not have the detector."""
    missing = [name for name in PACKAGES if importlib.util.find_spec(name) is None]
    return missing if shutil.which("ffmpeg") else [*missing, "ffmpeg"]


def _checksum(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def load_detector(config: dict[str, Any], data_dir: Path) -> Callable:
    from cv import pipeline

    return pipeline.load_detector(config, data_dir)


def shared_detector(version: VersionId, config: dict[str, Any], data_dir: Path) -> Callable:
    if version not in _loaded:
        _loaded.clear()  # free the memory of the other version first
        try:
            _loaded[version] = load_detector(config, data_dir)
        except ValueError as error:
            raise JobFailed("model_changed", "The model on this computer is not the one in the settings.") from error
    return _loaded[version]


def known_failure(error: BaseException) -> JobFailed | None:
    """The reason that the user should read, or None when the error is unexpected. The log keeps the cause."""
    from cv.pipeline import ClipError
    from cv.steady import CameraMotionError

    if isinstance(error, JobFailed):
        return error
    # OpenCV and PyTorch have their own errors for full memory. Only their text is the same everywhere.
    full = ("out of memory", "not enough memory", "insufficient memory", "bad alloc")
    if isinstance(error, MemoryError) or any(text in str(error).lower() for text in full):
        failure = JobFailed("out_of_memory", "The memory is full. Close other programs to free memory, then start again.")
    elif isinstance(error, CameraMotionError):
        message = "The camera view does not match the view of the counting lines, so the vehicles cannot be counted."
        failure = JobFailed("camera_not_matched", message)
    elif isinstance(error, ClipError):
        message = "The video could not be decoded to the end, although it is the approved file. Start again."
        failure = JobFailed("clip_not_readable", message)
    else:
        return None
    logger.warning("Vehicle counting stopped (%s): %s", failure.error.code, error)
    return failure


def clip_length_s(path: Path) -> float:
    """Length of a video in seconds, or 0 when it cannot be read."""
    import cv2

    video = cv2.VideoCapture(str(path))
    try:
        fps = video.get(cv2.CAP_PROP_FPS)
        return video.get(cv2.CAP_PROP_FRAME_COUNT) / fps if video.isOpened() and fps > 0 else 0.0
    finally:
        video.release()


def convert_for_browser(source: Path, target: Path) -> None:
    """Browsers cannot play the replay that OpenCV writes, so FFmpeg turns it into H.264."""
    command = [shutil.which("ffmpeg") or "ffmpeg", "-v", "error", "-n", "-i", str(source), "-an"]
    command += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "25", "-pix_fmt", "yuv420p"]
    command += ["-movflags", "+faststart", str(target)]
    try:
        subprocess.run(command, check=True, stdin=subprocess.DEVNULL, capture_output=True, timeout=600)
    except (OSError, subprocess.SubprocessError) as error:
        raise JobFailed("replay_failed", "FFmpeg could not prepare the replay for the browser.") from error


def compare_with_manual_count(crossings: Path, config: dict[str, Any], analysis_id: str) -> dict[str, Any]:
    """How far this run is from the count made by a person, for the same section."""
    from cv.evaluate import cells, score, usual_routes
    from cv.ground_truth import read_count

    manual = read_count(MANUAL_COUNTS[config["clip_id"]], CONFIGS)
    detected = read_count(crossings, CONFIGS)
    usual = usual_routes(config)
    result = score(manual, detected, usual)
    by_person, by_model = cells(manual), cells(detected)
    return {
        "workspace": "team-cctv",
        "analysis_id": analysis_id,
        "clip_id": config["clip_id"],
        "section": {"start_s": manual.start_s, "end_s": manual.end_s},
        "interval_s": manual.interval_s,
        "manual_label": "observed",
        "detected_label": "ml_estimate",
        "manual_total": result["manual"],
        "detected_total": result["detector"],
        "relative_error": result["relative_error"],
        "mae": result["mae"],
        "mae_by_type": sum(part["mae"] for part in result["types"].values()),
        "types": [
            {"class": kind, "manual": part["manual"], "detected": part["detector"], "mae": part["mae"]}
            for kind, part in result["types"].items()
        ],
        "intervals": [
            {"start_s": start, "zone_id": zone, "direction": way, "manual": by_person[key], "detected": by_model[key]}
            for key in sorted(by_person)
            for start, zone, way in [key]
            if (zone, way) in usual
        ],
    }


def pack(message: dict[str, Any], picture: bytes = b"") -> bytes:
    """One message of the live stream: two lengths (4 bytes each, big-endian), then the JSON and the JPEG picture."""
    text = json.dumps(message, separators=(",", ":")).encode()
    return struct.pack(">II", len(text), len(picture)) + text + picture


class VideoService:
    def __init__(self, data_dir: Path | None) -> None:
        self._data_dir = data_dir

    @property
    def data_dir(self) -> Path:
        if self._data_dir is None:
            raise ApiError(503, "storage_unavailable", "TT_DATA_DIR is not set on this computer.")
        return self._data_dir

    def clip_path(self, clip_id: str) -> Path:
        return self.data_dir / "team-cctv/prepared" / approved_clips()[clip_id]["file"]

    def has_clip(self, clip_id: str) -> bool:
        return self._data_dir is not None and self.clip_path(clip_id).is_file()

    def folder(self, analysis_id: str) -> Path:
        """Folder of one analysis. IDs come from the database, but a path is never built from anything else."""
        if not re.fullmatch(r"[A-Za-z0-9_-]+", analysis_id):
            raise ApiError(404, "analysis_not_found", "No video analysis has this ID.")
        return self.data_dir / RESULTS / analysis_id

    def check_ready(self, clip_id: str, version: VersionId) -> None:
        """Refuse a job that cannot work, with a reason the user can act on."""
        if missing := missing_programs():
            message = "Counting is not available on this computer. The saved test results still are."
            raise ApiError(503, "detector_unavailable", message, {"missing": missing})
        if not self.has_clip(clip_id):
            raise ApiError(503, "clip_unavailable", "The approved clip is not on this computer. Upload it first.")
        model = read_config(version).get("model")
        if model and not (self.data_dir / model["file"]).is_file():
            raise ApiError(503, "model_unavailable", "The fine-tuned model is not on this computer.")

    def count(self, clip_id: str, version: VersionId, job: JobContext) -> dict[str, Any]:
        """Run the pipeline and save the replay and the comparison. A failed run leaves no files behind."""
        from cv import pipeline

        config = pipeline.load_config(CONFIGS / VERSIONS[version].config)
        section = pipeline.choose_section(config, SECTION)
        clip = self.clip_path(clip_id)
        if _checksum(clip) != config["sha256"]:
            raise JobFailed("clip_changed", "The clip on this computer is not the approved file.")
        # A new ID for each run, so two runs with the same settings never overwrite each other.
        analysis_id = f"{pipeline.analysis_id(config, section)}-{job.job_id}"
        folder = self.folder(analysis_id)
        reported = 0.0

        def report(share: float) -> None:
            nonlocal reported
            if share - reported >= 0.01:  # saving every single frame would slow the job down
                reported = share
                job.report_progress(0.05 + 0.85 * share)

        try:
            detector = shared_detector(version, config, self.data_dir)
            job.report_progress(0.05)
            result = pipeline.analyse(config, clip, section, folder, detector, report)
            drawn = folder / result["annotated_video_ref"]
            convert_for_browser(drawn, folder / "replay.mp4")
            job.report_progress(0.98)
            crossings = next(folder.glob("*-crossings.csv"))
            comparison = compare_with_manual_count(crossings, config, analysis_id)
            (folder / "accuracy.json").write_text(json.dumps(comparison, indent=2) + "\n", encoding="utf-8")
            result |= {"analysis_id": analysis_id, "annotated_video_ref": f"{analysis_id}/replay.mp4"}
            # The first files hold the ID without the run number. The database keeps the final result.
            drawn.unlink()
            drawn.with_suffix(".json").unlink()
            return result
        except BaseException as error:
            shutil.rmtree(folder, ignore_errors=True)
            failure = known_failure(error)
            if failure is None or failure is error:
                raise
            raise failure from error

    def play(self, clip_id: str, version: VersionId, reserve: Callable[[], bool]) -> Iterator[bytes]:
        """Play the clip and detect the vehicles in every frame right before it is sent. Nothing is saved.

        `reserve` takes `live_slot` when no clip is being counted. It is called here and not before, so a request
        whose stream is never read cannot keep the slot.
        """
        if not reserve():
            yield pack({"type": "error", "message": "Another clip is being counted. Wait until it is finished."})
            return
        try:
            yield from self._play(clip_id, version)
        except Exception as error:
            failure = known_failure(error)
            if failure is None:
                logger.exception("Detection during playback failed")
            message = failure.error.message if failure else "Detection stopped because of an unexpected error."
            yield pack({"type": "error", "message": message})
        finally:
            live_slot.release()

    def _play(self, clip_id: str, version: VersionId) -> Iterator[bytes]:
        from cv import live, pipeline

        yield pack({"type": "status", "message": "Checking the clip"})
        config = pipeline.load_config(CONFIGS / VERSIONS[version].config)
        section = pipeline.choose_section(config, SECTION)
        clip = self.clip_path(clip_id)
        if _checksum(clip) != config["sha256"]:
            raise JobFailed("clip_changed", "The clip on this computer is not the approved file.")
        if version not in _loaded:
            yield pack({"type": "status", "message": "Loading the detector"})
        detector = shared_detector(version, config, self.data_dir)
        yield pack({"type": "status", "message": "Starting the video"})

        counter, known, sent = None, 0, None
        frames = None
        try:
            if version not in _references:
                _references[version] = live.read_reference(config, clip)
            frames = live.watch(config, clip, section, detector, _references[version])
            for frame in frames:
                counter = frame.counter
                message = {
                    "type": "frame",
                    "time_s": round(frame.time_s, 3),
                    "speed": round(frame.speed, 2),
                    "boxes": frame.boxes,
                    "lines": frame.lines,
                    "crossings": [
                        {
                            "track_id": item.track_id,
                            "class": counter.vehicle_class(item.track_id),
                            "zone_id": item.line_id,
                            "direction": item.direction,
                            "time_s": round(item.time_s, 3),
                        }
                        for item in counter.crossings[known:]
                    ],
                }
                known = len(counter.crossings)
                counts = counter.counts(section.start_s, section.end_s, config["interval_s"])
                # Parts that were not played yet have no count. They are left out, not shown as 0.
                counts = [row for row in counts if row["start_s"] <= frame.time_s]
                if counts != sent:
                    message["counts"] = sent = counts
                yield pack(message, frame.jpeg)
        finally:
            if frames is not None:
                frames.close()
        with tempfile.TemporaryDirectory() as folder:
            crossings = Path(folder) / "crossings.csv"
            model_id = config["model"]["model_id"] if "model" in config else f"rf-detr-{config['detector']}-coco"
            pipeline.write_crossings(crossings, config, section, counter, model_id)
            comparison = compare_with_manual_count(crossings, config, "live")
        yield pack({"type": "done", "accuracy": comparison})

    def remove_unfinished(self, failed_job_ids: list[str]) -> None:
        """Call at startup. A job that was cut off could not delete its own files, and they can hold private video.

        Only the full job ID proves that a folder belongs to a failed job. Every other folder stays, because another
        database, such as the one in Docker, can use the same data folder and its jobs can start with the same characters.
        """
        if self._data_dir is None:
            return
        failed = set(failed_job_ids)
        old_failed = {job_id[:OLD_ID_LENGTH] for job_id in failed}
        for folder in (self._data_dir / RESULTS).glob("*-*"):
            owner = folder.name.rpartition("-")[2]
            if owner in failed:
                shutil.rmtree(folder, ignore_errors=True)
                if folder.exists():
                    logger.warning("Could not delete the unfinished video analysis %s", folder.name)
            elif owner in old_failed:
                logger.warning("Kept %s: it may be unfinished, but its short ID does not prove it", folder.name)

    def replay(self, analysis_id: str) -> Path:
        path = self.folder(analysis_id) / "replay.mp4"
        if not path.is_file():
            raise ApiError(404, "replay_not_found", "The replay of this analysis is not on this computer.")
        return path

    def accuracy(self, analysis_id: str) -> dict[str, Any]:
        path = self.folder(analysis_id) / "accuracy.json"
        if not path.is_file():
            raise ApiError(404, "accuracy_not_found", "This analysis has no comparison with a manual count.")
        return json.loads(path.read_text(encoding="utf-8"))

    async def save_upload(self, content_type: str, announced_bytes: int, chunks: AsyncIterator[bytes]) -> str:
        """Check an uploaded clip and keep it only when it is an approved one. Returns its clip ID."""
        if content_type.split(";")[0].strip().lower() != "video/mp4":
            raise ApiError(415, "wrong_file_type", "Upload an MP4 video.")
        too_large = ApiError(413, "clip_too_large", f"A clip can have at most {MAX_UPLOAD_BYTES // 1_000_000} MB.")
        if announced_bytes > MAX_UPLOAD_BYTES:
            raise too_large
        if importlib.util.find_spec("cv2") is None:
            raise ApiError(503, "detector_unavailable", "Clips cannot be checked on this computer.")
        folder = self.data_dir / "team-cctv/prepared"
        try:
            folder.mkdir(parents=True, exist_ok=True)
            file = tempfile.NamedTemporaryFile(dir=folder, prefix="upload-", suffix=".part", delete=False)  # noqa: SIM115
        except OSError as error:
            raise ApiError(503, "storage_unavailable", "Clips cannot be saved on this computer.") from error
        part = Path(file.name)
        try:
            digest, size, start = hashlib.sha256(), 0, b""
            with file:
                async for chunk in chunks:
                    size += len(chunk)  # counted here too, because the announced size can be wrong
                    if size > MAX_UPLOAD_BYTES:
                        raise too_large
                    start = start or chunk[:12]
                    digest.update(chunk)
                    await run_in_threadpool(file.write, chunk)
            length_s = await run_in_threadpool(clip_length_s, part) if start[4:8] == b"ftyp" else 0.0
            if length_s <= 0:
                raise ApiError(415, "wrong_file_type", "This file is not an MP4 video that can be read.")
            if length_s > MAX_CLIP_S + CLIP_LENGTH_TOLERANCE_S:
                raise ApiError(413, "clip_too_long", f"A clip can be at most {MAX_CLIP_S // 60} minutes long.")
            for clip_id, config in approved_clips().items():
                if digest.hexdigest() == config["sha256"]:
                    part.replace(folder / config["file"])
                    return clip_id
            message = "This clip is not on the approved list. New clips need counting lines and a manual count first."
            raise ApiError(422, "clip_not_approved", message)
        finally:
            part.unlink(missing_ok=True)
