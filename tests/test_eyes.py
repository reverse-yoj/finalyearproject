import pytest

from blinktalk.blink_events import BlinkDetector, Calibration, FaceSample
from blinktalk.calibration import CalibrationError, calibrate, valid_code
from blinktalk.face_math import angle_difference, eye_aspect_ratio, head_pose
from blinktalk.gestures import Gesture, GestureDetector
from blinktalk.intent import RuleIntent
from .helpers import CLOSED, OPEN, frames


def gestures(segments):
    d = GestureDetector(Calibration(), RuleIntent())
    return [g for g in (d.update(s) for s in frames(segments)) if g]


def test_ear_matches_hand_calculation():
    # eye 10 wide, lids 3 apart: (3 + 3) / (2 * 10) = 0.3
    assert eye_aspect_ratio((0, 0), (3, 1.5), (7, 1.5), (10, 0), (7, -1.5), (3, -1.5)) == pytest.approx(0.3)


def test_head_pose_is_independent_of_roll_for_lying_patient():
    upright = {234: (0, 0), 454: (100, 0), 1: (70, 10)}
    lying = {234: (0, 0), 454: (0, 100), 1: (-10, 70)}
    assert head_pose(upright)[0] == pytest.approx(0.2)
    assert head_pose(lying)[0] == pytest.approx(0.2)
    assert head_pose(lying)[1] == pytest.approx(90)


def test_angle_difference_wraps():
    assert angle_difference(179, -179) == pytest.approx(-2)


def test_blink_duration_is_measured():
    d = BlinkDetector(Calibration())
    events = [e for e in map(d.update, frames([(1, OPEN), (1, CLOSED), (1, OPEN)])) if e]
    assert len(events) == 1
    assert events[0].duration == pytest.approx(1.0, abs=0.05)
    assert events[0].min_openness == pytest.approx(0)
    assert events[0].closing_speed > 0 and events[0].opening_speed > 0


def test_natural_blinks_never_select():
    assert gestures([(1, OPEN), (0.2, CLOSED)] * 20 + [(1, OPEN)]) == []


def test_deliberate_blink_selects_once():
    assert gestures([(1, OPEN), (1, CLOSED), (1, OPEN)]) == [Gesture.SELECT]


def test_long_closure_is_rest_not_select():
    assert gestures([(1, OPEN), (6, CLOSED), (1, OPEN)]) == [Gesture.REST]


def test_blink_after_rest_selects_again():
    assert gestures([(1, OPEN), (4, CLOSED), (1, OPEN), (1, CLOSED), (1, OPEN)]) == [Gesture.REST, Gesture.SELECT]


@pytest.mark.parametrize("moved", [{"turn": 0.2}, {"turn": -0.2}, {"roll": 25}])
def test_held_head_movement_is_back_once(moved):
    assert gestures([(1, OPEN), (3, moved), (1, OPEN)]) == [Gesture.BACK]


def test_quick_head_movement_is_ignored():
    assert gestures([(1, OPEN), (0.5, {"turn": 0.2}), (1, OPEN)]) == []


def test_losing_the_face_does_not_select():
    assert gestures([(1, OPEN), (0.5, CLOSED), (1, {"face_found": False}), (1, OPEN)]) == []


def test_calibration_uses_patients_own_eyes():
    c = calibrate(frames([(3, {"ear": 0.24, "roll": 80})]), frames([(2, {"ear": 0.12})]))
    assert c.threshold == pytest.approx(0.18)
    assert c.roll == 80


def test_calibration_rejects_bad_input():
    with pytest.raises(CalibrationError):
        calibrate(frames([(3, OPEN)]), frames([(2, OPEN)]))
    with pytest.raises(CalibrationError):
        calibrate(frames([(3, {"face_found": False})]), frames([(2, CLOSED)]))


def test_codes_not_names():
    assert valid_code(" p01 ") == "P01"
    for bad in ("Ravi", "../P01", ""):
        with pytest.raises(ValueError):
            valid_code(bad)


def test_camera_pause_during_natural_blink_does_not_select():
    before = frames([(1, OPEN), (0.1, CLOSED)])
    after = frames([(0.1, CLOSED), (1, OPEN)], start=before[-1].t + 1.3)
    d = GestureDetector(Calibration(), RuleIntent())
    assert [g for g in map(d.update, before + after) if g] == []
