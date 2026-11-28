"""Homework 1: ten Berlin walking-tour illustrations from one Sana Endpoint run.

The prompts join each stop's scene (scenes.csv) with its tour's style from the
capstone records (solutions/project/data). The run waits for the Endpoint to be
ready, generates the ten images one after another, and writes metrics.json,
cost.json and one contact sheet per tour to runs/hw1/<timestamp>/.

Usage, from the repository root:
    uv run python solutions/01-consistent-media-generation-on-serverless-gpus/homework1/run_hw1.py --dry-run
    uv run python solutions/01-consistent-media-generation-on-serverless-gpus/homework1/run_hw1.py \
        --price-per-hour 0.7492 --startup-offset-s 20
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
import time
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
COURSE_CODE = REPO / "01-consistent-media-generation-on-serverless-gpus" / "code"
PROJECT_DATA = REPO / "solutions" / "project" / "data"
SCENES_CSV = HERE / "scenes.csv"
RUNS_DIR = REPO / "runs" / "hw1"

EXPECTED_SHOTS = 10
SEED = 7
SIZE = "1024x1024"
GPU = "L40S"
READY_DEADLINE_S = 900
NEGATIVE_PROMPT = "text, letters, words, signature, watermark, logo, blurry, distorted"
COUNTS = (1, 10, 1000)


@dataclass(frozen=True)
class Shot:
    stop_id: str
    tour_id: str
    name: str
    prompt: str


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def build_shots(scenes: list[dict], stops: list[dict], tours: list[dict]) -> list[Shot]:
    """Join every scene with its stop and its tour's style into one Sana prompt.

    A scene reads subject, then action, then camera and composition; the tour
    style comes last. Unwanted things (text, logos) go only to NEGATIVE_PROMPT:
    naming them in the prompt itself tends to add them.
    """
    stops_by_id = {row["id"]: row for row in stops}
    style_by_tour = {row["tour_id"]: row["style_prompt"] for row in tours}
    shots = []
    for scene in scenes:
        stop = stops_by_id.get(scene["stop_id"])
        if stop is None:
            raise ValueError(f"unknown stop_id {scene['stop_id']} in scenes.csv")
        style = style_by_tour[stop["tour_id"]]
        prompt = f"{scene['scene']}. {style}."
        shots.append(Shot(stop["id"], stop["tour_id"], stop["name"], prompt))
    if len(shots) != EXPECTED_SHOTS:
        raise ValueError(f"expected {EXPECTED_SHOTS} scenes, got {len(shots)}")
    return shots


def load_shots() -> list[Shot]:
    return build_shots(
        read_csv(SCENES_CSV),
        read_csv(PROJECT_DATA / "stops.csv"),
        read_csv(PROJECT_DATA / "tours.csv"),
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate ten Berlin walking-tour illustrations on one Sana Endpoint run."
    )
    parser.add_argument("--dry-run", action="store_true", help="print the prompts and exit")
    parser.add_argument(
        "--price-per-hour", type=float, help="USD per hour your run paid (preemptible L40S)"
    )
    parser.add_argument(
        "--startup-offset-s",
        type=float,
        default=0.0,
        help="seconds between clicking Create and starting this script",
    )
    args = parser.parse_args(argv)
    if not args.dry_run and (args.price_per_hour is None or args.price_per_hour <= 0):
        parser.error("--price-per-hour must be a positive number for a real run")
    if args.startup_offset_s < 0:
        parser.error("--startup-offset-s cannot be negative")
    return args


def save_contact_sheets(folder: Path, shots: list[Shot], paths: list[Path]) -> None:
    from image import image_comparison

    for tour_id in dict.fromkeys(shot.tour_id for shot in shots):
        tour_paths = [p for s, p in zip(shots, paths, strict=True) if s.tour_id == tour_id]
        (folder / f"sheet-{tour_id}.jpg").write_bytes(image_comparison(tour_paths))


def run(args: argparse.Namespace, shots: list[Shot]) -> Path:
    sys.path.insert(0, str(COURSE_CODE))
    from common import asset_record, calculate_cost, metrics, setup_endpoint, wait_ready, write_json
    from image import ImageGenerator
    from models import SANA

    base, token = setup_endpoint()
    started = time.perf_counter()
    wait_ready(base, token, deadline_s=READY_DEADLINE_S)
    ready_wait_s = round(time.perf_counter() - started, 2)
    print(f"Ready after {ready_wait_s} s of waiting")

    folder = RUNS_DIR / datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    folder.mkdir(parents=True)
    generator = ImageGenerator(base, token)
    paths, latencies = [], []
    for index, shot in enumerate(shots):
        out = folder / f"{index:02d}-{shot.stop_id}.png"
        paths.append(
            generator.generate_image(
                shot.prompt, out=out, seed=SEED, size=SIZE, negative_prompt=NEGATIVE_PROMPT
            )
        )
        latencies.append(round(generator.last_s, 4))

    record = metrics(
        {"model": SANA.model, "seed": SEED, "size": SIZE, "shots": [asdict(s) for s in shots]},
        mode="endpoint",
    )
    record.update(
        startup_s=args.startup_offset_s,
        ready_wait_s=ready_wait_s,
        latency_s=latencies,
        assets=[asset_record(p) for p in paths],
        status="completed",
    )
    record["env"]["gpu"] = GPU
    write_json(folder / "metrics.json", record)

    cost = calculate_cost(
        args.startup_offset_s, ready_wait_s, latencies, args.price_per_hour, counts=COUNTS
    )
    cost.update(
        price_per_hour=args.price_per_hour, median_generation_s=statistics.median(latencies)
    )
    write_json(folder / "cost.json", cost)
    save_contact_sheets(folder, shots, paths)
    return folder


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    shots = load_shots()
    if args.dry_run:
        for shot in shots:
            print(f"[{shot.stop_id}] {shot.prompt}\n")
        return 0
    folder = run(args, shots)
    cost = json.loads((folder / "cost.json").read_text())
    print(f"\nSaved to {folder}")
    print(f"Median generation time: {cost['median_generation_s']:.2f} s")
    print(f"Fixed cost per run F: ${cost['fixed_run_usd']:.4f}")
    print(f"Cost per asset c: ${cost['marginal_compute_usd']:.5f}")
    print(
        f"Projected cost per asset at N=1000: ${cost['projected_compute_usd_per_asset']['1000']:.5f}"
    )
    print("\nNow stop the Endpoint in the console and check that it is STOPPED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
