"""Make the page where a person names the reason for each error in the validation section (TT-052).

    .venv\\Scripts\\python -m cv.error_page cv/configs/pettah-a-tuned.json

Needs the validation analysis of the same config (cv.pipeline). The page and its video stay outside the repository.
"""

import argparse
import json
import math
import os
import subprocess
from pathlib import Path

from cv.evaluate import TRUTH
from cv.ground_truth import ManualCount, match, read_count
from cv.pipeline import ROOT, analysis_id, choose_section, load_config

SECTION = "validation"
REASONS = {
    "missed": {
        "hidden": "Hidden by another vehicle",
        "no_box": "Clear to see, but no box",
        "shared_box": "One box for two vehicles",
        "other_time": "Counted more than 1 s earlier or later",
        "not_counted": "Had its own box, but was not counted",
        "person_error": "No such vehicle: my count is wrong",
        "not_sure": "Not sure",
    },
    "extra": {
        "twice": "The same vehicle counted twice",
        "other_time": "Counted more than 1 s earlier or later",
        "no_vehicle": "No vehicle crossed the line",
        "person_error": "Real vehicle: I missed it",
        "not_sure": "Not sure",
    },
}


def errors(truth: ManualCount, found: ManualCount) -> list[dict]:
    """Vehicles only the person has (missed) and vehicles only the detector has (extra), in time order."""
    _, missed, extra = match(truth, found)
    rows = [("missed", c) for c in missed] + [("extra", c) for c in extra]
    rows.sort(key=lambda row: row[1].time_s)
    return [
        {"error": kind, "time_s": round(c.time_s, 2), "line_id": c.line_id, "class": c.vehicle_class}
        for kind, c in rows
    ]


def write_page(folder: Path, truth: ManualCount, found: ManualCount, video: str, first_frame_s: float) -> Path:
    folder = Path(folder).resolve()
    if folder.is_relative_to(ROOT):
        raise ValueError("Keep the page and its video outside the repository")
    settings = {"items": errors(truth, found), "reasons": REASONS, "video": video, "first_frame_s": first_frame_s}
    text = Path(__file__).with_name("error_page.html").read_text(encoding="utf-8")
    path = folder / f"errors-{truth.section}.html"
    path.write_text(text.replace("/*SETTINGS*/ null", json.dumps(settings)), encoding="utf-8")
    return path


def main():
    parser = argparse.ArgumentParser(description="Make the page for naming the reason of each validation error")
    parser.add_argument("config", type=Path)
    config = load_config(parser.parse_args().config)
    folder = Path(os.environ["TT_DATA_DIR"]) / "team-cctv"
    name = analysis_id(config, choose_section(config, SECTION))
    analysis = json.loads((folder / "analyses" / f"{name}.json").read_text(encoding="utf-8"))
    output = folder / "errors"
    output.mkdir(exist_ok=True)
    video = output / f"{name}.mp4"
    # H.264, because browsers cannot play the format OpenCV writes.
    command = ["ffmpeg", "-v", "error", "-y", "-i", str(folder / "analyses" / f"{name}.mp4"), "-c:v", "libx264"]
    command += ["-preset", "veryfast", "-crf", "21", "-g", "15", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    subprocess.run([*command, str(video)], check=True)
    start_s, fps = config["sections"][SECTION][0], analysis["clip_fps"]
    truth = read_count(TRUTH / f"{SECTION}_gayashan.csv")
    found = read_count(folder / "analyses" / f"{name}-crossings.csv")
    print(write_page(output, truth, found, video.name, math.ceil(start_s * fps - 1e-6) / fps))


if __name__ == "__main__":
    main()
