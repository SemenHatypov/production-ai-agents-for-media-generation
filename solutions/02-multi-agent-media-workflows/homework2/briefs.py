"""What each Berlin stop must look like: the Homework 1 scene, the tour style and a checklist.

The scene and the style are the Homework 1 prompt parts. criteria.csv adds what the judge must
see in the image; every stop shares the same "must not show" list.
"""

from __future__ import annotations

import csv
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SCENES_CSV = (
    REPO
    / "solutions"
    / "01-consistent-media-generation-on-serverless-gpus"
    / "homework1"
    / "scenes.csv"
)
PROJECT_DATA = REPO / "solutions" / "project" / "data"
CRITERIA_CSV = HERE / "criteria.csv"

MUST_NOT_SHOW = (
    "readable text, letters or signs",
    "logos or watermarks",
    "a face in close-up (people far away or seen from behind are fine)",
)


@dataclass(frozen=True)
class Brief:
    stop_id: str
    tour_id: str
    name: str
    idea: str
    style: str
    must_show: tuple[str, ...]

    def checklist(self) -> str:
        """The criteria the judge checks, in words a model can check from one image."""
        shown = "\n".join(f"- {item}" for item in self.must_show)
        avoided = "\n".join(f"- {item}" for item in MUST_NOT_SHOW)
        return (
            f"Stop: {self.name}\n"
            f"Must show:\n{shown}\n"
            f"Style: the image looks like {self.style}\n"
            f"Must not show:\n{avoided}"
        )


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def load_briefs(stop_ids: Iterable[str] | None = None) -> dict[str, Brief]:
    """Briefs for the given stops, or for all ten Homework 1 stops, in scenes.csv order."""
    scenes = {row["stop_id"]: row["scene"] for row in read_csv(SCENES_CSV)}
    criteria = {row["stop_id"]: row["must_show"] for row in read_csv(CRITERIA_CSV)}
    stops = {row["id"]: row for row in read_csv(PROJECT_DATA / "stops.csv")}
    styles = {row["tour_id"]: row["style_prompt"] for row in read_csv(PROJECT_DATA / "tours.csv")}

    wanted = list(stop_ids) if stop_ids is not None else list(scenes)
    unknown = [s for s in wanted if s not in scenes or s not in criteria]
    if unknown:
        raise ValueError(f"unknown stop(s): {', '.join(unknown)}")

    briefs = {}
    for stop_id in wanted:
        stop = stops[stop_id]
        briefs[stop_id] = Brief(
            stop_id=stop_id,
            tour_id=stop["tour_id"],
            name=stop["name"],
            idea=scenes[stop_id],
            style=styles[stop["tour_id"]],
            must_show=tuple(item.strip() for item in criteria[stop_id].split(";") if item.strip()),
        )
    return briefs
