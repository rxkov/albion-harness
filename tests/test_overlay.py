from albion_harness.overlay import build_annotations, detect_chat, detect_city


def test_detect_city_from_bank():
    lines = [
        {"text": "Bank of Fort Sterling", "x": 400, "y": 40, "w": 200, "h": 20},
        {"text": "Storage", "x": 400, "y": 80, "w": 80, "h": 16},
    ]
    assert detect_city(lines) == "Fort Sterling"


def test_detect_chat_region_strict():
    W, H = 1024, 768
    lines = [
        {"text": "[12:30] Player: ola", "x": 20, "y": 560, "w": 180, "h": 14},
        {"text": "[12:31] Other: vamos", "x": 20, "y": 580, "w": 180, "h": 14},
        {"text": "Global", "x": 20, "y": 540, "w": 50, "h": 12},
        {"text": "Random UI text", "x": 500, "y": 100, "w": 120, "h": 14},
    ]
    r = detect_chat(lines, W, H)
    assert r is not None
    assert r["x"] < 200
    assert r["y"] > 500
    assert r["w"] >= 180


def test_no_chat_for_random_text():
    W, H = 1024, 768
    lines = [
        {"text": "Inventory", "x": 500, "y": 100, "w": 100, "h": 20},
        {"text": "Sword", "x": 520, "y": 140, "w": 60, "h": 14},
    ]
    assert detect_chat(lines, W, H) is None


def test_build_annotations_only_chat_when_translation():
    W, H = 1024, 768
    lines = [
        {"text": "[12:30] Juan: hola amigo", "x": 20, "y": 560, "w": 200, "h": 14},
        {"text": "[12:31] Juan: vamos", "x": 20, "y": 580, "w": 160, "h": 14},
    ]
    anns = build_annotations(
        lines, W, H, translation="oi amigo, vamos", advice="", city="Fort Sterling", item="T4_BAG"
    )
    assert len(anns) == 1
    assert anns[0]["kind"] == "chat"
    assert "TR:" in anns[0]["body"]


def test_build_annotations_empty_when_no_signals():
    anns = build_annotations(
        [{"text": "foo", "x": 10, "y": 10, "w": 20, "h": 10}],
        1024,
        768,
        translation="",
        advice="",
        city="",
        item="",
    )
    assert anns == []
