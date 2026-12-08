import numpy as np

from app.risk import assess, level_of, probability, radius_km


def test_probability_matches_small_object_formula():
    sx, sy, miss, radius = 1.0, 2.0, 1.5, 0.01
    expected = radius**2 / (2 * sx * sy) * np.exp(-(miss**2) / (2 * sx**2))
    got = probability(miss, np.diag([sx**2, sy**2]), radius)
    assert abs(got / expected - 1) < 0.001


def test_probability_is_one_when_the_object_covers_all_the_error():
    assert abs(probability(0.0, np.diag([1e-4, 1e-4]), 0.1) - 1) < 0.01


def test_levels():
    assert [level_of(p) for p in (1e-3, 1e-5, 1e-9)] == ["high", "medium", "low"]


def test_rocket_bodies_are_larger_than_debris():
    assert radius_km({"OBJECT_NAME": "CZ-4C R/B"}) > radius_km({"OBJECT_NAME": "X", "OBJECT_TYPE": "DEBRIS"})


def encounter(miss_km, age_days=0.5, other="OLD SAT DEB"):
    r1 = np.array([7000.0, 0.0, 0.0])
    r2 = r1 + [miss_km, 0.0, 0.0]
    v1 = np.array([0.0, 7.5, 0.0])
    v2 = np.array([0.0, 0.0, 7.5])
    return assess(
        {"OBJECT_NAME": "ISS (ZARYA)"}, {"OBJECT_NAME": other}, r1, v1, r2, v2, [age_days, age_days]
    )


def test_closer_is_riskier_and_reasons_are_given():
    near, far = encounter(0.1), encounter(8.0)

    assert near["probability"] > far["probability"]
    assert near["level"] == "high"
    assert far["level"] == "low"
    assert near["worst_probability"] >= near["probability"]
    assert any("cannot be ruled out" in reason for reason in near["reasons"])
    assert any("debris" in reason for reason in near["reasons"])
