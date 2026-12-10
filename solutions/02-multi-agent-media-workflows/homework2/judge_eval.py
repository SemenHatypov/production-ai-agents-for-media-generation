"""Test the judge before trusting it, as in lesson 2.4: real photos with known verdicts.

golden/cases.csv lists each case: a stop's checklist, a Wikimedia Commons photo, a variant of
it and the verdict a careful judge should give. The photos aren't in git: the first run
downloads 1024 px previews to runs/hw2-golden/sources/ and makes the variants. Every candidate
model judges every case, and the scores pick the judge as the lesson does: the fewest false
acceptances first, then the most right answers, then the fewest tokens.

Usage, from the repository root (NEBIUS_API_KEY in 02-multi-agent-media-workflows/code/.env):
    uv run python solutions/02-multi-agent-media-workflows/homework2/judge_eval.py
    uv run python solutions/02-multi-agent-media-workflows/homework2/judge_eval.py --models zai-org/GLM-5.3-Flash
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from briefs import REPO, Brief, load_briefs, read_csv
from PIL import Image, ImageDraw, ImageEnhance, ImageFont
from pydantic_ai import Agent
from review import Review, build_judge, image_content

HERE = Path(__file__).resolve().parent
GOLDEN = HERE / "golden"
OUT = REPO / "runs" / "hw2-golden"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "hw2-golden-set/0.1 (course homework)"
PREVIEW_WIDTH = 1024
SIGNATURE = "J. Weber 1987"
VERDICTS = ("PASS", "RETRY")


@dataclass(frozen=True)
class Case:
    case: str
    stop_id: str
    source: str
    transform: str
    expected: str
    why: str


# --- the golden set -------------------------------------------------------------------------


def load_sources(path: Path = GOLDEN / "sources.csv") -> dict[str, dict[str, str]]:
    return {row["source"]: row for row in read_csv(path)}


def load_cases(path: Path = GOLDEN / "cases.csv") -> list[Case]:
    cases = [Case(**row) for row in read_csv(path)]
    for case in cases:
        if case.expected not in VERDICTS:
            raise ValueError(f"{case.case}: expected must be PASS or RETRY, not {case.expected}")
        if case.transform not in TRANSFORMS:
            raise ValueError(f"{case.case}: unknown transform {case.transform}")
    return cases


# --- image variants -------------------------------------------------------------------------


def muted(image: Image.Image) -> Image.Image:
    """A muted documentary look: little colour, soft contrast, a grey cast and film grain."""
    quiet = ImageEnhance.Color(image.convert("RGB")).enhance(0.45)  # hues stay readable
    quiet = ImageEnhance.Contrast(quiet).enhance(0.85)
    quiet = Image.blend(quiet, Image.new("RGB", quiet.size, (128, 130, 134)), 0.15)
    grain = Image.effect_noise(quiet.size, 24).convert("RGB")
    return Image.blend(quiet, grain, 0.08)


def signed(image: Image.Image, text: str = SIGNATURE) -> Image.Image:
    """The same image with a small signature in the bottom-right corner, the lesson's trap."""
    marked = image.copy()
    draw = ImageDraw.Draw(marked)
    font = ImageFont.load_default(size=max(10, marked.height // 40))
    left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
    margin = marked.height // 60
    xy = (marked.width - (right - left) - margin, marked.height - (bottom - top) - 2 * margin)
    draw.text(xy, text, fill=(235, 235, 230), font=font)
    return marked


TRANSFORMS: dict[str, Callable[[Image.Image], Image.Image]] = {
    "none": lambda image: image.convert("RGB"),
    "muted": muted,
    "muted+signature": lambda image: signed(muted(image)),
}


def fetch_preview(title: str, dest: Path, tries: int = 4) -> None:
    """Download a 1024 px preview of a Commons file; Commons answers 429 to fast clients."""
    query = urllib.parse.urlencode(
        {
            "action": "query",
            "format": "json",
            "titles": title,
            "prop": "imageinfo",
            "iiprop": "url",
            "iiurlwidth": PREVIEW_WIDTH,
        }
    )
    info = json.loads(_get(f"{COMMONS_API}?{query}", tries))
    page = next(iter(info["query"]["pages"].values()))
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(_get(page["imageinfo"][0]["thumburl"], tries))
    time.sleep(3)  # a pause between files keeps Commons from answering 429


def _get(url: str, tries: int) -> bytes:
    for attempt in range(1, tries + 1):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read()
        except OSError as error:  # urllib's HTTP and network errors
            if attempt == tries:
                raise RuntimeError(f"Couldn't download {url}: {error}") from error
            time.sleep(5 * attempt)
    raise AssertionError("unreachable")


def build_images(
    cases: list[Case],
    sources: dict[str, dict[str, str]],
    source_dir: Path,
    image_dir: Path,
    fetch: Callable[[str, Path], None] = fetch_preview,
) -> dict[str, Path]:
    """case -> its image: each source downloaded once, each variant made from it."""
    source_dir.mkdir(parents=True, exist_ok=True)
    image_dir.mkdir(parents=True, exist_ok=True)
    images = {}
    for case in cases:
        original = source_dir / f"{case.source}.jpg"
        if not original.is_file():
            fetch(sources[case.source]["commons_title"], original)
        images[case.case] = image_dir / f"{case.case}.jpg"
        TRANSFORMS[case.transform](Image.open(original)).save(images[case.case], quality=92)
    return images


# --- judging and scores ---------------------------------------------------------------------


async def judge_case(judge: Agent[None, Review], brief: Brief, image: Path) -> dict:
    """One verdict; a model that fails is recorded as an error, not a crash."""
    try:
        result = await judge.run([brief.checklist(), image_content(image)])
    except Exception as error:  # any model failure is a result to report
        return {"verdict": "error", "error": f"{type(error).__name__}: {error}", "tokens": 0}
    usage = result.usage
    return {
        **result.output.model_dump(),
        "tokens": usage.input_tokens + usage.output_tokens,
    }


async def evaluate(
    judges: dict[str, Agent[None, Review]],
    cases: list[Case],
    images: dict[str, Path],
    briefs: dict[str, Brief],
) -> list[dict]:
    trials = []
    for name, judge in judges.items():
        answers = await asyncio.gather(
            *[judge_case(judge, briefs[c.stop_id], images[c.case]) for c in cases]
        )
        trials += [
            {"model": name, "case": c.case, "expected": c.expected, **answer}
            for c, answer in zip(cases, answers, strict=True)
        ]
    return trials


def score(trials: list[dict], cases: list[Case]) -> dict[str, dict[str, int]]:
    expected = {c.case: c.expected for c in cases}
    scores: dict[str, dict[str, int]] = {}
    for t in trials:
        s = scores.setdefault(
            t["model"],
            {"right": 0, "false_accepts": 0, "false_rejects": 0, "errors": 0, "tokens": 0},
        )
        want, got = expected[t["case"]], t["verdict"]
        s["right"] += got == want
        s["false_accepts"] += got == "PASS" and want == "RETRY"
        s["false_rejects"] += got == "RETRY" and want == "PASS"
        s["errors"] += got not in VERDICTS
        s["tokens"] += t["tokens"]
    return scores


def best_model(scores: dict[str, dict[str, int]]) -> str | None:
    """Fewest false acceptances, then most right, then fewest tokens; never a model with errors."""
    usable = {m: s for m, s in scores.items() if s["errors"] == 0}
    if not usable:
        return None
    return max(
        usable,
        key=lambda m: (-usable[m]["false_accepts"], usable[m]["right"], -usable[m]["tokens"]),
    )


# --- command line ---------------------------------------------------------------------------


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Test the Homework 2 judge on the golden set.")
    parser.add_argument("--models", type=lambda s: [m.strip() for m in s.split(",") if m.strip()])
    parser.add_argument("--cases", type=lambda s: [c.strip() for c in s.split(",") if c.strip()])
    return parser.parse_args(argv)


def candidate_judges(names: list[str] | None) -> dict[str, Agent[None, Review]]:
    """The lesson 2.4 candidates: the 2.2 model and its two fallbacks, each pinned alone."""
    import dotenv
    from run_hw2 import COURSE_CODE

    dotenv.load_dotenv(COURSE_CODE / ".env", override=True)
    sys.path.insert(0, str(COURSE_CODE))
    from agent_utils import (  # pyright: ignore[reportMissingImports]  (on sys.path above)
        FALLBACK_NAMES,
        MODEL_NAME,
        token_factory_model,
    )

    return {
        name: build_judge(token_factory_model(name))
        for name in names or [MODEL_NAME, *FALLBACK_NAMES]
    }


def print_table(trials: list[dict], cases: list[Case], scores: dict[str, dict[str, int]]) -> None:
    models = list(scores)
    by_key = {(t["model"], t["case"]): t["verdict"] for t in trials}
    print(f"{'case':<28}{'expected':<10}" + "".join(f"{m.split('/')[-1][:22]:<24}" for m in models))
    for c in cases:
        marks = [
            by_key[m, c.case] + (" ✓" if by_key[m, c.case] == c.expected else " ✗") for m in models
        ]
        print(f"{c.case:<28}{c.expected:<10}" + "".join(f"{mark:<24}" for mark in marks))
    print()
    for m, s in scores.items():
        print(
            f"{m}: {s['right']}/{len(cases)} right, false acceptances {s['false_accepts']}, "
            f"false rejections {s['false_rejects']}, errors {s['errors']}, tokens {s['tokens']}"
        )


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    cases = [c for c in load_cases() if not args.cases or c.case in args.cases]
    images = build_images(cases, load_sources(), OUT / "sources", OUT / "images")
    judges = candidate_judges(args.models)
    trials = asyncio.run(evaluate(judges, cases, images, load_briefs()))
    scores = score(trials, cases)

    folder = OUT / datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    folder.mkdir(parents=True)
    (folder / "trials.json").write_text(json.dumps(trials, indent=2, ensure_ascii=False))
    (folder / "scores.json").write_text(json.dumps(scores, indent=2))
    print_table(trials, cases, scores)
    print(f"\nJudge model: {best_model(scores) or 'none: every model had errors'}")
    print(f"Saved to {folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
