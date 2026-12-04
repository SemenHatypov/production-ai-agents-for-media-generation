"""Offline checks for the Homework 2 command line: arguments, the task and the saved results."""

import json
from typing import Literal

import pytest
from briefs import load_briefs
from gpu import FakeGPU
from review import Review
from run_hw2 import build_task, parse_args, summarize
from studio import Studio


def test_real_run_needs_a_price_but_a_fake_one_does_not():
    with pytest.raises(SystemExit):
        parse_args([])
    assert parse_args(["--fake-gpu"]).fake_gpu
    assert parse_args(["--dry-run"]).dry_run
    assert parse_args(["--price-per-hour", "0.75"]).price_per_hour == 0.75


def test_dry_run_prints_the_task_and_checklists(capsys):
    from run_hw2 import main

    assert main(["--dry-run", "--stops", "wall-01"]) == 0
    printed = capsys.readouterr().out
    assert "wall-01" in printed and "Must show" in printed and "Must not show" in printed


def test_stops_can_be_limited():
    args = parse_args(["--fake-gpu", "--stops", "wall-01,queer-04"])
    assert args.stops == ["wall-01", "queer-04"]


def test_task_lists_every_stop_with_its_scene_and_style():
    briefs = load_briefs(["wall-01", "queer-04"])
    task = build_task(briefs)
    for brief in briefs.values():
        assert brief.stop_id in task and brief.idea in task and brief.style in task


def test_summary_counts_only_passed_images_and_prices_gpu_time(tmp_path):
    briefs = load_briefs(["wall-01", "queer-04"])
    gpu = FakeGPU()
    gpu.seconds = 360.0
    studio = Studio(briefs=briefs, gpu=gpu, judge=None, out_dir=tmp_path)  # pyright: ignore[reportArgumentType]
    runs: list[tuple[str, str, Literal["PASS", "RETRY"]]] = [
        ("a.png", "wall-01", "RETRY"),
        ("b.png", "wall-01", "PASS"),
        ("c.png", "queer-04", "RETRY"),
    ]
    for image, stop, verdict in runs:
        studio.images.setdefault(stop, []).append(image)
        studio.stop_of[image] = stop
        studio.prompts[image] = f"prompt for {image}"
        studio.latencies[image] = 4.0
        fix = "" if verdict == "PASS" else "fix it"
        problems = [] if verdict == "PASS" else ["wrong"]
        studio.reviews[image] = Review(verdict=verdict, problems=problems, fix=fix)

    summary = summarize(studio, price_per_hour=0.75, tokens=1234)
    assert summary["accepted"] == {"wall-01": "b.png"}
    assert summary["images"] == 3 and summary["rejected_share"] == pytest.approx(2 / 3)
    assert summary["no_pass"] == ["queer-04"]
    assert summary["gpu_usd"] == pytest.approx(0.075)
    assert summary["tokens"] == 1234
    json.dumps(summary)  # it must be saveable as JSON
