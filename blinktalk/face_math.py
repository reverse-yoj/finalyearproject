"""Module 1: the geometry. Turns face landmark points into two numbers:
how open the eyes are (EAR) and how far the head has moved."""
import math

RIGHT_EYE = (33, 160, 158, 133, 153, 144)   # p1..p6
LEFT_EYE = (362, 385, 387, 263, 373, 380)
NOSE_TIP = 1
CHEEK_A, CHEEK_B = 234, 454                 # the two sides of the face


def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def eye_aspect_ratio(p1, p2, p3, p4, p5, p6) -> float:
    """EAR = (|p2-p6| + |p3-p5|) / (2 |p1-p4|). Open ~0.3, closed ~0.1."""
    width = _dist(p1, p4)
    if width == 0:
        return 0.0
    return (_dist(p2, p6) + _dist(p3, p5)) / (2 * width)


def both_eyes_ear(points) -> float:
    right = eye_aspect_ratio(*(points[i] for i in RIGHT_EYE))
    left = eye_aspect_ratio(*(points[i] for i in LEFT_EYE))
    return (right + left) / 2


def head_pose(points) -> tuple[float, float]:
    """Return (turn, roll).

    turn: nose offset from the face centre, measured along the cheek-to-cheek
          line and divided by face width. 0 when facing the camera.
    roll: angle of the cheek-to-cheek line in degrees (head tilted to shoulder).
    """
    a, b, nose = points[CHEEK_A], points[CHEEK_B], points[NOSE_TIP]
    dx, dy = b[0] - a[0], b[1] - a[1]
    width_sq = dx * dx + dy * dy
    if width_sq == 0:
        return 0.0, 0.0
    along = ((nose[0] - a[0]) * dx + (nose[1] - a[1]) * dy) / width_sq
    return along - 0.5, math.degrees(math.atan2(dy, dx))


def angle_difference(a: float, b: float) -> float:
    """Smallest signed difference between two angles in degrees."""
    return (a - b + 180) % 360 - 180
