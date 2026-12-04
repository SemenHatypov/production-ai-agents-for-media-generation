"""The GPU behind the agent's tools: a real Sana Endpoint, or a fake one for offline runs.

Our code, not the agent, sets everything that costs money or carries credentials: the image,
the GPU, spot pricing, the token. The agent only asks to start, generate and stop.
"""

from __future__ import annotations

import base64
import itertools
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol

SANA_MODEL = "Efficient-Large-Model/Sana_1600M_1024px_diffusers"
SANA_IMAGE = "cr.eu-north1.nebius.cloud/e00gw2b7v3pxetvpy7/sana-serve:d315ae1"  # lesson 2.3
PLATFORM, PRESET = "gpu-l40s-a", "1gpu-8vcpu-32gb"  # Homework 1's L40S
SIZE, SEED, STEPS, GUIDANCE = "1024x1024", 7, 20, 4.5  # Homework 1's settings
NEGATIVE_PROMPT = "text, letters, words, signature, watermark, logo, blurry, distorted"
READY_TIMEOUT, STOP_TIMEOUT = "30m", "10m"


class GPU(Protocol):
    """What the Studio needs from a GPU: FakeGPU and SanaEndpoint both fit."""

    name: str
    running: bool
    started_once: bool
    seconds: float

    def start(self) -> None: ...
    def stop(self) -> None: ...
    def delete(self) -> None: ...
    def generate(self, prompt: str, out: Path) -> float: ...


class FakeGPU:
    """No GPU: copies images from a folder in turn, or draws plain placeholders."""

    name = "fake"

    def __init__(self, images_dir: Path | None = None):
        files = sorted(images_dir.glob("*.png")) if images_dir else []
        self._replay = itertools.cycle(files) if files else None
        self.running = False
        self.started_once = False
        self.seconds = 0.0

    def start(self) -> None:
        self.running = self.started_once = True

    def stop(self) -> None:
        self.running = False

    def delete(self) -> None:
        self.running = False

    def generate(self, prompt: str, out: Path) -> float:
        out.parent.mkdir(parents=True, exist_ok=True)
        if self._replay:
            out.write_bytes(next(self._replay).read_bytes())
        else:
            from PIL import Image

            Image.new("RGB", (256, 256), (128, 128, 128)).save(out)
        return 0.0


class SanaEndpoint:
    """A spot L40S Sana Endpoint the agent starts and stops, through nebius-serverless."""

    name = "sana"

    def __init__(self):
        self.endpoint: Any = None  # a nebius_serverless.Endpoint once started
        self.running = False
        self.started_once = False
        self.seconds = 0.0  # running time so far, for the cost
        self._since: float | None = None

    def start(self) -> None:
        import nebius_serverless as ns

        if self.endpoint is None:
            self.endpoint = ns.Endpoint(
                name=f"agent-sana-{datetime.now():%Y%m%d-%H%M%S}",
                image=SANA_IMAGE,
                port=8000,
                platform=PLATFORM,
                preset=PRESET,
                pricing="spot",
                disk="500Gi",
                shm="16Gi",
            ).create()  # the library makes the token; the agent never sees it
        elif not self.running:
            self.endpoint.start()
        self._since = time.monotonic()
        self.running = self.started_once = True
        self.endpoint.wait(READY_TIMEOUT, probe="/v1/models")  # ready when the model answers
        if self.endpoint.status != "RUNNING":
            raise RuntimeError(f"The sana endpoint is {self.endpoint.status}: check its logs")

    def stop(self) -> None:
        if not self.running:
            return
        endpoint = self._started()
        endpoint.stop()
        endpoint.wait(STOP_TIMEOUT, until="stopped")
        self.seconds += time.monotonic() - (self._since or time.monotonic())
        self.running = False

    def delete(self) -> None:
        if self.endpoint is not None:
            self.stop()
            self.endpoint.delete()
            self.endpoint: Any = None  # a nebius_serverless.Endpoint once started

    def _started(self) -> Any:
        if self.endpoint is None:
            raise RuntimeError("The sana endpoint isn't created yet: call start first")
        return self.endpoint

    def generate(self, prompt: str, out: Path) -> float:
        import requests

        endpoint = self._started()
        started = time.perf_counter()
        response = requests.post(
            f"{endpoint.url}/v1/images/generations",
            headers={"Authorization": f"Bearer {endpoint.token}"},
            json={
                "model": SANA_MODEL,
                "prompt": prompt,
                "size": SIZE,
                "seed": SEED,
                "num_inference_steps": STEPS,
                "guidance_scale": GUIDANCE,
                "negative_prompt": NEGATIVE_PROMPT,
                "response_format": "b64_json",
            },
            timeout=300,
        )
        response.raise_for_status()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(base64.b64decode(response.json()["data"][0]["b64_json"]))
        return time.perf_counter() - started
