from tools import telegram_setup as setup

TOKEN = "1234567890:" + "A" * 35


def test_guided_setup_saves_settings_and_sends_test(tmp_path, monkeypatch, capsys):
    env = tmp_path / ".env"
    env.write_text("AI_PROVIDER=gemini\nTELEGRAM_BOT_TOKEN=\nTELEGRAM_CHAT_ID=\nCAMERA_INDEX=0\n", encoding="utf-8")
    monkeypatch.setattr(setup, "ENV_FILE", env)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "")
    sent, updates = [], [[], [{"message": {"chat": {"id": 7, "first_name": "Me"}}},
                              {"my_chat_member": {"chat": {"id": -99, "title": "Nurses"}}}]]

    def call(token, method, **data):
        assert token == TOKEN
        if method == "getMe":
            return {"username": "demo_bot"}
        if method == "getUpdates":
            return updates.pop(0)
        sent.append(data)
        return {}
    monkeypatch.setattr(setup, "call", call)
    answers = iter(["wrong", TOKEN, "", "", "5", "2"])     # bad token, no message yet, bad choice
    monkeypatch.setattr("builtins.input", lambda _q="": next(answers))
    setup.main()
    lines = env.read_text(encoding="utf-8").splitlines()
    assert sorted(lines) == sorted(["AI_PROVIDER=gemini", "CAMERA_INDEX=0",
                                    f"TELEGRAM_BOT_TOKEN={TOKEN}", "TELEGRAM_CHAT_ID=-99"])
    assert sent[0]["chat_id"] == -99
    assert TOKEN not in capsys.readouterr().out
