from blinktalk.blink_events import FaceSample

FPS = 30


def frames(segments, start=0.0):
    """segments: list of (seconds, dict of FaceSample fields)."""
    t, out = start, []
    for seconds, fields in segments:
        for _ in range(round(seconds * FPS)):
            out.append(FaceSample(t=t, **{"ear": 0.30, **fields}))
            t += 1 / FPS
    return out


OPEN, CLOSED = {"ear": 0.30}, {"ear": 0.10}
