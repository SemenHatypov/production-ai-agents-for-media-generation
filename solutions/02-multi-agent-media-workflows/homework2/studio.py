"""The rules around the expensive steps, in code: the agent's tools only call these methods.

- generate needs a running GPU, and each stop gets at most max_attempts images;
- a prompt that says what to leave out is refused before it costs an attempt:
  Sana follows negations badly, and the GPU code already sends a negative prompt;
- a stop that already has a PASS gets no more images;
- every image gets one review: asking again returns the saved verdict, not a second vote;
- accepted() counts only images the judge passed, whatever the agent says.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from briefs import Brief
from gpu import GPU
from pydantic_ai import Agent, ModelRetry
from review import Review, image_content

NEGATION = re.compile(r"\b(no|not|without|avoid|don't|never)\b", re.IGNORECASE)


@dataclass
class Studio:
    briefs: dict[str, Brief]
    gpu: GPU  # gpu.FakeGPU or gpu.SanaEndpoint
    judge: Agent[None, Review]
    out_dir: Path
    max_attempts: int = 3
    images: dict[str, list[str]] = field(default_factory=dict)  # stop -> its images, in order
    prompts: dict[str, str] = field(default_factory=dict)  # image -> the prompt that made it
    latencies: dict[str, float] = field(default_factory=dict)  # image -> generation seconds
    reviews: dict[str, Review] = field(default_factory=dict)  # image -> its one review
    stop_of: dict[str, str] = field(default_factory=dict)  # image -> its stop

    def start_gpu(self) -> str:
        self.gpu.start()
        return "The GPU is ready."

    def stop_gpu(self) -> str:
        self.gpu.stop()
        return "The GPU is stopped."

    def generate(self, stop_id: str, prompt: str) -> str:
        if stop_id not in self.briefs:
            raise ModelRetry(f"Use one of these stop ids: {', '.join(self.briefs)}.")
        if not self.gpu.running:
            raise ModelRetry("The GPU isn't running. Call start_gpu first.")
        if found := NEGATION.search(prompt):
            raise ModelRetry(
                f"Remove '{found.group()}' and what follows it: describe only what the image "
                "shows. Text, logos and close-up faces are already in the negative prompt."
            )
        if stop_id in self.accepted():
            return f"Stop: {stop_id} already has an image that passed. Move on."
        made = self.images.setdefault(stop_id, [])
        if len(made) >= self.max_attempts:
            return f"Stop: no attempts left for {stop_id}. Move on and report it."
        path = self.out_dir / f"{stop_id}-{len(made) + 1}.png"
        self.latencies[str(path)] = self.gpu.generate(prompt, path)
        made.append(str(path))
        self.prompts[str(path)] = prompt
        self.stop_of[str(path)] = stop_id
        return str(path)

    async def review(self, image: str, usage=None) -> Review:
        if image not in self.stop_of:
            raise ModelRetry("Pass one of the paths generate_image returned.")
        if image not in self.reviews:
            brief = self.briefs[self.stop_of[image]]
            result = await self.judge.run(
                [brief.checklist(), image_content(Path(image))], usage=usage
            )
            self.reviews[image] = result.output
        return self.reviews[image]

    def accepted(self) -> dict[str, str]:
        """stop -> the image that passed. Only the judge's PASS counts."""
        return {
            self.stop_of[image]: image
            for image, review in self.reviews.items()
            if review.verdict == "PASS"
        }
