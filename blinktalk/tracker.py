"""Module 1: webcam -> face landmarks -> FaceSample numbers.
Pictures stay in memory for one frame only. Nothing is saved."""
import queue
import threading
import time

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_tasks
from mediapipe.tasks.python import vision

from . import config
from .blink_events import FaceSample
from .face_math import LEFT_EYE, RIGHT_EYE, both_eyes_ear, head_pose


class FaceReader:
    """Turns one picture into a FaceSample using MediaPipe Face Landmarker."""

    def __init__(self):
        if not config.FACE_MODEL.exists():
            raise FileNotFoundError(f"Missing {config.FACE_MODEL}. Run setup.bat again.")
        self._landmarker = vision.FaceLandmarker.create_from_options(
            vision.FaceLandmarkerOptions(
                # Loaded as bytes: MediaPipe can fail on Windows paths with spaces.
                base_options=mp_tasks.BaseOptions(model_asset_buffer=config.FACE_MODEL.read_bytes()),
                running_mode=vision.RunningMode.VIDEO, num_faces=1))
        self._last_ms = -1
        self.eye_points = []

    def read(self, frame_bgr, t: float) -> FaceSample:
        ms = max(int(t * 1000), self._last_ms + 1)     # must always increase
        self._last_ms = ms
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        result = self._landmarker.detect_for_video(
            mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), ms)
        if not result.face_landmarks:
            self.eye_points = []
            return FaceSample(t=t, face_found=False)
        height, width = frame_bgr.shape[:2]
        points = [(p.x * width, p.y * height) for p in result.face_landmarks[0]]
        self.eye_points = [points[i] for i in RIGHT_EYE + LEFT_EYE]
        turn, roll = head_pose(points)
        return FaceSample(t=t, ear=both_eyes_ear(points), turn=turn, roll=roll)

    def close(self):
        self._landmarker.close()


class CameraTracker:
    """Reads the webcam in the background and queues one FaceSample per frame."""

    def __init__(self, camera_index: int | None = None):
        self.samples: queue.Queue[FaceSample] = queue.Queue()
        self.preview = None              # latest small picture, for the screen only
        self.error: str | None = None
        self.fps = 0.0
        self._index = int(config.env("CAMERA_INDEX", "0") or 0) if camera_index is None else camera_index
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def drain(self) -> list[FaceSample]:
        out = []
        while True:
            try:
                out.append(self.samples.get_nowait())
            except queue.Empty:
                return out

    def close(self):
        self._stop.set()
        self._thread.join(timeout=5)

    def _run(self):
        camera = reader = None
        try:
            reader = FaceReader()
            camera = cv2.VideoCapture(self._index, cv2.CAP_DSHOW)
            camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            if not camera.isOpened():
                raise RuntimeError("Webcam not found, or another app is using it.")
            misses, last = 0, time.monotonic()
            while not self._stop.is_set():
                ok, frame = camera.read()
                t = time.monotonic()
                if not ok:
                    misses += 1
                    if misses > 50:
                        raise RuntimeError("The webcam stopped sending pictures.")
                    time.sleep(0.02)
                    continue
                misses = 0
                self.samples.put(reader.read(frame, t))
                self.fps = 0.9 * self.fps + 0.1 / max(t - last, 1e-3)
                last = t
                for x, y in reader.eye_points:
                    cv2.circle(frame, (int(x), int(y)), 2, (0, 255, 0), -1)
                small = cv2.resize(cv2.flip(frame, 1), (320, 240))
                self.preview = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
        except Exception as error:
            self.error = str(error)
        finally:
            if camera is not None:
                camera.release()
            if reader is not None:
                reader.close()
