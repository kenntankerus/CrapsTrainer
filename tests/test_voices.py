"""The stickman's personal calls, the crowd's reactions, and choosing a voice engine."""

import os

from test_web import me, signed_in_client

from web import calls, config, db, voice

PERSONAL = "voice-premium@example.com"


def test_money_and_bets_in_words():
    assert calls.money_words(500) == "five dollars"
    assert calls.money_words(583) == "five eighty-three"
    assert calls.money_words(100) == "one dollar"
    assert calls.money_words(4503) == "forty-five dollars and three cents"
    assert calls.money_words(1234500) == "twelve thousand three hundred forty-five dollars"
    assert calls.bet_words("hard_8") == "the hard eight"
    assert calls.bet_words("come_10") == "the come bet on the ten"
    assert calls.bet_words("hop_1_6") == "the hop, one six"
    assert calls.bet_words("pass") == "the line"


def roll_result(events, **extra):
    return {"events": events, "bonus_wins": [], "seven_out": False, "net": sum(e[1] for e in events), **extra}


def test_personal_calls():
    assert calls.personal_call(roll_result([("hard_8", 4500, "wins")]), "Kenn") == \
        ("Pay the hard eight, forty-five dollars.", "cheer")
    assert calls.personal_call(roll_result([("place_6", 700, "wins"), ("field", -500, "loses")]), "Kenn") == \
        ("Pay the six, seven dollars.", "cheer")
    assert calls.personal_call(roll_result([("place_6", 700, "wins"), ("pass", 500, "wins")]), "Kenn") == \
        ("Twelve dollars on the roll, Kenn.", "cheer")
    assert calls.personal_call(roll_result([("pass", -2500, "loses"), ("place_8", -1200, "loses")], seven_out=True),
                               "Kenn") == ("That's thirty-seven dollars off the table, Kenn.", "down")
    assert calls.personal_call(roll_result([("field", -500, "loses")]), "Kenn") is None
    assert calls.personal_call(None, "Kenn") is None
    assert "precious" in calls.personal_call(roll_result([("yo", 7500, "wins")]), "Kenn", "Precious (Gollum-ish)")[0]
    assert calls.personal_call(roll_result([("hard_8", 4500, "wins")]), "Kenn", "Master (Yoda-ish)") == \
        ("Pay the hard eight, we will. Forty-five dollars, it pays.", "cheer")


def test_master_has_every_line():
    """The Yoda-ish stickman says every line in his own words, so none falls back to the plain stickman."""
    from stickman import CHARACTER_LINES, LINES, voice_lines
    master = CHARACTER_LINES["Master (Yoda-ish)"]
    assert set(master) == set(LINES)
    assert all(variants for variants, _ in master.values())
    assert voice_lines("Master (Yoda-ish)")["out"][1] == "down"


def test_crowd_reactions():
    assert calls.reaction(["made_6", "coming_out"]) == "cheer"
    assert calls.reaction(["made_hard_8", "coming_out"]) == "big_cheer"
    assert calls.reaction(["out", "new_shooter"]) == "groan"
    assert calls.reaction(["co_12", "coming_out"]) == "aww"
    assert calls.reaction(["num_5"]) is None
    assert calls.reaction(["num_5"], net=20000) == "big_cheer"


def test_engines_and_personal_engine(monkeypatch):
    monkeypatch.setattr(config, "TTS", True)
    assert voice.engines("Ava") == ["edge"]
    assert voice.personal_engine("Ava", premium=False) == "edge"        # a free engine: everyone gets the calls
    monkeypatch.setattr(config, "ELEVENLABS_KEY", "key")
    monkeypatch.setattr(config, "ELEVENLABS_VOICES", {"Ava": "voice-id"})
    assert voice.engines("Ava") == ["elevenlabs", "edge"]
    assert voice.personal_engine("Ava", premium=True) == "elevenlabs"
    assert voice.personal_engine("Ava", premium=False) is None         # not a mismatched voice, and not on your bill
    assert voice.engines("Brian") == ["edge"]


def test_clip_address_changes_with_the_engine(monkeypatch):
    """A browser keeps a line for a week, so a voice moving to ElevenLabs must give its lines new addresses."""
    monkeypatch.setattr(config, "TTS", True)
    before = voice.clip_url("Ava", "out_0")
    monkeypatch.setattr(config, "ELEVENLABS_KEY", "key")
    monkeypatch.setattr(config, "ELEVENLABS_VOICES", {"Ava": "voice-id"})
    after = voice.clip_url("Ava", "out_0")
    assert before == "/api/voice/Ava/out_0?by=edge" and after.startswith("/api/voice/Ava/out_0?by=elevenlabs-")
    # the voice remade in ElevenLabs under a new ID: new addresses again, for the fixed lines and the personal calls
    db.init()
    call = voice.remember_line("Ava", "Pay the line, five dollars.", "cheer", "elevenlabs")
    monkeypatch.setattr(config, "ELEVENLABS_VOICES", {"Ava": "new-voice-id"})
    assert voice.clip_url("Ava", "out_0") != after
    assert voice.remember_line("Ava", "Pay the line, five dollars.", "cheer", "elevenlabs") != call


def test_a_voice_can_have_its_own_model(monkeypatch):
    """Precious sounds like itself on v2: its lines go there (without [directions]), with new addresses."""
    monkeypatch.setattr(config, "ELEVENLABS_KEY", "key")
    monkeypatch.setattr(config, "ELEVENLABS_VOICES", {"Ava": "voice-id", "Brian": "other-id"})
    before = voice.clip_url("Ava", "out_0")
    monkeypatch.setattr(config, "ELEVENLABS_MODELS", {"Ava": "eleven_multilingual_v2"})
    assert voice.clip_url("Ava", "out_0") != before
    _, (words, _, model) = voice.eleven_args("[crying] Seven out!", "hype", "Ava")
    assert (words, model) == ("Seven out!", "eleven_multilingual_v2")
    assert voice.eleven_args("Seven out!", "hype", "Brian")[1] == ("[excited] Seven out!", "other-id", "eleven_v3")
    assert voice.eleven_model("Ava", fast=True) == config.ELEVENLABS_FAST_MODEL     # personal calls stay quick
    assert voice.VOICE_SETTINGS["eleven_multilingual_v2"]["similarity_boost"] == 0.85


def test_stand_in_clip_is_not_the_best(monkeypatch, tmp_path):
    """When ElevenLabs refuses a line the next engine stands in, and the page is told not to keep it."""
    import asyncio
    monkeypatch.setattr(config, "TTS", True)
    monkeypatch.setattr(config, "VOICE_PACKS", str(tmp_path))
    monkeypatch.setattr(config, "ELEVENLABS_KEY", "key")
    monkeypatch.setattr(config, "ELEVENLABS_VOICES", {"Ava": "voice-id"})

    async def make(engine, text, mood, name, fast=False):
        if engine == "elevenlabs":
            raise RuntimeError("ElevenLabs said 401")
        return f"/cache/{engine}.mp3"
    monkeypatch.setattr(voice, "make", make)
    assert asyncio.run(voice.clip_path("Ava", "out_0")) == ("/cache/edge.mp3", False)


def test_elevenlabs_busy_is_tried_again(monkeypatch, tmp_path):
    """Past the plan's requests-at-once ElevenLabs answers 429: wait and try again rather than fall back."""
    import io
    import urllib.error
    db.init()
    monkeypatch.setattr(config, "ELEVENLABS_DAILY_CHARS", 0)
    monkeypatch.setattr(voice, "BUSY_WAITS", (0, 0, 0))
    tries = []

    class Audio(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def urlopen(request, timeout):
        tries.append(request)
        if len(tries) < 3:
            raise urllib.error.HTTPError(request.full_url, 429, "busy", {}, io.BytesIO(b"too_many_concurrent_requests"))
        return Audio(b"ID3")
    monkeypatch.setattr(voice.urllib.request, "urlopen", urlopen)
    path = str(tmp_path / "line.mp3")
    voice._eleven_make(path, "Hmm.", "voice-id", "eleven_v3")
    assert len(tries) == 3 and open(path, "rb").read() == b"ID3"


def test_daily_cap(monkeypatch):
    db.init()
    monkeypatch.setattr(config, "ELEVENLABS_DAILY_CHARS", 100)
    db.connect().execute("DELETE FROM tts_usage")
    assert voice.spend(60) is True
    assert voice.spend(60) is False
    assert voice.spend(40) is True
    assert voice.spend(1) is False


def test_roll_gives_reaction_and_personal_line(monkeypatch):
    c = signed_in_client(PERSONAL)
    c.post("/api/me", json={"name": "Kenn", "settings": {"voice": "Ava"}})
    pid = me(c)["players"][0]["id"]
    c.post(f"/api/players/{pid}/change", json={"action": "bet", "zone": "pass", "cents": 500})
    r = c.post(f"/api/players/{pid}/roll", json={"die1": 3, "die2": 4}).json()      # a natural
    assert r["reaction"] == "cheer" and all(p["url"].startswith("/api/voice/Ava/") for p in r["call"])
    assert not any(p.get("dynamic") for p in r["call"])                 # no engine here, so no personal call

    made = []

    async def fake_make(engine, text, mood, name, fast=False):
        made.append((engine, text, fast))
        path = os.path.join(config.DATA_DIR, "fake.mp3")
        open(path, "wb").write(b"ID3")
        return path

    monkeypatch.setattr(config, "TTS", True)
    monkeypatch.setattr(voice, "make", fake_make)
    r = c.post(f"/api/players/{pid}/roll", json={"die1": 5, "die2": 6}).json()      # yo eleven: the line wins again
    line = [p for p in r["call"] if p.get("dynamic")]
    assert line and line[0]["text"] == "Pay the line, five dollars."
    assert c.get(line[0]["url"]).content == b"ID3" and made == [("edge", "Pay the line, five dollars.", True)]
    assert c.get("/api/voice/Ava/line/not-a-token").status_code == 404

    c.post("/api/me", json={"settings": {"personal": False}})
    r = c.post(f"/api/players/{pid}/roll", json={"die1": 6, "die2": 5}).json()
    assert not any(p.get("dynamic") for p in r["call"])


def test_voice_clip_list():
    c = signed_in_client(PERSONAL)
    urls = c.get("/api/voice/Precious_Gollum_ish/clips").json()["urls"]
    assert any(u.startswith("/api/voice/Precious_Gollum_ish/out_0?by=") for u in urls)
    assert len(urls) == len(voice.clip_names("Precious (Gollum-ish)"))
    assert c.get("/api/voice/Nobody/clips").status_code == 404
    assert c.get("/api/sounds").json() == {"sounds": []}
