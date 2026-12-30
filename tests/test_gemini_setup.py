import pytest
import requests

from tools import gemini_setup as setup

KEY = "k" * 39


@pytest.mark.parametrize("available, expected", [
    (["gemini-3.5-flash-lite", "gemini-9-flash"], "gemini-3.5-flash-lite"),
    (["gemini-3.1-flash-lite", "gemini-4-flash-lite", "gemini-5-flash", "gemini-9-flash-lite-tts"], "gemini-4-flash-lite"),
    (["gemini-3.8-flash", "gemini-3.8-pro"], "gemini-3.8-flash"),
    (["something-else"], None)])
def test_pick_model(available, expected):
    assert setup.pick_model(available, "gemini-3.5-flash-lite") == expected


@pytest.mark.parametrize("fails", [False, True])
def test_guided_setup(tmp_path, monkeypatch, capsys, fails):
    env = tmp_path / ".env"
    env.write_text("AI_PROVIDER=off\nGEMINI_API_KEY=\nCAMERA_INDEX=0\n", encoding="utf-8")
    monkeypatch.setattr("tools.telegram_setup.ENV_FILE", env)
    for name in ("GEMINI_API_KEY", "GEMINI_MODEL", "AI_PROVIDER"):
        monkeypatch.setenv(name, "")
    monkeypatch.setattr(setup, "list_models", lambda key: ["gemini-3.5-flash-lite"] if key == KEY else None)

    def ask(prompt):
        if fails:
            raise requests.Timeout()
        return "எனக்குத் தண்ணீர் வேண்டும்" if "Tamil" in prompt else "मुझे पानी चाहिए" if "Hindi" in prompt else "Water, please."
    monkeypatch.setattr(setup, "ask_gemini", ask)
    answers = iter(["short", "x" * 39, KEY])       # not a key, refused key, good key
    monkeypatch.setattr("builtins.input", lambda _q="": next(answers))
    setup.main()
    saved = env.read_text(encoding="utf-8")
    assert f"GEMINI_API_KEY={KEY}\n" in saved and "AI_PROVIDER=gemini\n" in saved and "CAMERA_INDEX=0\n" in saved
    out = capsys.readouterr().out
    assert KEY not in out
    assert ("not every sentence worked" in out) == fails
