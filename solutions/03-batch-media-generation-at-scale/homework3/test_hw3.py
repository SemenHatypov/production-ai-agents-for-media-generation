"""Offline tests for the Homework 3 orders and run plan. No GPU, bucket or API key needed."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest
from orders import (
    FIELDS,
    MAX_PROMPT_CHARS,
    NEGATION,
    ORDERS,
    SCENES,
    SOURCE,
    build_order,
    build_orders,
    check_order,
    check_with_worker,
    hero_gift,
    judge_brief,
    scene_for,
    who,
    write_orders,
)
from plan import Limits, check_plan, group_ids, job_seconds, make_plan

# First wishlist items that would draw badly or name a brand if used as they are
AWKWARD = (
    "filament",
    "design software",
    "sports equipment",
    "camping gear",
    "lego set",
    "patterns",
    "tracks",
    "tech gadgets",
)


@pytest.fixture(scope="module")
def orders() -> list[dict[str, str]]:
    return build_orders()


def test_every_course_order_keeps_its_id_and_order(orders):
    with SOURCE.open(newline="", encoding="utf-8") as f:
        source = list(csv.DictReader(f))
    assert len(orders) == 200
    assert [o["id"] for o in orders] == [row["id"] for row in source]
    assert [o["wishlist"] for o in orders] == [row["wishlist"] for row in source]


def test_prompts_describe_only_what_the_picture_shows(orders):
    for order in orders:
        assert not NEGATION.search(order["prompt"]), order["id"]
        assert len(order["prompt"]) <= MAX_PROMPT_CHARS
        assert order["gift"] in order["prompt"]
        assert order["scene"] in order["prompt"]


def test_every_gift_reads_as_something_to_play_with(orders):
    raw_firsts = {o["wishlist"].split(",")[0].strip().lower() for o in orders}
    assert set(AWKWARD) <= raw_firsts  # the course data has them all as first items
    for order in orders:
        gift = order["gift"]
        assert gift not in AWKWARD, gift
        assert "lego" not in gift, gift
        assert not gift.startswith(("a a", "a e", "a i", "a o", "a u")), gift


@pytest.mark.parametrize(
    ("wishlist", "gift"),
    [
        ("a telescope", "a telescope"),
        ("Bike", "a bike"),
        ("easel, skateboard, guitar", "an easel"),
        ("Building blocks", "building blocks"),
        ("Lego set, easel", "a set of building bricks"),
        ("filament, Fishing rod", "a 3D printer with bright spools of filament".lower()),
        ("Remote control car, Dolls", "a remote-control car"),
    ],
)
def test_hero_gift(wishlist, gift):
    assert hero_gift(wishlist).lower() == gift


def test_an_empty_wishlist_is_refused():
    with pytest.raises(ValueError, match="empty"):
        hero_gift(" , books")


@pytest.mark.parametrize(
    ("age", "word"), [(2, "toddler"), (7, "7-year-old child"), (16, "16-year-old teenager")]
)
def test_who(age, word):
    assert who(age) == word


def test_scenes_are_stable_and_all_used(orders):
    assert scene_for("k01") == scene_for("k01")
    assert {o["scene"] for o in orders} == set(SCENES)


def test_a_prompt_with_a_negation_is_refused():
    order = build_order({"id": "k99", "name": "Ada", "age": "8", "wishlist": "a kite"})
    with pytest.raises(ValueError, match="says 'No'"):
        check_order({**order, "prompt": order["prompt"] + " No text."})
    with pytest.raises(ValueError, match="longer"):
        check_order({**order, "prompt": "x" * (MAX_PROMPT_CHARS + 1)})


def test_repeated_ids_are_refused(tmp_path: Path):
    source = tmp_path / "kids.csv"
    source.write_text("id,name,age,wishlist\nk01,Ada,8,a kite\nk01,Bo,9,a sled\n")
    with pytest.raises(ValueError, match="repeat"):
        build_orders(source)


def test_the_judge_brief_names_one_gift(orders):
    emma = orders[0]
    brief = judge_brief(emma)
    assert "Must show: a 7-year-old child using this gift: a telescope." in brief
    assert brief.endswith("Must not show: lettering or logos.")


def test_the_worker_accepts_the_saved_csv(orders, tmp_path: Path):
    path = tmp_path / "orders.csv"
    write_orders(orders, path)
    with path.open(newline="", encoding="utf-8") as f:
        assert tuple(csv.DictReader(f).fieldnames or ()) == FIELDS
    pytest.importorskip("pydantic")
    assert check_with_worker(path) == 200


def test_the_committed_csv_is_up_to_date(orders):
    with ORDERS.open(newline="", encoding="utf-8") as f:
        assert list(csv.DictReader(f)) == orders


def test_the_default_plan_fits_its_limits():
    plan = make_plan()
    check_plan(plan)
    assert (plan.groups, plan.jobs) == (4, 5)
    assert plan.expected_total_usd < 1.0
    assert plan.worst_case_usd <= plan.limits.budget_usd


def test_the_plan_counts_startup_once_per_job():
    plan = make_plan(orders=100, group_size=50, interrupt_after=10, spot_usd_per_hour=3.6)
    seconds = job_seconds(50) + job_seconds(10) + job_seconds(40)
    assert plan.jobs == 3
    assert plan.expected_gpu_usd == pytest.approx(seconds / 3600 * 3.6, abs=1e-4)


def test_a_plan_over_budget_is_refused():
    with pytest.raises(ValueError, match="budget"):
        check_plan(make_plan(spot_usd_per_hour=2.07))
    check_plan(make_plan(spot_usd_per_hour=2.07, limits=Limits(budget_usd=4.0)))


def test_a_timeout_shorter_than_a_group_is_refused():
    with pytest.raises(ValueError, match="timeout"):
        check_plan(make_plan(limits=Limits(job_timeout_min=5)))


@pytest.mark.parametrize(("size", "interrupt"), [(0, 1), (300, 1), (50, 0), (50, 50)])
def test_bad_groups_are_refused(size, interrupt):
    with pytest.raises(ValueError):
        make_plan(group_size=size, interrupt_after=interrupt)


def test_group_ids_cover_every_order_once():
    ids = [f"k{i:03d}" for i in range(1, 201)]
    groups = group_ids(ids, 50)
    assert list(groups) == ["orders-001-050", "orders-051-100", "orders-101-150", "orders-151-200"]
    assert sum(groups.values(), []) == ids
