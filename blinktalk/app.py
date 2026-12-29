"""The main BlinkTalk window.   Run:  python -m blinktalk.app
Keyboard practice mode: SPACE = deliberate blink, B = head movement, R = rest."""
import queue
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

from . import calibration, config
from .alerts import AlertManager
from .board import AskConfirm, Board, RaiseAlert, SpeakNow, SpeakRequest
from .gestures import Gesture, GestureDetector
from .intent import load_intent
from .phrases import LANGUAGES, PhraseBook
from .request_log import RequestLog
from .sentences import make_sentence
from .voice import Voice

BG, PANEL, TILE, TEXT, MUTED = "#101820", "#1b2733", "#26384a", "#ffffff", "#a9b8c6"
LIT, LIT_TEXT, URGENT, OK = "#ffd23f", "#101820", "#ff6b6b", "#4cd694"
FONT = "Nirmala UI"          # a Windows font that has Tamil and Hindi letters
TICK_MS = 30
OPEN_S, CLOSE_S, SETTLE_S = 4.0, 3.0, 1.0


class App:
    def __init__(self, root: tk.Tk, voice=None, log=None, alerts=None):
        self.root = root
        self.book = PhraseBook()
        self.voice = voice or Voice()
        self.log = log or RequestLog()
        self.inbox: queue.Queue = queue.Queue()      # results from background threads
        self.alerts = alerts or AlertManager(
            self.log, self.voice.alarm, lambda s: self.inbox.put(("alert", s)))
        self.tracker = self.detector = self.board = None
        self.calibrating = None
        self.last_tick = time.monotonic()
        self.first_pick_at = None
        self.beeped = False
        self.face_ok = True
        self.photo = None
        root.title("BlinkTalk")
        root.configure(bg=BG)
        root.geometry("1240x760")
        root.minsize(1000, 640)
        root.state("zoomed")         # fill the screen, whatever its size
        root.protocol("WM_DELETE_WINDOW", self.close)
        for key, gesture in (("<space>", Gesture.SELECT), ("b", Gesture.BACK), ("r", Gesture.REST)):
            root.bind(key, lambda _e, g=gesture: self.on_gesture(g) if self.board else None)
        self._start_screen()
        self._loop()

    # ---------- start screen ----------
    def _start_screen(self):
        self.board = None
        self._clear()
        box = tk.Frame(self.root, bg=BG)
        box.place(relx=0.5, rely=0.5, anchor="center")
        tk.Label(box, text="BlinkTalk", font=(FONT, 40, "bold"), bg=BG, fg=TEXT).pack(pady=(0, 4))
        tk.Label(box, text="Student prototype. Not a certified medical device.",
                 font=(FONT, 12), bg=BG, fg=MUTED).pack(pady=(0, 24))
        form = tk.Frame(box, bg=BG)
        form.pack()
        tk.Label(form, text="Patient code (e.g. P01)", font=(FONT, 14), bg=BG, fg=TEXT).grid(row=0, column=0, sticky="e", padx=10, pady=8)
        self.code_box = tk.Entry(form, font=(FONT, 14), width=14)
        self.code_box.insert(0, "P01")
        self.code_box.grid(row=0, column=1, sticky="w")
        tk.Label(form, text="Patient's language", font=(FONT, 14), bg=BG, fg=TEXT).grid(row=1, column=0, sticky="e", padx=10, pady=8)
        self.language_box = ttk.Combobox(form, values=list(LANGUAGES.values()), state="readonly", font=(FONT, 14), width=12)
        self.language_box.set("English")
        self.language_box.grid(row=1, column=1, sticky="w")
        for text, command in (("Start (calibrates the first time)", lambda: self.begin()),
                              ("Calibrate again and start", lambda: self.begin(recalibrate=True)),
                              ("Practice with keyboard, no camera", lambda: self.begin(camera=False))):
            tk.Button(box, text=text, command=command, font=(FONT, 14), width=34, bg=TILE, fg=TEXT,
                      activebackground=LIT, relief="flat", pady=6).pack(pady=6)

    def begin(self, camera=True, recalibrate=False):
        try:
            self.patient = calibration.valid_code(self.code_box.get())
        except ValueError as error:
            messagebox.showwarning("BlinkTalk", str(error))
            return
        self.lang = next(k for k, v in LANGUAGES.items() if v == self.language_box.get())
        self.root.focus_set()
        self._board_screen()
        if not camera:
            self.board = Board(self.book)
            self.status("Practice: SPACE = blink, B = head movement, R = rest")
            return
        from .tracker import CameraTracker
        self.tracker = CameraTracker()
        saved = None if recalibrate else calibration.load(self.patient)
        self._ready(saved) if saved else self._start_calibration()

    def _ready(self, profile):
        self.calibrating = None
        self.detector = GestureDetector(profile, load_intent())
        self.board = Board(self.book)
        self.first_pick_at = None
        self.status(f"Ready. Blink check: {self.detector.intent.name}")

    # ---------- calibration ----------
    def _start_calibration(self):
        self.calibrating = {"stage": "open", "since": None, "open": [], "closed": []}
        self._prompt("eyes_open")

    def _calibrate(self, sample):
        c = self.calibrating
        if not sample.face_found:
            self.status("Face not visible. Adjust the camera.")
            return
        c["since"] = c["since"] or sample.t
        spent = sample.t - c["since"]
        # Extra settling time lets the spoken instruction finish first.
        settle = SETTLE_S + 2.0
        if spent > settle:
            c[c["stage"]].append(sample)
        if c["stage"] == "open" and spent > settle + OPEN_S:
            c["stage"], c["since"] = "closed", None
            self._prompt("eyes_closed")
        elif c["stage"] == "closed" and spent > settle + CLOSE_S:
            self.voice.beep()
            try:
                profile = calibration.calibrate(c["open"], c["closed"])
            except calibration.CalibrationError as error:
                self.calibrating = None
                messagebox.showwarning("Calibration", f"{error}\n\nLet's try again.")
                self.tracker.drain()
                self._start_calibration()
                return
            calibration.save(self.patient, profile)
            self._ready(profile)

    def _prompt(self, name):
        line = self.book.prompts[name][self.lang]
        self.status(line)
        self.voice.say(line, self.lang)

    # ---------- main screen ----------
    def _clear(self):
        for child in self.root.winfo_children():
            child.destroy()

    def _board_screen(self):
        self._clear()
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)
        self.sentence_label = tk.Label(self.root, text="", font=(FONT, 22), bg=PANEL, fg=TEXT,
                                       anchor="w", padx=16, pady=12, wraplength=1100, justify="left")
        self.sentence_label.grid(row=0, column=0, columnspan=2, sticky="ew")
        grid = tk.Frame(self.root, bg=BG)
        grid.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        self.tiles = {}
        for r, row in enumerate(self.book.rows):
            grid.rowconfigure(r, weight=1, uniform="r")
            for c, tile in enumerate(row):
                grid.columnconfigure(c, weight=1, uniform="c")
                frame = tk.Frame(grid, bg=TILE, highlightthickness=3,
                                 highlightbackground=URGENT if tile.urgent else TILE)
                frame.grid(row=r, column=c, sticky="nsew", padx=5, pady=5)
                middle = tk.Frame(frame, bg=TILE)
                middle.place(relx=0.5, rely=0.5, anchor="center", relwidth=1)
                big = tk.Label(middle, text=tile.text[self.lang], font=(FONT, 19, "bold"),
                               bg=TILE, fg=TEXT, wraplength=195)
                big.pack()
                parts = [frame, middle, big]
                if self.lang != "en":
                    small = tk.Label(middle, text=tile.text["en"], font=(FONT, 11), bg=TILE, fg=MUTED)
                    small.pack()
                    parts.append(small)
                self.tiles[tile.id] = parts
        side = tk.Frame(self.root, bg=PANEL, width=340)
        side.grid(row=1, column=1, sticky="ns", padx=(0, 10), pady=10)
        side.grid_propagate(False)
        side.pack_propagate(False)
        self.camera_view = tk.Label(side, bg="#000000", fg=MUTED, text="No camera")
        self.camera_view.pack(padx=10, pady=10)
        self.eye_label = tk.Label(side, text="", font=(FONT, 12), bg=PANEL, fg=MUTED)
        self.eye_label.pack()
        self.picks_label = tk.Label(side, text="", font=(FONT, 14), bg=PANEL, fg=TEXT, wraplength=310, justify="left")
        self.picks_label.pack(pady=10)
        self.alert_label = tk.Label(side, text="", font=(FONT, 12), bg=PANEL, fg=TEXT, wraplength=310, justify="left")
        self.alert_label.pack(pady=6)
        self.ack_button = tk.Button(side, text="Nurse: acknowledge", font=(FONT, 14, "bold"), bg=URGENT,
                                    fg=LIT_TEXT, relief="flat", takefocus=0,
                                    command=lambda: self.alerts.acknowledge("Laptop button"))
        tk.Button(side, text="Stop and go back", font=(FONT, 11), bg=TILE, fg=TEXT, relief="flat",
                  takefocus=0, command=self.stop).pack(side="bottom", pady=10)
        self.status_label = tk.Label(self.root, text="", font=(FONT, 14), bg=PANEL, fg=LIT, anchor="w", padx=16, pady=6)
        self.status_label.grid(row=2, column=0, columnspan=2, sticky="ew")

    def status(self, text):
        if self.status_label.cget("text") != text:
            self.status_label.config(text=text)

    # ---------- the loop ----------
    def _loop(self):
        try:
            self._step()
        except Exception as error:          # one bad frame must not stop the board
            print(f"Loop problem: {type(error).__name__}: {error}")
        self.root.after(TICK_MS, self._loop)

    def _step(self):
        now = time.monotonic()
        dt, self.last_tick = min(now - self.last_tick, 0.5), now
        self._read_inbox()
        if self.tracker:
            if self.tracker.error:
                problem = self.tracker.error
                self.stop()
                messagebox.showerror("Camera", problem)
                return
            for sample in self.tracker.drain():
                self._on_sample(sample)
            self._show_camera()
        if not self.board:
            return
        closed = bool(self.detector and self.detector.eyes_closed)
        # The highlight waits while eyes are closed or the face is lost.
        if not closed and self.face_ok:
            self.board.tick(dt)
        self._draw()

    def _on_sample(self, sample):
        self.face_ok = sample.face_found
        if self.calibrating:
            self._calibrate(sample)
            return
        if not self.detector:
            return
        gesture = self.detector.update(sample)
        # Beep once the blink is long enough, so the patient knows to open again.
        closed = self.detector.closed_for(sample.t)
        if closed >= config.DELIBERATE_MIN_S and not self.beeped:
            self.beeped = True
            self.voice.beep()
        elif closed == 0:
            self.beeped = False
        if gesture:
            self.on_gesture(gesture)

    def on_gesture(self, gesture):
        had_picks = bool(self.board.picks)
        started = self.first_pick_at
        actions = self.board.handle(gesture)
        if self.board.picks and not had_picks:
            self.first_pick_at = time.monotonic()
        for action in actions:
            self._do(action, started or self.first_pick_at)
        if not self.board.picks:
            self.first_pick_at = None

    def _do(self, action, started):
        if isinstance(action, AskConfirm):
            self.voice.say(self.book.prompts["confirm"][self.lang], self.lang, urgent=True)
        elif isinstance(action, SpeakNow):
            self._say_tile(action.tile)
        elif isinstance(action, RaiseAlert):
            # Goes out first, before any sentence or AI work.
            tile = action.tile
            request_id = self.log.add(self.patient, self.lang, [tile.id], tile.sentence[self.lang], "fixed", urgent=True)
            self.alerts.raise_alert(request_id, self.patient, tile.text["en"])
            self._show_sentence(tile.sentence[self.lang])
            self.voice.say(tile.sentence[self.lang], self.lang, urgent=True)
            self.voice.say(self.book.prompts["alerting"][self.lang], self.lang)
        elif isinstance(action, SpeakRequest):
            seconds = round(time.monotonic() - started, 1) if started else None
            threading.Thread(target=self._compose, args=(list(action.picks), self.lang, self.patient, seconds), daemon=True).start()

    def _say_tile(self, tile):
        line = tile.sentence[self.lang]
        self.log.add(self.patient, self.lang, [tile.id], line, "fixed")
        self._show_sentence(line)
        self.voice.say(line, self.lang)

    def _compose(self, picks, lang, patient, seconds):
        """Background thread: AI may take a few seconds."""
        sentence = make_sentence(self.book, picks, lang)
        self.log.add(patient, lang, [t.id for t in picks], sentence.text, sentence.source, seconds)
        if any(t.urgent for t in picks):
            self.alerts.add_details(patient, " ".join(self.book.offline_sentences(picks, "en")))
        self.voice.say(sentence.text, lang, sentence.offline)
        self.inbox.put(("sentence", sentence.text))

    def _read_inbox(self):
        while True:
            try:
                kind, value = self.inbox.get_nowait()
            except queue.Empty:
                return
            if not getattr(self, "sentence_label", None) or not self.sentence_label.winfo_exists():
                continue
            if kind == "sentence":
                self._show_sentence(value)
            else:
                self._show_alert(value)

    def _show_sentence(self, text):
        self.sentence_label.config(text=text)

    def _show_alert(self, s):
        if s["state"] == "acknowledged":
            self.alert_label.config(text=f"Nurse acknowledged ({s['by']})", fg=OK)
            self.ack_button.pack_forget()
            self.voice.say(self.book.prompts["acknowledged"][self.lang], self.lang)
        elif self.alerts.active:
            self.alert_label.config(fg=URGENT, text=f"ALERT: {s['text']}\nTelegram: {s['telegram']}\n"
                                    f"ESP32: {s['esp32']}\nReminders sent: {s['repeats']}")
            self.ack_button.pack(pady=8)

    def _show_camera(self):
        picture = self.tracker.preview
        if picture is None:
            return
        from PIL import Image, ImageTk
        self.photo = ImageTk.PhotoImage(Image.fromarray(picture))
        self.camera_view.config(image=self.photo, text="")
        eyes = "Face not visible" if not self.face_ok else (
            "Eyes closed" if self.detector and self.detector.eyes_closed else "Eyes open")
        self.eye_label.config(text=f"{eyes}   {self.tracker.fps:.0f} fps")

    def _draw(self):
        lit = {t.id for t in self.board.highlighted()}
        for tile_id, parts in self.tiles.items():
            colour = LIT if tile_id in lit else TILE
            if parts[0].cget("bg") == colour:
                continue
            for part in parts:
                part.config(bg=colour)
            parts[2].config(fg=LIT_TEXT if tile_id in lit else TEXT)
            if len(parts) > 3:
                parts[3].config(fg=LIT_TEXT if tile_id in lit else MUTED)
        chosen = " + ".join(t.text[self.lang] for t in self.board.picks) or "-"
        self.picks_label.config(text=f"Chosen: {chosen}")
        if self.board.mode == Board.CONFIRM:
            self.status(f"{self.book.prompts['confirm'][self.lang]}  ({self.board.confirm_left:.0f})")
        elif self.board.mode == Board.PAUSED:
            self.status("Resting. One deliberate blink starts scanning again.")
        elif not self.face_ok:
            self.status("Face not visible. Scanning is waiting.")
        else:
            self.status("Long blink (about 1 second) = select.   Turn or tilt head for 1 second = go back.")

    # ---------- leaving ----------
    def stop(self):
        self._release_camera()
        self._start_screen()

    def _release_camera(self):
        self.detector = self.calibrating = None
        self.face_ok = True
        if self.tracker:
            self.tracker.close()
            self.tracker = None

    def close(self):
        if self.alerts.active and not messagebox.askyesno(
                "Alert still active", "The nurse has not acknowledged yet. Close anyway?"):
            return
        self.alerts.close()
        self._release_camera()
        self.root.destroy()


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
