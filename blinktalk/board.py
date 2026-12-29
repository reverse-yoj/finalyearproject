"""Module 3: row-column scanning. Pure logic, no window and no camera."""
from dataclasses import dataclass

from . import config
from .gestures import Gesture
from .phrases import PhraseBook, Tile


@dataclass(frozen=True)
class SpeakRequest:
    """The patient finished choosing: turn these picks into a sentence."""
    picks: tuple[Tile, ...]


@dataclass(frozen=True)
class SpeakNow:
    """Say this tile straight away (Yes / No)."""
    tile: Tile


@dataclass(frozen=True)
class AskConfirm:
    tile: Tile


@dataclass(frozen=True)
class RaiseAlert:
    tile: Tile


class Board:
    ROWS, TILES, CONFIRM, PAUSED = "rows", "tiles", "confirm", "paused"
    ROW_VISITS = 2           # passes over a row's tiles before going back to rows

    def __init__(self, book: PhraseBook):
        self.book = book
        self.picks: list[Tile] = []
        self.pending: Tile | None = None
        self._to_rows()

    def _to_rows(self):
        self.mode, self.row, self.col = self.ROWS, 0, 0
        self.pending, self._elapsed, self._steps = None, 0.0, 0

    @property
    def confirm_left(self) -> float:
        return max(0.0, config.CONFIRM_WINDOW_S - self._elapsed)

    def highlighted(self) -> list[Tile]:
        if self.mode == self.ROWS:
            return self.book.rows[self.row]
        if self.mode == self.TILES:
            return [self.book.rows[self.row][self.col]]
        return [self.pending] if self.mode == self.CONFIRM else []

    def tick(self, dt: float):
        """Advance time. Do not call this while the patient's eyes are closed,
        otherwise the highlight moves during the blink that selects it."""
        if self.mode == self.PAUSED:
            return
        self._elapsed += dt
        if self.mode == self.CONFIRM:
            if self._elapsed >= config.CONFIRM_WINDOW_S:
                self._to_rows()
            return
        if self._elapsed < config.SCAN_STEP_S:
            return
        self._elapsed = 0.0
        if self.mode == self.ROWS:
            self.row = (self.row + 1) % len(self.book.rows)
            return
        self._steps += 1
        width = len(self.book.rows[self.row])
        if self._steps >= self.ROW_VISITS * width:
            self._to_rows()
        else:
            self.col = (self.col + 1) % width

    def handle(self, gesture: Gesture) -> list:
        """React to a gesture. Returns the actions the app must carry out."""
        if gesture is Gesture.REST:
            self._to_rows()
            self.mode = self.PAUSED
            return []
        if gesture is Gesture.BACK:
            if self.mode != self.PAUSED:
                self._back()
            return []
        if self.mode == self.PAUSED:
            self._to_rows()
            return []
        if self.mode == self.ROWS:
            self.mode, self.col, self._elapsed, self._steps = self.TILES, 0, 0.0, 0
            return []
        if self.mode == self.CONFIRM:
            return self._confirmed()
        return self._choose(self.book.rows[self.row][self.col])

    def _back(self):
        """Undo one step: leave a row or a confirmation, else remove a pick."""
        if self.mode == self.ROWS and self.picks:
            self.picks.pop()
        self._to_rows()

    def _choose(self, tile: Tile) -> list:
        self._to_rows()
        if tile.kind == "back":
            self._back()
            return []
        if tile.kind == "speak":
            return self._finish()
        if tile.kind == "instant":
            return [SpeakNow(tile)]
        if tile.urgent:
            self.mode, self.pending = self.CONFIRM, tile
            return [AskConfirm(tile)]
        return self._add(tile)

    def _confirmed(self) -> list:
        tile = self.pending
        self._to_rows()
        actions = [RaiseAlert(tile)]
        if not tile.complete:
            actions += self._add(tile)
        return actions

    def _add(self, tile: Tile) -> list:
        if tile not in self.picks:
            self.picks.append(tile)
        return self._finish() if len(self.picks) >= config.MAX_PICKS else []

    def _finish(self) -> list:
        if not self.picks:
            return []
        picks, self.picks = tuple(self.picks), []
        return [SpeakRequest(picks)]
