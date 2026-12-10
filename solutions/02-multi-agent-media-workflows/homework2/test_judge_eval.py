"""Offline checks for the judge test: the golden set, the image variants and the scores."""

import asyncio

import pytest
from briefs import load_briefs
from judge_eval import (
    TRANSFORMS,
    Case,
    best_model,
    build_images,
    judge_case,
    load_cases,
    load_sources,
    muted,
    score,
    signed,
)
from PIL import Image, ImageStat
from pydantic_ai.messages import ModelResponse, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from review import build_judge


def colourful(size=(320, 200)) -> Image.Image:
    image = Image.new("RGB", size, (30, 90, 220))  # a blue sky
    image.paste((200, 40, 30), (0, size[1] // 2, size[0], size[1]))  # red brick
    return image


def saturation(image: Image.Image) -> float:
    return ImageStat.Stat(image.convert("HSV")).mean[1]


# --- the golden set -------------------------------------------------------------------------


def test_every_case_is_a_known_stop_source_and_transform():
    cases, sources, briefs = load_cases(), load_sources(), load_briefs()
    assert len(cases) == len({c.case for c in cases})
    for case in cases:
        assert case.stop_id in briefs and case.source in sources
        assert case.transform in TRANSFORMS and case.expected in ("PASS", "RETRY")
        assert case.why


def test_the_set_has_both_verdicts_and_every_source_has_a_licence():
    expected = {c.expected for c in load_cases()}
    assert expected == {"PASS", "RETRY"}
    assert all(s["author"] and s["license"] for s in load_sources().values())


def test_a_bad_row_is_refused(tmp_path):
    path = tmp_path / "cases.csv"
    path.write_text("case,stop_id,source,transform,expected,why\nx,wall-01,chapel,none,MAYBE,?\n")
    with pytest.raises(ValueError, match="expected"):
        load_cases(path)


# --- image variants -------------------------------------------------------------------------


def test_muted_drains_the_colour_and_keeps_the_size():
    image = colourful()
    quiet = muted(image)
    assert quiet.size == image.size
    assert saturation(quiet) < saturation(image) / 2


def test_signed_changes_only_the_bottom_right_corner():
    image = muted(colourful((400, 300)))
    mark = signed(image)
    diff = [
        (x, y)
        for x in range(0, 400, 4)
        for y in range(0, 300, 4)
        if image.getpixel((x, y)) != mark.getpixel((x, y))
    ]
    assert diff
    assert all(x > 400 * 0.6 and y > 300 * 0.8 for x, y in diff)


def test_build_images_makes_one_file_per_case_and_fetches_each_source_once(tmp_path):
    fetched = []

    def fake_fetch(title, dest):
        fetched.append(title)
        colourful().save(dest)

    cases = [
        Case("a", "wall-10", "bridge-wide", "muted", "PASS", "ok"),
        Case("b", "wall-10", "bridge-wide", "muted+signature", "RETRY", "signed"),
    ]
    images = build_images(cases, load_sources(), tmp_path / "src", tmp_path / "img", fake_fetch)
    assert sorted(images) == ["a", "b"] and all(p.is_file() for p in images.values())
    assert len(fetched) == 1


# --- scoring --------------------------------------------------------------------------------


def judge_answering(verdict: str) -> FunctionModel:
    def answer(messages, info: AgentInfo) -> ModelResponse:
        review = {"verdict": verdict, "problems": [], "fix": ""}
        if verdict == "RETRY":
            review = {"verdict": "RETRY", "problems": ["x"], "fix": "show y"}
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, review)])

    return FunctionModel(answer)


def test_judge_case_returns_the_verdict_and_tokens(tmp_path):
    path = tmp_path / "a.png"
    colourful().save(path)
    brief = load_briefs(["wall-10"])["wall-10"]
    trial = asyncio.run(judge_case(build_judge(judge_answering("PASS")), brief, path))
    assert trial["verdict"] == "PASS" and trial["tokens"] > 0


def test_judge_case_records_a_model_that_breaks(tmp_path):
    path = tmp_path / "a.png"
    colourful().save(path)

    def broken(messages, info):
        raise RuntimeError("no image input")

    brief = load_briefs(["wall-10"])["wall-10"]
    trial = asyncio.run(judge_case(build_judge(FunctionModel(broken)), brief, path))
    assert trial["verdict"] == "error" and "no image input" in trial["error"]


def test_score_counts_false_acceptances_and_rejections():
    cases = [
        Case("p", "wall-10", "bridge-wide", "muted", "PASS", ""),
        Case("r", "wall-10", "bridge-wide", "none", "RETRY", ""),
        Case("s", "wall-10", "bridge-wide", "none", "RETRY", ""),
    ]
    trials = [
        {"model": "lenient", "case": "p", "verdict": "PASS", "tokens": 10},
        {"model": "lenient", "case": "r", "verdict": "PASS", "tokens": 10},
        {"model": "lenient", "case": "s", "verdict": "RETRY", "tokens": 10},
        {"model": "strict", "case": "p", "verdict": "RETRY", "tokens": 50},
        {"model": "strict", "case": "r", "verdict": "RETRY", "tokens": 50},
        {"model": "strict", "case": "s", "verdict": "error", "tokens": 0},
    ]
    scores = score(trials, cases)
    assert scores["lenient"] == {
        "right": 2,
        "false_accepts": 1,
        "false_rejects": 0,
        "errors": 0,
        "tokens": 30,
    }
    assert scores["strict"]["false_rejects"] == 1 and scores["strict"]["errors"] == 1
    # a model with errors can't be the judge, whatever its other numbers
    assert best_model(scores) == "lenient"
    # fewest false acceptances first, as in lesson 2.4
    scores["strict"]["errors"] = 0
    assert best_model(scores) == "strict"
