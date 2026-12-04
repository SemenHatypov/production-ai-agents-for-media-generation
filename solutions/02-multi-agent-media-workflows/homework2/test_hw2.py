"""Offline checks for Homework 2: no GPU, no Token Factory, scripted models only."""

import asyncio
from pathlib import Path

import pytest
from briefs import Brief, load_briefs
from gpu import FakeGPU
from media_agent import build_media_agent, run_media_agent
from pydantic import ValidationError
from pydantic_ai import ModelRetry
from pydantic_ai.messages import (
    ModelResponse,
    TextPart,
    ToolCallPart,
    ToolReturnPart,
)
from pydantic_ai.models.function import AgentInfo, FunctionModel
from review import Review, build_judge
from studio import Studio

BRIEF = Brief(
    stop_id="s1",
    tour_id="t1",
    name="Stop 1",
    idea="a red bridge over a river",
    style="ink sketch",
    must_show=("a red bridge", "a river"),
)


def judge_model(verdicts: list[str]) -> FunctionModel:
    """A judge that answers with the given verdicts, one per call."""
    answers = iter(verdicts)

    def answer(messages, info: AgentInfo) -> ModelResponse:
        verdict = next(answers)
        review = {"verdict": verdict, "problems": [], "fix": ""}
        if verdict == "RETRY":
            review = {"verdict": "RETRY", "problems": ["no river"], "fix": "add the river"}
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, review)])

    return FunctionModel(answer)


def make_studio(tmp_path: Path, verdicts: list[str], max_attempts: int = 3) -> Studio:
    return Studio(
        briefs={BRIEF.stop_id: BRIEF},
        gpu=FakeGPU(),
        judge=build_judge(judge_model(verdicts)),
        out_dir=tmp_path,
        max_attempts=max_attempts,
    )


# --- briefs ---------------------------------------------------------------------------------


def test_real_briefs_cover_ten_stops_with_criteria():
    briefs = load_briefs()
    assert len(briefs) == 10
    assert {b.tour_id for b in briefs.values()} == {"berlin-wall", "queer-berlin"}
    assert all(b.must_show and b.style and b.idea for b in briefs.values())


def test_brief_checklist_names_what_to_show_and_avoid():
    text = BRIEF.checklist()
    assert "a red bridge" in text and "ink sketch" in text
    assert "readable text" in text


def test_unknown_stop_is_rejected():
    with pytest.raises(ValueError, match="unknown stop"):
        load_briefs(["nope"])


# --- review ---------------------------------------------------------------------------------


def test_retry_needs_a_problem_and_a_fix():
    with pytest.raises(ValidationError):
        Review(verdict="RETRY", problems=[], fix="")
    assert Review(verdict="PASS", problems=[], fix="").verdict == "PASS"


# --- studio rules, no agent -----------------------------------------------------------------


def test_generate_needs_a_running_gpu(tmp_path):
    studio = make_studio(tmp_path, [])
    with pytest.raises(ModelRetry, match="start_gpu"):
        studio.generate("s1", "a red bridge")


def test_attempts_are_capped_per_stop(tmp_path):
    studio = make_studio(tmp_path, [], max_attempts=2)
    studio.start_gpu()
    studio.generate("s1", "first")
    studio.generate("s1", "second")
    assert studio.generate("s1", "third").startswith("Stop")
    assert len(studio.images["s1"]) == 2


def test_one_review_per_image_and_only_pass_is_accepted(tmp_path):
    studio = make_studio(tmp_path, ["RETRY", "PASS"])
    studio.start_gpu()
    first = studio.generate("s1", "a bridge")
    review = asyncio.run(studio.review(first))
    again = asyncio.run(studio.review(first))  # no second vote: the saved review comes back
    assert review.verdict == again.verdict == "RETRY"
    assert studio.accepted() == {}

    second = studio.generate("s1", "a bridge over a river")
    assert asyncio.run(studio.review(second)).verdict == "PASS"
    assert studio.accepted() == {"s1": second}
    assert studio.generate("s1", "one more").startswith("Stop")  # the stop is done


@pytest.mark.parametrize(
    "prompt",
    [
        "a red bridge. No text, no signs",
        "a red bridge without people",
        "a red bridge, avoid logos",
        "a red bridge, don't show faces",
        "a red bridge. Do not add text",
    ],
)
def test_prompts_with_negations_are_refused_and_cost_no_attempt(tmp_path, prompt):
    studio = make_studio(tmp_path, [])
    studio.start_gpu()
    with pytest.raises(ModelRetry, match="negative prompt"):
        studio.generate("s1", prompt)
    assert studio.images.get("s1", []) == []


def test_words_that_only_contain_a_negation_are_fine(tmp_path):
    studio = make_studio(tmp_path, [])
    studio.start_gpu()
    assert studio.generate("s1", "Nollendorfplatz station, a notable knot of tracks").endswith(
        ".png"
    )


def test_review_refuses_unknown_images(tmp_path):
    studio = make_studio(tmp_path, [])
    with pytest.raises(ModelRetry, match="generate_image returned"):
        asyncio.run(studio.review("elsewhere.png"))


# --- the agent loop with scripted models ----------------------------------------------------


def scripted_media_model() -> FunctionModel:
    """Start the GPU, generate, review, regenerate on RETRY, review, stop the GPU, answer."""

    def step(messages, info: AgentInfo) -> ModelResponse:
        returns = [p for m in messages for p in m.parts if isinstance(p, ToolReturnPart)]
        images = [r.content for r in returns if r.tool_name == "generate_image"]
        reviews = [r for r in returns if r.tool_name == "review_image"]
        if not returns:
            return ModelResponse(parts=[ToolCallPart("start_gpu", {})])
        last = returns[-1].tool_name
        if last in ("start_gpu",) or (last == "review_image" and len(images) == 1):
            prompt = "a red bridge" if not images else "a red bridge over a river"
            return ModelResponse(
                parts=[ToolCallPart("generate_image", {"stop_id": "s1", "prompt": prompt})]
            )
        if last == "generate_image":
            return ModelResponse(parts=[ToolCallPart("review_image", {"image": images[-1]})])
        if last == "review_image" and len(reviews) == 2:
            return ModelResponse(parts=[ToolCallPart("stop_gpu", {})])
        return ModelResponse(parts=[TextPart("Done: s1 passed on the second try.")])

    return FunctionModel(step)


def test_agent_retries_after_a_retry_verdict_and_stops_the_gpu(tmp_path):
    studio = make_studio(tmp_path, ["RETRY", "PASS"])
    agent = build_media_agent(scripted_media_model())
    output, trace, tokens = asyncio.run(run_media_agent(agent, studio, "Illustrate stop s1."))

    assert "passed" in output
    assert tokens > 0  # the agent's and the judge's tokens together
    assert list(studio.accepted()) == ["s1"]
    assert len(studio.images["s1"]) == 2
    assert not studio.gpu.running
    assert [t["tool"] for t in trace] == [
        "start_gpu",
        "generate_image",
        "review_image",
        "generate_image",
        "review_image",
        "stop_gpu",
    ]


def test_gpu_is_stopped_even_when_the_agent_breaks(tmp_path):
    studio = make_studio(tmp_path, [])

    def broken(messages, info):
        if any(isinstance(p, ToolReturnPart) for m in messages for p in m.parts):
            raise RuntimeError("model went away")
        return ModelResponse(parts=[ToolCallPart("start_gpu", {})])

    with pytest.raises(RuntimeError, match="went away"):
        asyncio.run(run_media_agent(build_media_agent(FunctionModel(broken)), studio, "go"))
    assert studio.gpu.started_once and not studio.gpu.running


def test_agent_rewrites_refused_prompts_and_carries_on(tmp_path):
    """Two refused prompts in a row must not end the run: the agent gets a few tries."""
    prompts = ["a red bridge. No text", "a red bridge without signs", "a red bridge over a river"]

    def step(messages, info: AgentInfo) -> ModelResponse:
        parts = [p for m in messages for p in m.parts if isinstance(p, ToolReturnPart)]
        refused = [p for p in parts if p.outcome == "retried"]  # ModelRetry comes back like this
        done = [p for p in parts if p.outcome != "retried"]
        returns = [p.tool_name for p in done]
        images = [p.content for p in done if p.tool_name == "generate_image"]
        if not returns:
            return ModelResponse(parts=[ToolCallPart("start_gpu", {})])
        if returns[-1] == "start_gpu":
            prompt = prompts[len(refused)]
            return ModelResponse(
                parts=[ToolCallPart("generate_image", {"stop_id": "s1", "prompt": prompt})]
            )
        if returns[-1] == "generate_image":
            return ModelResponse(parts=[ToolCallPart("review_image", {"image": images[-1]})])
        if returns[-1] == "review_image":
            return ModelResponse(parts=[ToolCallPart("stop_gpu", {})])
        return ModelResponse(parts=[TextPart("Done: s1 passed.")])

    studio = make_studio(tmp_path, ["PASS"])
    agent = build_media_agent(FunctionModel(step))
    asyncio.run(run_media_agent(agent, studio, "Illustrate stop s1."))

    assert list(studio.accepted()) == ["s1"]
    assert list(studio.prompts.values()) == ["a red bridge over a river"]
