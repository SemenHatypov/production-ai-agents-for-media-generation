"""The Homework 3 run plan: groups, limits and a cost estimate, decided before any GPU starts.

The timings come from the lesson 3.3 recording: a fresh Spot H100 Job spends about 400 s on
startup and loading Sana, then about a second per 512 px picture. The judge (Gemma 3 27B on
Token Factory) cost about $0.00019 per review there. Larger groups pay that startup fewer
times, so the plan uses 4 groups of 50 plus one replacement Job for the interrupted group.

The budget check is the lesson 3.4 rule: the worst case, every Job running to its timeout plus
a review for every order, has to fit in the budget before anything is submitted. Check the
current Spot price first and pass it with --spot-usd-per-hour.

Usage, from the repository root:
    uv run python solutions/03-batch-media-generation-at-scale/homework3/plan.py
    uv run python solutions/03-batch-media-generation-at-scale/homework3/plan.py --spot-usd-per-hour 2.07
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path

from orders import ORDERS, REPO

HERE = Path(__file__).resolve().parent
PLAN = HERE / "plan.json"

STARTUP_AND_LOAD_S = 400.0  # lesson 3.3 recording: 397-400 s per fresh Job
DRAW_S_PER_PICTURE = 1.0  # lesson 3.3 recording: 24.9 s for 25 pictures
JUDGE_USD_PER_REVIEW = 0.0046 / 25  # lesson 3.3 recording: 25 reviews for $0.0046
SPOT_USD_PER_HOUR = 0.85  # lesson 3.3 recording, 30 Nov 2026; check before launch


@dataclass(frozen=True)
class Limits:
    budget_usd: float = 2.00
    deadline_min: float = 120.0  # from the first submission to the last review
    job_timeout_min: float = 20.0  # --timeout on every Job, the replacement included
    min_acceptance: float = 0.5  # cumulative PASS share, checked after each group


@dataclass(frozen=True)
class Plan:
    orders: int
    group_size: int
    groups: int
    interrupt_after: int  # pictures saved in the interrupted group before the cancel
    jobs: int
    expected_wall_min: float
    expected_gpu_usd: float
    expected_judge_usd: float
    expected_total_usd: float
    worst_case_usd: float
    spot_usd_per_hour: float
    limits: Limits


def job_seconds(pictures: int) -> float:
    return STARTUP_AND_LOAD_S + pictures * DRAW_S_PER_PICTURE


def make_plan(
    orders: int = 200,
    group_size: int = 50,
    interrupt_after: int = 5,
    spot_usd_per_hour: float = SPOT_USD_PER_HOUR,
    limits: Limits = Limits(),
) -> Plan:
    """The expected run: groups one after another on one Spot GPU, one of them interrupted."""
    if not 0 < group_size <= orders:
        raise ValueError("The group size must be between 1 and the number of orders.")
    if not 0 < interrupt_after < group_size:
        raise ValueError("Interrupt after at least one picture and before the group ends.")
    groups = math.ceil(orders / group_size)
    # Every group but one runs in full; the interrupted one is split between two Jobs
    seconds = [job_seconds(min(group_size, orders - i * group_size)) for i in range(groups - 1)]
    seconds += [job_seconds(interrupt_after), job_seconds(group_size - interrupt_after)]
    jobs = len(seconds)
    gpu_usd = sum(seconds) / 3600 * spot_usd_per_hour
    judge_usd = orders * JUDGE_USD_PER_REVIEW
    worst = jobs * limits.job_timeout_min / 60 * spot_usd_per_hour + judge_usd
    return Plan(
        orders=orders,
        group_size=group_size,
        groups=groups,
        interrupt_after=interrupt_after,
        jobs=jobs,
        expected_wall_min=round(sum(seconds) / 60, 1),
        expected_gpu_usd=round(gpu_usd, 4),
        expected_judge_usd=round(judge_usd, 4),
        expected_total_usd=round(gpu_usd + judge_usd, 4),
        worst_case_usd=round(worst, 4),
        spot_usd_per_hour=spot_usd_per_hour,
        limits=limits,
    )


def check_plan(plan: Plan) -> None:
    """Refuse a plan that could break a limit before it starts."""
    if plan.worst_case_usd > plan.limits.budget_usd:
        raise ValueError(
            f"Worst case ${plan.worst_case_usd:.2f} is over the ${plan.limits.budget_usd:.2f} "
            "budget: shorten the Job timeout, use bigger groups or raise the budget."
        )
    if plan.expected_wall_min > plan.limits.deadline_min:
        raise ValueError(
            f"The expected {plan.expected_wall_min} min is over the "
            f"{plan.limits.deadline_min} min deadline."
        )
    if plan.limits.job_timeout_min * 60 < job_seconds(plan.group_size):
        raise ValueError("The Job timeout is shorter than one full group needs.")


def group_ids(ids: list[str], group_size: int) -> dict[str, list[str]]:
    """Group names the way the lessons name shards, such as orders-001-050."""
    return {
        f"orders-{start + 1:03d}-{min(start + group_size, len(ids)):03d}": ids[
            start : start + group_size
        ]
        for start in range(0, len(ids), group_size)
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--group-size", type=int, default=50)
    parser.add_argument("--spot-usd-per-hour", type=float, default=SPOT_USD_PER_HOUR)
    args = parser.parse_args()

    import csv  # noqa: PLC0415

    with ORDERS.open(newline="", encoding="utf-8") as f:
        ids = [row["id"] for row in csv.DictReader(f)]
    plan = make_plan(len(ids), args.group_size, spot_usd_per_hour=args.spot_usd_per_hour)
    check_plan(plan)
    groups = group_ids(ids, args.group_size)
    PLAN.write_text(json.dumps({**asdict(plan), "group_ids": groups}, indent=2) + "\n")
    print(json.dumps(asdict(plan), indent=2))
    print(f"Groups: {', '.join(groups)}. Saved {PLAN.relative_to(REPO)}")


if __name__ == "__main__":
    main()
