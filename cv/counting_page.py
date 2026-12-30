"""Make the page and video that a person uses to count vehicles by hand (TT-051). The detector is not run.

.venv\\Scripts\\python -m cv.counting_page cv/configs/pettah-a.json validation test
"""

import argparse
import json
import os
import subprocess
from pathlib import Path

import cv2

from cv.ground_truth import CLASSES
from cv.pipeline import ROOT, ClipError, load_config, read_frames, sha256
from cv.steady import Steadier, move

SIZE = (1280, 720)
TEMPLATE = Path(__file__).with_name("counting_page.html")


def draw_guide(frame, matrix, lines, time_s: float, start_s: int, interval_s: int):
    """Draw the counting lines on their piece of road, with the time and the interval number."""
    frame = frame.copy()
    back = cv2.invertAffineTransform(matrix)
    for line in lines:
        start, end = (tuple(int(v) for v in p) for p in move(back, [line["start_px"], line["end_px"]]).round())
        cv2.line(frame, start, end, (0, 255, 255), 2, cv2.LINE_AA)
    text = f"{time_s:.1f} s   interval {int((time_s - start_s) // interval_s) + 1}"
    for colour, width in (((0, 0, 0), 6), ((255, 255, 255), 2)):
        cv2.putText(frame, text, (30, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.2, colour, width)
    return cv2.resize(frame, SIZE, interpolation=cv2.INTER_AREA)


def write_video(config: dict, clip: Path, section: str, path: Path) -> float:
    """Write the section with its guide lines. Returns the clip time of its first frame."""
    start_s, end_s = config["sections"][section]
    _, reference = next(read_frames(clip, config["reference_s"], config["reference_s"] + 1))
    steadier = Steadier(reference)
    video = cv2.VideoCapture(str(clip))
    fps = video.get(cv2.CAP_PROP_FPS)
    video.release()
    # H.264, because browsers cannot play the format OpenCV writes. A key frame every half second makes stepping quick.
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{SIZE[0]}x{SIZE[1]}"]
    command += ["-r", f"{fps:.6f}", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21"]
    command += ["-g", "15", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(path)]
    first = None
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for time_s, frame in read_frames(clip, start_s, end_s):
            first = time_s if first is None else first
            guide = draw_guide(
                frame, steadier.to_reference(frame), config["lines"], time_s, start_s, config["interval_s"]
            )
            encoder.stdin.write(guide.tobytes())
        encoder.stdin.close()
    if encoder.returncode:
        raise OSError("FFmpeg could not write the counting video")
    return first


def write_page(config: dict, section: str, first_frame_s: float, video_name: str, path: Path) -> None:
    start_s, end_s = config["sections"][section]
    settings = {
        "clip_id": config["clip_id"],
        "section": section,
        "start_s": start_s,
        "end_s": end_s,
        "first_frame_s": first_frame_s,
        "video": video_name,
        "classes": list(CLASSES),
        # Each road is one-way. The rare vehicle going the wrong way has its own tick box.
        "lines": [{"id": z["id"], "usual": z["usual"], "wrong": wrong_way(z)} for z in config["lines"]],
    }
    text = TEMPLATE.read_text(encoding="utf-8")
    path.write_text(text.replace("/*SETTINGS*/ null", json.dumps(settings)), encoding="utf-8")


def wrong_way(line: dict) -> str:
    return line["to_right"] if line["usual"] == line["to_left"] else line["to_left"]


def make(config: dict, clip: Path, section: str, output: Path) -> Path:
    output = Path(output).resolve()
    if output.is_relative_to(ROOT):
        raise ValueError("Write counting videos outside the repository: they can show faces and number plates")
    output.mkdir(parents=True, exist_ok=True)
    video = output / f"{config['clip_id']}-{section}-count.mp4"
    page = output / f"count-{section}.html"
    write_page(config, section, write_video(config, clip, section, video), video.name, page)
    return page


def main():
    parser = argparse.ArgumentParser(description="Make the pages for counting vehicles by hand")
    parser.add_argument("config", type=Path)
    parser.add_argument("sections", nargs="+")
    args = parser.parse_args()
    config = load_config(args.config)
    folder = Path(os.environ["TT_DATA_DIR"]) / "team-cctv"
    clip = folder / "prepared" / config["file"]
    if not clip.is_file() or sha256(clip) != config["sha256"]:
        raise ClipError("The clip is missing or is not the one in the config")
    for section in args.sections:
        print(make(config, clip, section, folder / "counting"))


if __name__ == "__main__":
    main()
