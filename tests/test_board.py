import pytest

from blinktalk import config, sentences
from blinktalk.board import AskConfirm, Board, RaiseAlert, SpeakNow, SpeakRequest
from blinktalk.gestures import Gesture
from blinktalk.phrases import LANGUAGES, PhraseBook

BOOK = PhraseBook()


def pick(board, tile_id):
    """Scan to a tile the way a patient would, then select it."""
    target = BOOK.tile(tile_id)
    for _ in range(50):
        if target in board.highlighted():
            break
        board.tick(config.SCAN_STEP_S)
    board.handle(Gesture.SELECT)
    for _ in range(50):
        if board.highlighted() == [target]:
            break
        board.tick(config.SCAN_STEP_S)
    return board.handle(Gesture.SELECT)


def ids(board):
    return [t.id for t in board.picks]


def test_grid_is_4_by_4_and_fully_translated():
    assert [len(r) for r in BOOK.rows] == [4] * 4
    for t in BOOK.tiles:
        assert set(t.text) == set(LANGUAGES)
        assert not t.sentence or set(t.sentence) == set(LANGUAGES)


@pytest.mark.parametrize("tile", [t for t in BOOK.tiles if t.kind == "phrase" and not t.urgent], ids=lambda t: t.id)
def test_every_plain_tile_can_be_picked(tile):
    board = Board(BOOK)
    assert pick(board, tile.id) == []
    assert ids(board) == [tile.id]


def test_picks_then_speak():
    board = Board(BOOK)
    pick(board, "water")
    pick(board, "medicine")
    [request] = pick(board, "speak")
    assert [t.id for t in request.picks] == ["water", "medicine"]
    assert board.picks == []


def test_third_pick_speaks_automatically():
    board = Board(BOOK)
    pick(board, "water")
    pick(board, "food")
    assert isinstance(pick(board, "medicine")[0], SpeakRequest)


def test_yes_is_immediate_and_keeps_picks():
    board = Board(BOOK)
    pick(board, "water")
    assert pick(board, "yes") == [SpeakNow(BOOK.tile("yes"))]
    assert ids(board) == ["water"]


@pytest.mark.parametrize("tile_id", ["call_nurse", "breath", "pain"])
def test_urgent_needs_confirmation(tile_id):
    board = Board(BOOK)
    assert pick(board, tile_id) == [AskConfirm(BOOK.tile(tile_id))]
    assert board.handle(Gesture.SELECT)[0] == RaiseAlert(BOOK.tile(tile_id))


def test_unconfirmed_urgent_cancels():
    board = Board(BOOK)
    pick(board, "call_nurse")
    board.tick(config.CONFIRM_WINDOW_S)
    assert board.mode == Board.ROWS and board.picks == []


def test_head_movement_cancels_confirmation():
    board = Board(BOOK)
    pick(board, "call_nurse")
    board.handle(Gesture.BACK)
    assert board.mode == Board.ROWS


def test_pain_then_chest_makes_one_sentence():
    board = Board(BOOK)
    pick(board, "pain")
    board.handle(Gesture.SELECT)
    pick(board, "chest")
    [request] = pick(board, "speak")
    assert BOOK.offline_sentences(request.picks, "en") == ["I have pain in my chest."]


def test_urgent_as_third_pick_alerts_and_speaks():
    board = Board(BOOK)
    pick(board, "water")
    pick(board, "chest")
    pick(board, "pain")
    alert, request = board.handle(Gesture.SELECT)
    assert isinstance(alert, RaiseAlert) and len(request.picks) == 3


def test_back_tile_and_head_remove_last_pick():
    board = Board(BOOK)
    pick(board, "water")
    pick(board, "food")
    pick(board, "back")
    assert ids(board) == ["water"]
    board.handle(Gesture.BACK)
    assert ids(board) == []


def test_speak_with_nothing_chosen_does_nothing():
    assert pick(Board(BOOK), "speak") == []


def test_rest_pauses_until_a_blink():
    board = Board(BOOK)
    board.handle(Gesture.REST)
    board.tick(100)
    assert board.highlighted() == []
    assert board.handle(Gesture.SELECT) == [] and board.mode == Board.ROWS


def test_unused_row_returns_to_rows():
    board = Board(BOOK)
    board.handle(Gesture.SELECT)
    for _ in range(8):
        board.tick(config.SCAN_STEP_S)
    assert board.mode == Board.ROWS


# --- sentences ---
PICKS = [BOOK.tile("water"), BOOK.tile("medicine")]


def use_ai(monkeypatch, reply):
    monkeypatch.setenv("AI_PROVIDER", "gemini")

    def ask(_prompt):
        if isinstance(reply, Exception):
            raise reply
        return reply
    monkeypatch.setitem(sentences.PROVIDERS, "gemini", ask)


def test_good_ai_sentence_is_used(monkeypatch):
    use_ai(monkeypatch, '"Please give me water and my medicine."')
    s = sentences.make_sentence(BOOK, PICKS, "en")
    assert (s.text, s.source) == ("Please give me water and my medicine.", "gemini")


@pytest.mark.parametrize("reply", [ValueError("no key"), sentences.requests.ConnectionError(), "", "x " * 200, "a\nb"])
def test_bad_ai_falls_back_to_template(monkeypatch, reply):
    use_ai(monkeypatch, reply)
    assert sentences.make_sentence(BOOK, PICKS, "en").source == "template"


def test_wrong_language_falls_back(monkeypatch):
    use_ai(monkeypatch, "I want water.")
    s = sentences.make_sentence(BOOK, PICKS, "ta")
    assert s.source == "template" and "தண்ணீர்" in s.text


def test_prompt_has_only_phrases():
    lines = BOOK.offline_sentences(PICKS, "ta")
    p = sentences.build_prompt(lines, "ta")
    assert all(line in p for line in lines) and "Tamil" in p


def test_offline_lines_all_have_saved_audio():
    for lang in LANGUAGES:
        fixed = set(BOOK.fixed_lines(lang))
        for a in BOOK.tiles[:12]:
            for b in BOOK.tiles[:12]:
                if a != b:
                    assert set(BOOK.offline_sentences([a, b], lang)) <= fixed
