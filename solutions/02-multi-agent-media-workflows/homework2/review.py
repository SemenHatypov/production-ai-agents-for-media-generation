"""The judge: a separate agent that compares one image with one stop's checklist.

As in lesson 2.4, it returns a typed Review that code can branch on, and a RETRY must say
what to change. The judge has no fallback model: pin one model and test that one.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, model_validator
from pydantic_ai import Agent, BinaryContent

JUDGE_INSTRUCTIONS = """
You review illustrations for an audio walking tour of Berlin.
You get one image and the checklist for its stop.

PASS only if everything under "Must show" is clearly visible, the image matches the style,
and nothing under "Must not show" is in the image, including small details in the corners.
Otherwise RETRY: list the problems and say how to change the image prompt to fix them.
Write the fix as what the image should show, never as what to leave out: the image model
follows negations badly, and text, logos and close-up faces are already in its negative prompt.
""".strip()


class Review(BaseModel):
    verdict: Literal["PASS", "RETRY"]
    problems: list[str]
    fix: str

    @model_validator(mode="after")
    def retry_says_what_to_change(self) -> Review:
        if self.verdict == "RETRY" and not (self.problems and self.fix.strip()):
            raise ValueError("A RETRY needs at least one problem and a fix for the prompt.")
        return self


def build_judge(model) -> Agent[None, Review]:
    return Agent(
        model=model, name="image_judge", output_type=Review, instructions=JUDGE_INSTRUCTIONS
    )


def image_content(path: Path) -> BinaryContent:
    media_type = (
        "image/jpeg" if path.suffix.lower() in (".jpg", ".jpeg") else f"image/{path.suffix[1:]}"
    )
    return BinaryContent(data=path.read_bytes(), media_type=media_type)
