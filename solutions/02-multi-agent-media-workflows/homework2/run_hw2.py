"""Homework 2: the Homework 1 Berlin illustrations, made by an agent and checked by a judge.

The agent starts a spot L40S Sana Endpoint, writes a prompt per stop, generates, sends each
image to the judge, regenerates on RETRY, and stops the Endpoint. Our code caps the attempts,
keeps one review per image, accepts only a PASS, and deletes the Endpoint at the end.
Results go to runs/hw2/<timestamp>/: the images, reviews.json, trace.json and summary.json.

Usage, from the repository root (NEBIUS_API_KEY in 02-multi-agent-media-workflows/code/.env):
    # no GPU: placeholder images, real agent and judge on Token Factory
    uv run python solutions/02-multi-agent-media-workflows/homework2/run_hw2.py --fake-gpu --stops wall-01
    # the real run
    uv run python solutions/02-multi-agent-media-workflows/homework2/run_hw2.py --price-per-hour 0.75
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from briefs import REPO, Brief, load_briefs
from gpu import GPU, FakeGPU, SanaEndpoint
from media_agent import build_media_agent, run_media_agent
from review import build_judge
from studio import Studio

COURSE_CODE = REPO / "02-multi-agent-media-workflows" / "code"
RUNS_DIR = REPO / "runs" / "hw2"
MAX_ATTEMPTS = 3


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Homework 2: a media agent with a judge.")
    parser.add_argument(
        "--fake-gpu",
        nargs="?",
        const=True,
        default=False,
        help="no GPU: draw placeholders, or replay the PNGs from the given folder",
    )
    parser.add_argument("--stops", type=lambda s: [x.strip() for x in s.split(",") if x.strip()])
    parser.add_argument("--price-per-hour", type=float, help="USD per hour of the spot L40S")
    parser.add_argument(
        "--judge-model",
        help="one pinned Token Factory model for the judge; default: the lesson 2.2 model",
    )
    parser.add_argument("--max-attempts", type=int, default=MAX_ATTEMPTS)
    parser.add_argument(
        "--dry-run", action="store_true", help="print the task and the checklists, call nothing"
    )
    args = parser.parse_args(argv)
    real_run = not (args.fake_gpu or args.dry_run)
    if real_run and (args.price_per_hour is None or args.price_per_hour <= 0):
        parser.error("--price-per-hour must be a positive number for a real run")
    if args.max_attempts < 1:
        parser.error("--max-attempts must be at least 1")
    return args


def build_task(briefs: dict[str, Brief]) -> str:
    lines = ["Illustrate these stops:"]
    for b in briefs.values():
        lines.append(f"- {b.stop_id} ({b.name}). Scene: {b.idea}. Style: {b.style}.")
    return "\n".join(lines)


def summarize(studio: Studio, price_per_hour: float | None, tokens: int) -> dict:
    """What the run made, what the judge passed, and what the GPU time cost."""
    images = [image for made in studio.images.values() for image in made]
    accepted = studio.accepted()
    gpu_usd = studio.gpu.seconds * price_per_hour / 3600 if price_per_hour else 0.0
    return {
        "accepted": accepted,
        "no_pass": [stop for stop in studio.briefs if stop not in accepted],
        "images": len(images),
        "rejected_share": 1 - len(accepted) / len(images) if images else 0.0,
        "gpu": studio.gpu.name,
        "gpu_seconds": round(studio.gpu.seconds, 1),
        "price_per_hour": price_per_hour,
        "gpu_usd": gpu_usd,
        "usd_per_accepted_image": gpu_usd / len(accepted) if accepted else None,
        "tokens": tokens,
    }


def reviews_table(studio: Studio) -> list[dict]:
    return [
        {
            "image": image,
            "stop_id": studio.stop_of[image],
            "prompt": studio.prompts[image],
            "generation_s": round(studio.latencies.get(image, 0.0), 2),
            **(
                studio.reviews[image].model_dump() if image in studio.reviews else {"verdict": None}
            ),
        }
        for made in studio.images.values()
        for image in made
    ]


def models(judge_model: str | None):
    """The agent's model with fallbacks, and one pinned judge model, from lessons 2.2 and 2.4."""
    import dotenv

    dotenv.load_dotenv(COURSE_CODE / ".env", override=True)
    sys.path.insert(0, str(COURSE_CODE))
    from agent_utils import (  # pyright: ignore[reportMissingImports]  (on sys.path above)
        MODEL_NAME,
        lesson_model,
        token_factory_model,
    )

    return lesson_model(), token_factory_model(judge_model or MODEL_NAME)


async def run(args: argparse.Namespace) -> Path:
    briefs = load_briefs(args.stops)
    agent_model, judge_model = models(args.judge_model)
    folder = RUNS_DIR / datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    folder.mkdir(parents=True)
    gpu: GPU
    if args.fake_gpu:
        gpu = FakeGPU(Path(args.fake_gpu) if isinstance(args.fake_gpu, str) else None)
    else:
        gpu = SanaEndpoint()
    studio = Studio(briefs, gpu, build_judge(judge_model), folder, args.max_attempts)
    agent = build_media_agent(agent_model)
    output, trace, tokens = "", [], 0
    try:
        output, trace, tokens = await run_media_agent(agent, studio, build_task(briefs), live=True)
    finally:
        gpu.delete()  # nothing left running or stopped: the next run creates a new Endpoint
        summary = summarize(studio, args.price_per_hour, tokens)
        (folder / "reviews.json").write_text(json.dumps(reviews_table(studio), indent=2))
        (folder / "trace.json").write_text(json.dumps(trace, indent=2))
        (folder / "summary.json").write_text(json.dumps(summary, indent=2))
        (folder / "answer.txt").write_text(output)
    return folder


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.dry_run:
        briefs = load_briefs(args.stops)
        print(build_task(briefs), "\n")
        for brief in briefs.values():
            print(brief.checklist(), "\n")
        return 0
    folder = asyncio.run(run(args))
    summary = json.loads((folder / "summary.json").read_text())
    print(f"\nSaved to {folder}")
    print(
        f"Accepted {len(summary['accepted'])} of {len(summary['accepted']) + len(summary['no_pass'])} stops"
    )
    print(f"Images made: {summary['images']}, rejected share: {summary['rejected_share']:.0%}")
    print(f"GPU: {summary['gpu_seconds']} s, about ${summary['gpu_usd']:.3f}")
    print("\nCheck that nothing is left: nebius ai endpoint list")
    return 0


if __name__ == "__main__":
    sys.exit(main())
