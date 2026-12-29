"""Module 2: measure natural blinks in the public Eyeblink8 / Talking Face videos.
The result (data/public/natural_blinks.csv) is already in the repo, so the team
does not need to run this. It is kept so the numbers can be reproduced.

Download and unzip from https://www.blinkingmatters.com/research, then run:
  python -m tools.extract_natural_blinks <folder with the unzipped videos>"""
import csv
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import median, quantiles

import cv2

from blinktalk import config
from blinktalk.blink_events import FEATURES, BlinkDetector, Calibration
from blinktalk.tracker import FaceReader

COLUMNS = ["person", "source", "label", *FEATURES]


def read_annotations(path: Path) -> dict[int, tuple[int, int]]:
    """.tag file -> {blink number: (first frame, last frame)}"""
    frames, inside = defaultdict(list), False
    for line in path.read_text(errors="ignore").splitlines():
        if line.startswith("#start"):
            inside = True
        elif line.startswith("#end"):
            break
        elif inside and ":" in line:
            parts = line.split(":")
            if int(parts[1]) >= 0:
                frames[int(parts[1])].append(int(parts[0]))
    return {k: (min(v), max(v)) for k, v in frames.items()}


def frames_near_blinks(annotations, fps) -> set[int]:
    """One second either side of every marked blink."""
    margin = round(fps)
    return {f for a, b in annotations.values() for f in range(max(0, a - margin), b + margin + 1)}


def measure(video: Path, wanted: set[int], sample_every: int = 30):
    """Measure the wanted frames, plus an even sample of the rest for calibration."""
    capture, reader = cv2.VideoCapture(str(video)), FaceReader()
    fps = capture.get(cv2.CAP_PROP_FPS) or 30
    near, spread, index = [], [], 0
    while capture.grab():
        if index in wanted or index % sample_every == 0:
            ok, frame = capture.retrieve()
            if ok:
                sample = reader.read(frame, index / fps)
                if index in wanted:
                    near.append(sample)
                if index % sample_every == 0:
                    spread.append(sample)
        index += 1
    capture.release()
    reader.close()
    return near, spread, fps


def blinks_in(near, spread, annotations, fps):
    """Keep only detected closures that a human annotator also marked as a blink."""
    # No "close your eyes" step in these videos: open eyes come from the even
    # sample, closed eyes from the lowest EARs seen around the marked blinks.
    open_ear = median(s.ear for s in spread if s.face_found)
    closed_ear = quantiles([s.ear for s in near if s.face_found], n=200)[0]
    detector, kept, previous = BlinkDetector(Calibration(open_ear=open_ear, closed_ear=closed_ear)), [], None
    for s in near:
        if previous is not None and s.t - previous > 1.5 / fps:
            detector.reset()                 # jumped to the next marked blink
        previous = s.t
        event = detector.update(s)
        if event and any(a / fps <= event.end and event.start <= b / fps for a, b in annotations.values()):
            kept.append(event)
    return kept


def process(tag: Path):
    videos = [p for p in tag.parent.iterdir() if p.suffix.lower() in (".avi", ".mp4", ".mov")]
    video = next((v for v in videos if v.stem == tag.stem), videos[0] if videos else None)
    if video is None:
        return tag, None, []
    annotations = read_annotations(tag)
    capture = cv2.VideoCapture(str(video))
    fps = capture.get(cv2.CAP_PROP_FPS) or 30
    capture.release()
    near, spread, fps = measure(video, frames_near_blinks(annotations, fps))
    return tag, (len(annotations), fps, len(near)), blinks_in(near, spread, annotations, fps)


def main(folder: Path):
    rows = []
    # Two videos at a time keeps an 8 GB laptop usable.
    with ProcessPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(process, sorted(folder.rglob("*.tag"))))
    for index, (tag, info, events) in enumerate(results, 1):
        if info is None:
            print(f"{tag}: no video")
            continue
        print(f"{tag.parent.name}/{tag.stem}: {info[2]} frames measured at {info[1]:.0f} fps, "
              f"{len(events)} of {info[0]} marked blinks measured", flush=True)
        rows += [[f"PUB{index}", "public", "natural", *(round(v, 5) for v in e.features())] for e in events]
    out = config.NATURAL_BLINKS_CSV
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(COLUMNS)
        writer.writerows(rows)
    print(f"Saved {len(rows)} natural blinks to {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
