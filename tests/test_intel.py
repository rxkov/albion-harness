from albion_harness.intel import danger_score


def test_danger_score_low():
    d = danger_score({"killFame": 100, "fameRatio": 0.5, "avgIp": 900, "totalValue": 10000})
    assert d["level"] == "baixo"
    assert d["score"] == 0


def test_danger_score_high():
    d = danger_score(
        {"killFame": 2_000_000, "fameRatio": 5.2, "avgIp": 1500, "totalValue": 6_000_000}
    )
    assert d["level"] == "alto"
    assert d["score"] >= 6
    assert d["reasons"]


def test_danger_score_medium():
    d = danger_score({"killFame": 150_000, "fameRatio": 2.1, "avgIp": 1200, "totalValue": 1000})
    assert d["level"] == "medio"
