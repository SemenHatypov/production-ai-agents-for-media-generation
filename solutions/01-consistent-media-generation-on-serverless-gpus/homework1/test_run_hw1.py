"""Offline checks for the Homework 1 prompts and arguments."""

import pytest
from run_hw1 import EXPECTED_SHOTS, build_shots, load_shots, parse_args

TOURS = [{"tour_id": "t1", "style_prompt": "ink sketch"}]
STOPS = [{"id": f"s{i}", "tour_id": "t1", "name": f"Stop {i}"} for i in range(EXPECTED_SHOTS)]
SCENES = [{"stop_id": f"s{i}", "scene": f"scene {i}"} for i in range(EXPECTED_SHOTS)]


def test_prompt_joins_scene_and_style_without_negations():
    shots = build_shots(SCENES, STOPS, TOURS)
    assert shots[0].prompt == "scene 0. ink sketch."
    assert [s.stop_id for s in shots] == [f"s{i}" for i in range(EXPECTED_SHOTS)]


def test_unknown_stop_is_rejected():
    scenes = [*SCENES[:-1], {"stop_id": "missing", "scene": "x"}]
    with pytest.raises(ValueError, match="unknown stop_id missing"):
        build_shots(scenes, STOPS, TOURS)


def test_wrong_number_of_scenes_is_rejected():
    with pytest.raises(ValueError, match="expected 10 scenes"):
        build_shots(SCENES[:3], STOPS, TOURS)


def test_real_scenes_cover_two_tours():
    shots = load_shots()
    assert len(shots) == EXPECTED_SHOTS
    assert {s.tour_id for s in shots} == {"berlin-wall", "queer-berlin"}


def test_real_run_needs_a_price():
    with pytest.raises(SystemExit):
        parse_args([])
    assert parse_args(["--price-per-hour", "0.75"]).price_per_hour == 0.75
    assert parse_args(["--dry-run"]).dry_run
